"""The endpoints, served on a local port, with a fake subprocess."""

import http.client
import json
import sys
import threading
import time
from typing import get_args

import pytest
from ui_helpers import FakeRun, make_root, manifest_ids, store

from flagpoint.cli import build_parser
from flagpoint.fake_llm import Scenario
from ui import jobs, server

OPENED: list[str] = []
sys.addaudithook(lambda event, args: event == "open" and OPENED.append(str(args[0])))


class Client:
    def __init__(self, running):
        self.port = running.server_address[1]

    def request(self, method, path, body=None, headers=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        connection.request(method, path, body, headers or {})  # the path is sent as written
        response = connection.getresponse()
        data = response.read()
        connection.close()
        return response.status, data

    def get(self, path, **headers):
        status, data = self.request("GET", path, headers=headers)
        return status, json.loads(data)

    def post(self, body, **headers):
        sent = {"Content-Type": "application/json", **headers}
        status, data = self.request("POST", "/api/runs", json.dumps(body), sent)
        return status, json.loads(data)

    def wait(self):
        for _ in range(200):
            job = self.get("/api/job")[1]
            if job and not job["running"]:
                return job
            time.sleep(0.02)
        raise AssertionError("the run did not end")


@pytest.fixture
def root(tmp_path):
    return make_root(tmp_path)


@pytest.fixture
def start(root):
    """Starts a server over `root`; returns a client and the fake subprocess."""
    servers = []

    def make(name="discount_codes", **options):
        fake = FakeRun(root / "logs", name, **options)
        runner = jobs.Runner(root, root / "logs", popen=fake, kill=fake.kill_it, timeout=1)
        running = server.Server(0, root, runner)
        threading.Thread(target=running.serve_forever, args=(0.02,), daemon=True).start()
        servers.append(running)
        return Client(running), fake

    yield make
    for running in servers:
        running.shutdown()
        running.server_close()


REQUEST = {"project": "shop", "feature": "discount_codes", "mode": "offline"}


def test_a_started_run_can_be_followed_by_offset(start):
    client, fake = start()
    status, job = client.post(REQUEST)
    assert (status, job["running"]) == (202, True)
    assert fake.argv == ["uv", "run", "flagpoint", "run", "--project=shop",
                         "--feature=discount_codes", "--mode=offline", "--scenario=normal"]
    assert fake.options["start_new_session"] and fake.options["cwd"].name == "root"
    assert client.get("/api/job")[1]["run_id"] == fake.run_id  # found before the run ends
    status, found = client.get(f"/api/events?run={fake.run_id}&offset=14")
    assert (status, found["offset"], [s["index"] for s in found["steps"]]) == (200, 16, [14, 15])
    assert found["graph"]["finished"] and found["calls"]
    assert found["result"]["heading"] == "Where the flag goes"
    assert client.post(REQUEST)[0] == 409
    fake.release.set()
    job = client.wait()
    assert (job["exit_code"], job["run_id"], job["error"]) == (0, fake.run_id, None)
    assert job["verdict"].startswith("SUCCESS") and "Trace:" in job["output"]


def test_a_run_past_the_time_limit_is_killed(start):
    client, fake = start(hang=True)
    client.post(REQUEST)
    job = client.wait()
    assert fake.killed and job["error"] == "stopped after 1 seconds"
    assert job["run_id"] == fake.run_id  # matched by project, feature and mode


def test_a_missing_command_is_reported(root):
    def absent(*args, **kwargs):
        raise FileNotFoundError("uv")

    job = jobs.Runner(root, root / "logs", popen=absent).start(dict(REQUEST, scenario="normal", hint=""))
    assert not job["running"] and "uv" in job["error"]


@pytest.mark.parametrize(("change", "status"), [
    ({"project": "billing"}, 400), ({"feature": " "}, 400), ({"mode": "replay"}, 400),
    ({"scenario": "nothing"}, 400), ({"mode": "live", "scenario": "never_submits"}, 400),
    ({"hint": "a" * 1001}, 400), ({"feature": ["x"]}, 400), ({"feature": "a\u0000b"}, 400),
])
def test_bad_form_values_start_nothing(start, change, status):
    client, fake = start()
    assert client.post({**REQUEST, **change})[0] == status and fake.argv is None


@pytest.mark.parametrize("headers", [
    {"Host": "example.test"}, {"Origin": "http://example.test"}, {"Content-Type": "text/plain"},
])
def test_another_page_cannot_start_a_run(start, headers):
    client, fake = start()
    assert client.post(REQUEST, **headers)[0] in (400, 403) and fake.argv is None


def test_values_are_never_read_as_options(start):
    request = {"project": "shop", "feature": "--help", "mode": "live", "scenario": "normal",
               "hint": "--mode=offline"}
    args = build_parser().parse_args(jobs.command(request)[3:])
    assert (args.feature, args.hint, args.mode) == ("--help", "--mode=offline", "live")


def test_the_scenario_list_matches_the_command_line():
    assert jobs.SCENARIOS == get_args(Scenario)


def test_a_project_file_is_served(start):
    client, _ = start()
    status, found = client.get("/api/file?path=shop/app.py")
    assert status == 200 and "def apply_code" in found["text"]


@pytest.mark.parametrize(("path", "status"), [
    ("../secret.txt", 403), ("shop/../../secret.txt", 403), ("shop/..%2F..%2Fsecret.txt", 403),
    ("..\\secret.txt", 403), ("/etc/hosts", 403), ("C:/secret.txt", 403),
    ("shop/link.txt", 403), ("shop/folder/secret.txt", 403), ("shop/.env", 403),
    ("shop", 404), ("shop/nothing.py", 404), ("", 403),
])
def test_the_file_endpoint_stays_inside_projects(start, root, path, status):
    (root / "secret.txt").write_text("outside-value")
    (root / ".env").write_text("outside-value")
    (root / "projects" / "shop" / "link.txt").symlink_to(root / "secret.txt")
    (root / "projects" / "shop" / "folder").symlink_to(root)
    (root / "projects" / "shop" / ".env").write_text("outside-value")
    client, _ = start()
    found_status, data = client.request("GET", f"/api/file?path={path}")
    assert found_status == status and b"outside-value" not in data


@pytest.mark.parametrize("path", [
    "/static/../server.py", "/static/%2e%2e/server.py", "/static//etc/hosts", "/server.py",
    "/api/events?run=../../etc/hosts", "/api/plan?run=" + "0" * 32,
])
def test_other_addresses_serve_nothing(start, path):
    client, _ = start()
    status, data = client.request("GET", path)
    assert status in (403, 404) and b"import" not in data


def test_every_view_answers_and_no_settings_file_is_opened(start, root):
    (root / ".env").write_text("FLAGPOINT_LLM_API_KEY=settings-value")
    run_id = store(root / "logs", "rejected")
    client, fake = start()
    OPENED.clear()
    seen = b""
    for path in ["/", "/static/app.css", "/static/run.js", "/api/options", "/api/runs",
                 "/api/job", "/api/evaluation", "/api/guardrails", f"/api/events?run={run_id}",
                 f"/api/replay?run={run_id}", f"/api/plan?run={run_id}"]:
        status, data = client.request("GET", path)
        assert status == 200, path
        seen += data
    client.post({**REQUEST, "mode": "live"})
    fake.release.set()
    client.wait()
    assert OPENED and not [p for p in OPENED if p.rsplit("/", 1)[-1].startswith(".env")]
    assert b"settings-value" not in seen
    assert {p["id"] for p in client.get("/api/options")[1]["projects"]} == manifest_ids()
    replayed = client.get(f"/api/replay?run={run_id}")[1]
    assert len(replayed["frames"]) == 21
    assert replayed["result"]["heading"] == "No plan was accepted"


def test_the_page_says_what_offline_mode_is(start):
    client, _ = start()
    page = client.request("GET", "/")[1].decode()
    assert "Offline mode replays scripted answers and does not measure accuracy." in page
    assert server.HOST == "127.0.0.1" and server.DEFAULT_PORT == 8770

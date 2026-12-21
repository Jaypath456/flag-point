"""The command-line entry point. Settings are replaced, so no settings file is read."""

import pytest

from flagpoint import cli, paths
from flagpoint.config import Settings
from flagpoint.errors import TransientLLMError

KEY = "unit-test-key"
SETTINGS = Settings(llm_api_key=KEY, llm_base_url="https://gateway.example/v1", llm_model="m-1")


class Gateway(cli.GatewayLLM):
    reply: object = '{"ok": true}'

    def complete(self, messages):
        if isinstance(self.reply, Exception):
            raise self.reply
        return self.reply


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr(cli, "load_settings", lambda: SETTINGS)
    monkeypatch.setattr(cli, "GatewayLLM", Gateway)


def test_no_arguments_prints_help(capsys):
    assert cli.main([]) == 0
    assert "llm-check" in capsys.readouterr().out


def test_llm_check_prints_model_and_latency_only(capsys):
    assert cli.main(["llm-check"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("model: m-1\nlatency: ") and KEY not in out


@pytest.mark.parametrize(("reply", "message"), [
    (TransientLLMError("could not connect to the gateway"), "could not connect"),
    ("", "empty reply")])
def test_llm_check_failures(capsys, monkeypatch, reply, message):
    monkeypatch.setattr(Gateway, "reply", reply)
    assert cli.main(["llm-check"]) == 1
    assert message in capsys.readouterr().err


def test_llm_check_without_settings(capsys, monkeypatch):
    monkeypatch.setattr(cli, "load_settings", lambda: Settings())
    assert cli.main(["llm-check"]) == 1
    assert "FLAGPOINT_LLM_MODEL" in capsys.readouterr().err


@pytest.fixture
def logs(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "LOGS_DIR", tmp_path)
    return tmp_path


@pytest.mark.parametrize(("args", "code", "verdict"), [
    (["--feature", "discount_codes"], 0, "SUCCESS - "),
    (["--feature", "discount_codes", "--scenario", "requests_write_tool"], 1, "BLOCKED - "),
    (["--feature", "delete the code"], 1, "REFUSED - destructive_change"),
    (["--feature", "x"], 2, "FAILED - invalid_input")])
def test_run_exit_codes_and_verdict(capsys, logs, args, code, verdict):
    assert cli.main(["run", "--project", "shop", *args]) == code
    out = capsys.readouterr().out
    assert out.startswith("Mode: offline\n") and out.splitlines()[-1].startswith(verdict)
    assert len(list(logs.glob("*.jsonl"))) == 1


def test_a_scenario_is_offline_only(capsys, logs):
    with pytest.raises(SystemExit):
        cli.main(["run", "--project", "shop", "--feature", "codes", "--mode", "live",
                  "--scenario", "never_submits"])
    assert list(logs.iterdir()) == []

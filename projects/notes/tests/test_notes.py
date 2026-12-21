import pytest

import app
import store
from flags import is_enabled


@pytest.fixture(autouse=True)
def notes_file(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "NOTES_FILE", tmp_path / "notes.json")


def test_add_and_list():
    assert app.add_command(["buy", "milk"]) == "Added note 1."
    assert app.add_command(["call", "home"]) == "Added note 2."
    assert app.list_command([]) == "1. buy milk\n2. call home"


def test_empty_list():
    assert app.list_command([]) == "No notes."


def test_unknown_command_shows_help(capsys):
    assert app.main(["remove"]) == 1
    assert capsys.readouterr().out.startswith("Commands:")


def test_flag_can_be_switched_off(monkeypatch):
    monkeypatch.setenv("FLAGPOINT_FLAGS_OFF", "one, two")
    assert not is_enabled("two")
    assert is_enabled("three")


@pytest.mark.feature("export_csv")
def test_export_writes_a_header_and_rows(tmp_path):
    app.add_command(["milk,", "eggs"])
    target = tmp_path / "out.csv"
    assert app.export_command([str(target)]) == f"Exported 1 note(s) to {target}."
    assert target.read_text(encoding="utf-8") == 'id,text\n1,"milk, eggs"\n'


@pytest.mark.feature("tags")
def test_list_can_be_filtered_by_tag():
    app.add_command(["buy", "milk"])
    app.add_command(["call", "home"])
    assert app.tag_command(["2", "#Family"]) == "Tagged note 2."
    assert app.list_command(["family"]) == "2. call home"


@pytest.mark.feature("tags")
def test_tagging_a_missing_note():
    assert app.tag_command(["9", "x"]) == "No note 9."

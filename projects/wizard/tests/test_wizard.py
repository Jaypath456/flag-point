import pytest

from flags import is_enabled
from flow import Wizard, preview, run
from render import render_step


def play(*choices):
    shown = []
    feed = iter(choices)
    answers = run(read=lambda _: next(feed), write=shown.append)
    return answers, shown


def test_answers_are_collected_in_order():
    answers, _ = play("Ada", "ada@example.com", "pro")
    assert answers == {"name": "Ada", "email": "ada@example.com", "plan": "pro"}


def test_invalid_answer_stays_on_the_step():
    wizard = Wizard()
    wizard.next("Ada")
    assert not wizard.next("not-an-address")
    assert wizard.index == 1


def test_preview_shows_every_step():
    shown = []
    preview(write=shown.append)
    assert len(shown) == 3


def test_flag_can_be_switched_off(monkeypatch):
    monkeypatch.setenv("FLAGPOINT_FLAGS_OFF", "one, two")
    assert not is_enabled("two")
    assert is_enabled("three")


@pytest.mark.feature("back_button")
def test_back_returns_to_the_previous_step():
    wizard = Wizard()
    wizard.next("Ada")
    assert wizard.back()
    assert wizard.index == 0
    assert wizard.answers == {}


@pytest.mark.feature("back_button")
def test_back_on_the_first_step_does_nothing():
    assert not Wizard().back()


@pytest.mark.feature("back_button")
def test_typing_b_lets_an_answer_be_changed():
    answers, _ = play("Ada", "b", "Grace", "q")
    assert answers == {"name": "Grace"}


@pytest.mark.feature("progress_bar")
def test_progress_bar_fills_up():
    assert render_step(0).splitlines()[0] == "[####--------]"
    assert render_step(2).splitlines()[0] == "[############]"

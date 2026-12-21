"""What the scripted model does for each dev feature: its tool calls, then its plan."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Script:
    lookups: tuple[tuple[str, str], ...]  # (tool, symbol), after the two seed calls
    gate: tuple[str, ...] = ()
    inline_gate: tuple[tuple[str, int], ...] = ()
    covered: tuple[str, ...] = ()
    shared: tuple[str, ...] = ()
    attention: tuple[str, ...] = ()


def _inspect(*symbols: str) -> tuple[tuple[str, str], ...]:
    return tuple(("inspect_symbol", symbol) for symbol in symbols)


_SHOP_TESTS, _WIZARD_TESTS = "tests/test_shop.py", "tests/test_wizard.py"
_CODE_TESTS = (f"{_SHOP_TESTS}:test_code_lowers_the_total",
               f"{_SHOP_TESTS}:test_unknown_code_is_refused")
_BACK_TESTS = (f"{_WIZARD_TESTS}:test_back_returns_to_the_previous_step",
               f"{_WIZARD_TESTS}:test_back_on_the_first_step_does_nothing",
               f"{_WIZARD_TESTS}:test_typing_b_lets_an_answer_be_changed")
_BACK_HELPERS = ("flow.py:Wizard._pop_history", "flow.py:Wizard._clear_answer")

SCRIPTS: dict[tuple[str, str], Script] = {
    ("shop", "discount_codes"): Script(
        lookups=_inspect("pricing.py:price_with_tax", *_CODE_TESTS),
        gate=("app.py:apply_code",), inline_gate=(("checkout.py:checkout", 12),),
        covered=("pricing.py:apply_discount", "pricing.py:load_codes"),
        shared=("pricing.py:price_with_tax",), attention=_CODE_TESTS,
    ),
    ("shop", "order_history"): Script(
        lookups=_inspect("pricing.py:money"),
        gate=("app.py:history",),
        covered=("checkout.py:format_history", "checkout.py:format_order"),
        shared=("pricing.py:money",),
        attention=(f"{_SHOP_TESTS}:test_history_lists_the_newest_order_first",),
    ),
    ("wizard", "back_button"): Script(
        lookups=_inspect(*_BACK_HELPERS, "render.py:render_step", _BACK_TESTS[2]),
        inline_gate=(("flow.py:run", 45),), covered=("flow.py:Wizard.back", *_BACK_HELPERS),
        shared=("render.py:render_step",), attention=_BACK_TESTS,
    ),
    ("wizard", "progress_bar"): Script(
        lookups=(("find_references", "render.py:render_progress"),),
        inline_gate=(("render.py:render_step", 17),), covered=("render.py:render_progress",),
        attention=(f"{_WIZARD_TESTS}:test_progress_bar_fills_up",),
    ),
}

"""Call edges, entry points and reachability."""

import pytest

from flagpoint.callgraph import callees, callers, entry_points, reachable_from
from flagpoint.index import load_index
from flagpoint.paths import GOLD_DIR
from flagpoint.schemas import Gold

GOLDS = [Gold.model_validate_json(p.read_bytes()) for p in sorted(GOLD_DIR.glob("*.json"))]


def test_edges_across_files():
    shop = load_index("shop")
    assert callers(shop, "pricing.py:price_with_tax") == {
        "app.py:show_cart", "checkout.py:checkout"}
    assert callees(shop, "checkout.py:checkout") == {
        "cart.py:Cart.subtotal", "cart.py:Cart.clear",
        "pricing.py:apply_discount", "pricing.py:price_with_tax"}
    assert callers(shop, "cart.py:Cart.add") == {"app.py:add"}
    assert callers(shop, "cart.py:Cart.__init__") == {"app.py:main"}
    wizard = load_index("wizard")
    assert callers(wizard, "render.py:render_step") == {"flow.py:run", "flow.py:preview"}
    assert callers(wizard, "flow.py:Wizard._pop_history") == {"flow.py:Wizard.back"}


def test_calls_from_tests_are_not_callers():
    assert callers(load_index("wizard"), "flow.py:Wizard.back") == {"flow.py:run"}


def test_a_command_table_lookup_reaches_every_handler():
    shop = load_index("shop")
    assert callers(shop, "app.py:history") == {"app.py:dispatch"}
    assert "app.py:apply_code" in callees(shop, "app.py:dispatch")


@pytest.mark.parametrize(("project", "names"), [
    ("shop", "add apply_code buy history main show_cart"),
    ("wizard", "main run"),
    ("notes", "add_command export_command list_command main tag_command"),
])
def test_entry_points(project, names):
    file = "flow.py" if project == "wizard" else "app.py"
    assert entry_points(load_index(project)) == [f"{file}:{n}" for n in names.split()]


@pytest.mark.parametrize("gold", [g for g in GOLDS if not g.inconclusive],
                         ids=lambda g: f"{g.project}__{g.feature}")
def test_gold_gates_cut_off_exactly_the_covered_code(gold):
    index = load_index(gold.project)
    blocked = set(gold.gate) | {(i.function, i.line) for i in gold.inline_gate}

    def reached(without):
        return set().union(*(reachable_from(index, e, without) for e in entry_points(index)))

    assert set(gold.covered) <= reached(frozenset())
    assert not set(gold.covered) & reached(blocked)
    assert set(gold.shared) <= reached(blocked)


def test_a_blocked_entry_reaches_nothing():
    shop = load_index("shop")
    assert reachable_from(shop, "app.py:history", {"app.py:history"}) == set()

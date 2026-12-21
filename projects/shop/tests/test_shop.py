import pytest

import app
from cart import Cart
from checkout import ORDERS, checkout
from flags import is_enabled


@pytest.fixture(autouse=True)
def empty_history():
    ORDERS.clear()


def cart_with(name, quantity):
    cart = Cart()
    cart.add(name, quantity)
    return cart


def test_add_and_show_cart():
    cart = Cart()
    assert app.dispatch(cart, "add mug 2") == "Added 2 x mug."
    assert app.dispatch(cart, "cart") == "mug x2  $17.28"


def test_checkout_adds_tax_and_empties_the_cart():
    cart = cart_with("shirt", 1)
    assert checkout(cart)["total"] == 16.2
    assert cart.items == {}


def test_unknown_item_is_reported():
    assert app.dispatch(Cart(), "add hat") == "No such item: hat"


def test_flag_can_be_switched_off(monkeypatch):
    monkeypatch.setenv("FLAGPOINT_FLAGS_OFF", "one, two")
    assert not is_enabled("two")
    assert is_enabled("three")


@pytest.mark.feature("discount_codes")
def test_code_lowers_the_total():
    cart = cart_with("shirt", 2)
    assert app.dispatch(cart, "apply-code save10") == "Code SAVE10 applied."
    assert checkout(cart)["total"] == 29.16


@pytest.mark.feature("discount_codes")
def test_unknown_code_is_refused():
    cart = cart_with("mug", 1)
    assert app.dispatch(cart, "apply-code FREE") == "Unknown code: FREE"
    assert cart.code is None


@pytest.mark.feature("order_history")
def test_history_lists_the_newest_order_first():
    checkout(cart_with("mug", 1))
    checkout(cart_with("poster", 2))
    lines = app.dispatch(Cart(), "history").splitlines()
    assert lines == ["#2  2 item(s)  $10.80", "#1  1 item(s)  $8.64"]

"""Turns a cart into an order and keeps the orders placed in this session."""

from pricing import apply_discount, money, price_with_tax

ORDERS = []


def checkout(cart):
    if not cart.items:
        raise ValueError("The cart is empty.")
    subtotal = cart.subtotal()
    if cart.code:
        total = price_with_tax(apply_discount(subtotal, cart.code))
    else:
        total = price_with_tax(subtotal)
    order = {"number": len(ORDERS) + 1, "items": dict(cart.items), "total": total}
    ORDERS.append(order)
    cart.clear()
    return order


def format_order(order):
    count = sum(order["items"].values())
    return f"#{order['number']}  {count} item(s)  {money(order['total'])}"


def format_history(orders, limit):
    if not orders:
        return "No orders yet."
    return "\n".join(format_order(order) for order in reversed(orders[-limit:]))

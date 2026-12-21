"""Command-line store: type a command, read the reply."""

from cart import PRICES, Cart
from checkout import ORDERS, checkout, format_history
from pricing import load_codes, money, price_with_tax

SETTINGS = {"history_limit": 5}


def add(cart, args):
    if not args or (len(args) > 1 and not args[1].isdigit()):
        return "Usage: add ITEM [QUANTITY]"
    quantity = int(args[1]) if len(args) > 1 else 1
    cart.add(args[0], quantity)
    return f"Added {quantity} x {args[0]}."


def show_cart(cart, args):
    lines = [
        f"{name} x{quantity}  {money(price_with_tax(PRICES[name] * quantity))}"
        for name, quantity in cart.items.items()
    ]
    return "\n".join(lines) or "The cart is empty."


def apply_code(cart, args):
    code = args[0].upper() if args else ""
    if code not in load_codes():
        return f"Unknown code: {code}"
    cart.code = code
    return f"Code {code} applied."


def buy(cart, args):
    order = checkout(cart)
    return f"Order {order['number']} placed: {money(order['total'])}"


def history(cart, args):
    return format_history(ORDERS, SETTINGS["history_limit"])


COMMANDS = {
    "add": add,
    "cart": show_cart,
    "apply-code": apply_code,
    "checkout": buy,
    "history": history,
}


def dispatch(cart, line):
    name, *args = line.split() or [""]
    handler = COMMANDS.get(name)
    if handler is None:
        return f"Commands: {', '.join(COMMANDS)}, quit"
    try:
        return handler(cart, args)
    except ValueError as error:
        return str(error)


def main():
    cart = Cart()
    while (line := input("shop> ").strip()) != "quit":
        print(dispatch(cart, line))


if __name__ == "__main__":
    main()

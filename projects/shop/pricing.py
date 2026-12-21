"""Prices, tax and discounts."""

TAX_RATE = 0.08
CODES = {"SAVE10": 10, "SAVE25": 25}


def price_with_tax(amount):
    return round(amount * (1 + TAX_RATE), 2)


def money(amount):
    return f"${amount:.2f}"


def load_codes():
    return dict(CODES)


def apply_discount(amount, code):
    percent = load_codes()[code]
    return amount * (100 - percent) / 100

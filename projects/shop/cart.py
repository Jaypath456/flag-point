"""The shopping cart for one session."""

PRICES = {"mug": 8.0, "shirt": 15.0, "poster": 5.0}


class Cart:
    def __init__(self):
        self.items = {}
        self.code = None

    def add(self, name, quantity=1):
        if name not in PRICES:
            raise ValueError(f"No such item: {name}")
        if quantity < 1:
            raise ValueError("Quantity must be at least 1.")
        self.items[name] = self.items.get(name, 0) + quantity

    def subtotal(self):
        return sum(PRICES[name] * quantity for name, quantity in self.items.items())

    def clear(self):
        self.items = {}
        self.code = None

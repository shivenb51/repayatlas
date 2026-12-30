"""Rupee formatting with Indian digit grouping."""


def inr(amount) -> str:
    """158024 -> ₹1,58,024"""
    digits = str(round(amount))
    head, tail = digits[:-3], digits[-3:]
    groups = []
    while head:
        groups.insert(0, head[-2:])
        head = head[:-2]
    return "₹" + ",".join([*groups, tail])


def short_inr(amount) -> str:
    """4605783 -> ₹46.1 L (lakh), 126854574 -> ₹12.7 Cr (crore)"""
    if amount >= 1e7:
        return f"₹{amount / 1e7:.1f} Cr"
    return f"₹{amount / 1e5:.1f} L" if amount >= 1e5 else inr(amount)

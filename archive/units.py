"""
Unit helpers (FR-3.3).

People can enter 1.2 m or 120 cm. I always save the value in a base unit:
centimeters for length, grams for weight, millilitres for volume. Then
searching and filtering work the same for every entry, whatever unit the user
typed. "pcs" is a plain count (knots, strings, beads), it has no other unit.
"""

# How many base units are in one of each unit. The first unit of a group is its base unit.
LENGTH_UNITS = {"cm": 1, "mm": 0.1, "m": 100, "in": 2.54, "ft": 30.48}
WEIGHT_UNITS = {"g": 1, "kg": 1000, "oz": 28.3495, "lb": 453.592}
VOLUME_UNITS = {"ml": 1, "l": 1000}
COUNT_UNITS = {"pcs": 1}
GROUPS = [LENGTH_UNITS, WEIGHT_UNITS, VOLUME_UNITS, COUNT_UNITS]

UNIT_CHOICES = [
    ("mm", "mm"),
    ("cm", "cm"),
    ("m", "m"),
    ("in", "inch"),
    ("ft", "foot"),
    ("g", "g"),
    ("kg", "kg"),
    ("oz", "ounce"),
    ("lb", "pound"),
    ("ml", "ml"),
    ("l", "litre"),
    ("pcs", "count (a plain number)"),
]


def group_of(unit):
    for group in GROUPS:
        if unit in group:
            return group
    return None


def units_like(unit):
    """All units of the same kind. For "cm" I get ["cm", "mm", "m", "in", "ft"]."""
    group = group_of(unit)
    if group:
        return list(group)
    return [unit] if unit else []


def base_unit(unit):
    """The unit the numbers are saved in: "cm" for "m", "g" for "kg"."""
    group = group_of(unit)
    return next(iter(group)) if group else unit


def factor(unit):
    group = group_of(unit)
    # Unknown unit: I do not convert anything.
    return group[unit] if group else 1


def to_base(value, unit):
    """120 cm -> 120, 1.2 m -> 120, 2 kg -> 2000"""
    if value is None:
        return None
    # 1.1 * 100 is 110.00000000000001 for a computer (floating point). I
    # round to 6 decimals, much finer than any craft is measured, so the API
    # shows 110 and not the long number.
    return round(value * factor(unit), 6)


def from_base(value, unit):
    """The other way: 120 (cm) shown in m -> 1.2"""
    if value is None:
        return None
    return round(value / factor(unit), 3)

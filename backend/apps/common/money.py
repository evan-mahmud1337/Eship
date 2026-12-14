"""Money is BDT stored as integer paisa (1 টাকা = 100 পয়সা). Never float.

Model fields: use `PaisaField` (a BigIntegerField). Convert only at the edges.
"""
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from django.db import models

PAISA_PER_TAKA = 100


class PaisaField(models.BigIntegerField):
    """An amount in paisa. Signed: ledgers record debits and credits."""


def to_paisa(taka) -> int:
    """'12.50' / Decimal('12.5') / 12 → 1250. Rejects floats to avoid binary rounding."""
    if isinstance(taka, float):
        raise TypeError("Pass taka as str, int or Decimal, not float.")
    try:
        d = Decimal(str(taka))
    except InvalidOperation as e:
        raise ValueError(f"Not an amount: {taka!r}") from e
    if not d.is_finite():
        raise ValueError(f"Not an amount: {taka!r}")
    return int((d * PAISA_PER_TAKA).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def to_taka(paisa: int) -> Decimal:
    """1250 → Decimal('12.50')."""
    return (Decimal(int(paisa)) / PAISA_PER_TAKA).quantize(Decimal("0.01"))

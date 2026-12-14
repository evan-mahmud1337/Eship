from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from apps.accounts.phone import normalize_bd_phone
from apps.common.money import to_paisa, to_taka


@pytest.mark.parametrize("raw", ["01712345678", "+8801712345678", "8801712345678",
                                 "017-1234 5678", "০১৭১২৩৪৫৬৭৮"])
def test_phone_normalises_to_e164(raw):
    assert normalize_bd_phone(raw) == "+8801712345678"


@pytest.mark.parametrize("raw", ["", "0171234567", "01212345678", "+8811712345678", "abc", None])
def test_phone_rejects_invalid(raw):
    with pytest.raises(ValidationError):
        normalize_bd_phone(raw)


@pytest.mark.parametrize("taka,paisa", [("12.50", 1250), (12, 1200), (Decimal("0.005"), 1),
                                        ("-3.10", -310), ("0", 0)])
def test_to_paisa(taka, paisa):
    assert to_paisa(taka) == paisa


def test_to_paisa_rejects_float_and_garbage():
    with pytest.raises(TypeError):
        to_paisa(0.1)
    with pytest.raises(ValueError):
        to_paisa("abc")
    with pytest.raises(ValueError):
        to_paisa("NaN")


def test_to_taka_round_trip():
    assert to_taka(1250) == Decimal("12.50")
    assert to_paisa(to_taka(123457)) == 123457

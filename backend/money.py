"""Canonical integer-minor-unit monetary representation."""
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_EVEN, InvalidOperation

MINOR_UNITS = {"BIF": 0, "CLP": 0, "DJF": 0, "GNF": 0, "ISK": 0, "JPY": 0, "KMF": 0, "KRW": 0, "PYG": 0, "RWF": 0, "UGX": 0, "UYI": 0, "VND": 0, "VUV": 0, "XAF": 0, "XOF": 0, "XPF": 0, "BHD": 3, "IQD": 3, "JOD": 3, "KWD": 3, "LYD": 3, "OMR": 3, "TND": 3}


def currency_exponent(currency: str) -> int:
    code = currency.upper().strip()
    if len(code) != 3 or not code.isalpha():
        raise ValueError("currency must be a three-letter ISO 4217 code")
    return MINOR_UNITS.get(code, 2)


def to_minor_units(value, currency: str) -> int:
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError("invalid monetary amount") from exc
    if not amount.is_finite():
        raise ValueError("monetary amount must be finite")
    factor = Decimal(10) ** currency_exponent(currency)
    return int((amount * factor).quantize(Decimal("1"), rounding=ROUND_HALF_EVEN))


def from_minor_units(value: int, currency: str) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError("minor-unit value must be an integer")
    return Decimal(value) / (Decimal(10) ** currency_exponent(currency))


def legacy_to_minor(document: dict, field: str = "amount") -> int:
    """Read canonical minor units or deliberately convert a legacy amount."""
    minor_field = f"{field}_minor"
    if minor_field in document:
        value = document[minor_field]
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(f"{minor_field} is not an integer")
        return value
    if field not in document:
        raise KeyError(field)
    return to_minor_units(document[field], document["currency"])


@dataclass(frozen=True)
class Money:
    amount_minor: int
    currency: str

    def __post_init__(self):
        currency_exponent(self.currency)
        if isinstance(self.amount_minor, bool) or not isinstance(self.amount_minor, int):
            raise TypeError("amount_minor must be an integer")

    @property
    def decimal(self) -> Decimal:
        return from_minor_units(self.amount_minor, self.currency)

from decimal import Decimal
import asyncio
import tempfile
import pytest

from money import Money, from_minor_units, legacy_to_minor, to_minor_units
from storage import DeterministicTestScanner, LocalPrivateStorage, MalwareDetectedError


def test_decimal_precision_and_bankers_rounding():
    assert to_minor_units(Decimal('0.1') + Decimal('0.2'), 'EUR') == 30
    assert to_minor_units('1.005', 'EUR') == 100
    assert to_minor_units('1.015', 'EUR') == 102
    assert from_minor_units(30, 'EUR') == Decimal('0.3')


def test_currency_exponents_negative_corrections_and_aggregation():
    assert to_minor_units('100.4', 'JPY') == 100
    assert to_minor_units('1.2345', 'KWD') == 1234
    corrections = [Money(1001, 'EUR'), Money(-1, 'EUR')]
    assert sum(item.amount_minor for item in corrections) == 1000


def test_legacy_money_conversion_is_explicit():
    assert legacy_to_minor({'amount': 0.1 + 0.2, 'currency': 'EUR'}) == 30
    assert legacy_to_minor({'amount_minor': 30, 'amount': 999, 'currency': 'EUR'}) == 30


def test_local_private_storage_enforces_tenant(monkeypatch):
    monkeypatch.setenv('APP_ENV', 'test')
    with tempfile.TemporaryDirectory() as root:
        storage = LocalPrivateStorage(root)
        key = asyncio.run(storage.put('tenant-a', b'private'))
        assert asyncio.run(storage.get('tenant-a', key)) == b'private'
        with pytest.raises(PermissionError): asyncio.run(storage.get('tenant-b', key))
        asyncio.run(storage.delete('tenant-a', key))


def test_deterministic_scanner_clean_and_eicar():
    scanner = DeterministicTestScanner()
    assert asyncio.run(scanner.scan(b'clean')).clean
    with pytest.raises(MalwareDetectedError):
        asyncio.run(scanner.scan(b'EICAR-STANDARD-ANTIVIRUS-TEST-FILE'))

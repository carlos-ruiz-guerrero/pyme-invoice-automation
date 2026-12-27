from datetime import date

import pytest

from invoice_automation.models import Invoice, parse_amount, parse_date


@pytest.mark.parametrize("raw,expected", [
    ("1.234,56 €", 1234.56), ("1,210.00", 1210.0), ("99.00", 99.0), ("-150,00", -150.0),
    ("1.000", 1000.0), ("99,5", 99.5), (12, 12.0), (None, None), ("", None),
])
def test_parse_amount(raw, expected):
    assert parse_amount(raw) == expected


@pytest.mark.parametrize("raw,expected", [
    ("05/10/2026", date(2026, 10, 5)), ("2026-10-05", date(2026, 10, 5)),
    ("5-1-26", date(2026, 1, 5)), ("15 de enero de 2027", date(2027, 1, 15)),
    ("January 9, 2027", date(2027, 1, 9)), (None, None),
])
def test_parse_date(raw, expected):
    assert parse_date(raw) == expected


def test_bad_date_raises():
    with pytest.raises(ValueError):
        parse_date("mañana")


def test_missing_and_merge():
    a = Invoice(proveedor="X", total="10,00")
    assert a.missing_critical() == ["numero_factura", "fecha_emision"]
    b = Invoice(numero_factura="A-1", fecha_emision="2026-01-02", total=99)
    assert a.merge_missing(b) is True
    assert a.total == 10.0 and a.numero_factura == "A-1" and not a.missing_critical()


def test_amounts_consistent():
    ok = Invoice(base_imponible=1000, tipo_iva=21, cuota_iva=210, retencion_irpf=150, total=1060)
    assert ok.amounts_consistent()
    assert not Invoice(base_imponible=500, cuota_iva=105, total=650).amounts_consistent()
    assert Invoice(total=10).amounts_consistent()  # sin datos para comprobar

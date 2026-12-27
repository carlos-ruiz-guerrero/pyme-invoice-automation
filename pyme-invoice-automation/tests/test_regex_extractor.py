from datetime import date

from invoice_automation.extractors.regex_extractor import extract

TEXT = """Suministros Ejemplo S.L.
NIF: B00000001

FACTURA
Factura nº: F-2026-0101
Fecha de emisión: 05/10/2026
Fecha de vencimiento: 04/11/2026

Cliente: Mi Pyme de Ejemplo S.L.
NIF: B00000000

Base imponible: 1.000,00 €
IVA (21%): 210,00 €
TOTAL FACTURA: 1.210,00 €
"""


def test_standard_spanish_invoice():
    inv = extract(TEXT)
    assert inv.proveedor == "Suministros Ejemplo S.L."
    assert inv.nif_proveedor == "B00000001"  # el del proveedor, no el del cliente
    assert inv.numero_factura == "F-2026-0101"
    assert inv.fecha_emision == date(2026, 10, 5)
    assert inv.fecha_vencimiento == date(2026, 11, 4)
    assert (inv.base_imponible, inv.tipo_iva, inv.cuota_iva, inv.total) == (1000.0, 21.0, 210.0, 1210.0)
    assert inv.amounts_consistent() and not inv.missing_critical()


def test_irpf_retention_is_positive_and_consistent():
    text = TEXT.replace("TOTAL FACTURA: 1.210,00 €", "Retención IRPF (15%): -150,00 €\nTOTAL FACTURA: 1.060,00 €")
    inv = extract(text)
    assert inv.retencion_irpf == 150.0 and inv.total == 1060.0 and inv.amounts_consistent()


def test_payment_terms_set_due_date():
    text = TEXT.replace("Fecha de vencimiento: 04/11/2026", "Forma de pago: pago a 30 días")
    assert extract(text).fecha_vencimiento == date(2026, 11, 4)


def test_unknown_total_label_is_missing():
    inv = extract(TEXT.replace("TOTAL FACTURA", "Importe a liquidar"))
    assert inv.total is None and "total" in inv.missing_critical()


def test_header_word_factura_alone_is_not_a_number():
    assert extract("FACTURA\nsin datos").numero_factura is None

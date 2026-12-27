"""Extractor basado en expresiones regulares para facturas españolas habituales."""
from __future__ import annotations

import re
from datetime import timedelta

from ..models import Invoice, parse_amount, parse_date

AMT = r"(-?\d[\d.,]*\d)"
DATE = r"(\d{1,2}[/\-.]\d{1,2}[/\-.]\d{2,4}|\d{4}-\d{2}-\d{2})"
TOKEN = r"([A-Z0-9][A-Z0-9\-/]*)"
NIF = r"([A-Z]\d{7,8}[A-Z0-9]?|\d{8}[A-Z]|[XYZ]\d{7}[A-Z])"

_NUMERO = [
    re.compile(rf"Factura\s*(?:n[ºo°]|n[úu]m(?:ero)?)\s*[:.]?\s*{TOKEN}", re.I),
    re.compile(rf"N[ºo°]\.?\s*(?:de\s*)?factura\s*[:.]?\s*{TOKEN}", re.I),
    re.compile(rf"Invoice\s*(?:no\.?|number|#)\s*[:#]?\s*{TOKEN}", re.I),
]
_EMISION = re.compile(rf"Fecha\s*(?:de\s*)?(?:emisi[óo]n|factura|expedici[óo]n)?\s*[:\-]?\s*{DATE}", re.I)
_VENCIMIENTO = re.compile(rf"(?:vencimiento|vto\.?)\s*[:\-]?\s*{DATE}", re.I)
_PAGO_DIAS = re.compile(r"(?:pago\s+a|vencimiento\s*[:\-]?)\s*(\d{1,3})\s*d[ií]as", re.I)
_NIF = re.compile(rf"(?i:NIF|CIF)\s*[:\-]?\s*{NIF}")
_BASE = re.compile(rf"Base\s+imponible\s*(?:\(€\))?\s*:?\s*{AMT}", re.I)
_IVA = re.compile(rf"IVA\s*\(?\s*(\d{{1,2}}(?:[.,]\d+)?)\s*%\s*\)?\s*:?\s*{AMT}", re.I)
_IRPF = re.compile(
    rf"(?:Retenci[óo]n(?:\s+IRPF)?|IRPF)\s*(?:\(?\s*\d{{1,2}}(?:[.,]\d+)?\s*%\s*\)?)?\s*:?\s*-?\s*{AMT}", re.I)
_TOTAL = [
    re.compile(rf"TOTAL\s+FACTURA\s*(?:\(€\))?\s*:?\s*{AMT}", re.I),
    re.compile(rf"TOTAL\s+A\s+PAGAR\s*(?:\(€\))?\s*:?\s*{AMT}", re.I),
    re.compile(rf"IMPORTE\s+TOTAL\s*(?:\(€\))?\s*:?\s*{AMT}", re.I),
    re.compile(rf"^\s*TOTAL\s*(?:\(€\))?\s*:?\s*{AMT}", re.I | re.M),
]


def _last(pattern: re.Pattern, text: str):
    matches = list(pattern.finditer(text))
    return matches[-1] if matches else None


def _first_date(pattern: re.Pattern, text: str):
    m = pattern.search(text)
    try:
        return parse_date(m.group(1)) if m else None
    except ValueError:
        return None


def _amount(m) -> float | None:
    try:
        return parse_amount(m.group(1)) if m else None
    except ValueError:
        return None


def extract(text: str, default_payment_days: int = 30) -> Invoice:
    numero = None
    for pattern in _NUMERO:
        for m in pattern.finditer(text):
            if re.search(r"\d", m.group(1)):
                numero = m.group(1)
                break
        if numero:
            break

    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    proveedor = next((ln for ln in lines if not re.match(r"(?i)factura|invoice", ln)), None)

    emision = _first_date(_EMISION, text)
    vencimiento = _first_date(_VENCIMIENTO, text)
    if vencimiento is None and emision is not None:
        dias = _PAGO_DIAS.search(text)
        if dias:
            vencimiento = emision + timedelta(days=int(dias.group(1)))

    total = None
    for pattern in _TOTAL:
        total = _amount(_last(pattern, text))
        if total is not None:
            break

    iva = _last(_IVA, text)
    nif = _NIF.search(text)
    irpf = _amount(_last(_IRPF, text))
    return Invoice(
        proveedor=proveedor,
        nif_proveedor=nif.group(1) if nif else None,
        numero_factura=numero,
        fecha_emision=emision,
        fecha_vencimiento=vencimiento,
        base_imponible=_amount(_last(_BASE, text)),
        tipo_iva=parse_amount(iva.group(1)) if iva else None,
        cuota_iva=_amount_group(iva, 2),
        retencion_irpf=abs(irpf) if irpf is not None else None,
        total=total,
        extraccion="regex",
    )


def _amount_group(m, group: int) -> float | None:
    if not m:
        return None
    try:
        return parse_amount(m.group(group))
    except ValueError:
        return None

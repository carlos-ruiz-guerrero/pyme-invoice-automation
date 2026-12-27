"""Modelo de factura y utilidades de parseo de importes y fechas (formato español)."""
from __future__ import annotations

import re
from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, field_validator

CRITICAL_FIELDS = ("numero_factura", "fecha_emision", "total")

_MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7,
    "agosto": 8, "septiembre": 9, "setiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12,
    "january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6, "july": 7,
    "august": 8, "september": 9, "october": 10, "november": 11, "december": 12,
}


def parse_amount(value: Any) -> float | None:
    """'1.234,56 €' -> 1234.56 ; '1,234.56' -> 1234.56 ; '99.00' -> 99.0"""
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        return round(float(value), 2)
    s = re.sub(r"[^\d,.\-]", "", str(value))
    if not re.search(r"\d", s):
        return None
    if "," in s and "." in s:
        decimal = "," if s.rfind(",") > s.rfind(".") else "."
        thousands = "." if decimal == "," else ","
        s = s.replace(thousands, "").replace(decimal, ".")
    elif "," in s:
        s = s.replace(",", ".") if re.search(r",\d{1,2}$", s) else s.replace(",", "")
    elif re.fullmatch(r"-?\d{1,3}(\.\d{3})+", s):
        s = s.replace(".", "")
    return round(float(s), 2)


def parse_date(value: Any) -> date | None:
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    s = str(value).strip().lower()
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        return date(int(m[1]), int(m[2]), int(m[3]))
    m = re.fullmatch(r"(\d{1,2})[/\-.](\d{1,2})[/\-.](\d{2,4})", s)
    if m:
        year = int(m[3]) + (2000 if len(m[3]) == 2 else 0)
        return date(year, int(m[2]), int(m[1]))
    m = re.fullmatch(r"(\d{1,2})\s+(?:de\s+)?([a-záéíóú]+)\s+(?:de\s+)?(\d{4})", s)
    if m and m[2] in _MONTHS:
        return date(int(m[3]), _MONTHS[m[2]], int(m[1]))
    m = re.fullmatch(r"([a-z]+)\s+(\d{1,2}),?\s+(\d{4})", s)
    if m and m[1] in _MONTHS:
        return date(int(m[3]), _MONTHS[m[1]], int(m[2]))
    raise ValueError(f"Fecha no reconocida: {value!r}")


class Invoice(BaseModel):
    proveedor: str | None = None
    nif_proveedor: str | None = None
    numero_factura: str | None = None
    fecha_emision: date | None = None
    fecha_vencimiento: date | None = None
    base_imponible: float | None = None
    tipo_iva: float | None = None
    cuota_iva: float | None = None
    retencion_irpf: float | None = None
    total: float | None = None
    moneda: str = "EUR"
    extraccion: str = "regex"

    @field_validator("fecha_emision", "fecha_vencimiento", mode="before")
    @classmethod
    def _dates(cls, v):
        return parse_date(v)

    @field_validator("base_imponible", "tipo_iva", "cuota_iva", "retencion_irpf", "total", mode="before")
    @classmethod
    def _amounts(cls, v):
        return parse_amount(v)

    def missing_critical(self) -> list[str]:
        return [f for f in CRITICAL_FIELDS if getattr(self, f) in (None, "")]

    def merge_missing(self, other: "Invoice") -> bool:
        """Rellena con `other` los campos vacíos. Devuelve True si cambió algo."""
        changed = False
        for name in type(self).model_fields:
            if name in ("moneda", "extraccion"):
                continue
            if getattr(self, name) in (None, "") and getattr(other, name) not in (None, ""):
                setattr(self, name, getattr(other, name))
                changed = True
        return changed

    def amounts_consistent(self, tol: float = 0.05) -> bool:
        """base + IVA - retención ≈ total. Si faltan datos para comprobarlo, devuelve True."""
        if self.base_imponible is None or self.total is None:
            return True
        cuota = self.cuota_iva
        if cuota is None and self.tipo_iva is not None:
            cuota = round(self.base_imponible * self.tipo_iva / 100, 2)
        if cuota is None:
            return True
        retencion = abs(self.retencion_irpf or 0.0)
        return abs(self.base_imponible + cuota - retencion - self.total) <= tol

"""Orquesta: PDF -> texto -> extracción -> validación -> SQLite."""
from __future__ import annotations

import logging
from collections import Counter
from datetime import date
from pathlib import Path

from . import storage
from .config import Settings
from .extractors import extract
from .inbox import fetch_mails
from .models import CRITICAL_FIELDS, Invoice
from .pdf_text import extract_text, sha256_bytes

log = logging.getLogger(__name__)


def process_pdf(conn, data: bytes, archivo: str, settings: Settings, message_id: str | None = None) -> str:
    """Devuelve 'nuevo' o 'duplicado' (mismo archivo ya procesado)."""
    sha = sha256_bytes(data)
    if storage.exists(conn, sha):
        return "duplicado"

    notes: list[str] = []
    try:
        text = extract_text(data)
    except Exception as exc:
        log.error("No se pudo leer %s: %s", archivo, exc)
        invoice, text = Invoice(extraccion="error"), ""
        notes.append("No se pudo leer el PDF")
    else:
        if not text.strip():
            invoice = Invoice(extraccion="sin_texto")
            notes.append("PDF sin texto (¿escaneado? haría falta OCR)")
        else:
            invoice = extract(text, settings)
            missing = invoice.missing_critical()
            if missing:
                notes.append("Faltan campos: " + ", ".join(missing))
            if not invoice.amounts_consistent():
                notes.append("Importes incoherentes (base + IVA - IRPF ≠ total)")

    new_id = storage.insert(conn, invoice, sha, archivo, message_id, bool(notes), " | ".join(notes))
    dups = storage.find_possible_duplicates(conn, new_id)
    if dups:
        storage.flag_for_review(conn, new_id, "Posible duplicado de #" + ", #".join(map(str, dups)))
    return "nuevo"


def process_dir(conn, pdf_dir: Path, settings: Settings) -> Counter:
    stats: Counter = Counter()
    for path in sorted(Path(pdf_dir).rglob("*.pdf")):
        stats[process_pdf(conn, path.read_bytes(), path.name, settings)] += 1
    return stats


def fetch_and_process(conn, settings: Settings) -> Counter:
    stats: Counter = Counter()
    since = date.fromisoformat(settings.search_since)
    for mail in fetch_mails(settings.gmail_user, settings.gmail_app_password,
                            settings.invoice_query, since, skip_ids=storage.known_message_ids(conn)):
        for name, data in mail.attachments:
            stats[process_pdf(conn, data, name, settings, mail.message_id)] += 1
    return stats


__all__ = ["process_pdf", "process_dir", "fetch_and_process", "CRITICAL_FIELDS"]

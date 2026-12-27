"""Estrategia: regex primero (rápido, gratis, local); LLM solo si faltan campos críticos."""
from __future__ import annotations

from ..config import Settings
from ..models import Invoice
from . import llm_extractor, regex_extractor


def extract(text: str, settings: Settings) -> Invoice:
    invoice = regex_extractor.extract(text, settings.default_payment_days)
    if invoice.missing_critical() and settings.llm_provider in ("anthropic", "ollama"):
        fallback = llm_extractor.extract(text, settings)
        if fallback and invoice.merge_missing(fallback):
            invoice.extraccion = "regex+llm"
    return invoice

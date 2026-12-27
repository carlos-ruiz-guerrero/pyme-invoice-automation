"""Configuración desde variables de entorno / .env (nunca desde el código)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def _path(value: str) -> Path:
    p = Path(value)
    return p if p.is_absolute() else ROOT / p


@dataclass
class Settings:
    gmail_user: str = ""
    gmail_app_password: str = ""
    invoice_query: str = "has:attachment filename:pdf (factura OR invoice)"
    search_since: str = "2026-01-01"
    data_dir: Path = ROOT / "data" / "private"
    default_payment_days: int = 30
    llm_provider: str = "none"  # none | anthropic | ollama
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-haiku-5-5"
    ollama_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1"
    google_sheets_id: str = ""
    google_credentials_file: Path = ROOT / "data" / "private" / "credentials.json"

    @property
    def db_path(self) -> Path:
        return self.data_dir / "facturas.db"

    @classmethod
    def load(cls) -> "Settings":
        g = os.getenv
        return cls(
            gmail_user=g("GMAIL_USER", ""),
            gmail_app_password=g("GMAIL_APP_PASSWORD", ""),
            invoice_query=g("INVOICE_QUERY", cls.invoice_query),
            search_since=g("SEARCH_SINCE", cls.search_since),
            data_dir=_path(g("DATA_DIR", "data/private")),
            default_payment_days=int(g("DEFAULT_PAYMENT_DAYS", "30")),
            llm_provider=g("LLM_PROVIDER", "none").strip().lower(),
            anthropic_api_key=g("ANTHROPIC_API_KEY", ""),
            anthropic_model=g("ANTHROPIC_MODEL", cls.anthropic_model),
            ollama_url=g("OLLAMA_URL", cls.ollama_url).rstrip("/"),
            ollama_model=g("OLLAMA_MODEL", cls.ollama_model),
            google_sheets_id=g("GOOGLE_SHEETS_ID", ""),
            google_credentials_file=_path(g("GOOGLE_CREDENTIALS_FILE", "data/private/credentials.json")),
        )

from __future__ import annotations

import hashlib
import io


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def extract_text(data: bytes) -> str:
    """Texto de un PDF (no hace OCR: un PDF escaneado devuelve cadena vacía)."""
    import pdfplumber

    with pdfplumber.open(io.BytesIO(data)) as pdf:
        return "\n".join((page.extract_text() or "") for page in pdf.pages)

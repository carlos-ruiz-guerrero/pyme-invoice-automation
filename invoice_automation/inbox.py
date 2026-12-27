"""Lectura de facturas desde Gmail por IMAP.

Seguridad: carpeta abierta en SOLO LECTURA y BODY.PEEK (no marca como leído ni modifica nada).
"""
from __future__ import annotations

import email
import imaplib
import re
from dataclasses import dataclass
from datetime import date
from email.header import decode_header, make_header
from typing import Iterator


@dataclass
class Mail:
    message_id: str
    attachments: list[tuple[str, bytes]]  # (nombre, bytes) solo PDFs


def gmail_query(query: str, since: date) -> str:
    return f"{query} after:{since:%Y/%m/%d}"


def _decode(value: str | None) -> str:
    return str(make_header(decode_header(value))) if value else ""


def _all_mail_folder(imap: imaplib.IMAP4_SSL) -> str:
    _, data = imap.list()
    for raw in data or []:
        line = raw.decode(errors="replace") if isinstance(raw, bytes) else str(raw)
        if "\\All" in line:
            match = re.search(r'"([^"]+)"\s*$', line)
            if match:
                return f'"{match.group(1)}"'
    return "INBOX"


def fetch_mails(user: str, password: str, query: str, since: date,
                skip_ids: set[str] | frozenset[str] = frozenset()) -> Iterator[Mail]:
    imap = imaplib.IMAP4_SSL("imap.gmail.com")
    try:
        imap.login(user, password)
        imap.select(_all_mail_folder(imap), readonly=True)
        raw_query = gmail_query(query, since).replace('"', "")
        _, data = imap.uid("SEARCH", None, "X-GM-RAW", f'"{raw_query}"')
        for uid in data[0].split():
            _, head = imap.uid("FETCH", uid, "(BODY.PEEK[HEADER.FIELDS (MESSAGE-ID)])")
            header = email.message_from_bytes(head[0][1])
            message_id = (header.get("Message-ID") or f"uid-{uid.decode()}").strip()
            if message_id in skip_ids:
                continue
            _, body = imap.uid("FETCH", uid, "(BODY.PEEK[])")
            msg = email.message_from_bytes(body[0][1])
            attachments = []
            for part in msg.walk():
                name = _decode(part.get_filename())
                if name.lower().endswith(".pdf"):
                    payload = part.get_payload(decode=True)
                    if payload:
                        attachments.append((name, payload))
            if attachments:
                yield Mail(message_id, attachments)
    finally:
        try:
            imap.logout()
        except Exception:
            pass

"""SQLite: una fila por PDF (clave única: sha256 del archivo)."""
from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

from .models import Invoice

SCHEMA = """
CREATE TABLE IF NOT EXISTS facturas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sha256 TEXT UNIQUE NOT NULL,
    archivo TEXT, message_id TEXT,
    proveedor TEXT, nif_proveedor TEXT, numero_factura TEXT,
    fecha_emision TEXT, fecha_vencimiento TEXT,
    base_imponible REAL, tipo_iva REAL, cuota_iva REAL, retencion_irpf REAL, total REAL,
    moneda TEXT, extraccion TEXT,
    estado TEXT NOT NULL DEFAULT 'pendiente',
    revisar INTEGER NOT NULL DEFAULT 0,
    notas TEXT NOT NULL DEFAULT '',
    sincronizado INTEGER NOT NULL DEFAULT 0,
    creada_en TEXT
);
"""


def connect(db_path: Path | str) -> sqlite3.Connection:
    if str(db_path) != ":memory:":
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def exists(conn, sha256: str) -> bool:
    return conn.execute("SELECT 1 FROM facturas WHERE sha256=?", (sha256,)).fetchone() is not None


def known_message_ids(conn) -> set[str]:
    return {r[0] for r in conn.execute("SELECT DISTINCT message_id FROM facturas WHERE message_id IS NOT NULL")}


def insert(conn, invoice: Invoice, sha256: str, archivo: str, message_id: str | None,
           revisar: bool, notas: str) -> int:
    cur = conn.execute(
        """INSERT INTO facturas (sha256, archivo, message_id, proveedor, nif_proveedor, numero_factura,
           fecha_emision, fecha_vencimiento, base_imponible, tipo_iva, cuota_iva, retencion_irpf, total,
           moneda, extraccion, revisar, notas, creada_en)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (sha256, archivo, message_id, invoice.proveedor, invoice.nif_proveedor, invoice.numero_factura,
         invoice.fecha_emision and invoice.fecha_emision.isoformat(),
         invoice.fecha_vencimiento and invoice.fecha_vencimiento.isoformat(),
         invoice.base_imponible, invoice.tipo_iva, invoice.cuota_iva, invoice.retencion_irpf, invoice.total,
         invoice.moneda, invoice.extraccion, int(revisar), notas, datetime.now().isoformat(timespec="seconds")),
    )
    conn.commit()
    return cur.lastrowid


def find_possible_duplicates(conn, invoice_id: int) -> list[int]:
    """Misma factura (proveedor + número) recibida en otro PDF distinto."""
    row = conn.execute("SELECT * FROM facturas WHERE id=?", (invoice_id,)).fetchone()
    if not row or not row["numero_factura"]:
        return []
    key, value = ("nif_proveedor", row["nif_proveedor"]) if row["nif_proveedor"] else ("proveedor", row["proveedor"])
    if not value:
        return []
    rows = conn.execute(
        f"SELECT id FROM facturas WHERE {key}=? AND numero_factura=? AND id<>? ORDER BY id",
        (value, row["numero_factura"], invoice_id)).fetchall()
    return [r["id"] for r in rows]


def flag_for_review(conn, invoice_id: int, note: str) -> None:
    conn.execute(
        "UPDATE facturas SET revisar=1, notas=CASE WHEN notas='' THEN ? ELSE notas || ' | ' || ? END WHERE id=?",
        (note, note, invoice_id))
    conn.commit()


def all_rows(conn) -> list[dict]:
    return [dict(r) for r in conn.execute("SELECT * FROM facturas ORDER BY id")]


def mark_paid(conn, invoice_id: int) -> bool:
    cur = conn.execute("UPDATE facturas SET estado='pagada' WHERE id=?", (invoice_id,))
    conn.commit()
    return cur.rowcount == 1

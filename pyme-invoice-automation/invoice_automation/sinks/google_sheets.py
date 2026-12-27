"""Sincronización opcional con Google Sheets (gspread, cuenta de servicio)."""
from __future__ import annotations

from ..config import Settings

COLUMNS = ["id", "proveedor", "nif_proveedor", "numero_factura", "fecha_emision", "fecha_vencimiento",
           "base_imponible", "tipo_iva", "cuota_iva", "retencion_irpf", "total", "estado", "revisar", "notas"]


def open_worksheet(settings: Settings):
    import gspread  # import perezoso: solo hace falta si usas sync-sheets

    if not settings.google_sheets_id:
        raise RuntimeError("Falta GOOGLE_SHEETS_ID en .env")
    client = gspread.service_account(filename=str(settings.google_credentials_file))
    return client.open_by_key(settings.google_sheets_id).sheet1


def sync(conn, worksheet) -> int:
    """Añade a la hoja las facturas aún no sincronizadas. Devuelve cuántas."""
    rows = conn.execute("SELECT * FROM facturas WHERE sincronizado=0 ORDER BY id").fetchall()
    if not rows:
        return 0
    if not worksheet.row_values(1):
        worksheet.append_row(COLUMNS)
    values = [["" if r[c] is None else r[c] for c in COLUMNS] for r in rows]
    worksheet.append_rows(values, value_input_option="USER_ENTERED")
    conn.executemany("UPDATE facturas SET sincronizado=1 WHERE id=?", [(r["id"],) for r in rows])
    conn.commit()
    return len(rows)

"""Informes: vencimientos, gasto por proveedor y cola de revisión."""
from __future__ import annotations

from datetime import date, timedelta


def due_report(conn, today: date, days: int = 7) -> dict:
    """Facturas pendientes vencidas y las que vencen en los próximos `days` días."""
    rows = [dict(r) for r in conn.execute(
        "SELECT id, proveedor, numero_factura, fecha_vencimiento, total FROM facturas "
        "WHERE estado='pendiente' AND fecha_vencimiento IS NOT NULL ORDER BY fecha_vencimiento")]
    limit = today + timedelta(days=days)
    vencidas = [r for r in rows if date.fromisoformat(r["fecha_vencimiento"]) < today]
    proximas = [r for r in rows if today <= date.fromisoformat(r["fecha_vencimiento"]) <= limit]
    return {
        "vencidas": vencidas,
        "proximas": proximas,
        "total_vencido": round(sum(r["total"] or 0 for r in vencidas), 2),
        "total_proximo": round(sum(r["total"] or 0 for r in proximas), 2),
    }


def by_supplier(conn) -> list[dict]:
    return [dict(r) for r in conn.execute(
        "SELECT COALESCE(proveedor,'(desconocido)') AS proveedor, COUNT(*) AS facturas, "
        "ROUND(SUM(COALESCE(total,0)),2) AS total FROM facturas GROUP BY 1 ORDER BY total DESC")]


def review_queue(conn) -> list[dict]:
    return [dict(r) for r in conn.execute(
        "SELECT id, archivo, proveedor, numero_factura, total, notas FROM facturas "
        "WHERE revisar=1 ORDER BY id")]


def format_table(rows: list[dict], columns: list[str]) -> str:
    if not rows:
        return "(sin resultados)"
    cells = [[("" if r.get(c) is None else str(r.get(c))) for c in columns] for r in rows]
    widths = [max(len(c), *(len(row[i]) for row in cells)) for i, c in enumerate(columns)]
    line = lambda vals: "  ".join(v.ljust(w) for v, w in zip(vals, widths))  # noqa: E731
    return "\n".join([line(columns), line(["-" * w for w in widths]), *(line(r) for r in cells)])

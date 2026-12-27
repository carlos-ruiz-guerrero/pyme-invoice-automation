"""CLI:  python -m invoice_automation {fetch|process|report|suppliers|review|pay|export-csv|sync-sheets}"""
from __future__ import annotations

import argparse
import csv
import logging
from datetime import date
from pathlib import Path

from . import pipeline, reports, storage
from .config import Settings


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="invoice_automation", description=__doc__)
    p.add_argument("--db", help="Ruta de la base de datos SQLite (por defecto la de .env)")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("fetch", help="Descargar facturas de Gmail y procesarlas")
    pr = sub.add_parser("process", help="Procesar PDFs de una carpeta")
    pr.add_argument("--pdf-dir", required=True)
    rp = sub.add_parser("report", help="Facturas vencidas y próximas a vencer")
    rp.add_argument("--days", type=int, default=7)
    rp.add_argument("--today", help="Fecha de referencia YYYY-MM-DD (por defecto hoy)")
    sub.add_parser("suppliers", help="Gasto por proveedor")
    sub.add_parser("review", help="Facturas que requieren revisión manual")
    pay = sub.add_parser("pay", help="Marcar una factura como pagada")
    pay.add_argument("id", type=int)
    ex = sub.add_parser("export-csv", help="Exportar todo a CSV")
    ex.add_argument("--out", default="facturas.csv")
    sub.add_parser("sync-sheets", help="Enviar facturas nuevas a Google Sheets")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    settings = Settings.load()
    conn = storage.connect(args.db or settings.db_path)

    if args.cmd == "fetch":
        if not settings.gmail_user or not settings.gmail_app_password:
            print("Faltan GMAIL_USER / GMAIL_APP_PASSWORD (revisa tu .env).")
            return 2
        print(dict(pipeline.fetch_and_process(conn, settings)))
    elif args.cmd == "process":
        print(dict(pipeline.process_dir(conn, Path(args.pdf_dir), settings)))
    elif args.cmd == "report":
        today = date.fromisoformat(args.today) if args.today else date.today()
        r = reports.due_report(conn, today, args.days)
        cols = ["id", "proveedor", "numero_factura", "fecha_vencimiento", "total"]
        print(f"VENCIDAS ({r['total_vencido']:.2f} EUR)\n{reports.format_table(r['vencidas'], cols)}\n")
        print(f"VENCEN EN {args.days} DÍAS ({r['total_proximo']:.2f} EUR)\n{reports.format_table(r['proximas'], cols)}")
    elif args.cmd == "suppliers":
        print(reports.format_table(reports.by_supplier(conn), ["proveedor", "facturas", "total"]))
    elif args.cmd == "review":
        print(reports.format_table(reports.review_queue(conn), ["id", "archivo", "proveedor", "numero_factura", "total", "notas"]))
    elif args.cmd == "pay":
        ok = storage.mark_paid(conn, args.id)
        print("Marcada como pagada." if ok else "No existe esa factura.")
        return 0 if ok else 1
    elif args.cmd == "export-csv":
        rows = storage.all_rows(conn)
        if rows:
            with open(args.out, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=list(rows[0]))
                w.writeheader()
                w.writerows(rows)
        print(f"{len(rows)} facturas -> {args.out}")
    elif args.cmd == "sync-sheets":
        from .sinks import google_sheets

        print(f"{google_sheets.sync(conn, google_sheets.open_worksheet(settings))} facturas enviadas.")
    return 0

"""Genera facturas PDF SINTÉTICAS (todo ficticio) para probar el proyecto.

Uso:  python scripts/generate_sample_invoices.py [carpeta_salida]
Por defecto escribe en data/sample/invoices/. Requiere reportlab (requirements-dev.txt).
Incluye casos difíciles a propósito: IRPF, "pago a 30 días", total con otra etiqueta,
importes incoherentes, factura en inglés y un duplicado.
"""
from __future__ import annotations

import sys
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

CLIENTE = ["Cliente: Mi Pyme de Ejemplo S.L.", "NIF: B00000000"]


def es(n: float) -> str:
    return f"{n:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def spanish(prov, nif, numero, emision, venc=None, base=100.0, tipo=21, irpf=0, pago_dias=None,
            total_label="TOTAL FACTURA", total_override=None, extra=()):
    cuota = round(base * tipo / 100, 2)
    ret = round(base * irpf / 100, 2)
    total = total_override if total_override is not None else round(base + cuota - ret, 2)
    lines = [prov, f"NIF: {nif}", "", "FACTURA", f"Factura nº: {numero}", f"Fecha de emisión: {emision}"]
    if venc:
        lines.append(f"Fecha de vencimiento: {venc}")
    if pago_dias:
        lines.append(f"Forma de pago: transferencia, pago a {pago_dias} días")
    lines += ["", *CLIENTE, "", "Concepto: servicios y suministros (ficticio)", "",
              f"Base imponible: {es(base)} €", f"IVA ({tipo}%): {es(cuota)} €"]
    if irpf:
        lines.append(f"Retención IRPF ({irpf}%): -{es(ret)} €")
    lines += [f"{total_label}: {es(total)} €", *extra]
    return lines


INVOICES = {
    "01_suministros_ejemplo.pdf": spanish("Suministros Ejemplo S.L.", "B00000001", "F-2026-0101",
                                          "05/10/2026", "04/11/2026", 1000.0),
    "02_papeleria_demo.pdf": spanish("Papelería Demo S.A.", "A00000002", "PD-2026-554",
                                     "20/11/2026", "20/12/2026", 250.0),
    "03_catering_muestra.pdf": spanish("Catering Muestra S.L.", "B00000003", "CM-8841",
                                       "25/11/2026", "28/12/2026", 400.0, tipo=10),
    "04_consultoria_irpf.pdf": spanish("Consultoría Ficticia (autónomo)", "00000004R", "2026/045",
                                       "01/12/2026", "31/12/2026", 1000.0, irpf=15),
    "05_limpiezas_pago_30_dias.pdf": spanish("Limpiezas Ficticias S.L.", "B00000005", "LF-0372",
                                             "03/12/2026", base=320.0, pago_dias=30),
    "06_hosting_total_raro.pdf": spanish("Hosting Imaginario S.L.", "B00000006", "HI-2026-1290",
                                         "05/12/2026", "12/12/2026", 99.0,
                                         total_label="Importe a liquidar"),
    "07_descuadrada.pdf": spanish("Servicios Descuadrados S.L.", "B00000007", "SD-2026-77",
                                  "07/12/2026", "06/01/2027", 500.0, total_override=650.0),
    "08_global_widgets_en.pdf": [
        "Global Widgets Ltd.", "VAT ID: GB000000000", "", "INVOICE", "Invoice No: INV-2026-118",
        "Invoice date: December 10, 2026", "Due date: January 9, 2027", "",
        "Bill to: Mi Pyme de Ejemplo S.L.", "", "Net amount: 1,000.00 EUR", "VAT 21%: 210.00 EUR",
        "Total due: 1,210.00 EUR"],
    "09_copia_duplicada_de_01.pdf": spanish("Suministros Ejemplo S.L.", "B00000001", "F-2026-0101",
                                            "05/10/2026", "04/11/2026", 1000.0, extra=["COPIA"]),
}


def draw(path: Path, lines: list[str]) -> None:
    c = canvas.Canvas(str(path), pagesize=A4)
    c.setFont("Helvetica", 10)
    y = 800
    for line in lines:
        c.drawString(50, y, line)
        y -= 15
    c.save()


def generate(out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, lines in INVOICES.items():
        draw(out_dir / name, lines)
        paths.append(out_dir / name)
    return paths


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "data" / "sample" / "invoices"
    print(f"{len(generate(target))} facturas ficticias -> {target}")

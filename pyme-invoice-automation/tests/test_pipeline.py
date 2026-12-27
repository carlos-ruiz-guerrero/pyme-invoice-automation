from datetime import date

from invoice_automation import pipeline, reports, storage
from tests.conftest import SAMPLES


def run(conn, settings):
    return pipeline.process_dir(conn, SAMPLES, settings)


def by_file(conn):
    return {r["archivo"]: r for r in storage.all_rows(conn)}


def test_sample_invoices_end_to_end(conn, settings):
    assert run(conn, settings)["nuevo"] == 9
    rows = by_file(conn)

    ok = rows["01_suministros_ejemplo.pdf"]
    assert ok["total"] == 1210.0 and ok["numero_factura"] == "F-2026-0101" and ok["revisar"] == 0

    irpf = rows["04_consultoria_irpf.pdf"]
    assert irpf["retencion_irpf"] == 150.0 and irpf["total"] == 1060.0 and irpf["revisar"] == 0

    assert rows["05_limpiezas_pago_30_dias.pdf"]["fecha_vencimiento"] == "2027-01-02"
    assert "total" in rows["06_hosting_total_raro.pdf"]["notas"]
    assert "incoherentes" in rows["07_descuadrada.pdf"]["notas"]
    assert rows["08_global_widgets_en.pdf"]["revisar"] == 1
    assert "duplicado" in rows["09_copia_duplicada_de_01.pdf"]["notas"]


def test_idempotent(conn, settings):
    run(conn, settings)
    assert run(conn, settings)["duplicado"] == 9
    assert len(storage.all_rows(conn)) == 9


def test_bad_and_empty_pdf_go_to_review(conn, settings):
    assert pipeline.process_pdf(conn, b"no soy un pdf", "mal.pdf", settings) == "nuevo"
    assert storage.all_rows(conn)[0]["revisar"] == 1


def test_reports(conn, settings):
    run(conn, settings)
    r = reports.due_report(conn, date(2026, 12, 15), days=7)
    nums = {x["numero_factura"] for x in r["vencidas"]}
    assert {"F-2026-0101", "HI-2026-1290"} <= nums
    assert [x["numero_factura"] for x in r["proximas"]] == ["PD-2026-554"]
    top = reports.by_supplier(conn)[0]
    assert top["proveedor"].startswith("Suministros Ejemplo") and top["facturas"] == 2
    assert len(reports.review_queue(conn)) >= 4
    storage.mark_paid(conn, r["vencidas"][0]["id"])
    assert len(reports.due_report(conn, date(2026, 12, 15))["vencidas"]) == len(r["vencidas"]) - 1

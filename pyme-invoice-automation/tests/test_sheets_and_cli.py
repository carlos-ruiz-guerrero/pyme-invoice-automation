from invoice_automation import cli, pipeline
from invoice_automation.sinks import google_sheets
from tests.conftest import SAMPLES


class FakeWorksheet:
    def __init__(self):
        self.rows = []

    def row_values(self, n):
        return self.rows[0] if self.rows else []

    def append_row(self, row):
        self.rows.append(row)

    def append_rows(self, rows, value_input_option=None):
        self.rows.extend(rows)


def test_sync_is_incremental(conn, settings):
    pipeline.process_dir(conn, SAMPLES, settings)
    ws = FakeWorksheet()
    assert google_sheets.sync(conn, ws) == 9
    assert ws.rows[0] == google_sheets.COLUMNS and len(ws.rows) == 10
    assert google_sheets.sync(conn, ws) == 0


def test_cli_flow(tmp_path, capsys, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    db = str(tmp_path / "t.db")
    assert cli.main(["--db", db, "process", "--pdf-dir", str(SAMPLES)]) == 0
    assert cli.main(["--db", db, "report", "--today", "2026-12-15"]) == 0
    out = capsys.readouterr().out
    assert "F-2026-0101" in out and "VENCIDAS" in out
    assert cli.main(["--db", db, "suppliers"]) == 0
    assert cli.main(["--db", db, "review"]) == 0
    assert cli.main(["--db", db, "pay", "1"]) == 0
    assert cli.main(["--db", db, "pay", "999"]) == 1
    out_csv = tmp_path / "out.csv"
    assert cli.main(["--db", db, "export-csv", "--out", str(out_csv)]) == 0
    assert out_csv.read_text(encoding="utf-8").count("\n") == 10

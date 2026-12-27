# 🧾 PYME Invoice Automation

Automatiza el ciclo de las **facturas de proveedores** que llegan por email:
Gmail → PDF → extracción (regex + LLM opcional) → SQLite → avisos de vencimiento → Google Sheets.

> Todos los datos de ejemplo (proveedores, NIF, importes) son **ficticios**.

## Qué hace
- Lee facturas PDF de Gmail por IMAP en **solo lectura** (`BODY.PEEK`).
- Extrae proveedor, NIF, nº factura, fechas, base, IVA, retención IRPF y total.
- **Regex primero** (gratis, local); un **LLM solo como respaldo** si faltan campos críticos
  (`LLM_PROVIDER=none|anthropic|ollama`).
- Validaciones: `base + IVA − IRPF ≈ total`, campos obligatorios, **posibles duplicados**
  (mismo proveedor + nº de factura). Lo dudoso va a una **cola de revisión**.
- Informes: vencidas, próximas a vencer, gasto por proveedor. Exporta a CSV y a Google Sheets.

## Estructura
```
invoice_automation/  config, models, pdf_text, inbox, pipeline, storage, reports, cli
  extractors/        regex_extractor, llm_extractor
  sinks/             google_sheets (opcional)
scripts/             generador de facturas PDF ficticias
data/sample/invoices PDFs de ejemplo (versionados)
tests/
```

## Demo en 1 minuto (PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
python -m invoice_automation --db demo.db process --pdf-dir data/sample/invoices
python -m invoice_automation --db demo.db report --today 2026-12-15
python -m invoice_automation --db demo.db review
python -m invoice_automation --db demo.db suppliers
pytest
```

## Con tu correo
`copy .env.example .env`, rellena `GMAIL_USER` y `GMAIL_APP_PASSWORD` (contraseña de aplicación) y ejecuta
`python -m invoice_automation fetch`. Otros comandos: `pay ID`, `export-csv`, `sync-sheets`
(requiere `pip install gspread` y una cuenta de servicio de Google).

## Privacidad
- Credenciales solo en `.env`; `data/private/`, `*.db` y PDFs reales están en `.gitignore`.
- Con `LLM_PROVIDER=anthropic` el **texto** de las facturas no resueltas por regex se envía a la API;
  con `ollama` todo queda en local. El prompt trata la factura como dato, no como instrucciones.

## Limitaciones
- PDFs con texto (sin OCR). Regex orientada a facturas españolas habituales.
- `sync-sheets` solo añade filas nuevas; no actualiza cambios posteriores de estado.

import json
from unittest.mock import MagicMock, patch

from invoice_automation.config import Settings
from invoice_automation.extractors import extract, llm_extractor

PAYLOAD = {"proveedor": "Global Widgets Ltd.", "numero_factura": "INV-1", "fecha_emision": "2026-12-10",
           "fecha_vencimiento": "2027-01-09", "base_imponible": 1000, "tipo_iva": 21, "cuota_iva": 210,
           "total": 1210, "retencion_irpf": None, "nif_proveedor": None}


def fake_response(body):
    r = MagicMock()
    r.json.return_value = body
    r.raise_for_status.return_value = None
    return r


def test_anthropic_call_and_parse():
    s = Settings(llm_provider="anthropic", anthropic_api_key="test-key")
    body = {"content": [{"type": "text", "text": "Aquí:\n" + json.dumps(PAYLOAD)}]}
    with patch.object(llm_extractor.requests, "post", return_value=fake_response(body)) as post:
        inv = llm_extractor.extract("texto", s)
    assert inv.total == 1210.0 and inv.extraccion == "llm"
    assert post.call_args.kwargs["headers"]["x-api-key"] == "test-key"
    assert "<factura>" in post.call_args.kwargs["json"]["messages"][0]["content"]


def test_ollama_call():
    s = Settings(llm_provider="ollama")
    body = {"message": {"content": json.dumps(PAYLOAD)}}
    with patch.object(llm_extractor.requests, "post", return_value=fake_response(body)) as post:
        assert llm_extractor.extract("texto", s).numero_factura == "INV-1"
    assert post.call_args.kwargs["json"]["format"] == "json"


def test_failures_return_none():
    s = Settings(llm_provider="anthropic", anthropic_api_key="k")
    with patch.object(llm_extractor.requests, "post", side_effect=RuntimeError("red")):
        assert llm_extractor.extract("x", s) is None
    with patch.object(llm_extractor.requests, "post",
                      return_value=fake_response({"content": [{"text": "no es json"}]})):
        assert llm_extractor.extract("x", s) is None
    assert llm_extractor.extract("x", Settings(llm_provider="anthropic")) is None  # sin API key


def test_fallback_only_when_critical_fields_missing():
    s = Settings(llm_provider="ollama")
    body = {"message": {"content": json.dumps(PAYLOAD)}}
    with patch.object(llm_extractor.requests, "post", return_value=fake_response(body)) as post:
        inv = extract("Invoice No: INV-9\nsin mas", s)
    assert post.called and inv.extraccion == "regex+llm" and inv.numero_factura == "INV-9"
    full = "Factura nº: A-1\nFecha de emisión: 01/01/2026\nTOTAL FACTURA: 10,00 €"
    with patch.object(llm_extractor.requests, "post") as post:
        extract(full, s)
    assert not post.called


def test_no_llm_when_provider_none():
    with patch.object(llm_extractor.requests, "post") as post:
        extract("nada", Settings(llm_provider="none"))
    assert not post.called

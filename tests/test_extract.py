import json
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from app.db import ROOT, load_sample
from app.extract import build_note
from app.main import app

client = TestClient(app)
TEXT = (ROOT / "data" / "sample_wheat_contract.txt").read_text(encoding="utf-8")


def fake_groq(monkeypatch: pytest.MonkeyPatch, reply: Any, status: int = 200) -> list[dict[str, Any]]:
    """Replace the network call; returns the request bodies that were sent."""
    sent: list[dict[str, Any]] = []

    def post(url: str, **kwargs: Any) -> httpx.Response:
        sent.append(kwargs["json"])
        content = reply if isinstance(reply, str) else json.dumps(reply)
        return httpx.Response(status, json={"choices": [{"message": {"content": content}}]},
                              request=httpx.Request("POST", url))

    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setattr("app.extract.httpx.post", post)
    return sent


def sample_reply(**changes: Any) -> dict[str, Any]:
    notes = {
        "quantity": {"confidence": "high", "quote": "1,000 (one  thousand) METRIC tonnes"},
        "price": {"confidence": "high", "quote": "USD 999 per tonne"},
    }
    return {"contract": {**load_sample().model_dump(mode="json"), **changes}, "notes": notes}


def test_extracts_and_checks_quotes(monkeypatch: pytest.MonkeyPatch) -> None:
    sent = fake_groq(monkeypatch, sample_reply())
    r = client.post("/api/extract", files={"file": ("c.txt", TEXT.encode())})
    assert r.status_code == 200
    body = r.json()
    assert body["contract"] == load_sample().model_dump(mode="json") and body["errors"] == []
    assert body["notes"]["quantity"]["confidence"] == "high"
    assert body["notes"]["price"]["confidence"] == "low"  # invented quote
    assert body["notes"]["penalty_cap"]["confidence"] == "not_found"
    assert sent[0]["messages"][1]["content"] == TEXT


def test_missing_and_invalid_fields_are_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_groq(monkeypatch, sample_reply(quantity=None, price=-5, invented="x"))
    body = client.post("/api/extract", data={"text": TEXT}).json()
    assert {e["field"] for e in body["errors"]} == {"quantity", "price"}
    assert "invented" not in body["contract"]


@pytest.mark.parametrize("reply, status", [("not json", 200), ("[]", 200), ({}, 200), ({}, 429)])
def test_bad_groq_reply(monkeypatch: pytest.MonkeyPatch, reply: Any, status: int) -> None:
    fake_groq(monkeypatch, reply, status)
    assert client.post("/api/extract", data={"text": TEXT}).status_code == 502


def test_no_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    r = client.post("/api/extract", data={"text": TEXT})
    assert r.status_code == 503 and "sample" in r.json()["detail"]


@pytest.mark.parametrize("data", [b"", b"%PDF-broken", b"\xff\xfe\x00"])
def test_unreadable_upload(data: bytes) -> None:
    assert client.post("/api/extract", files={"file": ("c.pdf", data)}).status_code == 422


def test_quote_matches_despite_pdf_ligatures() -> None:
    raw = {"confidence": "high", "quote": "five hundred"}
    assert build_note(500, raw, "two thousand \ufb01ve\nhundred tonnes")["confidence"] == "high"

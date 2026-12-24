import json
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import db
from app.main import app


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    with TestClient(app) as c:  # "with" runs startup, which creates the tables
        yield c


def test_sample_confirm_run(client: TestClient) -> None:
    contract = client.get("/api/sample").json()["contract"]
    saved = client.post("/api/contracts", json={"name": "Wheat", "contract": contract})
    assert saved.status_code == 201
    body = client.post(f"/api/contracts/{saved.json()['id']}/run").json()
    assert len(body["worst"]) == 5 and len(body["gaps"]) == 3
    with db.connect() as conn:
        row = conn.execute("SELECT * FROM runs WHERE id = ?", (body["run_id"],)).fetchone()
    assert json.loads(row["contract_json"]) == contract
    assert json.loads(row["result_json"])["mean"] == body["mean"]


def test_confirm_rejects_bad_clause(client: TestClient) -> None:
    contract = {**client.get("/api/sample").json()["contract"], "price": 0}
    r = client.post("/api/contracts", json={"name": "Bad", "contract": contract})
    assert r.status_code == 422 and r.json()["detail"][0]["loc"] == ["body", "contract", "price"]


def test_unknown_contract(client: TestClient) -> None:
    assert client.post("/api/contracts/999/run").status_code == 404


def test_page_loads(client: TestClient) -> None:
    assert "Contract Crash Test" in client.get("/").text


def test_compare_shows_the_cap_lowering_losses(client: TestClient) -> None:
    contract = client.get("/api/sample").json()["contract"]
    run_ids = []
    for cap in (None, 5):
        body = {"name": "Wheat", "contract": {**contract, "penalty_cap": cap}}
        saved = client.post("/api/contracts", json=body).json()["id"]
        run_ids.append(client.post(f"/api/contracts/{saved}/run").json()["run_id"])
    r = client.get("/api/compare", params={"before": run_ids[0], "after": run_ids[1]}).json()
    assert (r["before"]["contract"]["penalty_cap"], r["after"]["contract"]["penalty_cap"]) == (None, 5)
    for k in ("mean", "p95", "worst"):
        assert r["delta"][k] == r["after"][k] - r["before"][k] < 0
    assert client.get("/api/compare", params={"before": run_ids[0], "after": 999}).status_code == 404

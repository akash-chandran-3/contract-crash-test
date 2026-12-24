"""SQLite storage. Contracts and results are stored as JSON text."""
import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from app.schema import Contract

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "crash_test.db"
SAMPLE_PATH = ROOT / "data" / "sample_wheat.json"

# runs.contract_json is a snapshot: editing a contract later must not
# change what an earlier run was based on (needed for before/after).
TABLES = """
CREATE TABLE IF NOT EXISTS contracts (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    contract_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    contract_json TEXT NOT NULL,
    seed INTEGER NOT NULL,
    result_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""


@contextmanager
def connect() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        with conn:  # commits on success, rolls back on error
            yield conn
    finally:
        conn.close()


def load_sample() -> Contract:
    return Contract.model_validate_json(SAMPLE_PATH.read_text(encoding="utf-8"))


def init_db() -> None:
    """Create tables and seed the sample contract on first start."""
    with connect() as conn:
        conn.executescript(TABLES)
        empty = conn.execute("SELECT 1 FROM contracts").fetchone() is None
    if empty:
        save_contract("Sample wheat contract", load_sample())


def save_contract(name: str, contract: Contract) -> int:
    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO contracts (name, contract_json) VALUES (?, ?)",
            (name, contract.model_dump_json()),
        )
        return int(cur.lastrowid)


def get_contract(contract_id: int) -> Contract | None:
    with connect() as conn:
        row = conn.execute(
            "SELECT contract_json FROM contracts WHERE id = ?", (contract_id,)
        ).fetchone()
    return Contract.model_validate_json(row["contract_json"]) if row else None


def save_run(contract_id: int, contract: Contract, seed: int, result: dict[str, Any]) -> int:
    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO runs (contract_id, contract_json, seed, result_json) VALUES (?, ?, ?, ?)",
            (contract_id, contract.model_dump_json(), seed, json.dumps(result)),
        )
        return int(cur.lastrowid)


def get_run(run_id: int) -> dict[str, Any] | None:
    with connect() as conn:
        row = conn.execute(
            "SELECT contract_json, result_json FROM runs WHERE id = ?", (run_id,)
        ).fetchone()
    if row is None:
        return None
    return {"contract": json.loads(row["contract_json"]), "result": json.loads(row["result_json"])}

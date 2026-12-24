from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app import db
from app.engine import SEED, simulate
from app.extract import ExtractionError, extract_contract, pdf_text
from app.gaps import find_gaps
from app.schema import Contract

MAX_UPLOAD = 5 * 1024 * 1024


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    db.init_db()
    yield


app = FastAPI(title="Contract Crash Test", lifespan=lifespan)


class ConfirmRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    contract: Contract


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(db.ROOT / "static" / "index.html")


@app.get("/api/sample")
def sample() -> dict[str, Any]:
    """Same shape as /api/extract, so the page treats both alike."""
    return {"contract": db.load_sample().model_dump(mode="json"), "notes": {}, "errors": []}


# Plain "def" on purpose: FastAPI runs it in a thread, so the slow AI call blocks nobody.
@app.post("/api/extract")
def extract(file: UploadFile | None = None, text: str = Form("")) -> dict[str, Any]:
    """Accepts a PDF or .txt upload, or pasted text. Saves nothing: the user confirms first."""
    try:
        if file is not None:
            data = file.file.read(MAX_UPLOAD + 1)
            if len(data) > MAX_UPLOAD:
                raise ExtractionError("The file is over 5 MB.", 413)
            text = pdf_text(data) if data.startswith(b"%PDF") else data.decode("utf-8-sig")
        return extract_contract(text)
    except UnicodeDecodeError as exc:
        raise HTTPException(422, "Upload a PDF or a plain text (UTF-8) file.") from exc
    except ExtractionError as exc:
        raise HTTPException(exc.status, str(exc)) from exc


@app.post("/api/contracts", status_code=201)
def confirm(body: ConfirmRequest) -> dict[str, int]:
    """Save the clauses the user has checked. Only saved contracts can be run."""
    return {"id": db.save_contract(body.name, body.contract)}


@app.post("/api/contracts/{contract_id}/run")
def run(contract_id: int) -> dict[str, Any]:
    contract = db.get_contract(contract_id)
    if contract is None:
        raise HTTPException(404, "Contract not found.")
    result = {**simulate(contract), "gaps": find_gaps(contract)}
    return {"run_id": db.save_run(contract_id, contract, SEED, result), **result}


@app.get("/api/compare")
def compare(before: int, after: int) -> dict[str, Any]:
    """Compare two saved runs. Both used the same scenarios, so only the clauses differ."""
    sides: list[dict[str, Any]] = []
    for run_id in (before, after):
        saved = db.get_run(run_id)
        if saved is None:
            raise HTTPException(404, f"Run {run_id} not found.")
        r = saved["result"]
        sides.append({
            "contract": saved["contract"],
            "mean": r["mean"], "p95": r["p95"], "worst": r["worst"][0]["total_loss"],
        })
    old, new = sides
    return {"before": old, "after": new,
            "delta": {k: new[k] - old[k] for k in ("mean", "p95", "worst")}}

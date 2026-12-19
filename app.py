"""Fepost Analytics local demonstration web application."""
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from analytics import analyze


ROOT = Path(__file__).resolve().parent
app = FastAPI(title="Fepost Analytics", version="1.0.0")
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")


class AnalysisRequest(BaseModel):
    csv_text: str = Field(min_length=1, max_length=8_000_000)
    product: str | None = Field(default=None, max_length=120)


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(ROOT / "static" / "index.html")


@app.get("/api/demo")
def demo(product: str | None = None):
    result = analyze((ROOT / "data" / "demo_sales.csv").read_text(encoding="utf-8"), product)
    return {"source": "Kurgusal örnek veri", **result}


@app.get("/sample.csv", include_in_schema=False)
def sample():
    return FileResponse(ROOT / "data" / "demo_sales.csv", filename="fepost-demo-satis.csv", media_type="text/csv")


@app.post("/api/analyze")
def analyze_upload(body: AnalysisRequest):
    try:
        result = analyze(body.csv_text, body.product)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return {"source": "Yüklenen CSV", **result}

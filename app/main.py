from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from app.core import KnowledgeBase
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parents[1]
kb: KnowledgeBase

@asynccontextmanager
async def lifespan(app: FastAPI):
    global kb
    kb = KnowledgeBase(ROOT / "knowledge_base")
    yield

app = FastAPI(title="CampusPilot API", version="1.1.0", description="Grounded campus and placement knowledge assistant", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=ROOT / "frontend"), name="static")

@app.get("/", include_in_schema=False)
def home():
    return FileResponse(ROOT / "frontend" / "index.html")

class Query(BaseModel):
    question: str = Field(min_length=3, max_length=1000, examples=["When are internship applications due?"])
    top_k: int = Field(default=3, ge=1, le=5)
    method: Literal["lexical", "semantic", "hybrid"] = Field(default="hybrid", description="Retrieval strategy")

@app.get("/health")
def health():
    return {"status": "ok", "indexed_chunks": len(kb.chunks)}

@app.get("/v1/sources")
def sources():
    return {"sources": sorted({c.source for c in kb.chunks}), "count": len({c.source for c in kb.chunks})}

@app.post("/v1/query")
def query(payload: Query):
    try:
        return kb.answer(payload.question, payload.top_k, payload.method)
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Query failed; semantic mode may need to download its model on first use") from exc

@app.post("/v1/admin/reload")
def reload_index():
    # Demo endpoint: protect with authentication before exposing publicly.
    return {"indexed_chunks": kb.reload(), "status": "reloaded"}

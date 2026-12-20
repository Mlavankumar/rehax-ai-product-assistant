"""FastAPI server for the ReHAX AI Product Assistant."""

from __future__ import annotations

import json
import logging
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Any, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from config import (
    ALLOWED_ORIGINS,
    ALLOWED_ORIGIN_REGEX,
    CHROMA_COLLECTION_NAME,
    EMBEDDING_MODEL,
    ENQUIRIES_FILE_PATH,
    GENERATION_MODEL,
    KNOWLEDGE_BASE_PATH,
    is_gemini_configured,
)
from scripts.ingest_chroma import main as run_chroma_ingestion
from services.rag_pipeline import generate_chat_response
from services.vector_store import get_indexed_count

logger = logging.getLogger("rehax.api")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Self-initialize ChromaDB on startup if empty (e.g., fresh cloud deploy)."""
    if get_indexed_count() == 0 and is_gemini_configured() and KNOWLEDGE_BASE_PATH.exists():
        try:
            logger.info("ChromaDB index is empty on startup; running automatic ingestion...")
            run_chroma_ingestion()
            logger.info("Automatic ChromaDB ingestion completed (%d docs).", get_indexed_count())
        except Exception as exc:
            logger.warning("Startup ChromaDB auto-ingestion skipped/failed: %s", exc)
    yield


app = FastAPI(
    title="ReHAX AI Product Assistant API",
    version="1.0.0",
    description="Catalogue-grounded B2B RAG backend for ReHAX™ rehabilitation products.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_origin_regex=ALLOWED_ORIGIN_REGEX,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, description="User query text.")
    history: list[dict[str, Any]] = Field(default_factory=list, description="Prior conversation turns.")
    page_context: Optional[dict[str, Any]] = Field(
        default=None,
        description="Optional metadata describing which ReHAX webpage/product the visitor is currently viewing.",
    )


class EnquiryRequest(BaseModel):
    name: str = Field(..., min_length=1)
    organization: str = Field(default="")
    contact: str = Field(..., min_length=1)
    product_interest: str = Field(default="")
    notes: str = Field(default="")


@app.get("/api/health")
def health_check() -> dict[str, Any]:
    """Report API readiness, Gemini key configuration, and ChromaDB index count."""
    return {
        "status": "ok",
        "gemini_configured": is_gemini_configured(),
        "indexed_documents": get_indexed_count(),
        "collection_name": CHROMA_COLLECTION_NAME,
        "generation_model": GENERATION_MODEL,
        "embedding_model": EMBEDDING_MODEL,
    }


@app.post("/api/chat")
def chat_endpoint(payload: ChatRequest) -> dict[str, Any]:
    """Answer B2B product queries using ChromaDB retrieval + Gemini structured RAG."""
    if not is_gemini_configured():
        raise HTTPException(
            status_code=503,
            detail="GEMINI_API_KEY is not configured in backend/.env.",
        )

    if get_indexed_count() == 0:
        if KNOWLEDGE_BASE_PATH.exists():
            try:
                run_chroma_ingestion()
            except Exception as exc:
                raise HTTPException(
                    status_code=503,
                    detail=f"ChromaDB index is empty and auto-ingestion failed: {exc}",
                ) from exc
        else:
            raise HTTPException(
                status_code=503,
                detail="ChromaDB index is empty. Run backend/scripts/ingest_chroma.py first.",
            )

    return generate_chat_response(
        payload.message,
        payload.history,
        page_context=payload.page_context,
    )


@app.post("/api/enquiry")
def enquiry_endpoint(payload: EnquiryRequest) -> dict[str, Any]:
    """Persist B2B callback/quote enquiry submissions to backend/data/enquiries.json."""
    ENQUIRIES_FILE_PATH.parent.mkdir(parents=True, exist_ok=True)

    existing: list[dict[str, Any]] = []
    if ENQUIRIES_FILE_PATH.exists():
        try:
            existing = json.loads(ENQUIRIES_FILE_PATH.read_text(encoding="utf-8"))
            if not isinstance(existing, list):
                existing = []
        except json.JSONDecodeError:
            existing = []

    enquiry_id = f"REHAX-{uuid.uuid4().hex[:8].upper()}"
    record = {
        "enquiry_id": enquiry_id,
        "submitted_at": datetime.now(timezone.utc).isoformat(),
        "name": payload.name.strip(),
        "organization": payload.organization.strip(),
        "contact": payload.contact.strip(),
        "product_interest": payload.product_interest.strip(),
        "notes": payload.notes.strip(),
    }
    existing.append(record)
    ENQUIRIES_FILE_PATH.write_text(
        json.dumps(existing, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    return {
        "status": "received",
        "enquiry_id": enquiry_id,
        "message": "Your ReHAX™ B2B callback/quote request has been saved.",
    }

"""ChromaDB persistent vector store and Google Gemini embedding helpers."""

from __future__ import annotations

from typing import Any

import chromadb
from google import genai
from google.genai import types

from config import (
    CHROMA_COLLECTION_NAME,
    CHROMA_PERSIST_DIR,
    EMBEDDING_FALLBACK_MODEL,
    EMBEDDING_MODEL,
    require_gemini_api_key,
)


def get_genai_client() -> genai.Client:
    """Create an authenticated Google GenAI client with fast single-attempt HTTP retry options."""
    return genai.Client(
        api_key=require_gemini_api_key(),
        http_options=types.HttpOptions(
            timeout=20000,
            retry_options=types.HttpRetryOptions(attempts=1),
        ),
    )


def embed_texts(
    texts: list[str],
    task_type: str = "RETRIEVAL_DOCUMENT",
) -> list[list[float]]:
    """Embed a list of texts using Gemini embeddings with fallback support."""
    if not texts:
        return []

    client = get_genai_client()
    embed_config = types.EmbedContentConfig(task_type=task_type)

    try:
        response = client.models.embed_content(
            model=EMBEDDING_MODEL,
            contents=texts,
            config=embed_config,
        )
    except Exception as primary_err:
        err_msg = str(primary_err).lower()
        if any(token in err_msg for token in ("not found", "unsupported", "404", "invalid argument")):
            response = client.models.embed_content(
                model=EMBEDDING_FALLBACK_MODEL,
                contents=texts,
                config=embed_config,
            )
        else:
            raise

    embeddings = getattr(response, "embeddings", None) or []
    return [list(item.values) for item in embeddings]


def get_chroma_client() -> chromadb.PersistentClient:
    """Return a persistent ChromaDB client rooted at backend/chroma_db."""
    CHROMA_PERSIST_DIR.mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(path=str(CHROMA_PERSIST_DIR))


def get_indexed_count() -> int:
    """Return number of indexed documents in rehax_catalogue (0 if missing)."""
    if not CHROMA_PERSIST_DIR.exists():
        return 0
    client = get_chroma_client()
    try:
        collection = client.get_collection(name=CHROMA_COLLECTION_NAME)
        return int(collection.count())
    except Exception:
        return 0


def reset_and_index_chunks(chunks: list[dict[str, Any]]) -> int:
    """Idempotently replace the rehax_catalogue collection and index all chunks."""
    client = get_chroma_client()
    existing_names = [
        c.name if hasattr(c, "name") else str(c) for c in client.list_collections()
    ]
    if CHROMA_COLLECTION_NAME in existing_names:
        client.delete_collection(name=CHROMA_COLLECTION_NAME)

    collection = client.create_collection(
        name=CHROMA_COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )

    documents = [chunk["text"] for chunk in chunks]
    ids = [chunk["id"] for chunk in chunks]
    metadatas = [chunk["metadata"] for chunk in chunks]

    # Embed in clean batches to respect API payload limits
    batch_size = 16
    all_embeddings: list[list[float]] = []
    for start in range(0, len(documents), batch_size):
        batch_docs = documents[start : start + batch_size]
        all_embeddings.extend(embed_texts(batch_docs, task_type="RETRIEVAL_DOCUMENT"))

    collection.add(
        ids=ids,
        documents=documents,
        embeddings=all_embeddings,
        metadatas=metadatas,
    )
    return int(collection.count())


def query_catalogue(query: str, top_k: int = 6) -> list[dict[str, Any]]:
    """Retrieve the top-k most relevant catalogue chunks for a user query."""
    client = get_chroma_client()
    try:
        collection = client.get_collection(name=CHROMA_COLLECTION_NAME)
    except Exception as exc:
        raise RuntimeError(
            "ChromaDB collection 'rehax_catalogue' is not initialized. "
            "Run backend/scripts/ingest_chroma.py first."
        ) from exc

    total = int(collection.count())
    if total == 0:
        raise RuntimeError(
            "ChromaDB collection 'rehax_catalogue' is empty. "
            "Run backend/scripts/ingest_chroma.py first."
        )

    query_embedding = embed_texts([query], task_type="RETRIEVAL_QUERY")[0]
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(top_k, total),
        include=["documents", "metadatas", "distances"],
    )

    ids = results.get("ids", [[]])[0]
    docs = results.get("documents", [[]])[0]
    metas = results.get("metadatas", [[]])[0]
    dists = results.get("distances", [[]])[0]

    hits: list[dict[str, Any]] = []
    for doc_id, text, meta, dist in zip(ids, docs, metas, dists):
        hits.append(
            {
                "id": doc_id,
                "text": text,
                "metadata": meta or {},
                "distance": float(dist) if dist is not None else 0.0,
            }
        )
    return hits

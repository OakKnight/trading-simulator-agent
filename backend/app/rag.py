"""Document RAG (Retrieval-Augmented Generation) utilities.

Provides the retrieval endpoint used by the chat tool-calling system
so the AI can search uploaded document content with semantic search.
"""

import logging
from typing import List, Optional

from sqlalchemy.orm import Session
from app.models import SystemConfig

logger = logging.getLogger(__name__)


async def retrieve_document_chunks(
    db: Session,
    user_id: int,
    query: str,
    top_k: int = 5,
) -> List[dict]:
    """Embed *query* via DashScope and search Qdrant for relevant document chunks.

    Returns a list of dicts, each with:
      - content      — full chunk text
      - filename     — source document file name
      - file_type    — extension (lowercase, no dot)
      - chunk_index  — 0-based position within the source document
      - score        — cosine-similarity score from Qdrant

    Returns an empty list when Qdrant or DashScope is not configured, or
    when no chunks match the query.
    """
    # ── 1. Read DashScope + Qdrant config from DB ──
    def _cfg(key: str) -> Optional[str]:
        row = db.query(SystemConfig).filter(
            SystemConfig.config_key == key
        ).first()
        if row and row.config_value:
            return row.config_value
        from app.config import settings
        fb = {
            "dashscope_api_key": settings.embedding_api_key or settings.llm_api_key or settings.dashscope_api_key,
            "dashscope_embedding_model": settings.embedding_model_id or settings.dashscope_embedding_model,
            "qdrant_url": settings.qdrant_url,
            "qdrant_api_key": settings.qdrant_api_key,
        }
        return fb.get(key) or None

    dashscope_key = _cfg("dashscope_api_key")
    if not dashscope_key:
        logger.warning("DashScope API key not configured; document RAG disabled")
        return []

    qdrant_url   = _cfg("qdrant_url") or "http://localhost:6333"
    qdrant_key   = _cfg("qdrant_api_key") or None
    model_name   = _cfg("dashscope_embedding_model") or "text-embedding-v3"
    collection   = f"user_{user_id}_docs"

    # ── 2. Embed the query via DashScope ──
    from openai import AsyncOpenAI

    emb_client = AsyncOpenAI(
        api_key=dashscope_key,
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
    )
    try:
        emb_resp = await emb_client.embeddings.create(
            model=model_name, input=query[:8000]
        )
        query_vector = emb_resp.data[0].embedding
    except Exception as exc:
        logger.error("DashScope embedding failed: %s", exc)
        return []

    # ── 3. Search Qdrant ──
    from qdrant_client import AsyncQdrantClient

    qdrant = AsyncQdrantClient(url=qdrant_url, api_key=qdrant_key, prefer_grpc=False)
    try:
        if not await qdrant.collection_exists(collection):
            logger.info("No Qdrant collection '%s' for user %d", collection, user_id)
            return []

        search_result = await qdrant.query_points(
            collection_name=collection,
            query=query_vector,
            limit=top_k,
            with_payload=True,
        )
        results = search_result.points
    except Exception as exc:
        logger.error("Qdrant search failed for user %d: %s", user_id, exc)
        return []
    finally:
        qdrant.close()

    # ── 4. Format results ──
    chunks = []
    for pt in results:
        p = pt.payload or {}
        chunks.append({
            "content": p.get("content", ""),
            "filename": p.get("filename", ""),
            "file_type": p.get("file_type", ""),
            "chunk_index": p.get("chunk_index", 0),
            "score": pt.score,
        })

    logger.info(
        "retrieve_document_chunks: %d chunk(s) for user=%d query=%.60q",
        len(chunks), user_id, query,
    )
    return chunks


async def search_knowledge_graph(
    db: Session,
    user_id: int,
    query: str,
    limit: int = 20,
) -> List[dict]:
    """Search the Neo4j knowledge graph for entities relevant to *query*.

    Returns a list of subgraph dicts:
      {entity: {name, type, description},
       relationships: [{source, target, type, description}, ...]}

    Returns an empty list if Neo4j is not configured or no entities match.
    """
    from app.neo4j_client import get_driver, search_graph as _search

    driver = await get_driver(db)
    if not driver:
        logger.info("Neo4j not configured; knowledge graph search disabled")
        return []

    try:
        results = await _search(driver, query, user_id, limit=limit)
        return results
    except Exception as exc:
        logger.error("Knowledge graph search failed: %s", exc)
        return []
    finally:
        await driver.close()

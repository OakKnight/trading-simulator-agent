"""Neo4j knowledge graph client for document entity extraction and retrieval."""
import json, logging, re
from typing import Dict, List, Optional, Tuple
from neo4j import AsyncGraphDatabase, AsyncDriver
from openai import AsyncOpenAI
from sqlalchemy.orm import Session
from app.config import settings
from app.models import SystemConfig
logger = logging.getLogger(__name__)
def _read_config(db, key, default=None):
    row = db.query(SystemConfig).filter(SystemConfig.config_key == key).first()
    return row.config_value if (row and row.config_value) else default
async def get_driver(db):
    uri = _read_config(db, "neo4j_uri")
    user = _read_config(db, "neo4j_username")
    pw = _read_config(db, "neo4j_password")
    if not all([uri, user, pw]):
        logger.info("Neo4j not configured (set neo4j_uri/neo4j_user/neo4j_password)")
        return None
    try:
        drv = AsyncGraphDatabase.driver(uri, auth=(user, pw), max_connection_lifetime=3600)
        await drv.verify_connectivity()
        logger.info("Neo4j connected: %s", uri)
        return drv
    except Exception as exc:
        logger.warning("Neo4j connection failed (%s): %s", uri, exc)
        return None
E_PROMPT = (
    "Extract financial entities and relationships as JSON. "
    'Return {"entities":[{"name":"...","type":"...","description":"..."}],'
    '"relationships":[{"source":"...","target":"...","type":"...","description":"..."}]}. '
    "Entity types: Company, Person, Metric, Product, Regulation, Market, Technology, FinancialInstrument, Event, Concept. "
    "Relationship types: acquired, invested_in, partnered_with, competes_with, regulated_by, ceo_of, subsidiary_of, produces, belongs_to, affected_by, related_to. "
    "Text:\n"
)
async def extract_entities_from_chunk(chunk_text, chunk_index):
    client = AsyncOpenAI(api_key=settings.openai_api_key, base_url=settings.openai_base_url)
    try:
        resp = await client.chat.completions.create(
            model="deepseek-chat",
            messages=[{"role":"system","content":"Extract financial entities as JSON."},
                      {"role":"user","content":E_PROMPT + chunk_text[:4000]}],
            temperature=0.05, max_tokens=2000)
        raw = resp.choices[0].message.content
        if "```json" in raw: raw = raw.split("```json")[1].split("```")[0]
        elif "```" in raw: raw = raw.split("```")[1].split("```")[0]
        data = json.loads(raw.strip())
        return data.get("entities", []), data.get("relationships", [])
    except Exception as exc:
        logger.warning("Entity extraction failed chunk %d: %s", chunk_index, exc)
        return [], []
async def store_document_graph(driver, doc_id, user_id, entities, relationships):
    rel_count = 0
    async with driver.session() as session:
        for ent in entities:
            name = ent.get("name","").strip()
            if not name: continue
            await session.run(
                "MERGE (e:Entity {name: $name}) SET e.type=$type, e.description=$desc, "
                "e.document_ids=CASE WHEN $did IN COALESCE(e.document_ids,[]) THEN e.document_ids "
                "ELSE COALESCE(e.document_ids,[])+$did END, e.user_id=$uid",
                name=name, type=ent.get("type","Unknown"), desc=ent.get("description",""),
                did=doc_id, uid=user_id)
        for rel in relationships:
            src, tgt = rel.get("source","").strip(), rel.get("target","").strip()
            if not src or not tgt: continue
            rt = re.sub(r"[^A-Z_]", "_", rel.get("type","related_to").upper().replace(" ","_")).strip("_") or "RELATED_TO"
            await session.run(
                "MATCH (a:Entity {name:$src,user_id:$uid}) MATCH (b:Entity {name:$tgt,user_id:$uid}) "
                f"MERGE (a)-[r:{rt}]->(b) SET r.description=$desc, "
                "r.document_ids=CASE WHEN $did IN COALESCE(r.document_ids,[]) THEN r.document_ids "
                "ELSE COALESCE(r.document_ids,[])+$did END",
                src=src, tgt=tgt, desc=rel.get("description",""), did=doc_id, uid=user_id)
            rel_count += 1
    return rel_count
async def search_graph(driver, query_text, user_id, limit=20):
    results = []
    async with driver.session() as session:
        rows = await session.run(
            "MATCH (e:Entity {user_id:$uid}) WHERE e.name CONTAINS $kw OR e.description CONTAINS $kw "
            "OPTIONAL MATCH (e)-[r]-(c:Entity) "
            "RETURN e.name AS n, e.type AS t, e.description AS d, "
            "collect(DISTINCT {source:CASE WHEN startNode(r)=e THEN e.name ELSE c.name END, "
            "target:CASE WHEN endNode(r)=e THEN e.name ELSE c.name END, type:type(r), description:r.description}) AS rels "
            "LIMIT $lim",
            uid=user_id, kw=query_text, lim=limit)
        async for row in rows:
            results.append({"entity":{"name":row["n"],"type":row["t"],"description":row["d"]},"relationships":row["rels"]})
    return results

"""Lesson 5: embed document passages with local Ollama (nomic-embed-text, 768 numbers each).

- Reads passages from dbt's tables (<db>.F1.TRANSCRIPT_PASSAGES, REGULATION_SECTIONS, GLOSSARY_SECTIONS).
- Writes only to <db>.F1.PASSAGE_EMBEDDINGS, never to tables Fivetran owns.
- Incremental: a passage is embedded when it is new or its text changed (text_hash). Nothing is dropped.
- Runs as the service user with the transformer role, then lets the analyst role read the table.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from datetime import datetime, timezone
from typing import Callable

import requests

MODEL = "nomic-embed-text"
DIMS = 768
DOC_PREFIX, QUERY_PREFIX = "search_document: ", "search_query: "
MAX_CHARS = 6000
BATCH = 32
OLLAMA_PORT = 11434


def ollama_url() -> str:
    return os.environ.get("OLLAMA_URL", f"http://127.0.0.1:{OLLAMA_PORT}")


def sources(db: str) -> dict[str, tuple[str, str]]:
    """source name -> (table, text expression)"""
    return {
        "transcript": (f"{db}.F1.TRANSCRIPT_PASSAGES",
                       "coalesce(speaker || ': ', '') || coalesce(question || ' ', '') || text"),
        "regulation": (f"{db}.F1.REGULATION_SECTIONS", "coalesce(section || ': ', '') || text"),
        "glossary": (f"{db}.F1.GLOSSARY_SECTIONS", "coalesce(section || ': ', '') || text"),
    }


def table(db: str) -> str:
    return f"{db}.F1.PASSAGE_EMBEDDINGS"


def embed(texts: list[str], prefix: str = DOC_PREFIX) -> list[list[float]]:
    for attempt in range(4):  # Ollama can refuse once while it loads the model; retry a few times
        try:
            r = requests.post(f"{ollama_url()}/api/embed", timeout=300,
                              json={"model": MODEL, "input": [prefix + t[:MAX_CHARS] for t in texts]})
            r.raise_for_status()
            break
        except (requests.HTTPError, requests.ConnectionError):
            if attempt == 3:
                raise
            time.sleep(3 * (attempt + 1))
    vectors = r.json()["embeddings"]
    if any(len(v) != DIMS for v in vectors):
        raise ValueError(f"expected {DIMS} numbers per passage from {MODEL}")
    return vectors


def todo(con, db: str) -> dict[str, list[tuple]]:
    """Passages that are new or changed since they were last embedded, per source."""
    cur = con.cursor()
    cur.execute(f"""create table if not exists {table(db)} (
        source varchar, document_id varchar, position number, text_hash varchar,
        embedding vector(float, {DIMS}), model varchar, embedded_at timestamp_tz)""")
    out = {}
    for source, (tbl, expr) in sources(db).items():
        cur.execute(f"select document_id, position, {expr} as t from {tbl}")
        rows = cur.fetchall()
        cur.execute(f"select document_id, position, text_hash from {table(db)} where source = %s", (source,))
        have = {(d, p): h for d, p, h in cur.fetchall()}
        out[source] = []
        for doc, pos, text in rows:
            h = hashlib.sha256((text or "").encode()).hexdigest()
            if text and have.get((doc, pos)) != h:
                out[source].append((doc, pos, text, h))
    return out


def run(con, db: str, analyst_role: str, limit: int | None = None,
        progress: Callable[[str], None] = print) -> int:
    cur = con.cursor()
    work = todo(con, db)
    total = 0
    stage = f"{db}.F1.EMB_STAGE"
    for source, items in work.items():
        items = items[:limit] if limit else items
        progress(f"{source}: {len(items)} passages to embed")
        for i in range(0, len(items), BATCH):
            chunk = items[i:i + BATCH]
            vectors = embed([c[2] for c in chunk])
            cur.execute(f"create or replace temporary table {stage} (document_id varchar, position number, "
                        "text_hash varchar, emb varchar)")
            cur.executemany(f"insert into {stage} values (%s, %s, %s, %s)",
                            [(c[0], c[1], c[3], json.dumps(v)) for c, v in zip(chunk, vectors)])
            t = "PASSAGE_EMBEDDINGS"
            cur.execute(f"delete from {table(db)} using {stage} s where {t}.source = %s "
                        f"and {t}.document_id = s.document_id and {t}.position = s.position", (source,))
            cur.execute(f"insert into {table(db)} select %s, document_id, position, text_hash, "
                        f"parse_json(emb)::array::vector(float, {DIMS}), %s, %s from {stage}",
                        (source, MODEL, datetime.now(timezone.utc).isoformat()))
            total += len(chunk)
            if (i // BATCH) % 10 == 9 or i + BATCH >= len(items):
                progress(f"  {source}: {min(i + BATCH, len(items))}/{len(items)}")
    cur.execute(f"grant select on table {table(db)} to role {analyst_role}")
    return total


def counts(con, db: str) -> dict[str, int]:
    cur = con.cursor()
    cur.execute(f"select source, count(*) from {table(db)} group by 1")
    return {s: int(n) for s, n in cur.fetchall()}

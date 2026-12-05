"""Lesson 5: hybrid document search. Meaning (vectors) plus keywords, fused by reciprocal rank (RRF).

Runs as the read-only agent. The query is embedded with the same Ollama model as the passages. Returns the best 5
passages with source_url for citation. `mode` = hybrid (default), keyword or vector: used to show what embeddings add.
"""
from __future__ import annotations

import json
import re

from . import embed as emb

STOP = {"the", "a", "an", "of", "to", "in", "is", "are", "what", "how", "and", "or", "for", "on", "at", "by", "does",
        "do", "grand", "prix", "race", "driver", "drivers"}


def parents(db: str) -> dict[str, tuple[str, str]]:
    return {"transcript": (f"{db}.F1.TRANSCRIPTS", f"{db}.F1.TRANSCRIPT_PASSAGES"),
            "regulation": (f"{db}.F1.REGULATIONS", f"{db}.F1.REGULATION_SECTIONS"),
            "glossary": (f"{db}.F1.GLOSSARY", f"{db}.F1.GLOSSARY_SECTIONS")}


def keywords(query: str) -> list[str]:
    """Plain words only (letters and digits), so they are safe to put in SQL."""
    return [w for w in re.findall(r"[a-zA-Z0-9]+", query.lower()) if len(w) > 2 and w not in STOP][:8]


def sql(query: str, db: str, mode: str = "hybrid", k: int = 5, candidates: int = 20, text_len: int = 600,
        vector: list[float] | None = None) -> str:
    if mode not in ("hybrid", "keyword", "vector"):
        raise ValueError("mode must be hybrid, keyword or vector")
    vec_on = "true" if mode in ("hybrid", "vector") else "false"
    kw_on = "true" if mode in ("hybrid", "keyword") else "false"
    if vector is None:
        vector = emb.embed([query], prefix=emb.QUERY_PREFIX)[0] if mode != "keyword" else [0.0] * emb.DIMS
    vec = json.dumps([float(x) for x in vector])
    words = keywords(query)
    kw_score = " + ".join(f"iff(contains(lower(p.text || ' ' || d.title), '{w}'), 1, 0)" for w in words) or "0"
    docs = " union all ".join(
        f"select '{source}' as source, p.document_id, p.position, p.text, d.source_url, d.title, ({kw_score}) as kw "
        f"from {passages} p join {parent} d on d.document_id = p.document_id"
        for source, (parent, passages) in parents(db).items())
    return f"""
    with docs as ({docs}),
    vec as (
      select e.source, e.document_id, e.position,
             row_number() over (order by vector_cosine_similarity(
                 e.embedding, parse_json('{vec}')::array::vector(float, {emb.DIMS})) desc) as r
      from {emb.table(db)} e where {vec_on}
      qualify r <= {candidates}),
    kwr as (
      select source, document_id, position, row_number() over (order by kw desc, position) as r
      from docs where kw > 0 and {kw_on}
      qualify r <= {candidates}),
    fused as (
      select coalesce(v.source, k.source) source, coalesce(v.document_id, k.document_id) document_id,
             coalesce(v.position, k.position) position,
             coalesce(1 / (60 + v.r), 0) + coalesce(1 / (60 + k.r), 0) as score
      from vec v full outer join kwr k
        on v.source = k.source and v.document_id = k.document_id and v.position = k.position)
    select f.score, d.source, d.document_id, d.title, d.source_url, d.position, left(d.text, {int(text_len)}) as text
    from fused f join docs d on d.source = f.source and d.document_id = f.document_id and d.position = f.position
    order by f.score desc limit {int(k)}"""


def search(con, query: str, db: str, mode: str = "hybrid", k: int = 5) -> list[dict]:
    cur = con.cursor()
    cur.execute(sql(query, db, mode, k))
    cols = [c[0].lower() for c in cur.description]
    return [dict(zip(cols, row)) for row in cur.fetchall()]


def as_text(rows: list[dict]) -> str:
    if not rows:
        return "No passages found. A miss does not prove the text doesn't exist; try other words."
    out = []
    for r in rows:
        out.append(f"[{r['source']}] {r['title']} (document_id {r['document_id']}, position {r['position']})\n"
                   f"source_url: {r['source_url']}\n{r['text']}")
    return "\n\n".join(out)

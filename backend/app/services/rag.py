"""Tiny, fast RAG over Munimji's own documents (loan terms, rules, FAQ, Paytm context).

Embeddings: fastembed BAAI/bge-small-en-v1.5 (ONNX, CPU, ~5 ms/query).
English is enough because the agent works in English (voice uses an English pivot).
Store/search: pgvector cosine distance.
"""
from __future__ import annotations

import re
import threading
import time

from .. import config, db

_model = None
_lock = threading.Lock()


def model():
    global _model
    with _lock:
        if _model is None:
            from fastembed import TextEmbedding
            _model = TextEmbedding("BAAI/bge-small-en-v1.5")
    return _model


def _vec(texts: list[str]) -> list[list[float]]:
    return [v.tolist() for v in model().embed(texts)]


def _chunks():
    for f in sorted((config.DATA / "rag").glob("*.md")):
        text = f.read_text(encoding="utf-8")
        parts = re.split(r"\n(?=## )", text)
        title = parts[0].splitlines()[0].lstrip("# ").strip()
        for p in parts[1:] if len(parts) > 1 else parts:
            lines = p.strip().splitlines()
            heading = lines[0].lstrip("# ").strip()
            body = "\n".join(lines[1:]).strip()
            if body:
                yield f.name, f"{title} > {heading}", body


def build_index() -> int:
    rows = list(_chunks())
    vecs = _vec([f"{h}\n{c}" for _, h, c in rows])
    db.ex("DELETE FROM rag_chunks")
    with db.conn() as c:
        with c.cursor() as cur:
            cur.executemany("INSERT INTO rag_chunks(source, heading, content, embedding) VALUES(%s,%s,%s,%s::vector)",
                            [(s, h, c, str(v)) for (s, h, c), v in zip(rows, vecs)])
    return len(rows)


def search(query: str, k: int = 3) -> dict:
    t = time.time()
    v = _vec([query])[0]
    rows = db.q("SELECT source, heading, content, 1 - (embedding <=> %s::vector) AS score FROM rag_chunks "
                "ORDER BY embedding <=> %s::vector LIMIT %s", (str(v), str(v), k))
    return {"results": [{**r, "score": round(float(r["score"]), 3)} for r in rows], "ms": int((time.time() - t) * 1000)}

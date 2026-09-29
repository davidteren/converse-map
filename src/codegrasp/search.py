"""Hybrid search (F-10): a keyword lens and a vector lens over the index, merged into one list.

Search opens the index read-only, embeds only the question, and never changes the index.
It returns the INDEX result shape, which F-17 and F-18 reuse with their own lenses.
"""

import heapq
import math
import os
import re
import sqlite3
from collections.abc import Callable

from codegrasp import CodegraspError, embed, index, store, walk

LIMIT, MAX_LIMIT = 8, 50  # hits cost tokens, and tokens are part of the F-21 bar
DEPTH = 50  # candidates each lens hands to the fusion
FUSION_K = 60  # reciprocal rank fusion (Cormack, Clarke, and Buettcher, SIGIR 2009)
SNIPPET_LINES, SNIPPET_CHARS = 30, 2000
# Question words and articles. "where" matters most: Rails code is full of `.where` calls.
STOPWORDS = frozenset(
    "a an the is are was were be do does did where what which who whom whose why when how of in on to for".split()
)
PARTIAL = {
    "incomplete": "the last index run stopped early; results may miss files",
    "indexing": "an index run is in progress; results may miss files it has not reached yet",
}


def search(repo: str, question: str, limit: int = LIMIT) -> dict:
    """The best chunks for a question, from both lenses, in the INDEX result shape."""
    question = question.strip()
    if not question:
        raise CodegraspError('the question is empty; ask one, such as `codegrasp search "where are invoices totalled"`')
    if not 1 <= limit <= MAX_LIMIT:
        raise CodegraspError(f"--limit must be from 1 to {MAX_LIMIT}, not {limit}")
    root = walk.repo_root(repo)
    store.check_folder(root)  # the same guards as status: search results reach an agent's context
    name = walk.tracked_name(root, store.FOLDER)
    if name:
        raise CodegraspError(index.committed(name))
    conn = store.open_readonly(root)  # refuses another schema version or model
    if conn is None:
        raise CodegraspError(index.MISSING)
    try:
        store.begin_read(conn)  # both lenses read one snapshot, even while a run writes
        partial = _partial(root, conn)
        ranked: dict[str, list[int]] = {}
        lenses = []
        for lens, run in (("keyword", _keyword), ("vector", _vector)):
            ids, entry = run(conn, question)
            if entry["status"] == "answered":
                ranked[lens] = ids
                entry = _with_note(entry, partial)
            lenses.append(entry)
        return {"hits": _hits(conn, ranked, limit), "lenses": lenses}
    except sqlite3.Error as error:
        raise store.index_error(store.db_path(root), error) from None
    finally:
        conn.close()


def _partial(root, conn: sqlite3.Connection) -> str | None:
    if store.lock_held(root):
        return PARTIAL["indexing"]
    if store.get_meta(conn, "run_state") != "complete":
        return PARTIAL["incomplete"]
    return None


def _with_note(entry: dict, note: str | None) -> dict:
    """An answered lens with one more note; two notes join into one sentence."""
    if note:
        entry["note"] = f"{entry['note']}; {note}" if entry.get("note") else note
    return entry


def keyword_query(question: str) -> tuple[str | None, list[str]]:
    """The FTS5 query, or None when no search word is left, and the question words left out.

    A word is a run of letters and digits. Each word is quoted, so no question can break the
    query syntax, and the words are joined with OR.
    """
    words = re.findall(r"[^\W_]+", question.lower())
    dropped = list(dict.fromkeys(word for word in words if word in STOPWORDS))
    kept = list(dict.fromkeys(word for word in words if word not in STOPWORDS))
    return (" OR ".join(f'"{word}"' for word in kept) or None), dropped


def _keyword(conn: sqlite3.Connection, question: str) -> tuple[list[int], dict]:
    query, dropped = keyword_query(question)
    if query is None:
        return [], {"name": "keyword", "status": "answered", "note": "no search words left after dropping question words"}
    try:
        rows = conn.execute(
            "SELECT rowid FROM chunks_fts WHERE chunks_fts MATCH ? ORDER BY bm25(chunks_fts) LIMIT ?", (query, DEPTH)
        ).fetchall()
    except sqlite3.Error as error:
        return [], {"name": "keyword", "status": "failed", "reason": f"the keyword search failed: {error}"}
    entry = {"name": "keyword", "status": "answered"}
    if dropped:
        entry["note"] = f"left out the question words: {', '.join(dropped)}"
    return [row[0] for row in rows], entry


def _vector(conn: sqlite3.Connection, question: str) -> tuple[list[int], dict]:
    if not os.environ.get(embed.KEY):
        return [], {"name": "vector", "status": "skipped", "reason": embed.NO_KEY}
    try:
        query = embed.Client(embed.SEARCH_ATTEMPTS, embed.SEARCH_TIMEOUT).query(question)
    except embed.TimedOut as error:
        return [], {"name": "vector", "status": "timeout", "reason": error.message}
    except (embed.CallFailed, embed.KeyRejected) as error:
        return [], {"name": "vector", "status": "failed", "reason": error.message}
    stored = store.get_meta(conn, "dimensions")
    if stored is not None and int(stored) != len(query):
        raise store.NeedsRebuild(
            f"the embedding model returned a vector of length {len(query)}, and this index holds "
            f"vectors of length {stored}; {store.rebuild_advice(conn)}"
        )
    # NOTE: a plain-Python scan of every vector, about 0.25 s at 8,000 chunks and 0.85 s at
    # 30,000 (measured). Past that, move the scan to numpy or sqlite-vec.
    rows = conn.execute("SELECT id, vector FROM chunks")
    best = heapq.nlargest(DEPTH, ((math.sumprod(query, store.unpack(blob)), chunk_id) for chunk_id, blob in rows))
    return [chunk_id for _, chunk_id in best], {"name": "vector", "status": "answered"}


def fuse(ranked: dict[str, list[int]], place: Callable[[int], tuple[str, int]]) -> list[tuple[int, list[str]]]:
    """Reciprocal rank fusion: each lens adds 1 / (K + rank). Ties break by path, then start line.

    Returns (chunk id, the lenses that found it) in fused order.
    """
    scores: dict[int, float] = {}
    found: dict[int, list[str]] = {}
    for lens, ids in ranked.items():
        for rank, chunk_id in enumerate(ids, 1):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1 / (FUSION_K + rank)
            found.setdefault(chunk_id, []).append(lens)
    order = sorted(scores, key=lambda chunk_id: (-scores[chunk_id], place(chunk_id)))
    return [(chunk_id, found[chunk_id]) for chunk_id in order]


def cut_snippet(text: str) -> tuple[str, bool]:
    """At most SNIPPET_LINES lines and SNIPPET_CHARS characters, and whether anything was cut."""
    snippet = "\n".join(text.split("\n")[:SNIPPET_LINES])[:SNIPPET_CHARS]
    return snippet, snippet != text


def _hits(conn: sqlite3.Connection, ranked: dict[str, list[int]], limit: int) -> list[dict]:
    ids = sorted({chunk_id for found in ranked.values() for chunk_id in found})
    if not ids:
        return []
    marks = ", ".join("?" * len(ids))
    rows = {
        row[0]: row[1:]
        for row in conn.execute(
            f"SELECT id, path, start_line, end_line, kind, symbol, heading, text FROM chunks WHERE id IN ({marks})", ids
        )
    }
    hits = []
    for chunk_id, found_by in fuse(ranked, lambda chunk_id: rows[chunk_id][:2])[:limit]:
        path, start, end, kind, symbol, heading, text = rows[chunk_id]
        snippet, truncated = cut_snippet(text)
        hits.append(
            {
                "path": path,
                "start_line": start,
                "end_line": end,
                "snippet": snippet,
                "found_by": found_by,
                "kind": kind,
                "name": symbol or heading,
                "truncated": truncated,
            }
        )
    return hits

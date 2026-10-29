"""Hybrid search (F-10): a keyword lens and a vector lens over the index, merged into one list.

Search opens the index read-only, embeds only the question, and never changes the index.
It returns the INDEX result shape, which F-17 and F-18 reuse with their own lenses.
"""

import itertools
import math
import os
import sqlite3
from collections.abc import Callable, Iterable

from codegrasp import CodegraspError, chunk, embed, index, store, walk

LIMIT, MAX_LIMIT = 8, 50  # hits cost tokens, and tokens are part of the F-21 bar
DEPTH = 50  # candidates each lens hands to the fusion
FUSION_K = 60  # reciprocal rank fusion (Cormack, Clarke, and Buettcher, SIGIR 2009)
# A Markdown or test chunk (see secondary) keeps this share of its fused score, so code wins a close call and a
# much better note still wins. Measured on 43 questions written separately from F-21: 0.95 lifted code answers to first place
# without losing a note answer; 0.9 and below began to push notes out of the top 5.
SECONDARY_WEIGHT = 0.95
TEST_DIRS = ("test", "tests", "spec")
SNIPPET_LINES, SNIPPET_CHARS = 30, 2000
# Question words and articles. "where" matters most: Rails code is full of `.where` calls.
STOPWORDS = frozenset(
    "a an the is are was were be do does did where what which who whom whose why when how of in on to for".split()
)
PARTIAL = {
    "incomplete": "an index run stopped early; results may miss files",
    "indexing": "an index run is in progress; results may miss files it has not reached yet",
}


def search(repo: str, question: str, limit: int = LIMIT, *, keyword_only: bool = False,
           profile: str = "code", path_prefix: str | None = None) -> dict:
    """The best chunks for a question, from both lenses, in the INDEX result shape."""
    question = question.strip()
    if not question:
        raise CodegraspError('the question is empty; ask one, such as `codegrasp search "where are invoices totalled"`')
    if not 1 <= limit <= MAX_LIMIT:
        raise CodegraspError(f"--limit must be from 1 to {MAX_LIMIT}, not {limit}")
    if profile not in ("code", "documents"):
        raise CodegraspError("profile must be 'code' or 'documents'")
    path_prefix = validate_path_prefix(path_prefix)
    root = walk.repo_root(repo)
    store.check_folder(root)  # the same guards as status: search results reach an agent's context
    name = walk.tracked_name(root, store.FOLDER)
    if name:
        raise CodegraspError(index.committed(name))
    conn = store.open_readonly(root)  # refuses another schema version or model
    if conn is None:  # a first run, or a rebuild, may not have made the file yet
        raise CodegraspError(index.INDEXING if store.lock_held(root) else index.MISSING)
    try:
        needs = index.rebuild_reason(conn)  # the answer status gives, before any paid request
        if needs:
            raise store.NeedsRebuild(needs)
        # The network call comes before the snapshot: a snapshot held for as long as OpenRouter
        # takes (up to 31 seconds) would keep SQLite from resetting the WAL while a run writes.
        if keyword_only:
            asked = None, {"name": "vector", "status": "skipped", "reason": "keyword-only search makes no embedding request"}
        elif not store.vector_count(conn, path_prefix):
            reason = "this search scope has no stored vectors; keyword search is available" if path_prefix else index.NO_VECTORS
            asked = None, {"name": "vector", "status": "skipped", "reason": reason}
        else:
            asked = _ask(question)
        store.begin_read(conn)  # both lenses read one snapshot, even while a run writes
        partial = _partial(root, conn)
        ranked: dict[str, list[int]] = {}
        lenses = []
        for lens, (ids, entry) in (("keyword", _keyword(conn, question, path_prefix)),
                                   ("vector", _vector(conn, asked, path_prefix))):
            if entry["status"] == "answered":
                ranked[lens] = ids
                entry = _with_note(entry, partial)
            lenses.append(entry)
        return {"hits": _hits(conn, ranked, limit, profile), "lenses": lenses}
    except sqlite3.Error as error:
        raise store.index_error(store.db_path(root), error) from None
    finally:
        conn.close()


def validate_path_prefix(path_prefix: str | None) -> str | None:
    """A repository-relative file or directory name, never a traversal or an absolute path."""
    if path_prefix is None:
        return None
    if not isinstance(path_prefix, str):
        raise CodegraspError("path_prefix must be a relative file or directory path")
    prefix = path_prefix.removesuffix("/")
    if (not prefix or "\\" in prefix or "\x00" in prefix or ":" in prefix
            or any(part in ("", ".", "..") for part in prefix.split("/"))):
        raise CodegraspError("path_prefix must be a relative file or directory path without '.' or '..' segments")
    return prefix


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
    words = chunk.WORD.findall(question.lower())
    dropped = list(dict.fromkeys(word for word in words if word in STOPWORDS))
    kept = list(dict.fromkeys(word for word in words if word not in STOPWORDS))
    return (" OR ".join(f'"{word}"' for word in kept) or None), dropped


def _top(matches: Iterable[tuple[int, str]]) -> list[int]:
    """The first DEPTH chunk ids, best first, skipping files that the deny list covers.

    A file that a newer deny list covers keeps its rows until the next index run deletes them.
    Skipping them before the cut keeps them from taking a place among the DEPTH.
    """
    return list(itertools.islice((chunk_id for chunk_id, path in matches if walk.deny_match(path) is None), DEPTH))


def _keyword(conn: sqlite3.Connection, question: str, path_prefix: str | None = None) -> tuple[list[int], dict]:
    query, dropped = keyword_query(question)
    if query is None:  # no query runs, so the lens did not answer (AGENTS.md rule 8: a skip is not a pass)
        reason = (
            "no search words left after dropping question words" if dropped
            else "the question has no letters or digits to search for"
        )
        return [], {"name": "keyword", "status": "skipped", "reason": reason}
    try:
        matches = store.keyword_matches(conn, query) if path_prefix is None else store.keyword_matches(conn, query, path_prefix)
        ids = _top(matches)
    except sqlite3.Error as error:
        return [], _failed("keyword", error)
    entry = {"name": "keyword", "status": "answered"}
    if dropped:
        entry["note"] = f"left out the question words: {', '.join(dropped)}"
    return ids, entry


def _ask(question: str) -> tuple[list[float] | None, dict | None]:
    """The question's vector, or else the vector lens's entry: skipped, failed, or timeout."""
    if not os.environ.get(embed.KEY):
        return None, {"name": "vector", "status": "skipped", "reason": embed.NO_KEY}
    try:
        return embed.Client(embed.SEARCH_ATTEMPTS, embed.SEARCH_TIMEOUT, embed.SEARCH_WAIT).query(question), None
    except embed.TimedOut as error:
        return None, {"name": "vector", "status": "timeout", "reason": error.message}
    except (embed.CallFailed, embed.KeyRejected) as error:
        return None, {"name": "vector", "status": "failed", "reason": error.message}


def _vector(conn: sqlite3.Connection, asked: tuple[list[float] | None, dict | None],
            path_prefix: str | None = None) -> tuple[list[int], dict]:
    query, entry = asked
    if query is None:
        return [], entry
    try:
        stored = store.get_meta(conn, "dimensions")
        if stored is not None and int(stored) != len(query):
            return [], {
                "name": "vector",
                "status": "failed",
                "reason": (
                    f"the embedding model returned a vector of length {len(query)}, and this index holds "
                    f"vectors of length {stored}; {store.rebuild_advice(conn)}"
                ),
            }
        # NOTE: a plain-Python scan of every vector, about 0.25 s at 8,000 chunks and 0.85 s at
        # 30,000 (measured). Past that, move the scan to numpy or sqlite-vec.
        # Negated scores, so equal scores keep the lower chunk id first.
        vectors = store.vectors(conn) if path_prefix is None else store.vectors(conn, path_prefix)
        scored = sorted((-math.sumprod(query, vector), chunk_id, path) for chunk_id, path, vector in vectors)
        ids = _top((chunk_id, path) for _, chunk_id, path in scored)
        total = store.chunk_count(conn, path_prefix)
    except sqlite3.Error as error:
        return [], _failed("vector", error)
    if not scored:
        reason = "this search scope has no stored vectors; keyword search is available" if path_prefix else index.NO_VECTORS
        return [], {"name": "vector", "status": "skipped", "reason": reason}
    entry = {"name": "vector", "status": "answered"}
    if len(scored) < total:
        entry["note"] = f"{total - len(scored)} chunks have no vectors; vector search covers only embedded chunks"
    return ids, entry


def _failed(name: str, error: sqlite3.Error) -> dict:
    """The entry of a lens that SQLite failed. A damaged index file is not one lens's problem: it needs a rebuild."""
    if store.damaged(error):
        raise error
    return {"name": name, "status": "failed", "reason": f"the {name} search failed: {error}"}


def secondary(path: str) -> bool:
    """A Markdown note, a Ruby or Python test file, or any file under a top-level test, tests, or
    spec folder: the kinds that crowded the right code file out of the top hits. Other languages'
    test names (such as a .test.ts suffix) are not covered; they were not in the benchmark."""
    parts = path.split("/")
    name = parts[-1].lower()  # as chunk.chunk_file reads it, so NOTES.MD counts as Markdown
    return (
        name.endswith(chunk.MARKDOWN_SUFFIXES)
        or parts[0].lower() in TEST_DIRS
        or name.endswith(("_test.rb", "_spec.rb", "_test.py"))
        or (name.startswith("test_") and name.endswith(".py"))
    )


def fuse(ranked: dict[str, list[int]], place: Callable[[int], tuple[str, int]],
         profile: str = "code") -> list[tuple[int, list[str]]]:
    """Reciprocal rank fusion: each lens adds 1 / (K + rank), times SECONDARY_WEIGHT for a Markdown
    or test chunk. Ties break by path, then start line.

    Returns (chunk id, the lenses that found it) in fused order.
    """
    scores: dict[int, float] = {}
    found: dict[int, list[str]] = {}
    for lens, ids in ranked.items():
        for rank, chunk_id in enumerate(ids, 1):
            share = SECONDARY_WEIGHT if profile == "code" and secondary(place(chunk_id)[0]) else 1.0
            scores[chunk_id] = scores.get(chunk_id, 0.0) + share / (FUSION_K + rank)
            found.setdefault(chunk_id, []).append(lens)
    order = sorted(scores, key=lambda chunk_id: (-scores[chunk_id], place(chunk_id)))
    return [(chunk_id, found[chunk_id]) for chunk_id in order]


def cut_snippet(text: str) -> tuple[str, bool]:
    """At most SNIPPET_LINES lines and SNIPPET_CHARS characters, and whether anything was cut."""
    snippet = "\n".join(text.split("\n")[:SNIPPET_LINES])[:SNIPPET_CHARS]
    return snippet, snippet != text


def _hits(conn: sqlite3.Connection, ranked: dict[str, list[int]], limit: int, profile: str = "code") -> list[dict]:
    chunks = store.chunks_by_id(conn, {chunk_id for found in ranked.values() for chunk_id in found})
    hits = []
    hashes = store.source_hashes(conn, (found.path for found in chunks.values()))
    for chunk_id, found_by in fuse(ranked, lambda chunk_id: (chunks[chunk_id].path, chunks[chunk_id].start_line), profile)[:limit]:
        found = chunks[chunk_id]
        snippet, truncated = cut_snippet(found.text)
        hits.append(
            {
                "path": found.path,
                "start_line": found.start_line,
                "end_line": found.end_line,
                "snippet": snippet,
                "found_by": found_by,
                "kind": found.kind,
                "name": found.symbol or found.heading or None,  # a section with no heading has none
                "truncated": truncated,
                "source_sha256": hashes[found.path],
            }
        )
    return hits

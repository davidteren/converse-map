"""Compare embedding models on one repo: time to embed every chunk, then vector-only search quality.

Not part of the `codegrasp` package and never run in CI. Torch lives only in the throwaway
environment that `uv run --with` builds, never in pyproject.toml (AGENTS.md hard rule 2).

    uv run --with "sentence-transformers[image]>=5" --with torch \
        python bench/embed_bench.py --repo PATH --questions bench/questions/X.toml --model gemma

Chunks come from CodeGrasp's own walk and chunker, and each model reads `chunk.situated_text`,
the text the real index embeds. Search here is the vector lens alone: the keyword lens and the
fusion are the same for every model, so they would only blur the comparison.
"""

import argparse
import json
import resource
import statistics
import subprocess
import sys
import time
import tomllib
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from codegrasp import chunk, embed, walk

TOP_FILES = 20  # files ranked per question; the score uses the set's hit_depth
PENALTIES = (0.02, 0.05, 0.1)  # subtracted from a Markdown or test chunk's cosine score
TEST_DIRS = ("test", "tests", "spec")


def demoted(path: str) -> bool:
    """Markdown notes and test files: the kinds that crowded real code out of the top 5."""
    parts = Path(path).parts
    name = parts[-1]
    return (
        name.endswith(chunk.MARKDOWN_SUFFIXES)
        or parts[0] in TEST_DIRS
        or name.endswith(("_test.rb", "_spec.rb", "_test.py"))
        or (name.startswith("test_") and name.endswith(".py"))
    )


def load_chunks(repo: str) -> list[chunk.Chunk]:
    root = walk.repo_root(repo)
    chunks = []
    for entry in walk.scan(root, walk.list_files(root)):
        if not (entry.category or entry.vanished or entry.skip_reason):
            chunks += chunk.chunk_file(entry.path, entry.text)
    return chunks


class Voyage:
    name = embed.MODEL

    def __init__(self):
        self.client = embed.Client()

    def documents(self, texts):
        done = self.client.documents(texts)
        return np.array(done.vectors, dtype=np.float32), {"tokens": done.tokens, "cost_usd": done.cost}

    def query(self, question):
        return np.array(self.client.query(question), dtype=np.float32)


class Gemma:
    name = "google/embeddinggemma-2"

    def __init__(self, batch: int):
        import torch
        from sentence_transformers import SentenceTransformer

        # ponytail: float32 because the M1 has no native bfloat16, and the model card forbids float16.
        device = "mps" if torch.backends.mps.is_available() else "cpu"
        started = time.perf_counter()
        self.model = SentenceTransformer(self.name, device=device, model_kwargs={"torch_dtype": torch.float32})
        self.model.max_seq_length = 8192  # the model's context; the card leaves it unset
        self.load_seconds = round(time.perf_counter() - started, 2)
        self.device, self.batch = device, batch

    def documents(self, texts):
        vectors = self.model.encode(
            texts, prompt_name="Document", batch_size=self.batch, normalize_embeddings=True, show_progress_bar=True
        )
        tokens = sum(len(ids) for ids in self.model.tokenizer(texts)["input_ids"])
        return vectors.astype(np.float32), {"tokens": tokens, "cost_usd": 0.0}

    def query(self, question):
        return self.model.encode(question, prompt_name="CodeRetrieval", normalize_embeddings=True).astype(np.float32)


def ranked_files(scores: np.ndarray, chunks: list[chunk.Chunk]) -> list[str]:
    files: list[str] = []
    for i in np.argsort(-scores):
        if chunks[i].path not in files:
            files.append(chunks[i].path)
            if len(files) == TOP_FILES:
                break
    return files


def variants(scores: np.ndarray, chunks: list[chunk.Chunk], low: np.ndarray) -> dict[str, list[str]]:
    """The same vector scores ranked by each rule. `low` marks the demoted chunks."""
    plain = ranked_files(scores, chunks)
    ranked = {
        "none": plain,
        # ponytail: a stable partition of the plain top files, so a doc only ranks if code runs out
        "code_first": [f for f in plain if not demoted(f)] + [f for f in plain if demoted(f)],
    }
    for p in PENALTIES:
        ranked[f"penalty_{p}"] = ranked_files(scores - p * low, chunks)
    return ranked


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    parser.add_argument("--questions", required=True)
    parser.add_argument("--model", choices=["voyage", "gemma"], required=True)
    parser.add_argument("--batch", type=int, default=8, help="Gemma texts per forward pass")
    parser.add_argument("--out", default=str(Path(__file__).parent / "results"))
    args = parser.parse_args()

    qset = tomllib.loads(Path(args.questions).read_text())
    depth = qset["hit_depth"]
    commit = subprocess.run(["git", "-C", args.repo, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    if not commit.startswith(qset["repo_commit"][:7]) and not qset["repo_commit"].startswith(commit):
        sys.exit(f"repo is at {commit}, the question set expects {qset['repo_commit']}")

    chunks = load_chunks(args.repo)
    texts = [chunk.situated_text(c) for c in chunks]
    files = {c.path for c in chunks}
    missing = [f for q in qset["q"] for f in q["expect"] if f not in files]
    if missing:
        sys.exit(f"expected files with no chunks: {missing}")
    print(f"{len(chunks)} chunks from {len(files)} files, {sum(map(len, texts)):,} characters", file=sys.stderr)

    model = Voyage() if args.model == "voyage" else Gemma(args.batch)
    cache = Path(__file__).parent / "vectors" / f"{Path(args.repo).name}-{commit}-{args.model}.npy"
    cached = cache.exists()
    if cached:
        vectors = np.load(cache)
        if len(vectors) != len(chunks):
            sys.exit(f"{cache} has {len(vectors)} vectors for {len(chunks)} chunks; delete it and embed again")
        print(f"loaded {len(vectors)} vectors from {cache}", file=sys.stderr)
    else:
        started = time.perf_counter()
        vectors, usage = model.documents(texts)
        embed_seconds = round(time.perf_counter() - started, 2)
        print(f"embedded in {embed_seconds} s", file=sys.stderr)
        cache.parent.mkdir(exist_ok=True)
        np.save(cache, vectors)

    low = np.array([demoted(c.path) for c in chunks], dtype=np.float32)
    model.query("warm up")  # untimed: the first local call pays for kernel setup
    rows = []
    by_rule: dict[str, list[int | None]] = {}
    for q in qset["q"]:
        started = time.perf_counter()
        vector = model.query(q["text"])
        query_ms = round((time.perf_counter() - started) * 1000, 1)
        ranked = variants(vectors @ vector, chunks, low)
        for rule, top in ranked.items():
            by_rule.setdefault(rule, []).append(next((n for n, f in enumerate(top, 1) if f in q["expect"]), None))
        top = ranked["none"]
        rank = next((n for n, f in enumerate(top, 1) if f in q["expect"]), None)
        rows.append({"question": q["text"], "expect": q["expect"], "top5": top[:depth], "rank": rank,
                     "hit": rank is not None and rank <= depth, "query_ms": query_ms})

    rules = {
        rule: {
            "hits": sum(r is not None and r <= depth for r in ranks),
            "mrr": round(sum(1 / r for r in ranks if r) / len(ranks), 3),
            "ranks": ranks,
        }
        for rule, ranks in by_rule.items()
    }
    ranking = Path(args.out) / f"{Path(args.repo).name}-{args.model}-ranking.json"
    ranking.write_text(json.dumps({"questions": [q["text"] for q in qset["q"]], "rules": rules}, indent=2) + "\n")
    for rule, r in rules.items():
        print(f"{rule:14} hits {r['hits']}/{len(rows)}  mrr {r['mrr']}")
    if cached:
        return  # no embed was timed, so keep the result file from the run that embedded

    hits = sum(r["hit"] for r in rows)
    result = {
        "model": model.name,
        "repo": Path(args.repo).name,
        "repo_commit": commit,
        "ran_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "machine": "Apple M1, 16 GB",
        "device": getattr(model, "device", "OpenRouter API"),
        "files": len(files),
        "chunks": len(chunks),
        "characters": sum(map(len, texts)),
        "dimensions": int(vectors.shape[1]),
        "load_seconds": getattr(model, "load_seconds", 0),
        "embed_seconds": embed_seconds,
        "chunks_per_second": round(len(chunks) / embed_seconds, 1),
        **usage,
        "peak_rss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**20),  # bytes on macOS
        "hit_depth": depth,
        "hits": hits,
        "questions": len(rows),
        "mrr": round(sum(1 / r["rank"] for r in rows if r["rank"]) / len(rows), 3),
        "query_ms_median": statistics.median(r["query_ms"] for r in rows),
        "rows": rows,
    }
    out = Path(args.out) / f"{result['repo']}-{args.model}.json"
    out.write_text(json.dumps(result, indent=2) + "\n")
    summary = {k: v for k, v in result.items() if k != "rows"}
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

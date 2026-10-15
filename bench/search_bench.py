"""Score the real hybrid search (keyword plus vector, fused) on a question set, plain and code first.

Needs an index built by `codegrasp index` on the repo, and OPENROUTER_API_KEY for the question vectors.

    uv run python bench/search_bench.py --repo PATH --questions bench/questions/X.toml
"""

import argparse
import functools
import json
import tomllib
from pathlib import Path

from codegrasp import search

LIMIT = search.MAX_LIMIT  # rank files over the full list; `in_default` checks the 8 an agent sees


def file_rank(hits: list[dict], expect: list[str]) -> int | None:
    files = list(dict.fromkeys(hit["path"] for hit in hits))
    return next((n for n, f in enumerate(files, 1) if f in expect), None)


def run(repo: str, questions: list[dict], depth: int) -> dict:
    rows = []
    for q in questions:
        hits = search.search(repo, q["text"], LIMIT)["hits"]
        rank = file_rank(hits, q["expect"])
        rows.append({
            "question": q["text"], "rank": rank, "hit": rank is not None and rank <= depth,
            "in_default": file_rank(hits[: search.LIMIT], q["expect"]) is not None,
            "top5": list(dict.fromkeys(hit["path"] for hit in hits))[:depth],
        })
    return {
        "hits": sum(r["hit"] for r in rows),
        "in_default": sum(r["in_default"] for r in rows),
        "mrr": round(sum(1 / r["rank"] for r in rows if r["rank"]) / len(rows), 3),
        "rows": rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    parser.add_argument("--questions", required=True)
    args = parser.parse_args()
    qset = tomllib.loads(Path(args.questions).read_text())

    search._ask = functools.cache(search._ask)  # one question vector, shared by both rules
    real = search.code_first
    search.code_first = lambda fused, path: fused
    plain = run(args.repo, qset["q"], qset["hit_depth"])
    search.code_first = real
    first = run(args.repo, qset["q"], qset["hit_depth"])

    n = len(qset["q"])
    result = {"repo": Path(args.repo).name, "rules": {"plain": plain, "code_first": first}}
    out = Path(__file__).parent / "results" / f"{Path(args.questions).stem}-search.json"
    out.write_text(json.dumps(result, indent=2) + "\n")
    for rule, r in result["rules"].items():
        print(f"{rule:11} hits {r['hits']}/{n}  in default 8: {r['in_default']}/{n}  mrr {r['mrr']}")
    for a, b in zip(plain["rows"], first["rows"]):
        print(f"  {a['rank']} -> {b['rank']}  {a['question'][:70]}")


if __name__ == "__main__":
    main()

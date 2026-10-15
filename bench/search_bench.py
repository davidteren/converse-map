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


WEIGHTS = (0.95, 0.9, 0.85, 0.8, 0.7)  # share of the fused score a Markdown or test chunk keeps


def weighted_fuse(weight: float):
    """search.fuse with each Markdown or test chunk's reciprocal rank scaled by `weight`."""
    def fuse(ranked, place):
        scores, found = {}, {}
        for lens, ids in ranked.items():
            for rank, chunk_id in enumerate(ids, 1):
                share = weight if search.secondary(place(chunk_id)[0]) else 1.0
                scores[chunk_id] = scores.get(chunk_id, 0.0) + share / (search.FUSION_K + rank)
                found.setdefault(chunk_id, []).append(lens)
        order = sorted(scores, key=lambda chunk_id: (-scores[chunk_id], place(chunk_id)))
        return [(chunk_id, found[chunk_id]) for chunk_id in order]
    return fuse


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    parser.add_argument("--questions", required=True)
    args = parser.parse_args()
    qset = tomllib.loads(Path(args.questions).read_text())

    search._ask = functools.cache(search._ask)  # one question vector, shared by every rule
    real_first, real_fuse = search.code_first, search.fuse
    rules = {}
    search.code_first = lambda fused, path: fused
    rules["plain"] = run(args.repo, qset["q"], qset["hit_depth"])
    for weight in WEIGHTS:
        search.fuse = weighted_fuse(weight)
        rules[f"weight_{weight}"] = run(args.repo, qset["q"], qset["hit_depth"])
    search.fuse, search.code_first = real_fuse, real_first
    rules["code_first"] = run(args.repo, qset["q"], qset["hit_depth"])
    plain, first = rules["plain"], rules["code_first"]

    n = len(qset["q"])
    result = {"repo": Path(args.repo).name, "rules": rules}
    out = Path(__file__).parent / "results" / f"{Path(args.questions).stem}-search.json"
    out.write_text(json.dumps(result, indent=2) + "\n")
    for rule, r in result["rules"].items():
        print(f"{rule:12} hits {r['hits']}/{n}  in default 8: {r['in_default']}/{n}  mrr {r['mrr']}")
    for i, q in enumerate(qset["q"]):
        print("  " + " ".join(f"{str(r['rows'][i]['rank']):>4}" for r in rules.values()), " ", q["text"][:60])


if __name__ == "__main__":
    main()

"""Collect every bench result into bench/results/scoreboard.csv: one row per method and question set.

    python3 bench/scoreboard.py

Reads the JSON files that embed_bench.py, search_bench.py, and the Augment runs wrote. A file
that is not there yet is skipped, so the board grows as tests finish.
"""

import csv
import json
import tomllib
from pathlib import Path

HERE = Path(__file__).parent
RESULTS = HERE / "results"
SETS = {  # question set: (repo, what the right answer is)
    "code_grasp": ("CodeGrasp", "code"),
    "code_grasp_docs": ("CodeGrasp", "docs"),
    "miela": ("Miela", "code"),
    "miela_docs": ("Miela", "docs"),
}
MODEL = {"voyage": "Voyage code 4", "gemma": "EmbeddingGemma 2"}
RULE = {
    "none": "plain", "plain": "plain", "code_first": "code first",
    **{f"penalty_{p}": f"score penalty {p}" for p in ("0.02", "0.05", "0.1")},
    **{f"weight_{w}": f"soft weight {w}" for w in ("0.95", "0.9", "0.85", "0.8", "0.7")},
}
VERDICT = {  # what we decided, in plain words; blank means no decision yet
    ("search", "plain"): "Baseline: CodeGrasp today",
    ("search", "soft weight 0.95"): "Best so far: code answers rise, docs unchanged",
    ("search", "code first"): "Rejected: doc questions collapse",
    ("vector", "EmbeddingGemma 2"): "Not now: about 60 times slower to index on this Mac, needs Torch",
    ("augment", ""): "Reference: the tool to beat (F-21)",
}
COLUMNS = ["method", "family", "engine", "rule", "question_set", "repo", "answer_kind", "hits", "questions",
           "hit_rate", "mrr", "embed_seconds", "cost_usd", "query_ms", "verdict", "source"]


def score(ranks: list[int | None], depth: int = 5) -> tuple[int, float]:
    hits = sum(r is not None and r <= depth for r in ranks)
    return hits, round(sum(1 / r for r in ranks if r) / len(ranks), 3)


def row(family, engine, rule, qset, ranks, source, **extra):
    repo, kind = SETS[qset]
    hits, mrr = score(ranks)
    name = {"vector": f"Vector only, {engine}, {rule}", "search": f"CodeGrasp search, {rule}",
            "augment": "Augment context engine"}[family]
    verdict = VERDICT.get((family, rule)) or VERDICT.get((family, engine)) or VERDICT.get((family, ""), "")
    return {"method": name, "family": family, "engine": engine, "rule": rule, "question_set": qset, "repo": repo,
            "answer_kind": kind, "hits": hits, "questions": len(ranks), "hit_rate": round(hits / len(ranks), 3),
            "mrr": mrr, "verdict": verdict, "source": f"bench/results/{source}", **extra}


def main() -> None:
    rows = []
    for qset in SETS:
        for model, engine in MODEL.items():  # the vector lens alone, from embed_bench.py
            ranking, run = RESULTS / f"{qset}-{model}-ranking.json", RESULTS / f"{qset}-{model}.json"
            if not ranking.exists():
                continue
            timing = json.loads(run.read_text()) if run.exists() else {}
            for rule, r in json.loads(ranking.read_text())["rules"].items():
                rows.append(row("vector", engine, RULE[rule], qset, r["ranks"], ranking.name,
                                embed_seconds=timing.get("embed_seconds", ""), cost_usd=timing.get("cost_usd", ""),
                                query_ms=timing.get("query_ms_median", "")))
        search = RESULTS / f"{qset}-search.json"  # the real fused search, from search_bench.py
        if search.exists():
            for rule, r in json.loads(search.read_text())["rules"].items():
                rows.append(row("search", MODEL["voyage"], RULE[rule], qset, [x["rank"] for x in r["rows"]], search.name))
        augment = RESULTS / f"augment-{qset}.json"
        if augment.exists():
            expect = [q["expect"] for q in tomllib.loads((HERE / "questions" / f"{qset}.toml").read_text())["q"]]
            found = [r["files"] for r in json.loads(augment.read_text())["rows"]]
            ranks = [next((n for n, f in enumerate(files, 1) if f in want), None) for files, want in zip(found, expect)]
            rows.append(row("augment", "Augment", "", qset, ranks, augment.name))
    with open(RESULTS / "scoreboard.csv", "w", newline="") as out:
        writer = csv.DictWriter(out, COLUMNS, restval="")
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} rows in {RESULTS / 'scoreboard.csv'}")


if __name__ == "__main__":
    main()

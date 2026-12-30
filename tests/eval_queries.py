"""Score search quality against docs/samples.

    python -m ctxsearch.cli ingest
    python tests/eval_queries.py            # uses CTX_BACKEND / CTX_EMBED_MODEL

Each query names the file that should come back. "paraphrase" queries share
almost no words with the answer, so they only pass with a real semantic model
(they are expected to fail with CTX_EMBED_MODEL=hash).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ctxsearch.engine import Engine  # noqa: E402

CASES = [
    # (query, expected file, kind)
    ("payment schedule for project Atlas", "atlas_contract.md", "keyword"),
    ("when do we get paid and how many days does the client have", "atlas_contract.md", "paraphrase"),
    ("how much notice to cancel the contract", "atlas_contract.md", "paraphrase"),
    ("how many vacation days do I get", "leave_policy.md", "keyword"),
    ("time off after having a baby", "leave_policy.md", "paraphrase"),
    ("why did checkout go down", "db_outage_postmortem.md", "keyword"),
    ("too many workers exhausted the database connections", "db_outage_postmortem.md", "paraphrase"),
    ("where do I park at the new office", "office_move.txt", "keyword"),
    ("which building are we moving to", "office_move.txt", "paraphrase"),
    ("how do I connect to internal tools from home", "laptop_onboarding.txt", "keyword"),
    ("first day computer setup", "laptop_onboarding.txt", "paraphrase"),
    ("dependence on a single big customer", "quarterly_review.md", "paraphrase"),
    ("what are the goals for next quarter", "quarterly_review.md", "keyword"),
]


def main(k: int = 3) -> int:
    engine = Engine()
    print(f"backend={engine.s.backend} model={engine.s.embed_model}\n")
    top1 = topk = 0
    for query, expected, kind in CASES:
        paths = [Path(h["path"]).name for h in engine.search(query, k)]
        hit1 = bool(paths) and paths[0] == expected
        hitk = expected in paths
        top1 += hit1
        topk += hitk
        mark = "PASS" if hit1 else ("top-%d" % k if hitk else "FAIL")
        print(f"{mark:6} [{kind:10}] {query!r}\n       expected {expected}, got {paths}")
    n = len(CASES)
    print(f"\nhit@1 {top1}/{n}   hit@{k} {topk}/{n}")
    return 0 if topk == n else 1


if __name__ == "__main__":
    sys.exit(main())

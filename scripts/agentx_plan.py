"""Fix the subset, the dev/held-out split and the 4 cache sizes BEFORE any server run.

Rules (written before looking at any hit rate):
- Subset: the first N trace ids in sorted order (N=100, the largest whose "almost all fits" pool
  stays within the 8 GB GPU share for a 0.5B model; see results/agentx_plan.json).
- Split: held-out when the first hex digit of SHA-256(trace id) is 8-f, else development.
- Sizes (tokens = scaled blocks): smallest = 1.1 x the longest request, rounded up to 1,024
  ("almost nothing fits"); largest = unique tokens of the bigger group, rounded up to 1,024
  ("almost all fits"); two sizes in between, evenly spaced on a log scale.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from agentx import DATA_REVISION, DATA_SHA256, is_heldout, load  # noqa: E402

N = 100


def up(x, m=1024):
    return int(math.ceil(x / m) * m)


def main(path):
    traces = load(Path(path))[:N]
    groups = {"dev": [t["id"] for t in traces if not is_heldout(t["id"])],
              "heldout": [t["id"] for t in traces if is_heldout(t["id"])]}
    stats = {}
    for g, ids in groups.items():
        sub = [t for t in traces if t["id"] in set(ids)]
        stats[g] = dict(traces=len(sub), requests=sum(len(t["requests"]) for t in sub),
                        prompt_tokens=sum(len(b) for t in sub for _, _, b in t["requests"]),
                        unique_tokens=sum(len({h for _, _, b in t["requests"] for h in b}) for t in sub),
                        longest_request=max(len(b) for t in sub for _, _, b in t["requests"]))
    lo = up(1.1 * max(s["longest_request"] for s in stats.values()))
    hi = up(max(s["unique_tokens"] for s in stats.values()))
    mid = [up(lo * (hi / lo) ** (k / 3)) for k in (1, 2)]
    plan = dict(
        dataset="semianalysisai/cc-traces-weka-042026", revision=DATA_REVISION, file="traces.jsonl",
        sha256=DATA_SHA256, subset_rule=f"first {N} trace ids in sorted order (of 739)",
        split_rule="held-out if sha256(trace id) first hex digit in 8-f",
        scaling="one 64-token block = one token id; ids from splitmix64(trace number, block hash)",
        order_rule="all traces start at t=0; one request at a time ordered by (time, trace, position)",
        sizes_tokens=[lo, *mid, hi], groups=groups, group_stats=stats,
        model="Qwen/Qwen2.5-0.5B-Instruct", model_revision="7ae557604adf67be50417f59c2c2f167def9a775",
        sglang="1.0.1", mem_fraction_static=0.4, chunked_prefill_size=4096, context_length=16384,
        server_repeats=3, policy="lru", page_size=1, max_new_tokens=1,
        decision="held-out: mean |real - sim| over 4 sizes <= 2 pp and every size <= 5 pp",
    )
    Path("results/agentx_plan.json").write_text(json.dumps(plan, indent=1) + "\n")
    print(json.dumps({k: plan[k] for k in ("sizes_tokens", "group_stats")}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])

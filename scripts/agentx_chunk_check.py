"""Extra check declared in results/agentx_freeze.json: is the chunk rule general, or tuned to 4,096?

One held-out server run at the smallest size with --chunked-prefill-size 2048. The frozen simulator
is run with chunk=2048 (nothing else changed) and, as a contrast, with the old chunk=4096.

  python scripts/agentx_chunk_check.py --traces FILE --runs RUN_DIR
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from agentx import load, replay, schedule  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--traces", required=True)
    ap.add_argument("--runs", required=True)
    args = ap.parse_args()
    plan = json.loads(Path("results/agentx_plan.json").read_text())
    run = json.loads((Path(args.runs) / "heldout_s0_r0_chunk2048.json").read_text())
    ids = set(plan["groups"]["heldout"])
    rows = schedule([t for t in load(Path(args.traces)) if t["id"] in ids])
    if run["prompt"] != [len(r["blocks"]) for r in rows]:
        raise RuntimeError("run does not match the request order")
    out = dict(group="heldout", server_pool_tokens=run["server_max_total_tokens"],
               chunked_prefill_size=run["chunked_prefill_size"], real_hit_rate=run["hit_rate"],
               replay_seconds=run["replay_s"], gpu=run.get("gpu"), sims={})
    for chunk in (2048, 4096):
        sim = replay(rows, run["server_max_total_tokens"], chunk=chunk)
        hr = sum(sim) / sum(run["prompt"])
        out["sims"][f"sglang_like_chunk{chunk}"] = dict(
            hit_rate=hr, error_pp=100 * (hr - run["hit_rate"]),
            requests_exact=sum(a == b for a, b in zip(sim, run["cached"])) / len(rows))
    Path("results/agentx_chunk2048.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()

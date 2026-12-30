"""Compare real SGLang cached tokens with three simulators on the same AgentX request order.

  python scripts/agentx_compare.py --traces FILE --runs RUN_DIR --groups dev [heldout] [--write]

Simulators (all LRU, same cache size in tokens as the server reported):
- sglang_like : radix tree, evict whole least-recently-used leaf nodes, last prompt token never hits.
- token_lru   : same tree, but trims only as many tokens as needed (finer than SGLang).
- naive       : token_lru without the trace namespace (local block hashes collide across traces)
                and without the last-token rule. The deliberately bad baseline.
Hit rate = sum(cached tokens) / sum(prompt tokens) over all requests of the group.
"""
import argparse
import json
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from agentx import load, replay, schedule  # noqa: E402

CHUNK = 4096  # the server's --chunked-prefill-size
SIMS = {"sglang_like": dict(whole_node=True, keep_last=True, namespace=True, chunk=CHUNK),
        "sglang_like_nochunk": dict(whole_node=True, keep_last=True, namespace=True),
        "token_lru": dict(whole_node=False, keep_last=True, namespace=True),
        "naive": dict(whole_node=False, keep_last=False, namespace=False)}


def per_trace(rows, cached):
    acc = {}
    for r, c in zip(rows, cached):
        a = acc.setdefault(r["trace"], [0, 0])
        a[0] += c
        a[1] += len(r["blocks"])
    return {t: a[0] / a[1] for t, a in sorted(acc.items())}


def analyse(group, rows, plan, runs):
    """One row per planned size. Each server run is compared with the simulators run at that
    run's own pool size (SGLang may give a smaller pool than requested when GPU memory is short)."""
    out = []
    cache = {}
    for s, size in enumerate(plan["sizes_tokens"]):
        reps = [json.loads(p.read_text()) for p in sorted(runs.glob(f"{group}_s{s}_r[0-9].json"))]
        if not reps:
            continue
        prompt = reps[0]["prompt"]
        if any(r["prompt"] != [len(x["blocks"]) for x in rows] for r in reps):
            raise RuntimeError("run does not match the request order")
        caps = [r["server_max_total_tokens"] for r in reps]
        real = [r["hit_rate"] for r in reps]
        real_mean = statistics.mean(real)
        same = sum(all(rep["cached"][i] == reps[0]["cached"][i] for rep in reps) for i in range(len(rows)))
        row = dict(size_index=s, size_tokens_requested=size, server_pool_tokens=caps, repeats=len(reps),
                   real_hit_rate=real, real_mean=real_mean, real_spread_pp=100 * (max(real) - min(real)),
                   requests_identical_across_repeats=same / len(rows),
                   replay_seconds=[r["replay_s"] for r in reps], startup_seconds=[r["startup_s"] for r in reps],
                   server_gpu_mib=[r.get("server_gpu_mib") for r in reps], gpu=reps[0].get("gpu"), sims={})
        real_trace_reps = [per_trace(rows, rep["cached"]) for rep in reps]
        row["real_per_trace_mean"] = {t: statistics.mean(x[t] for x in real_trace_reps) for t in real_trace_reps[0]}
        for name, kw in SIMS.items():
            t0 = time.time()
            per_rep = []
            for rep, cap in zip(reps, caps):
                if (name, cap) not in cache:
                    cache[name, cap] = replay(rows, cap, **kw)
                sim = cache[name, cap]
                first = next((i for i, (a, b) in enumerate(zip(sim, rep["cached"])) if a != b), None)
                per_rep.append(dict(
                    pool=cap, hit_rate=sum(sim) / sum(prompt), real=rep["hit_rate"],
                    error_pp=100 * (sum(sim) / sum(prompt) - rep["hit_rate"]),
                    requests_exact=sum(a == b for a, b in zip(sim, rep["cached"])) / len(rows),
                    first_mismatch=None if first is None else dict(
                        request_index=first, trace_position=rows[first]["pos"], prompt=prompt[first],
                        sim_cached=sim[first], real_cached=rep["cached"][first]),
                    per_trace=per_trace(rows, sim)))
            hr = statistics.mean(r["hit_rate"] for r in per_rep)
            traces_ = per_rep[0]["per_trace"]
            row["sims"][name] = dict(
                hit_rate=hr, error_pp=100 * (hr - real_mean), abs_error_pp=100 * abs(hr - real_mean),
                requests_exact=statistics.mean(r["requests_exact"] for r in per_rep),
                per_repeat=[{k: v for k, v in r.items() if k != "per_trace"} for r in per_rep],
                per_trace={t: statistics.mean(r["per_trace"][t] for r in per_rep) for t in traces_},
                seconds=round(time.time() - t0, 1))
        out.append(row)
        print(group, s, caps, "real", [round(100 * x, 3) for x in real],
              {k: round(v["error_pp"], 3) for k, v in row["sims"].items()},
              {k: round(v["requests_exact"], 4) for k, v in row["sims"].items()}, flush=True)
    summary = {}
    for name in SIMS:
        errs = [r["sims"][name]["abs_error_pp"] for r in out]
        if errs:
            summary[name] = dict(mae_pp=statistics.mean(errs), max_pp=max(errs),
                                 passes=len(errs) == 4 and statistics.mean(errs) <= 2 and max(errs) <= 5)
    return dict(sizes=out, summary=summary)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--traces", required=True)
    ap.add_argument("--runs", required=True)
    ap.add_argument("--groups", nargs="+", default=["dev"])
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    plan = json.loads(Path("results/agentx_plan.json").read_text())
    traces = load(Path(args.traces))
    result = {k: plan[k] for k in ("dataset", "revision", "sha256", "subset_rule", "split_rule", "scaling",
                                    "order_rule", "sizes_tokens", "model", "model_revision", "sglang",
                                    "policy", "page_size", "max_new_tokens", "decision", "group_stats")}
    result["simulators"] = {k: v for k, v in SIMS.items()}
    result["metric"] = "token hit rate = sum(cached_tokens) / sum(prompt_tokens); errors in percentage points"
    for g in args.groups:
        ids = set(plan["groups"][g])
        rows = schedule([t for t in traces if t["id"] in ids])
        result[g] = analyse(g, rows, plan, Path(args.runs))
        print(g, json.dumps(result[g]["summary"]))
    if args.write:
        Path("results/agentx.json").write_text(json.dumps(result, indent=1) + "\n")


if __name__ == "__main__":
    main()

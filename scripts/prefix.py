"""Small deterministic prefix cache replay. All costs in blocks."""
import argparse
import json
import random
from collections import Counter, OrderedDict
from pathlib import Path


def generate(seed, active, steps=2000):
    rng = random.Random(seed)
    trace = []
    sessions = {}
    for i in range(steps):
        tenant = rng.randrange(4)
        user = rng.randrange(active) if rng.random()<.75 else active+i
        key = (tenant,user)
        tokens = sessions.setdefault(key, ["header", f"topic{user%4}", f"user{user}"])
        tokens.extend([f"{i}.{j}" for j in range(rng.randint(1,6))])
        trace.append((tenant,tuple(tokens)))
    return trace


def replay(trace, budget, policy):
    if budget <= 0 or policy not in ("lru","twice","partition"):
        raise ValueError("invalid configuration")
    pools = [OrderedDict() for _ in range(4 if policy=="partition" else 1)]
    counts = Counter()
    hits = total = 0
    costs = [[] for _ in range(4)]
    for tenant, blocks in trace:
        if tenant not in range(4) or not blocks:
            raise ValueError("invalid request")
        pool = pools[tenant % len(pools)]
        limit = budget // len(pools)
        prefix = [(tenant,blocks[:i+1]) for i in range(len(blocks))]
        reused = 0
        for key in prefix:
            if key not in pool:
                break
            pool.move_to_end(key)
            reused += 1
        hits += reused
        total += len(blocks)
        costs[tenant].append(len(blocks)-reused)
        for key in prefix:
            counts[key] += 1
            if policy == "twice" and counts[key] < 2:
                break
            if len(key[1]) > limit:
                break
            pool[key] = True
            pool.move_to_end(key)
            if len(pool)>limit:
                pool.popitem(last=False)
    if not total:
        raise ValueError("empty trace")
    return dict(hit=hits/total, worst_p95=max(sorted(c)[(95*len(c)-1)//100] for c in costs if c))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--steps", type=int, default=2000)
    args = parser.parse_args()
    result = []
    for active in (8,64):
        for seed in range(10):
            trace = generate(seed, active, args.steps)
            for capacity in (128,512):
                row = {mode:replay(trace, capacity, mode) for mode in ("lru","twice","partition")}
                result.append(dict(active=active,seed=seed,capacity=capacity,**row))
    Path("results/replay.json").write_text(json.dumps(result,indent=2)+"\n")

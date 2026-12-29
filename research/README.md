# Session-aware inference

**Can reuse-aware eviction reduce response latency?**

Proposed follow-up. Execution is pending. [Existing project](../README.md) · [Ideas and prior decisions](../docs/ideas-log.md) · [Learning notes](../NOTES.md)

## Reading and reproduction

Prefix blocks depend on preceding tokens. Reusing an unrelated block would make a simulated hit rate meaningless. This is a provisional contest problem. [Read the reference](https://docs.vllm.ai/en/stable/design/prefix_caching/)

Start with [the existing project entry point](../scripts/demo.py). Match its split, preprocessing, scorer and compute budget before changing one factor. Record the upstream revision, dataset version, reported value, reproduced value and difference. If the population or metric differs, report the two estimates separately.

## Comparison

| Choice | Proposed design |
| --- | --- |
| Reference | least recently used eviction |
| Candidate | expected saved prefill per byte |
| Outcome | p95 time to first token in ms (lower is better) |
| Independent unit | independent workload trace |
| Development grid | reuse horizon in seconds · 10, 60, 300 |

Fit on earlier traces and replay complete unseen sessions. Reject traces with cross-tenant reuse or lower achieved throughput.

**Source fields.** trace, session, model revision, prefix identity, bytes, arrival and first token time. Keep raw data in its authorised environment. Export only paired aggregate scores. Check missingness, duplicate IDs, group sizes, outliers, failed runs and split overlap before fitting. Keep the same cases across settings.

## Interview questions

**How is the endpoint calculated?** Sort first-token latencies and take the nearest-rank 95th percentile per trace. Compare at the same arrival rate and memory cap.

**What could produce a misleading win?** Cache hits differ in prefill work saved. Check latency directly on the same engine before drawing a serving conclusion.

**Why compare in pairs?** For matched scores A and B, Var(B − A) = Var(A) + Var(B) − 2 Cov(A,B). Shared difficulty can reduce the variance of the difference. Equal group weights answer a different question from pooling all cases.

## Next decision

Check the original study criteria first. Freeze the setting on development scores. Inspect the held-out effect, its interval and the failure cases before accepting a change. Treat this replay as exploratory wherever the project specifies a different scorer, weighting or multiple-testing rule.

[Remote workflow](REMOTE.md) · [Machine-readable grid](study.json) · [Paper draft](manuscript.md)

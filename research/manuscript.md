# Session-aware inference — working manuscript

## Abstract

Prefix blocks depend on preceding tokens. Reusing an unrelated block would make a simulated hit rate meaningless. This is a provisional contest problem. We propose a paired study of expected saved prefill per byte against least recently used eviction. The primary question is whether the change improves p95 time to first token in ms on unseen groups.

## Methods

Fit on earlier traces and replay complete unseen sessions. Reject traces with cross-tenant reuse or lower achieved throughput. The proposed search varies reuse horizon in seconds over 10, 60, 300. We select the best mean development gain, resolving ties by the listed order. Each independent workload trace contributes equally to the exploratory estimate.

Sort first-token latencies and take the nearest-rank 95th percentile per trace. Compare at the same arrival rate and memory cap.

## Planned results

| Comparison | Independent groups | Reference | Candidate | Signed gain | Interval |
| --- | --- | --- | --- | --- | --- |
| p95 time to first token in ms | pending | pending | pending | pending | pending |

Figure 1 will show the held-out paired gain with a zero reference line. Report the study-specific checks alongside the [replay report](REMOTE.md). Keep synthetic controls separate from measured evidence.

## Limitations

Cache hits differ in prefill work saved. Check latency directly on the same engine before drawing a serving conclusion. The development search adds selection uncertainty. The group bootstrap conditions on the already selected setting. Report how many groups were available and whether confirmation used genuinely fresh data.

## Reference

[vLLM prefix caching](https://docs.vllm.ai/en/stable/design/prefix_caching/)

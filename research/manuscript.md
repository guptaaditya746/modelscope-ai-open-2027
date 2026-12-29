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

## Controlled tenant replay

Ten synthetic traces per condition replay the same 2,000 requests under LRU, second-use admission and equal partitions. Block hit rates follow in that order. 8 active slots and 128 blocks gave 4.01%, 5.18%, 4.81%. 8 active slots and 512 blocks gave 16.07%, 16.06%, 14.37%. 64 active slots and 128 blocks gave 11.81%, 15.48%, 11.95%. 64 active slots and 512 blocks gave 22.25%, 21.02%, 21.89%.

Bound the admission dictionary and test a fixed host-memory budget. Validate latency on a separate recorded trace.

## Second-use admission with fixed history

**Keep LRU as the default.** The bounded second-use rule improved token reuse by +2.742, +1.718, +1.214 percentage points on the full tool-agent trace at 128, 512 and 2,048 blocks respectively. After removing 10,938 requests with the same timestamp and input and output lengths as conversation requests, the changes were **+0.038, -0.105, -0.245 points**. The rule passed four of six required comparisons.

The [Mooncake release](https://github.com/kvcache-ai/Mooncake/tree/main/FAST25-release) contains anonymized prefix identifiers. We used one trace for development. It selected a 300-second reuse horizon. We left this choice fixed for the tool-agent trace, its overlap-excluded subset and the synthetic input. With 2,048 slots on the filtered trace, LRU reused 89.367% of input tokens and the filter reused 89.122%. The losses recurred across all ten block-ID permutations at both larger filtered capacities.

The two files share request signatures. Matching lengths and arrival times can identify overlap but cannot establish a shared tenant or session. Removing matches changes the distribution of requests. This diagnostic tests dependence on the workload. It cannot isolate the effect of overlap from the change in prompt mix. At 2,048 slots even the sign of the unfiltered effect changed in a collision check. The second-use rule should remain experimental.

The simulation credits contiguous, complete 512-token prefixes on serialized requests. The bounded metadata is the 64 KiB admission table payload. Offline canonicalization, the resident LRU, runtime object overhead and the traces themselves are outside that count. Reuse measures potential prefill savings. A service-level comparison would require real model execution, in-flight visibility and queueing.

[Capacity table](../results/recorded.md) · [Protocol](../docs/recorded.md) · [Policy rows](../results/recorded.json) · [Collision checks](../results/diagnostic.json)

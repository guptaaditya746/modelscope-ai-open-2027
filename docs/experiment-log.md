# Experiment Log

## Controlled tenant replay

Ten synthetic traces per condition replay the same 2,000 requests under LRU, second-use admission and equal partitions. Block hit rates follow in that order. 8 active slots and 128 blocks gave 4.01%, 5.18%, 4.81%. 8 active slots and 512 blocks gave 16.07%, 16.06%, 14.37%. 64 active slots and 128 blocks gave 11.81%, 15.48%, 11.95%. 64 active slots and 512 blocks gave 22.25%, 21.02%, 21.89%.

Run `python scripts/test_prefix.py` and `python scripts/prefix.py` with the standard library. Seeds 0–9 generate four tenants, a 75% recurring-slot draw and unique suffixes. A hit requires the entire tenant-specific prefix. The tail diagnostic takes the largest tenant p95 of recomputed blocks. This assumes equal block costs. The second-use dictionary consumes uncharged host memory. No server timings were collected. The [contest page](https://www.modelscope.cn/events/455) requires a protocol check before mapping to a score.

## Allocation closeout

The research step closed when the five-hour Codex allowance reached the reserved 5%. Slurm still had time available. One existing allocation served all eight studies. The work stopped before additional training.

## Second-use admission with fixed history

Replayed three input files pinned by commit and SHA-256. One serial worker used the existing allocation and node-local storage. Conversation selected 300 seconds. The horizon stayed fixed on transfer. The 64 KiB policy used 4,096 key and timestamp pairs. The smaller ablation used 256 pairs. Scoring began after floor(N/5) warm requests.

**Keep LRU as the default.** The bounded second-use rule improved token reuse by +2.742, +1.718, +1.214 percentage points on the full tool-agent trace at 128, 512 and 2,048 blocks respectively. After removing 10,938 requests with the same timestamp and input and output lengths as conversation requests, the changes were **+0.038, -0.105, -0.245 points**. The rule passed four of six required comparisons.

The first development attempt stopped at the missing-parent invariant. Both implementations now evict the deepest child first on equal request times. The independent audit first stopped on integer versus JSON string tenant keys, then on tuple versus packed resident IDs in the checker. After normalizing both representations, it matched all 4,800 reference transitions and rechecked the stored contrasts. No measured contrast from a failed run entered the final study.

[Capacity table](../results/recorded.md) · [Protocol](../docs/recorded.md) · [Policy rows](../results/recorded.json) · [Collision checks](../results/diagnostic.json)

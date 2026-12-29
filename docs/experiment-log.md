# Experiment Log

## Controlled tenant replay

Ten synthetic traces per condition replay the same 2,000 requests under LRU, second-use admission and equal partitions. Block hit rates follow in that order. 8 active slots and 128 blocks gave 4.01%, 5.18%, 4.81%. 8 active slots and 512 blocks gave 16.07%, 16.06%, 14.37%. 64 active slots and 128 blocks gave 11.81%, 15.48%, 11.95%. 64 active slots and 512 blocks gave 22.25%, 21.02%, 21.89%.

Run `python scripts/test_prefix.py` and `python scripts/prefix.py` with the standard library. Seeds 0–9 generate four tenants, a 75% recurring-slot draw and unique suffixes. A hit requires the entire tenant-specific prefix. The tail diagnostic takes the largest tenant p95 of recomputed blocks. This assumes equal block costs. The second-use dictionary consumes uncharged host memory. No server timings were collected. The [contest page](https://www.modelscope.cn/events/455) requires a protocol check before mapping to a score.

## Allocation closeout

The research step closed when the five-hour Codex allowance reached the reserved 5%. Slurm still had time available. One existing allocation served all eight studies. The work stopped before additional training.

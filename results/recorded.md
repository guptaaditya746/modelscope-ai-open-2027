# Second-use admission on recorded requests

The 300-second filter passed 4/6 required contrasts. Keep LRU as the default. Positive deltas mean more prompt tokens reused.

![Changes by workload and capacity](../docs/figures/recorded.svg)

## Decision table

| Workload | Block slots | Warm / scored | LRU | Filter | Change (pp) | Saved tokens vs LRU | p95 missed tokens, LRU → filter | Positive groups / 10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Conversation | 128 | 2,406 / 9,625 | 4.411% | 5.049% | +0.638 | +713,216 | 37,218 → 37,094 | 10 |
| Conversation | 512 | 2,406 / 9,625 | 4.447% | 6.533% | +2.086 | +2,330,624 | 37,218 → 36,939 | 10 |
| Conversation | 2,048 | 2,406 / 9,625 | 5.885% | 7.439% | +1.554 | +1,736,192 | 36,939 → 36,586 | 10 |
| Tool-agent | 128 | 4,721 / 18,887 | 33.335% | 36.076% | +2.742 | +4,358,144 | 24,790 → 24,759 | 10 |
| Tool-agent | 512 | 4,721 / 18,887 | 35.630% | 37.348% | +1.718 | +2,731,008 | 24,787 → 24,387 | 10 |
| Tool-agent | 2,048 | 4,721 / 18,887 | 36.770% | 37.984% | +1.214 | +1,929,216 | 24,612 → 24,229 | 10 |
| Overlap removed | 128 | 2,534 / 10,136 | 89.081% | 89.119% | +0.038 | +22,528 | 1,610 → 1,597 | 8 |
| Overlap removed | 512 | 2,534 / 10,136 | 89.228% | 89.122% | -0.105 | -61,952 | 1,592 → 1,597 | 1 |
| Overlap removed | 2,048 | 2,534 / 10,136 | 89.367% | 89.122% | -0.245 | -144,384 | 1,563 → 1,597 | 0 |
| Synthetic | 128 | 798 / 3,195 | 1.094% | 1.660% | +0.566 | +293,376 | 49,919 → 49,764 | 7 |
| Synthetic | 512 | 798 / 3,195 | 5.567% | 6.371% | +0.804 | +416,768 | 49,013 → 49,013 | 8 |
| Synthetic | 2,048 | 798 / 3,195 | 17.834% | 15.178% | -2.656 | -1,376,256 | 45,006 → 45,930 | 2 |

The denominator is the sum of input lengths. Each prefix hit credits 512 tokens. Groups are consecutive request deciles after warm-up, sharing the same evolving state. They show temporal variation within a trace. The p95 is over requests and uses residual prompt tokens.

The two recorded files share 10,938 arrival/input/output triples with multiplicity. The filter excluded 10,938 tool-agent rows matching any development signature. The remaining requests have a very different LRU hit rate. The change in mix prevents treating the gap between panels as a causal estimate of overlap.

## Development and memory

Mean development changes at 64 KiB, equally weighted across capacities: 10 s (-0.150 pp), 60 s (+1.208 pp), 300 s (+1.426 pp).

| Workload | Capacity | 4 KiB | 64 KiB | 64 KiB collisions |
|---|---:|---:|---:|---:|
| Conversation | 128 | +0.023 | +0.638 | 232,610 |
| Conversation | 512 | -0.013 | +2.086 | 244,325 |
| Conversation | 2048 | -1.451 | +1.554 | 244,325 |
| Tool-agent | 128 | +2.325 | +2.742 | 216,888 |
| Tool-agent | 512 | +0.030 | +1.718 | 226,617 |
| Tool-agent | 2048 | -1.110 | +1.214 | 226,617 |
| Overlap removed | 128 | -0.019 | +0.038 | 6,855 |
| Overlap removed | 512 | -0.166 | -0.105 | 6,855 |
| Overlap removed | 2048 | -0.306 | -0.245 | 6,855 |
| Synthetic | 128 | -0.196 | +0.566 | 84,209 |
| Synthetic | 512 | -4.655 | +0.804 | 86,804 |
| Synthetic | 2048 | -16.923 | -2.656 | 86,804 |

## Post-hoc checks

History collisions depend on block identifiers. Ten deterministic relabelings preserve prefix equality and request order. The range is a stress test. The 24-hour column keeps the same table and removes expiry within the recorded time range.

| Workload | Capacity | Relabeled range (pp) | 24 h (pp) |
|---|---:|---:|---:|
| Tool-agent | 128 | +2.754 to +2.828 | +2.742 |
| Tool-agent | 512 | +0.929 to +1.164 | +1.718 |
| Tool-agent | 2048 | -0.185 to +0.076 | +1.214 |
| Overlap removed | 128 | +0.016 to +0.038 | +0.043 |
| Overlap removed | 512 | -0.127 to -0.105 | -0.101 |
| Overlap removed | 2048 | -0.267 to -0.245 | -0.240 |

An independent implementation selected the oldest eligible leaf explicitly. It agreed on hits and resident identities in 4,800 request checks across three capacities with and without admission filtering.

## Tenant stress test

Four synthetic tenants use disjoint namespaces, a shared cache and simulated interarrival times of 100 ms. Ten paired seeds per setting. The worst tenant is the one with the largest absolute count of missed tokens within a run. The previously published second-use simulator averages over its entire trace with different eviction and no history limit, so its score stays out of these contrasts.

| Active slots | Capacity | Mean change (pp) | Paired seed range (pp) | Worst-tenant misses decreased |
|---:|---:|---:|---:|---:|
| 8 | 128 | +1.199 | -0.132 to +2.413 | 8/10 |
| 8 | 512 | +1.660 | -0.731 to +3.393 | 8/10 |
| 64 | 128 | +3.652 | +2.993 to +4.145 | 10/10 |
| 64 | 512 | +1.470 | +0.542 to +2.440 | 10/10 |

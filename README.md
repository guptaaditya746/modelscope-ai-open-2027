# ModelScope AI Open 2027

[Research guide](research/README.md) · [Paper draft](research/manuscript.md) · [Remote runs](research/REMOTE.md)

**Question.** A chat server can keep earlier conversation turns in a cache (the KV cache) so it does not recompute them. With a fixed amount of cache memory, which rule for keeping and dropping entries saves the most work?

**Answer so far.** Only a simulator on made-up traffic. Of three rules, the best one depends on the setting. **Admitting a block only on its second use** wins when the cache is small, for example 15.5% versus 11.8% of blocks reused with 64 returning users per tenant and 128 blocks. With 512 blocks, plain **LRU** ties or wins on average. Giving each tenant an equal share was never best on average, though it beat plain LRU when the cache was small.

![Cache hit rate per policy in four settings](docs/figures/replay.png)

> **Read this first.** The traffic is synthetic and every block has the same size. No model runs and no latency is measured. The contest task is a provisional choice from the contest listing and has not been confirmed with the organisers.

## How the replay works

```mermaid
flowchart LR
    T["Made-up traffic:<br/>4 tenants, 2,000 requests,<br/>75% returning users"] --> R["Each request is its whole<br/>conversation so far,<br/>as a chain of blocks"]
    R --> C["Find the longest<br/>prefix already cached"]
    C --> H["Count reused blocks"]
    C --> P["Store new blocks under the policy:<br/>LRU · admit on second use ·<br/>equal share per tenant"]
```

- **LRU:** store every block. When the cache is full, drop the least recently used one.
- **Admit on second use:** store a block only when it has been seen before, so one-off requests do not push out useful blocks.
- **Equal share per tenant:** split the cache into four fixed parts.

All three drop the least recently used block when full. A conversation prefix longer than the space available (the whole cache, or one tenant's quarter) is not stored at all.

## Results

Share of prompt blocks found in the cache, mean of 10 traces. Best per row in bold. In the 8/512 row LRU and second use tie (16.07% vs 16.06%).

| Returning users per tenant | Cache blocks | LRU | Admit on second use | Equal share per tenant |
|--:|--:|--:|--:|--:|
| 8 | 128 | 4.0% | **5.2%** | 4.8% |
| 64 | 128 | 11.8% | **15.5%** | 11.9% |
| 8 | 512 | **16.1%** | **16.1%** | 14.4% |
| 64 | 512 | **22.3%** | 21.0% | 21.9% |

[Raw numbers](results/replay.json) · [Simulator](scripts/prefix.py) · [Tests](scripts/test_prefix.py)

## What this teaches

- **Admission can matter.** When the cache was tight, storing a block only on its second use added 1.2 to 3.7 points over plain LRU.
- **Caps have side effects.** A quarter of the cache also caps how long a stored conversation can be, which may explain why equal shares lost at 512 blocks.
- **Hit rate is not latency.** The real target is response time, which needs a real model and a recorded trace.

## Open work

- Limit the memory of the "seen before" table, and test prefix-aware admission on a recorded trace.
- Confirm the task brief and the official latency harness with the organisers.

## Try it

```bash
python -m unittest discover -s tests -v   # standard library only
python scripts/demo.py                    # tiny made-up example, prints JSON
python scripts/test_prefix.py             # simulator checks (not part of CI)
```

Redraw the new chart from the saved results (needs matplotlib): `python scripts/plot_replay.py`

[Run plan](docs/PLAN.md) · [Ideas log](docs/ideas-log.md) · [Experiment log](docs/experiment-log.md) · [Findings](docs/findings.md) · [Next steps](docs/next-steps.md) · [Learning notes](NOTES.md) · [Cluster guide](docs/slurm-guide.md)

[Project page](https://aicontest.info/contest/modelscope-ai-open-2027/) · [Event page](https://www.modelscope.cn/events/455) · [Sources](NOTICE.md)

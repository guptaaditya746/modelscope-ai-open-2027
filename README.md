# ModelScope AI Open 2027

**Interview prep:** [60-second pitch, questions, bugs to find and CV bullets](docs/interview.md)

[Research guide](research/README.md) · [Paper draft](research/manuscript.md) · [Remote runs](research/REMOTE.md)

## New: the contest loop, simulator against a real SGLang server

Track 3.2 of the contest grades how close a CPU simulator's cache hit rate is to a real SGLang server's (pass: mean error at most 2 percentage points, every cell at most 5). We ran the first stage, LRU on the public AgentX Weka traces.

**Result: on 49 held-out traces our frozen simulator matched the real server exactly, 0.00 pp error at all 4 cache sizes, every request identical, 3 server runs each.** A naive simulator that ignores that block hashes are local to one trace was off by up to +24.565 pp.

| Cache size (tokens) | Real SGLang hit rate | Our simulator | Naive simulator |
|--:|--:|--:|--:|
| 15,360 | 65.584% | +0.00 pp | +24.565 pp |
| 43,008 | 89.506% | +0.00 pp | +7.623 pp |
| 120,832 | 96.107% | +0.00 pp | +1.206 pp |
| 336,896 | 96.236% | +0.00 pp | +1.078 pp |

![Real against simulated hit rate](docs/figures/agentx.png)

The key detail, found on development traces: SGLang prefills long prompts in 4,096-token chunks and stores each chunk as its own tree node, so eviction keeps earlier chunks. Without that rule the error was -2.846 pp. Limits: scaled replay (one 64-token block = one token), first 100 of 739 traces, LRU only, one request at a time, a 0.5B model. Not an official score.

[Findings](docs/findings.md#agentx-contest-loop-our-simulator-against-a-real-sglang-server) · [Numbers](results/agentx.json) · [Plan fixed before the runs](results/agentx_plan.json) · [Simulator](scripts/agentx.py)

## Earlier study: second-use admission

**Question.** A chat server can keep earlier conversation turns in a cache (the KV cache) so it does not recompute them. With a fixed amount of cache memory, which rule for keeping and dropping entries saves the most work?

**Keep LRU as the default.** The bounded second-use rule improved token reuse by +2.742, +1.718, +1.214 percentage points on the full tool-agent trace at 128, 512 and 2,048 blocks respectively. After removing 10,938 requests with the same timestamp and input and output lengths as conversation requests, the changes were **+0.038, -0.105, -0.245 points**. The rule passed four of six required comparisons.

[Capacity table](results/recorded.md) · [Protocol](docs/recorded.md) · [Policy rows](results/recorded.json) · [Collision checks](results/diagnostic.json)

![Study results](docs/figures/recorded.svg)

## Earlier synthetic replay

Of three rules, the best one depends on the setting. **Admitting a block only on its second use** wins when the cache is small, for example 15.5% versus 11.8% of blocks reused with 64 returning users per tenant and 128 blocks. With 512 blocks, plain **LRU** ties or wins on average. Giving each tenant an equal share was never best on average, though it beat plain LRU when the cache was small.

![Cache hit rate per policy in four settings](docs/figures/replay.png)

> **Scope.** The new replay uses recorded arrivals and anonymized prompt blocks. The earlier tenant demo uses generated traffic. Both measure simulated prefix reuse. The AgentX section above compares a simulator with a real server for LRU; end-to-end serving time and the other contest policies remain open.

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
- **Separate reuse from latency.** A cache simulator can count reusable blocks. A serving system also pays for lookup, memory movement and queueing.

## Open work

- Validate the frozen policy on a separately collected trace with different session histories. Measure the overhead and request latency before any deployment.
- Registered for official topic 3.2 ([brief](https://msdo-aiht2027-desk.ms.show/3.2.html)): a CPU-only KV cache simulator whose hit rates must match a real SGLang server on held-out AgentX Weka traces, for `lru`, `slru`, `tlru` and `priority` at several cache sizes. Pass: mean absolute error at most 2 points and at most 5 in every cell. The current Mooncake study is groundwork, not a contest number. Stage one (closed-loop replayer plus LRU, matched against the server) is done: see the AgentX section above.
- Confirm the task brief and the official latency harness with the organisers.
- Contest stage 2: SLRU, TLRU and priority eviction, several requests in flight, real tool waits and full-length (unscaled) prompts. Ask the mentors which AgentX trace version the hidden test uses.

## Try it

```bash
python -m unittest discover -s tests -v   # standard library only
python scripts/demo.py                    # tiny made-up example, prints JSON
python scripts/test_prefix.py             # simulator checks (not part of CI)
```

Redraw the new chart from the saved results (needs matplotlib): `python scripts/plot_replay.py`

[Run plan](docs/PLAN.md) · [Ideas log](docs/ideas-log.md) · [Experiment log](docs/experiment-log.md) · [Findings](docs/findings.md) · [Next steps](docs/next-steps.md) · [Learning notes](NOTES.md) · [Cluster guide](docs/slurm-guide.md)

[Project page](https://aicontest.info/contest/modelscope-ai-open-2027/) · [Event page](https://www.modelscope.cn/events/455) · [Sources](NOTICE.md)

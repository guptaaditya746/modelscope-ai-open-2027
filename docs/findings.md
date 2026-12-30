# Findings

## Controlled tenant replay

Ten synthetic traces per condition replay the same 2,000 requests under LRU, second-use admission and equal partitions. Block hit rates follow in that order. 8 active slots and 128 blocks gave 4.01%, 5.18%, 4.81%. 8 active slots and 512 blocks gave 16.07%, 16.06%, 14.37%. 64 active slots and 128 blocks gave 11.81%, 15.48%, 11.95%. 64 active slots and 512 blocks gave 22.25%, 21.02%, 21.89%.

## Second-use admission with fixed history

**Keep LRU as the default.** The bounded second-use rule improved token reuse by +2.742, +1.718, +1.214 percentage points on the full tool-agent trace at 128, 512 and 2,048 blocks respectively. After removing 10,938 requests with the same timestamp and input and output lengths as conversation requests, the changes were **+0.038, -0.105, -0.245 points**. The rule passed four of six required comparisons.

[Capacity table](../results/recorded.md) · [Protocol](../docs/recorded.md) · [Policy rows](../results/recorded.json) · [Collision checks](../results/diagnostic.json)

## AgentX contest loop: our simulator against a real SGLang server

**The frozen simulator predicted the real server's hit rate exactly on held-out traces: 0.00 pp error at all 4 cache sizes, every request identical, 3 server runs each.** The contest pass rule (mean at most 2 pp, every size at most 5 pp) is met for LRU. The naive simulator, which forgets that block hashes are local to one trace, was off by +24.56 pp at the smallest size.

```mermaid
flowchart LR
    T["AgentX trace<br/>(block hashes)"] --> K["Tokens:<br/>1 block = 1 token,<br/>namespaced by trace"]
    K --> O["One fixed request order<br/>(closed loop, one at a time)"]
    O --> S["Real SGLang 1.0.1<br/>Qwen2.5-0.5B, LRU"]
    O --> M["Our simulator<br/>radix tree + LRU"]
    S --> C["cached_tokens<br/>per request"]
    M --> C2["simulated cached<br/>tokens per request"]
    C --> E["Error in hit rate (pp)"]
    C2 --> E
```

Held-out traces (49 traces, 4,069 requests), hit rate = cached tokens / prompt tokens:

| Cache size (tokens) | Real SGLang (3 runs) | Frozen simulator | Without chunk boundaries | Token-level LRU | Naive |
|--:|--:|--:|--:|--:|--:|
| 15,360 | 65.584% | +0.00 pp | -2.846 pp | +2.813 pp | +24.565 pp |
| 43,008 | 89.506% | +0.00 pp | -0.138 pp | +0.356 pp | +7.623 pp |
| 120,832 | 96.107% | +0.00 pp | 0.00 pp | +0.0001 pp | +1.206 pp |
| 336,896 | 96.236% | +0.00 pp | 0.00 pp | 0.00 pp | +1.078 pp |

The three server runs per size gave identical per-request cached counts (spread 0 pp). Token-level LRU at 120,832 tokens matched 99.98% of requests (error +0.0001 pp).

![Real against simulated hit rate](figures/agentx.png)

**What made it exact.** Three SGLang details matter, and each was checked on development traces only:
1. The last prompt token is never served from cache (the server must compute it to produce output).
2. Eviction drops a whole least-recently-used leaf node of the radix tree, not just the tokens it needs. Token-level LRU keeps more and over-predicts by up to +3.132 pp (development) and +2.813 pp (held-out).
3. Long prompts are prefilled in 4,096-token chunks and each chunk is inserted into the tree. That leaves node boundaries, so an eviction keeps the earlier chunks. Without this rule the simulator under-predicts by up to -1.98 pp (development) and -2.846 pp (held-out).

**Extra check, declared at freeze time.** One more held-out run at 15,360 tokens with the server's prefill chunk changed to 2,048. Real hit rate 66.553%. The simulator with chunk 2,048 matched exactly (0.00 pp, every request); with the old 4,096 it was -0.969 pp off. So the chunk rule is a real mechanism, not a value tuned to one setting ([agentx_chunk2048.json](../results/agentx_chunk2048.json)).

**Honest limits.**
- Scaled replay: one 64-token block became one token, so the real contexts (median about 110k tokens) became about 1.7k tokens. Hit rates are in scaled tokens.
- Only LRU, only one request in flight, no real waiting between turns, 1 output token per request, a 0.5B model and page size 1. The contest also grades SLRU, TLRU and priority, and the hidden traces may use concurrency. Exactness here does not promise exactness there.
- Subset: the first 100 of 739 traces (GPU memory limit for the largest size).
- The smallest possible size must still hold the longest request, so even it gives 56-66% hits. "Almost nothing fits" was not reachable. The two largest sizes are both close to "all fits" (96.107% and 96.236%).
- For the largest size SGLang sometimes gives a smaller pool than asked (it profiles free GPU memory). On development it gave 264,761 and 154,845 tokens instead of 336,896. Each run was simulated at its own pool size.
- This is our own measurement against the public task description, not an official contest score.

[Numbers](../results/agentx.json) · [Plan fixed before the runs](../results/agentx_plan.json) · [Simulator freeze](../results/agentx_freeze.json) · [Simulator](../scripts/agentx.py) · [Tests](../tests/test_agentx.py)

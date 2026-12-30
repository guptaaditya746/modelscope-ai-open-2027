# Ideas log (ModelScope AI Open 2027)

## To try

The contest has a public task that matches this repo: [track 3.2, agentic traces, replayer and offline KV-cache simulator](https://msdo-aiht2027-desk.ms.show/3.2.html) (also reachable as [the official topic link](https://modelscope.cn/active/AIHT2027?topic=3.2)). The score is the average gap between the hit rate of the simulator and of a real SGLang server, over 4 policies (LRU, SLRU, TLRU, priority) and several cache sizes. Pass: average at most 2 percentage points (pp) and every cell at most 5 pp. Excellent: average at most 1 pp. The final test uses hidden traces. Our work so far used other data (Mooncake) and no real server, so it is not yet a contest number. Registration closes [10 January 2027, 18:00 Beijing time](https://modelscope.cn/api/v1/competitions/455/detail); only the owner can register. Ideas 1 and 2 are the contest task. They replace the old "workload replay suite". The old "predict returning sessions" and "tenant partition" ideas are folded into ideas 4 and 5. Hours are estimates.

### 1. Run the contest loop once: AgentX trace, real SGLang server, simulator, one error number (size: large, GPU, 8-10 h)
**Why:** The repo measured only simulated reuse, and its README says end-to-end serving and the contest evaluation are open. The official first stage is "replayer + LRU matches a real server on AgentX Weka traces".
**Plan:**
1. Get the public [AgentX Weka traces](https://huggingface.co/datasets/semianalysisai/cc-traces-weka-042026) (one 657 MB file, Apache-2.0). Pin the revision and SHA-256. Newer versions exist and the task page does not name one, so ask the mentors.
   - Block hashes are local to one trace. Add the trace id to every block key. If not, different sessions look shared.
2. Turn blocks into token ids: the same block always gives the same tokens. Recorded contexts are very long (median about 110k tokens). Shrink each 64-token block to one smaller server page so requests fit a small model. Label the result "scaled".
3. Start a small open model on the A100 with SGLang (pinned version), LRU, fixed KV pool size. Read `cached_tokens` for every request.
4. Write the closed-loop replayer: send turn t+1 only after turn t returns. Use recorded output lengths. Keep tool wait times, with an option to compress them.
5. Replay the same requests in our Python simulator and in the official [SGLang Simulator](https://github.com/sgl-project/sglang/blob/main/docs/docs/advanced_features/sglang_simulator.mdx). The old [HiSim is no longer maintained](https://github.com/alibaba/tair-kvcache/blob/main/hisim/README.md) and points there.
6. Compare request by request. Find the first request where they differ and explain it (page size, output tokens kept in cache, eviction order, shared nodes).
**Decision:** LRU, 4 cache sizes chosen before the run (from "almost nothing fits" to "almost all fits"), development traces and held-out traces split by trace id. Pass if mean absolute error is at most 2 pp and every size is at most 5 pp on held-out traces. Run the server 3 times; report the spread. Also report a naive simulator (no trace namespace, no paging) as the bad baseline.
**Chart:** Real hit rate (x) against simulated hit rate (y), one point per trace and size, with the diagonal and a ±2 pp band.
**Interview angle:** How prefix caching works (radix tree, pages) and how to validate a simulator.
**Sources:** [track 3.2](https://msdo-aiht2027-desk.ms.show/3.2.html) · [dataset card](https://huggingface.co/datasets/semianalysisai/cc-traces-weka-042026) · [SGLang agentic-trace loader](https://github.com/sgl-project/sglang/blob/main/python/sglang/benchmark/datasets/agentic_trace.py) · [vLLM prefix caching design](https://docs.vllm.ai/en/stable/design/prefix_caching/)

### 2. Full contest grid: 4 policies × cache sizes, with concurrency (size: large, GPU + CPU, 10 h)
**Why:** This is the graded metric. A public [competing repo](https://github.com/Coiss520/agentic-kvsim) already reports a very small error on its own small local grid (its own claim, not official), so passing is likely not enough. Ranking is by average error.
**Plan:**
1. Read SGLang's [eviction code](https://github.com/sgl-project/sglang/blob/main/python/sglang/srt/mem_cache/evict_policy.py) and copy each rule exactly. TLRU there means "tail-optimized LRU", not a time limit.
2. Unit-test each policy on tiny hand-made sequences.
3. Run the grid: 4 policies × 4 sizes, real server and simulator.
4. Sub-studies, each changes one thing: requests in parallel (1, 8, 32); policy settings (SLRU threshold, TLRU threshold, priority values); replay with recorded waits against compressed waits.
5. Make the package `pip install`-able with one command that rebuilds the error table.
**Decision:** Pass/excellent gates from the task page on held-out traces. Pre-register which settings are frozen before the held-out run. Error bars from bootstrap over whole traces, 3 server repeats.
**Chart:** Heatmap of signed error, policy × cache size, one panel per concurrency level.
**Interview angle:** LRU, SLRU, tail-aware and priority eviction, and why concurrency breaks simple simulators.
**Sources:** [track 3.2](https://msdo-aiht2027-desk.ms.show/3.2.html) · [eviction code](https://github.com/sgl-project/sglang/blob/main/python/sglang/srt/mem_cache/evict_policy.py)

### 3. How far is every policy from the best possible? (size: medium, CPU, 6-8 h)
**Why:** Our second-use filter won on some workloads and lost on others (4 of 6 checks passed). Without an upper bound we cannot say if a better policy has any room.
**Plan:**
1. Build full hit-rate-versus-size curves per trace from reuse distances. Try SHARDS-style sampling, which the task page cites, and measure its error.
2. Add an oracle that knows the future (evict the leaf used furthest ahead). Call it a heuristic bound, not proven optimal, because of the prefix tree rule.
3. Run LRU, the other three policies and our second-use filter on AgentX. This is the fresh, different dataset that the repo asked for.
4. Split misses into: first-time content, evicted too early, evicted after a long tool wait.
**Decision:** Freeze second-use settings from the Mooncake study. It "transfers" only if it beats LRU at every size on held-out AgentX traces, with a trace-bootstrap 95% interval above 0. Report the share of the LRU-to-oracle gap each policy closes.
**Chart:** Hit rate against cache size (log x): LRU, best policy, oracle.
**Interview angle:** Reuse distance, Belady's idea, and working-set size.
**Sources:** [track 3.2](https://msdo-aiht2027-desk.ms.show/3.2.html) · [Mooncake paper](https://arxiv.org/abs/2407.00079) · [TraceLab coding-agent traces](https://arxiv.org/abs/2606.30560)

### 4. Keep the right sessions during tool waits (size: large, CPU then GPU, 10 h)
**Why:** Agent sessions pause for tools and people, and LRU does not know who will come back. [Continuum](https://arxiv.org/abs/2511.02230) keeps KV for a time-to-live after tool calls. Track [3.1](https://msdo-aiht2027-desk.ms.show/3.1.html) asks for this kind of session-aware choice between GPU and storage.
**Plan:**
1. From training traces, predict "does this session return within T seconds?" Use only facts the server can see at decision time (turn number, last gap, context length, stop reason).
2. Compare LRU, fixed time-to-live, and the learned predictor in the simulator.
3. Add a second tier in host RAM (SGLang [HiCache](https://github.com/sgl-project/sglang/blob/main/docs/docs/advanced_features/hicache.mdx)): keep, move out, or load back early.
4. Sub-study: two or four tenants with isolated key space, shared pool against fixed shares.
5. Check the best policy on the real server.
**Decision:** Next-turn p95 time to first token (TTFT) falls against LRU at the same memory and load, throughput drops at most 5%, 3 repeats, paired bootstrap over sessions. No future information is used (check by code test).
**Chart:** Distribution of tool-wait length, with hit rate after each wait length for LRU and the new policy.
**Interview angle:** Tiered caches, time-to-live, leakage in prediction features.
**Sources:** [Continuum](https://arxiv.org/abs/2511.02230) · [track 3.1](https://msdo-aiht2027-desk.ms.show/3.1.html)

### 5. A hit is not always worth the same: hit rate against latency (size: large, GPU, 8 h)
**Why:** The repo's scope note says reusable blocks are not latency. Recomputing late tokens costs more than early ones, and [Penelope](https://arxiv.org/abs/2611.00391) evicts from the start of a history for this reason. Another [2026 study](https://arxiv.org/abs/2612.00909) looks at keeping the shared system prompt.
**Plan:**
1. Measure prefill time on the A100 for many (cached length, new length) pairs. Fit a small cost model.
2. Add it to the simulator so it predicts TTFT. Test on unseen request shapes.
3. Compare policies by hit rate and by saved prefill seconds: LRU, cost-weighted LRU, pinned system prompt, head eviction (simulator only, since it needs engine changes).
**Decision:** Cost model median TTFT error under 10% on held-out shapes. A policy "wins" only if saved seconds improve with a 95% paired interval above 0. List every case where hit rate and latency rank policies differently.
**Chart:** Hit rate against saved prefill seconds, one point per policy and size.
**Interview angle:** Prefill versus decode cost, TTFT, why a proxy metric can mislead.
**Sources:** [Penelope](https://arxiv.org/abs/2611.00391) · [system-prompt eviction study](https://arxiv.org/abs/2612.00909)

## Tried: worked

| Idea | Result | Evidence |
|---|---|---|
| Admit a block only on its second use, small synthetic caches | Better than LRU at 128 blocks (64 users: 15.48% vs 11.81% reused); ties or loses at 512 blocks. Made-up traffic only | [replay.json](../results/replay.json) |
| To-try 1: run the contest loop once (AgentX trace, real SGLang server, simulator, one error number) | Passed. On 49 held-out traces the frozen LRU simulator matched the real SGLang 1.0.1 server at all 4 sizes: 0.00 pp error, every request identical, 3 server runs each (real hit rates 65.584% to 96.236%). Naive simulator: up to +24.565 pp. Scaled replay (1 block = 1 token), LRU only, one request at a time, first 100 traces | [agentx.json](../results/agentx.json), [findings](findings.md) |

## Tried: did not work (and why)

| Idea | Result | Why |
|---|---|---|
| Second-use admission on a recorded tool-agent trace, setting frozen beforehand | +2.742 / +1.718 / +1.214 points at 128 / 512 / 2,048 blocks, but only +0.038 / -0.105 / -0.245 after removing 10,938 requests that matched the development trace. Passed 4 of 6 checks; LRU stays the default | The apparent gain came mostly from overlap between the two files ([recorded.md](../results/recorded.md), [diagnostic.json](../results/diagnostic.json)) |

## Controlled tenant replay

Ten synthetic traces per condition replay the same 2,000 requests under LRU, second-use admission and equal partitions. Block hit rates follow in that order. 8 active slots and 128 blocks gave 4.01%, 5.18%, 4.81%. 8 active slots and 512 blocks gave 16.07%, 16.06%, 14.37%. 64 active slots and 128 blocks gave 11.81%, 15.48%, 11.95%. 64 active slots and 512 blocks gave 22.25%, 21.02%, 21.89%.

Bound the admission dictionary and test a fixed host-memory budget. Validate latency on a separate recorded trace.

## Second-use admission with fixed history

**Keep LRU as the default.** The bounded second-use rule improved token reuse by +2.742, +1.718, +1.214 percentage points on the full tool-agent trace at 128, 512 and 2,048 blocks respectively. After removing 10,938 requests with the same timestamp and input and output lengths as conversation requests, the changes were **+0.038, -0.105, -0.245 points**. The rule passed four of six required comparisons.

Validate the frozen policy on a separately collected trace with different session histories. Measure the overhead and request latency before any deployment.

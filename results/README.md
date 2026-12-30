# Results

| File | What it holds |
|---|---|
| [replay.json](replay.json) | Synthetic cache replay: 40 runs (4 settings x 10 traces) for three policies. Not a model result. |
| [recorded.json](recorded.json) · [recorded.md](recorded.md) | Second-use admission on recorded public traces: rule chosen on the conversation trace, frozen, then tested on the tool-agent trace at three cache sizes, with and without the 10,938 overlapping requests. |
| [diagnostic.json](diagnostic.json) | Collision checks: the replay under relabelled block IDs, and a comparison with an independent reference simulator. |
| [tenant.json](tenant.json) | Synthetic four-tenant replay: 40 runs (2 user counts x 10 seeds x 2 cache sizes) comparing LRU with the bounded second-use rule at its frozen horizon; also stores the earlier simulator's second-use hit rate on the same traffic. |
| [demo.json](demo.json) | Output of the tiny made-up CPU demo. CI checks it still matches. |

None of these is an official competition score. The main [README](../README.md) explains each result and its limits.

## Run record

Save one Markdown report per run with its date, commit, configuration, seed, data revision, split, evaluator, hardware, elapsed time, reference score, candidate score, uncertainty and conclusion. Keep raw outputs in `runs/`.

## Second-use admission with fixed history

**Keep LRU as the default.** The bounded second-use rule improved token reuse by +2.742, +1.718, +1.214 percentage points on the full tool-agent trace at 128, 512 and 2,048 blocks respectively. After removing 10,938 requests with the same timestamp and input and output lengths as conversation requests, the changes were **+0.038, -0.105, -0.245 points**. The rule passed four of six required comparisons.

[Capacity table](../results/recorded.md) · [Protocol](../docs/recorded.md) · [Policy rows](../results/recorded.json) · [Collision checks](../results/diagnostic.json)

## AgentX contest loop (track 3.2 first stage)

| File | What it holds |
|---|---|
| [agentx_plan.json](agentx_plan.json) | Fixed before any server run: data revision and SHA-256, subset (first 100 traces), dev/held-out split by trace id, 4 cache sizes, server settings. |
| [agentx_freeze.json](agentx_freeze.json) | The simulator chosen on development traces, frozen (with the SHA-256 of `scripts/agentx.py`) before the held-out comparison. |
| [agentx.json](agentx.json) | Real SGLang hit rates (3 runs per size) and four simulators per size, for development and held-out traces; per-trace hit rates, per-run pool sizes, timings, GPU. |
| [agentx_chunk2048.json](agentx_chunk2048.json) | Extra check: one held-out run with a different prefill chunk size (2,048). |

Scaled replay (one 64-token block = one token) with Qwen2.5-0.5B on one A100 40 GB. Our own measurement, not an official contest score.

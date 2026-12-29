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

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

## AgentX contest loop: real SGLang server against our LRU simulator (To-try idea 1)

**Question.** Track 3.2 grades how close a CPU simulator's prefix-cache hit rate is to a real SGLang server's. Does our replayer with LRU predict what SGLang reports on the AgentX Weka traces?

**Data.** Public [AgentX Weka traces](https://huggingface.co/datasets/semianalysisai/cc-traces-weka-042026) (Apache-2.0, ungated), revision `ae1ab9b568b8b5896c561692c40a6703cf5f8525`, `traces.jsonl` SHA-256 `d9e30ba2…ed33` (full hash in [agentx_plan.json](../results/agentx_plan.json)). 739 traces. Subagent conversations inside a trace are replayed as their own sessions (start time + own offset).

**Fixed before any server run** ([agentx_plan.json](../results/agentx_plan.json)):
- Subset: the first 100 trace ids in sorted order. Reason: at the "almost all fits" size the KV pool must stay inside the 8 GB GPU share.
- Split by trace id: held-out when the first hex digit of SHA-256(id) is 8-f. Development: 51 traces, 2,784 requests. Held-out: 49 traces, 4,069 requests.
- Scaling: one 64-token block = one token id (ids from a fixed hash of trace number and block hash, so equal blocks give equal tokens and different traces never share). Contexts of about 110k tokens become about 1.7k tokens. Results are "scaled".
- Order: all traces start at time 0; one request at a time, ordered by (time, trace, position). So every session is closed-loop and server and simulator see the same order. Tool waits are kept only as order, not as real waiting time.
- Sizes: 15,360 / 43,008 / 120,832 / 336,896 tokens (smallest = 1.1 x the longest request; largest = unique tokens of the bigger group).
- Server: SGLang 1.0.1 (pip, CUDA 13 wheels), Qwen2.5-0.5B-Instruct (revision `7ae5576…`), `--radix-eviction-policy lru --page-size 1 --chunked-prefill-size 4096 --max-running-requests 4`, Triton attention, no CUDA graphs, `max_new_tokens=1`, prompts sent as token ids, `meta_info.cached_tokens` read per request. 3 server starts per size.

**Install problems solved (about 15 minutes).** `--disable-cuda-graph` was removed in 1.0 (use the decode/prefill flags). FlashInfer and SGLang JIT kernels need `nvcc` and `ninja`; both come with the pip wheels, so the replayer puts the venv `bin` and the pip CUDA toolkit on `PATH`/`CUDA_HOME` for the server.

**Development finding (before freezing).** The first simulator (whole-node LRU, last prompt token never cached) matched 99.07% of development requests at 15,360 tokens but was -1.98 pp off. Every wrong request had a real cached count of exactly 4,096 or 8,192 tokens. Cause: SGLang prefills long prompts in 4,096-token chunks and inserts each chunk into the radix tree, which leaves node boundaries there; when a leaf is evicted, the earlier chunks stay. Adding these chunk boundaries made the simulator reproduce every development request exactly. The simulator was then frozen ([agentx_freeze.json](../results/agentx_freeze.json), with the SHA-256 of `scripts/agentx.py`) before any held-out comparison was computed.

**Surprise: the pool size is not always what was asked for.** For the largest size SGLang printed "max_total_tokens=336896 is larger than the profiled value … Use the profiled value instead". It gave 264,761 tokens in two development runs and 154,845 in the third, depending on how much GPU memory other jobs used at start-up. The comparison therefore simulates every server run at the pool size that run reported (`server_max_total_tokens`).

**Commands.**
```bash
python scripts/agentx_plan.py traces.jsonl            # writes results/agentx_plan.json
python scripts/agentx_server.py --traces traces.jsonl --plan results/agentx_plan.json \
    --group {dev,heldout} --size {0..3} --repeat {0..2} --out RUN_DIR --model MODEL_DIR
python scripts/agentx_compare.py --traces traces.jsonl --runs RUN_DIR --groups dev heldout --write
python scripts/plot_agentx.py                          # docs/figures/agentx.png
python -m unittest discover -s tests                   # simulator hand checks (standard library)
```

**Results.** Held-out (49 traces, 4,069 requests), mean of 3 server runs: real hit rate 65.584% / 89.506% / 96.107% / 96.236% at 15,360 / 43,008 / 120,832 / 336,896 tokens. Frozen simulator error 0.00 pp at every size (mean 0.0, max 0.0), and 100% of requests identical in every run. Pass. Contrasts: without chunk boundaries mean 0.746 pp, max 2.846 pp; token-level LRU mean 0.792 pp, max 2.813 pp; naive mean 8.618 pp, max 24.565 pp (fails). The 3 server runs per held-out size gave identical per-request counts. Development gave the same picture (frozen simulator 0.00 pp everywhere; naive max 27.726 pp). Development size 3 got pools of 264,761, 264,761 and 154,845 tokens (real 95.476%, 95.476%, 95.439%); held-out size 3 got the full 336,896 in all 3 runs. Numbers: [agentx.json](../results/agentx.json).

**Extra check (declared in the freeze file).** Held-out, 15,360 tokens, server chunk 2,048: real 66.553%; simulator with chunk 2,048: 0.00 pp, all requests identical; with chunk 4,096: -0.969 pp ([agentx_chunk2048.json](../results/agentx_chunk2048.json)).

**Time and hardware.** One A100 40 GB shared with other jobs; our server used 1,898-5,722 MiB (per run in the JSON). 25 server runs, 23:45-02:01 node time including install and smoke tests. Server start-up 28-43 s; replay 181-352 s per run. Simulator comparison: about 3 minutes on one CPU thread.

**Not done (from the idea's plan).** The official SGLang Simulator was not run; only our own simulator. Recorded output lengths and real tool waits were not used (1 output token, no waiting). Only LRU; SLRU, TLRU, priority and concurrency are idea 2.

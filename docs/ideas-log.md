# Ideas log (ModelScope AI Open 2027)

## To try

Start with the [reference run](PLAN.md). Freeze the comparison before tuning and use paired measurements on held-out examples.

### 1. Build a workload replay suite

Generate bursty conversations, long shared prompts and one-off traffic. Validate replay against instrumented engine runs at identical capacities.

**Decision.** Require the simulator to predict the ordering of cache policies on held-out workloads. Report errors in reused tokens and latency.

### 2. Predict which sessions will return

Train a reuse estimator on earlier sessions and evict by expected compute saved per byte. Compare with recency and frequency at fixed memory.

**Decision.** Require lower p95 time to first token with stable throughput on unseen traces.

### 3. Partition cache across tenants

Test adaptive quotas against a shared pool and static partitions under mixed request lengths. Enforce tenant boundaries in cache keys.

**Decision.** Require fewer worst-tenant latency spikes with zero cross-tenant reuse and report the aggregate throughput cost.

## Tried: worked

No benchmark runs yet. Record the idea, score change, uncertainty and run link here.

## Tried: did not work (and why)

No failed experiments recorded. Include failures and inconclusive comparisons with the evidence and next decision.

## Controlled tenant replay

Ten synthetic traces per condition replay the same 2,000 requests under LRU, second-use admission and equal partitions. Block hit rates follow in that order. 8 active slots and 128 blocks gave 4.01%, 5.18%, 4.81%. 8 active slots and 512 blocks gave 16.07%, 16.06%, 14.37%. 64 active slots and 128 blocks gave 11.81%, 15.48%, 11.95%. 64 active slots and 512 blocks gave 22.25%, 21.02%, 21.89%.

Bound the admission dictionary and test a fixed host-memory budget. Validate latency on a separate recorded trace.

## Second-use admission with fixed history

**Keep LRU as the default.** The bounded second-use rule improved token reuse by +2.742, +1.718, +1.214 percentage points on the full tool-agent trace at 128, 512 and 2,048 blocks respectively. After removing 10,938 requests with the same timestamp and input and output lengths as conversation requests, the changes were **+0.038, -0.105, -0.245 points**. The rule passed four of six required comparisons.

Validate the frozen policy on a separately collected trace with different session histories. Measure the overhead and request latency before any deployment.

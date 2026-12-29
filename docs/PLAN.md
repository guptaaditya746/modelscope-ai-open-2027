# First reproducible run

[Project page](https://aicontest.info/contest/modelscope-ai-open-2027/) · [Technical reference](https://www.modelscope.cn/events/455)

## 1. Prepare inputs

Confirm the task brief, eligibility, deliverables and upstream repository with the organiser. Freeze a trace schema with time, session, model revision, prefix identity and block size.

## 2. Establish the reference

Replay synthetic session traces against least-recently-used eviction. Verify capacity and exact prefix matches. Collect throughput and time to first token on a real engine only after replay is stable.

## 3. Test one change

Generate bursty conversations, long shared prompts and one-off traffic. Validate replay against instrumented engine runs at identical capacities. Require the simulator to predict the ordering of cache policies on held-out workloads. Report errors in reused tokens and latency. Freeze the split and decision rule before inspecting final scores.

## 4. Report

Record the commit, upstream versions, seeds, hardware, runtime, paired measurements and failure cases in [results](../results/README.md). Link each completed experiment from the [ideas log](ideas-log.md).

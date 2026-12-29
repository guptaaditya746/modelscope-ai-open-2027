# ModelScope AI Open 2027 · learning notes

## Research question

Can a serving system reuse session history under a fixed cache budget?

Provisional problem choice from the contest listing. The CPU simulator treats each request as one equally sized cache block. It reports cache hits and misses. Real KV blocks also depend on prefix identity and model configuration.

## Follow one example

Read [the implementation](src/modelscope_ai_open_2027/baseline.py) alongside the [demo output](results/demo.json). The [tests](tests/test_baseline.py) exercise a known result and an invalid input.

```mermaid
flowchart LR
    A["Session trace"] --> B["Cache eviction"] --> C["Hit and miss counts"]
```

## What could make the result misleading?

A simulator hit saves different amounts of compute for different prefix lengths. Measure saved tokens and engine latency.

## Reproduction

Replay synthetic session traces against least-recently-used eviction. Verify capacity and exact prefix matches. Collect throughput and time to first token on a real engine only after replay is stable.

# ModelScope AI Open 2027

[Research guide](research/README.md) · [Paper draft](research/manuscript.md) · [Remote runs](research/REMOTE.md)

**Can a serving system reuse session history under a fixed cache budget?**

Provisional problem choice from the contest listing. The CPU simulator treats each request as one equally sized cache block. It reports cache hits and misses. Real KV blocks also depend on prefix identity and model configuration.

**Status** · CPU demonstration with synthetic inputs. Official evaluation pending.

## Quick start

Use Python 3.11 or newer from the repository root. The demo and tests use the standard library.

```bash
python scripts/demo.py
python -m unittest discover -s tests -v
```

The demo prints JSON. The [saved example](results/demo.json) is reproducible without a GPU or a dataset download.

## First experiment

Confirm the task brief, eligibility, deliverables and upstream repository with the organiser. Freeze a trace schema with time, session, model revision, prefix identity and block size.

[Run plan](docs/PLAN.md) · [Ideas log](docs/ideas-log.md) · [Learning notes](NOTES.md) · [Results](results/README.md)

[Project page](https://aicontest.info/contest/modelscope-ai-open-2027/) · [Technical reference](https://www.modelscope.cn/events/455)

## Controlled tenant replay

Ten synthetic traces per condition replay the same 2,000 requests under LRU, second-use admission and equal partitions. Block hit rates follow in that order. 8 active slots and 128 blocks gave 4.01%, 5.18%, 4.81%. 8 active slots and 512 blocks gave 16.07%, 16.06%, 14.37%. 64 active slots and 128 blocks gave 11.81%, 15.48%, 11.95%. 64 active slots and 512 blocks gave 22.25%, 21.02%, 21.89%.  [Measurements](results/replay.json) · [Run instructions](docs/experiment-log.md) · [Cluster guide](docs/slurm-guide.md)

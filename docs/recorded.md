# Recorded replay protocol

Decide the policy before reading the tool-agent file. Use the Mooncake FAST'25 conversation workload for development and tool-agent for transfer. Evaluate the separate synthetic file as context. Use the first 20% of each trace to warm the cache, preserving state into the final 80%. Keep all scored requests including short prompts. Sort by arrival time with file position breaking ties. Credit only complete blocks of 512 prompt tokens, and only the contiguous cached prefix. Each trace uses a separate namespace. Assume serial completion at arrival and ignore decode, scheduling and transfers.

Use LRU as the reference. Compare the same cache with a bounded second-use filter and reuse horizons of 10, 60 and 300 seconds. A direct-mapped table holds 4,096 pairs of unsigned 64-bit fields for the key and last observation time in ms. Use a fixed 64 KiB table per instance and a 4 KiB sensitivity check. Touch all candidate prefixes even when an ancestor fails admission. Insert and touch from shortest to longest. Truncate each request to the first C blocks for storage, and count the full request in the denominator. This keeps parents resident. Count each namespace independently, including shared global evictions. Test capacities 128, 512 and 2,048 blocks.

Select one horizon by the largest arithmetic mean improvement over LRU across the three development capacities, breaking ties in favor of the shorter horizon. Freeze that horizon for the other files. Require strictly positive saved-token changes at all three capacities on the tool-agent file to recommend a general change. Report paired hit fractions, scored counts, tail misses and ten contiguous time-ordered request groups per workload. These groups measure variation within the sample. The files have no tenant labels, so use four distinct namespaces only in a separate synthetic stress test. Profile hit rate, with no inference about server latency. Compare the old unbounded second-use simulator separately.

## Input audit amendment before the first timing or hit-rate run

The released files share 10,938 tuples of timestamp, input length and output length (multiset intersection). The anonymous hash dictionaries differ between files. Keep the primary full-file comparison and repeat it after excluding every tool-agent request whose triple occurs in conversation. Apply the exclusion before splitting, assigning identifiers or warming the cache. Report retained counts. Even this stricter panel can share unseen session history. Reserve the synthetic file as a separate domain. Use the same frozen policy and require all-capacity improvements on the filtered panel as well before recommending adoption.

## Smoke failure and repair

The first development attempt stopped at the missing-ancestor assertion before horizon selection. Inserting a parent first left it older than its child when both were accessed in one request. A later unrelated insertion could evict the ancestor and leave the child. Both policies now resolve hits before admission, protect the resident prefix and order ties by making the parent more recent than the child. Thus the oldest item is always a leaf. The regression sequence is (a,b), (c), (a,b) with two slots. The last request must recover exactly one block. The independent single-root test and paired studies use the corrected implementation.

## Reproduce the replay

Use the [Mooncake FAST'25 release](https://github.com/kvcache-ai/Mooncake/tree/main/FAST25-release) on private scratch. [The manifest](../scripts/traces.json) contains the pinned URL prefix, three filenames and SHA-256 values. Fetch each file once by joining the prefix and filename. The loader rejects drift. Use one process on the node-local checkout with CPython 3.14, 64-bit integers, and the standard library. The direct-mapped table uses the CPython tuple hash over two nonnegative integers. Other interpreter versions can place keys differently. For an independent check, run the relabeling diagnostic.

```bash
python scripts/recorded.py "$SCRATCH"
python scripts/diagnostic.py "$SCRATCH"
python scripts/summarize_recorded.py
python -m unittest discover -s scripts -p 'test_*.py'
python -m unittest discover -s tests
```

The simulator sorts stably by arrival time in ms. It starts cold for each workload and capacity. The first floor(N/5) requests update both policies. Hits are measured before admissions. Keys represent the full chain of complete parent hashes. We credit 512 tokens for each complete matching block. Partial blocks never earn credit. Count all scored input tokens including those in prompts too long to store. The cached prefix is capped at capacity. Blocks beyond that depth cannot be reused, so their metadata is never inserted. Record prompts under one logical namespace per file because the released traces provide no tenant IDs. The tenant stress workload uses four isolated namespaces.

The filter observes all eligible-depth identifiers, including descendants that cannot yet be admitted. The horizon is inclusive since the previous observation. A prior tag is required for a miss to be admitted, even if another key mapped to the same slot. A resident prefix survives history expiry until eviction. On collision the stored full tag must still match. The admission arrays use 4,096 or 256 key-time pairs of 16 bytes each. The two methods have equal resident slots. The baseline uses zero extra history bytes. Resident block data, eviction metadata, array headers and offline identifier maps are outside this memory comparison.

The arrival/input/output triple is an overlap screen. Counts use multiset intersection and removal uses set membership. These quantities need not be equal when triples repeat. Filtering precedes chronological replay. The first scored request can hit a prefix from the warm-up. Ten consecutive groups show sign variation under the same evolving state, so they cannot be treated as ten independent workloads.

The extra diagnostic checks exact cache contents on the first 800 development requests under three capacities and two admission choices. It also recomputes all primary tool-agent rows, permutes identifiers ten ways and extends expiry to 24 hours. These checks follow the locked comparison. Collision counts cover warm-up as well as scored requests. The four-tenant study uses the earlier generator for ten paired seeds, including both earlier active-set sizes. Its per-tenant miss totals are synthetic. Request concurrency, completions, generated text, operator overhead and response time require separate instrumentation.

## Frozen trace identities

[conversation_trace.jsonl](https://raw.githubusercontent.com/kvcache-ai/Mooncake/60202e4c1fa26d75df25dc3536749461e2f1612c/FAST25-release/traces/conversation_trace.jsonl) · [toolagent_trace.jsonl](https://raw.githubusercontent.com/kvcache-ai/Mooncake/60202e4c1fa26d75df25dc3536749461e2f1612c/FAST25-release/traces/toolagent_trace.jsonl) · [synthetic_trace.jsonl](https://raw.githubusercontent.com/kvcache-ai/Mooncake/60202e4c1fa26d75df25dc3536749461e2f1612c/FAST25-release/traces/synthetic_trace.jsonl)

Use a different directory for each snapshot. Record SHA-256 values with the run. The file names refer to external inputs. The repository stores only replay summaries, tests and scripts. In a separate diagnostic, initial comparison of serialized output to the in-memory structure differed in the string representation of tenant keys. The verification now uses the same JSON representation in both arms. The reference cache represents keys as pairs and compares them with unpacked resident integers.

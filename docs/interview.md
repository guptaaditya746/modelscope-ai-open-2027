# Interview prep: KV-cache admission study

**How to use this page.** Read a question, answer it out loud in under 90 seconds, then open the model answer.
Interviewers ask "why?" next, so practise the reason, not only the fact.

> **Read this first.** This is a **cache simulator**, not a serving system. It counts how many prompt tokens could be
> reused from a KV cache. It does **not** measure response time, and the contest's official harness was **not** run.
> So no number here is a leaderboard score. The recorded traces are public, anonymized request logs (the Mooncake
> FAST'25 release); the earlier tenant study uses made-up traffic.

Words used below:
- **KV cache**: memory where a chat server keeps work it already did for the start of a prompt, so it can skip it next time.
- **Block**: a fixed-size piece of a prompt. A block can be reused only if every block before it matches too (a *prefix*).
- **LRU** (least recently used): store every new block; when full, drop the block that was used longest ago.
- **Second-use rule**: store a block only if it was already seen within the last 300 seconds.
- **pp** (percentage points): the plain difference of two percentages, e.g. 33% to 36% is +3 pp.

## Whole project in one picture

```mermaid
flowchart LR
    A["Data<br/>3 public request traces<br/>+ made-up 4-tenant traffic"] --> B["Method<br/>replay requests through a cache<br/>LRU vs second-use rule"]
    B --> C["Pick the rule on the<br/>conversation trace only<br/>300 s horizon: +1.426 pp"]
    C --> D["Frozen test on tool-agent trace<br/>+2.742 / +1.718 / +1.214 pp<br/>at 128 / 512 / 2,048 blocks"]
    D --> E["Duplicate check<br/>remove 10,938 matching requests<br/>+0.038 / -0.105 / -0.245 pp"]
    E --> F["Decision<br/>passed 4 of 6 checks<br/>keep LRU as default"]
    F --> G["Lesson<br/>a gain can come from<br/>overlap between files"]
```

## 60-second pitch

> I built a small simulator for the KV cache of a chat server. The question was simple: with a fixed amount of cache
> memory, is it better to store every block, which is LRU, or to store a block only on its second use? I replayed
> public, anonymized request logs. I chose the rule's setting on one trace and froze it before I looked at the
> second trace. On the second trace the rule looked good: +2.742, +1.718 and +1.214 percentage points more reused
> tokens at three cache sizes. Then I found that 10,938 requests in the test file matched requests in the
> development file. After removing them, the gain almost disappeared: +0.038, -0.105 and -0.245 points. The rule
> passed only 4 of 6 checks I had fixed in advance, so I kept LRU. The limits: this counts reused tokens, not response
> time, and I did not run the official harness. My main lesson: check for overlap between your files before you trust a gain.

## Likely interview questions

1. What does "token reuse" measure here, and what does it not measure?
   > *your answer*

   <details><summary>Model answer</summary>

   It is the share of all prompt tokens that were covered by a matching prefix already in the cache. For example, plain
   LRU reused 33.335% on the tool-agent trace with 128 blocks. The denominator is every prompt token, even tokens too
   long to store. It does not measure response time: there is no model, no queue and no cost for lookups or memory
   moves. So it is an upper bound on saved prefill work, not a speed result.

   </details>

2. Why would storing a block only on its second use ever beat LRU?
   > *your answer*

   <details><summary>Model answer</summary>

   Many requests are one-offs. Under LRU each one pushes useful blocks out of a small cache. The second-use rule makes a
   block "prove" it is reused before it gets a slot. In the made-up traffic with 64 returning users per tenant and 128
   blocks, LRU reused 11.81% and the second-use rule 15.48%. With 512 blocks it reversed: LRU 22.25% versus 21.02%.
   When the cache is big enough, delaying storage just costs you the first reuse.

   </details>

3. Why did you choose the 300-second horizon on one trace and then freeze it?
   > *your answer*

   <details><summary>Model answer</summary>

   If I tune on the same file I report, I pick the setting that fits its noise, and the result looks better than it
   is. So the conversation trace was for choosing only. The mean gains there were -0.150 pp for 10 s, +1.208 pp for
   60 s and +1.426 pp for 300 s, so 300 s won. I then applied it unchanged to the tool-agent trace. This is the same
   idea as a validation set and a test set.

   </details>

4. Why compare both rules on exactly the same requests?
   > *your answer*

   <details><summary>Model answer</summary>

   It is a paired comparison. Both rules see the same requests in the same order, so the difference is caused by the
   rule, not by easier traffic. The code even stops if the two arms score different token totals. I also split the
   scored part into 10 time-ordered groups. On the tool-agent trace at 128 blocks the rule was ahead in 10 of 10 groups.
   These groups share one cache state, so they show stability over time, not 10 independent tests.

   </details>

5. *(failure)* The rule won on the tool-agent trace. Why didn't you adopt it?
   > *your answer*

   <details><summary>Model answer</summary>

   Before running, I wrote a rule: it must also win at all three cache sizes after removing requests that look like
   duplicates of the development file. 10,938 tool-agent requests had the same timestamp, input length and output
   length as a conversation request. After removing them, the changes were +0.038, -0.105 and -0.245 pp. So the rule
   passed 4 of 6 checks, not 6 of 6. A gain that depends on possible overlap with the tuning data is not a general gain.

   </details>

6. Why does a duplicate or overlap check matter so much in ML evaluation?
   > *your answer*

   <details><summary>Model answer</summary>

   If test items also appear in the data you tuned on, the test is partly a re-run of tuning. That is leakage, and it
   makes results look better than they will be on new data. Here the two files are separate downloads, so I could have
   assumed they were independent. The cheap check (matching timestamp and lengths) found 10,938 shared triples. It
   cannot prove they are the same sessions, but it was enough to change the decision.

   </details>

7. *(failure)* After filtering, why did the loss grow with cache size?
   > *your answer*

   <details><summary>Model answer</summary>

   With the second-use rule the cache never filled up: only 268 blocks were resident at both 512 and 2,048 slots. So
   extra memory gave it nothing, and it stayed at 89.122%. LRU used the extra space and rose from 89.081% at 128 blocks
   to 89.367% at 2,048. A strict admission rule can waste memory when there is room for everything.

   </details>

8. Can you say that the overlap *caused* the earlier gain?
   > *your answer*

   <details><summary>Model answer</summary>

   No. Removing the requests also changed the kind of traffic. LRU reused 33.335% on the full tool-agent trace at 128
   blocks but 89.081% on the filtered one. That is a very different workload. So the gap between the two panels mixes
   "overlap removed" with "different requests". I report both panels and do not claim a cause.

   </details>

9. The admission rule uses a small fixed table. What can go wrong with it?
   > *your answer*

   <details><summary>Model answer</summary>

   The table has a fixed size, so different blocks can land in the same slot and overwrite each other's history. This
   is a hash collision. With the 64 KiB table there were 216,888 collisions on the tool-agent trace at 128 blocks. With
   a 4 KiB table the rule got worse, for example -1.110 pp at 2,048 blocks. I also relabeled block IDs 10 ways: at 2,048
   blocks the change ranged from -0.185 to +0.076 pp, so even the sign depended on which IDs collided.

   </details>

10. Why use a warm-up period before scoring?
    > *your answer*

    <details><summary>Model answer</summary>

    Every cache starts empty, and the first requests miss for both rules. That start-up phase is not what you care
    about in a long-running server. So the first fifth of each trace only fills the cache: on the tool-agent trace
    4,721 requests warm up and 18,887 are scored. The cache state carries over, so scoring starts from a realistic state.

    </details>

11. *(limit)* Equal cache shares per tenant sound fair. What happened?
    > *your answer*

    <details><summary>Model answer</summary>

    On made-up traffic with 4 tenants, equal shares were never best on average. They helped a little when the cache was
    small (4.81% versus LRU 4.01% with 8 users and 128 blocks), but lost with 512 blocks (14.37% versus 16.07%). A side
    effect: each tenant only gets a quarter of the cache, so a long conversation may not fit at all. Fairness rules have
    hidden costs.

    </details>

12. Why is +2.742 pp of reused tokens not the same as a faster server?
    > *your answer*

    <details><summary>Model answer</summary>

    The simulator replays requests one at a time and ignores decoding, queueing, memory transfers and the cost of the
    admission table itself. A real server pays for lookups and moves data between memory types. A hit on a short prefix
    saves less than a hit on a long one. To claim speed, you need time-to-first-token measured on a real engine with the
    same memory budget, which I did not do.

    </details>

13. *(failure)* What broke during the project, and how did you catch it?
    > *your answer*

    <details><summary>Model answer</summary>

    The first development run stopped on my own check "missing ancestor": a child block was in the cache but its parent
    had been evicted. Parents and children used in the same request got the wrong age order. I fixed the order and
    wrote a second, slow reference version that picks the oldest leaf explicitly. The two agreed on all 4,800 request
    checks. No number from the failed run was kept.

    </details>

14. What would you do next, and what would change your mind about LRU?
    > *your answer*

    <details><summary>Model answer</summary>

    I would test the frozen rule on a new trace collected separately, with different sessions. If it wins at all three
    sizes there and on a filtered panel, and if a real engine shows lower time-to-first-token after paying for the
    table, I would switch. A single +0.038 pp win at 128 blocks is not enough, because the other two sizes lost.

    </details>

## Bugs to find

Each snippet is adapted from this repo's code. Exercises 1-3 have a bug **planted for practice**. Exercise 4 is a
**real bug the project hit and fixed** (documented in [docs/recorded.md](recorded.md), "Smoke failure and repair").

**1. Hit rate is suspiciously high.** Hint: when is the cache looked up, relative to when it is updated?

```python
for tenant, blocks in trace:
    prefix = [(tenant, blocks[:i+1]) for i in range(len(blocks))]
    for key in prefix:                    # store first
        pool[key] = True
        pool.move_to_end(key)
        if len(pool) > limit:
            pool.popitem(last=False)
    reused = 0
    for key in prefix:                    # then count hits
        if key not in pool:
            break
        reused += 1
    hits += reused
    total += len(blocks)
```

<details><summary>Answer</summary>

The request is stored *before* its hits are counted, so it finds itself in the cache. Almost every block counts as a hit. This is leakage: the answer is written before the question is asked. The real code counts hits first, then
admits (`scripts/prefix.py`).

</details>

**2. The share looks better than it should.** Hint: what is in the denominator?

```python
for i, (now, tenant, length, blocks) in enumerate(requests):
    hit = cache.request(now, tenant, blocks)   # tokens reused
    if i < warm:
        continue
    totals[group] += len(blocks) * BLOCK       # tokens in complete blocks
    saved[group] += hit
fraction = sum(saved) / sum(totals)
```

<details><summary>Answer</summary>

`blocks` holds only complete blocks, so the partial last block of each prompt is left out of the total. A smaller
denominator gives a bigger fraction. The protocol says to count the full prompt length: `totals[group] += length`.

</details>

**3. Choosing the setting.** Hint: which file is used for what?

```python
dev, sig = load(folder, "conversation_trace.jsonl")
held, _ = load(folder, "toolagent_trace.jsonl")
grid = table(held)                  # try 10, 60 and 300 seconds
horizon, means = select(grid)       # keep the best mean gain
panels = dict(toolagent=table(held, horizon))
```

<details><summary>Answer</summary>

The horizon is chosen on the tool-agent file and then reported on the same file. That is using the test set for
selection, so the reported gain is biased upward. The real code tunes on `dev` (conversation) and only then loads
the tool-agent file with the horizon frozen.

</details>

**4. "missing ancestor" error after many requests.** Hint: after a request, which block must be the oldest?

```python
for key in path[hits:]:                 # new blocks, parent first
    if len(self.resident) == self.capacity:
        self.resident.popitem(last=False)   # drop the oldest
    self.resident[key] = None
# nothing else: the parent was inserted before its child,
# so the parent is now *older* than the child
```

<details><summary>Answer</summary>

The parent ends up older than its child, so a later eviction can drop the parent and keep the child. A child without
its parent can never be hit, because reuse needs the whole prefix. The fix touches the path again from the deepest
block back to the root (`for key in reversed(path): move_to_end(key)`), so the oldest item is always a leaf.

</details>

## CV bullet points

- Built a standard-library KV-cache simulator and replayed a public recorded tool-agent trace (18,887 scored requests);
  a second-use admission rule added +1.214 to +2.742 points of simulated token reuse over LRU (simulated reuse only,
  not latency, not a contest score).
- Found that the gain almost vanished (+0.038, -0.105, -0.245 points) after removing 10,938 requests that matched the
  tuning trace; kept LRU as the default because the rule passed only 4 of 6 checks fixed in advance.
- Checked the simulator against an independent reference implementation (4,800 request-level checks) and stress-tested
  hash collisions with a 64 KiB versus 4 KiB history table and 10 block-ID relabelings.

## Be ready for these follow-ups

- *"Is this result good?"* As a product result, no: the rule did not survive the overlap check, so the honest outcome
  is "keep LRU". As an engineering result, yes: the plan was fixed before the test, and the check caught a gain that
  would not have held.
- *"What was your part?"* I worked with an AI assistant on code and writing. I decided the test plan, for example
  to freeze the horizon on the conversation trace and to require wins at all three sizes on the filtered panel. The
  reason: without a rule fixed in advance, I would be tempted to call 4 of 6 "good enough".
- *"How would you measure real latency?"* Run a real engine (for example vLLM with prefix caching) on the same trace,
  same memory budget, and compare p95 time to first token, including the cost of the admission table.
- *"Why not just use more cache memory?"* Memory is the fixed budget in the question. And here LRU already used extra
  memory well: 89.081% to 89.367% from 128 to 2,048 blocks on the filtered trace.

## Where every number comes from

`recorded.json` rows below are the rows with `seconds = 300` and `kib = 64` unless the row says otherwise. Changes
in pp are `change × 100`; shares in % are `fraction × 100`. `replay.json` shares are means over the 10 seeds of one
setting.

| Number | Meaning | Source |
|---|---|---|
| 3 traces | recorded traces replayed | `recorded.json -> panels` keys conversation, toolagent, synthetic (filtered is a subset) |
| 4 tenants | tenants in made-up traffic | `tenant.json -> [*] -> lru -> tenant_misses` (4 keys) |
| 300 s | chosen reuse horizon | `recorded.json -> seconds` |
| -0.150 / +1.208 / +1.426 pp | mean development gain for 10 / 60 / 300 s | `recorded.json -> development -> 10 / 60 / 300` |
| 128 / 512 / 2,048 | cache sizes in blocks | `recorded.json -> panels -> * -> capacity` |
| +2.742 / +1.718 / +1.214 pp | tool-agent change at 128 / 512 / 2,048 | `recorded.json -> panels -> toolagent -> change` |
| 10,938 | tool-agent requests removed by the overlap screen (also the shared triples) | `recorded.json -> excluded` and `-> shared_triples` |
| +0.038 / -0.105 / -0.245 pp | filtered change at 128 / 512 / 2,048 | `recorded.json -> panels -> filtered -> change` |
| 4 of 6 | required comparisons with change > 0 (tool-agent + filtered, 64 KiB) | count over `recorded.json -> panels -> toolagent/filtered -> change`; `advance = false` |
| 33.335% | LRU reuse, tool-agent, 128 blocks | `recorded.json -> panels -> toolagent -> [128] -> lru -> fraction` |
| 11.81% / 15.48% | LRU / second use, 64 users, 128 blocks | `replay.json -> active 64, capacity 128 -> lru/twice -> hit` |
| 22.25% / 21.02% | LRU / second use, 64 users, 512 blocks | `replay.json -> active 64, capacity 512 -> lru/twice -> hit` |
| 10 of 10 groups | groups where rule beat LRU, tool-agent 128 | `recorded.json -> panels -> toolagent -> [128] -> group_change` (10 values > 0) |
| 268 | resident blocks under the rule, filtered, 512 and 2,048 | `recorded.json -> panels -> filtered -> [512], [2048] -> candidate -> resident` |
| 89.122% | rule's reuse, filtered, 512 and 2,048 | `recorded.json -> panels -> filtered -> [512], [2048] -> candidate -> fraction` |
| 89.081% / 89.367% | LRU reuse, filtered, 128 / 2,048 | `recorded.json -> panels -> filtered -> [128] / [2048] -> lru -> fraction` |
| 216,888 | history-table collisions, tool-agent 128, 64 KiB | `recorded.json -> panels -> toolagent -> [128] -> candidate -> collisions` |
| 64 KiB / 4 KiB | history table size | `recorded.json -> panels -> * -> kib` (and `candidate -> history_bytes` 65536 / 4096) |
| -1.110 pp | tool-agent change at 2,048 with 4 KiB table | `recorded.json -> panels -> toolagent -> [2048, kib 4] -> change` |
| 10 relabelings | block-ID permutations | `diagnostic.json -> replay -> [*] -> permuted` (10 values) |
| -0.185 to +0.076 pp | range over relabelings, tool-agent 2,048 | `diagnostic.json -> replay -> [toolagent, 2048] -> permuted` min / max |
| 4,721 / 18,887 | warm-up / scored requests, tool-agent | `recorded.json -> panels -> toolagent -> [*] -> lru -> warm / scored` |
| 4.01% / 4.81% | LRU / equal shares, 8 users, 128 blocks | `replay.json -> active 8, capacity 128 -> lru/partition -> hit` |
| 16.07% / 14.37% | LRU / equal shares, 8 users, 512 blocks | `replay.json -> active 8, capacity 512 -> lru/partition -> hit` |
| 4,800 | request checks where reference and simulator agreed | `diagnostic.json -> reference` (6 values of 800, summed) |

"""AgentX Weka traces: load, split, turn blocks into tokens, and simulate an LRU prefix cache.

Standard library only. Used by agentx_plan.py (choose subset and sizes before any run),
agentx_server.py (replay against a real SGLang server) and agentx_compare.py (simulators and error).

Scaling: every 64-token block of the trace becomes ONE token id, so a request of B blocks is a
prompt of B tokens. Block hashes are local to one trace, so the token id depends on (trace, hash).
Results are therefore "scaled": cache sizes are in blocks (= tokens of the small model).
"""
import hashlib
import json
from pathlib import Path

DATA_SHA256 = "d9e30ba2120d624cb5818a7b19f0150b1181b18ba2e4fe0c05c64218713eed33"
DATA_REVISION = "ae1ab9b568b8b5896c561692c40a6703cf5f8525"
TOKEN_LOW, TOKEN_SPAN = 100, 149_900  # ordinary Qwen2.5 token ids, no special tokens


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load(path, check=True):
    """All traces, sorted by id. Each trace: dict(id, num, requests=[(t, session, hash_ids)])."""
    if check and sha256_file(path) != DATA_SHA256:
        raise ValueError("unexpected file: SHA-256 differs from the pinned revision")
    traces = []
    with open(path) as f:
        for line in f:
            traces.append(flatten(json.loads(line)))
    traces.sort(key=lambda tr: tr["id"])
    return traces


def flatten(raw):
    """Main-agent requests plus subagent requests (subagent time = start + own offset)."""
    out = []
    for q in raw["requests"]:
        if "requests" in q:  # a subagent: its own conversation inside the same trace
            for s in q["requests"]:
                if s.get("hash_ids"):
                    out.append((q["t"] + s["t"], "sub:" + q["agent_id"], tuple(s["hash_ids"])))
        elif q.get("hash_ids"):
            out.append((q["t"], "main", tuple(q["hash_ids"])))
    return dict(id=raw["id"], num=int(raw["id"].split("_")[1]), requests=out)


def is_heldout(trace_id):
    """Fixed before any result: held-out when the first hex digit of SHA-256(id) is 8-f."""
    return hashlib.sha256(trace_id.encode()).hexdigest()[0] in "89abcdef"


def schedule(traces):
    """One global request order: all traces start at time 0, order by (time, trace, position).

    Requests are sent one at a time in this order, so every session is closed-loop
    (turn t+1 is sent after turn t returned) and server and simulator see the same order.
    """
    rows = []
    for tr in traces:
        for pos, (t, session, blocks) in enumerate(tr["requests"]):
            rows.append((t, tr["num"], pos, tr["id"], session, blocks))
    rows.sort(key=lambda r: r[:3])
    return [dict(trace=r[3], num=r[1], pos=r[2], session=r[4], blocks=r[5]) for r in rows]


def _mix(x):
    """splitmix64 finaliser: a fixed, well-spread hash of a 64-bit integer."""
    x = (x + 0x9E3779B97F4A7C15) & 0xFFFFFFFFFFFFFFFF
    x = ((x ^ (x >> 30)) * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
    x = ((x ^ (x >> 27)) * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF
    return x ^ (x >> 31)


def tokens(num, blocks, namespace=True):
    """Block hashes -> token ids. With namespace=False, equal local hashes collide across traces."""
    base = (num << 32) if namespace else 0
    return [TOKEN_LOW + _mix(base | h) % TOKEN_SPAN for h in blocks]


def _common(key, toks, i):
    """Length of the common prefix of key and toks[i:]."""
    m = min(len(key), len(toks) - i)
    if key[:m] == toks[i:i + m]:
        return m
    n = 0
    while key[n] == toks[i + n]:
        n += 1
    return n


class Node:
    __slots__ = ("key", "children", "parent", "last", "lock")

    def __init__(self, key, parent, now):
        self.key, self.children, self.parent, self.last, self.lock = key, {}, parent, now, 0


class RadixLRU:
    """Token radix tree with LRU eviction, modelled on SGLang's radix cache.

    whole_node=True : evict whole least-recently-used leaf nodes until enough room (SGLang-style).
    whole_node=False: trim only as many tokens as needed from the LRU leaf (token-granular LRU).
    keep_last=True  : at most len(prompt)-1 tokens can hit (SGLang always computes the last token).
    """

    def __init__(self, capacity, whole_node=True, keep_last=True, chunk=None):
        if capacity <= 0 or (chunk is not None and chunk <= 0):
            raise ValueError("capacity and chunk must be positive")
        self.capacity, self.whole_node, self.keep_last = capacity, whole_node, keep_last
        self.chunk = chunk
        self.clock = 0
        self.root = Node((), None, 0)
        self.root.lock = 1
        self.used = 0

    def _tick(self):
        self.clock += 1
        return self.clock

    def _split(self, child, n):
        """Split child so its first n tokens become a new parent node."""
        top = Node(child.key[:n], child.parent, child.last)
        top.lock = child.lock
        child.parent.children[child.key[0]] = top
        child.key = child.key[n:]
        child.parent = top
        top.children[child.key[0]] = child
        return top

    def _walk(self, toks, now):
        """Longest cached prefix; refresh times; split at the end of the match. Returns (len, path)."""
        node, i, path = self.root, 0, [self.root]
        node.last = now
        while i < len(toks) and toks[i] in node.children:
            child = node.children[toks[i]]
            child.last = now
            k = child.key
            n = _common(k, toks, i)
            partial = n < len(k)
            if partial:
                child = self._split(child, n)
            path.append(child)
            i += n
            node = child
            if partial:
                break
        return i, path

    def _evict(self, need, locked):
        """Free at least `need` tokens from unlocked leaves, least recently used first."""
        freed = 0
        while freed < need:
            leaves = [n for n in self._leaves() if n not in locked]
            if not leaves:
                raise RuntimeError("cache too small for this request")
            leaf = min(leaves, key=lambda n: n.last)
            if self.whole_node or len(leaf.key) <= need - freed:
                del leaf.parent.children[leaf.key[0]]
                freed += len(leaf.key)
                self.used -= len(leaf.key)
            else:
                cut = need - freed
                leaf.key = leaf.key[:-cut]
                freed += cut
                self.used -= cut
        return freed

    def _leaves(self):
        stack = list(self.root.children.values())
        while stack:
            n = stack.pop()
            if n.children:
                stack.extend(n.children.values())
            else:
                yield n

    def request(self, toks):
        """Serve one prompt. Returns the number of cached (hit) tokens."""
        toks = tuple(toks)
        if len(toks) > self.capacity:
            raise ValueError("prompt longer than the cache")
        limit = len(toks) - 1 if self.keep_last else len(toks)
        hit, path = self._walk(toks[:limit], self._tick())
        locked = set(path)
        # Chunked prefill: new tokens are computed in chunks; after each chunk the prompt so far
        # is inserted into the tree, which leaves node boundaries at hit + k * chunk.
        ends = list(range(hit + self.chunk, len(toks), self.chunk)) if self.chunk else []
        start = hit
        for end in ends + [len(toks)]:
            free = self.capacity - self.used
            if end - start > free:
                self._evict(end - start - free, locked)
            locked |= set(self._insert(toks[:end], self._tick()))
            start = end
        return hit

    def _insert(self, toks, now):
        """Insert toks; returns the nodes on its path (so the caller can protect them)."""
        node, i, path = self.root, 0, [self.root]
        while i < len(toks):
            node.last = now
            child = node.children.get(toks[i])
            if child is None:
                new = Node(toks[i:], node, now)
                node.children[toks[i]] = new
                self.used += len(toks) - i
                path.append(new)
                return path
            k = child.key
            n = _common(k, toks, i)
            if n < len(k):
                child = self._split(child, n)
            i += n
            node = child
            path.append(node)
        node.last = now
        return path


def replay(schedule_rows, capacity, whole_node=True, keep_last=True, namespace=True, chunk=None):
    """Simulated cached tokens for every request in order."""
    cache = RadixLRU(capacity, whole_node=whole_node, keep_last=keep_last, chunk=chunk)
    return [cache.request(tokens(r["num"], r["blocks"], namespace)) for r in schedule_rows]


def hit_rate(cached, prompt):
    return sum(cached) / sum(prompt)


if __name__ == "__main__":
    import sys
    trs = load(Path(sys.argv[1]))
    print(len(trs), "traces", sum(len(t["requests"]) for t in trs), "requests")

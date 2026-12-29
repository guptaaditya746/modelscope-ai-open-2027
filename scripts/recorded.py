"""Serial request replay with fixed-width, tenant-scoped admission history."""
import argparse
from array import array
from collections import OrderedDict, Counter
import hashlib
import json
from pathlib import Path
import statistics
import time

BLOCK = 512
SIZES = (128, 512, 2048)
HORIZONS = (10, 60, 300)
MANIFEST = Path(__file__).with_name("traces.json")


def load(folder, name, exclude=None):
    raw = (folder / name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != json.loads(MANIFEST.read_text())["files"][name]:
        raise ValueError("unverified input")
    records = []
    for line in raw.splitlines():
        obj = json.loads(line)
        signature = (obj["timestamp"], obj["input_length"],obj["output_length"])
        if any(type(x) is not int or x < 0 for x in signature) or not signature[1]:
            raise ValueError("invalid arrival or length")
        if exclude and signature in exclude:
            continue
        blocks = obj["hash_ids"]
        if len(blocks) != (signature[1]+BLOCK-1)//BLOCK or any(type(x) is not int or x < 0 for x in blocks):
            raise ValueError("invalid block sequence")
        records.append((signature,blocks))
    records.sort(key=lambda row:row[0][0])
    # Canonicalize the chain offline. An equal suffix under another parent cannot hit.
    ids = {}
    requests = []
    for (timestamp, length, _), blocks in records:
        parent = 0
        path = []
        for index in range(length//BLOCK):
            edge = (parent,blocks[index])
            parent = ids.setdefault(edge,len(ids)+1)
            path.append(parent)
        requests.append((timestamp,0,length,tuple(path)))
    return requests,Counter(sig for sig,_ in records)


class Cache:
    def __init__(self, capacity, horizon=None, kib=64):
        if capacity <= 0 or (horizon is not None and horizon<=0) or kib not in (4,64):
            raise ValueError("invalid budget")
        self.capacity = capacity
        self.resident = OrderedDict()
        self.expiry = None if horizon is None else horizon*1000
        self.index = array("Q",[0])*(0 if horizon is None else kib*1024//8)
        if self.index.itemsize != 8:
            raise RuntimeError("expected 64-bit counters")
        self.replacements = 0
        self.last = -1

    def request(self, now, tenant, blocks):
        if now < self.last or not 0 <= tenant < 2**32:
            raise ValueError("invalid namespace or reversed clock")
        self.last = now
        # Resolve all hits against pre-request state and protect the path.
        path = []
        hits = 0
        eligible = True
        for depth, block in enumerate(blocks):
            if depth >= self.capacity:
                break
            if not 0 < block < 2**32:
                raise ValueError("invalid block key")
            key = tenant << 32 | block
            stored = key in self.resident
            if stored:
                if hits != depth:
                    raise RuntimeError("missing ancestor")
                hits += 1
            if self.expiry is not None:
                # The full key comparison turns a collision into lost history.
                slot = 2*(hash((tenant,block)) & (len(self.index)//2-1))
                prev = self.index[slot]
                repeat = prev == key and now-self.index[slot+1] <= self.expiry
                if prev and prev != key:
                    self.replacements += 1
                self.index[slot] = key
                self.index[slot+1] = now
                eligible = eligible and (stored or repeat)
            if eligible:
                path.append(key)
        # Within a request parents are more recent than their children.
        # Move resident ancestors first so eviction can never orphan a suffix.
        for key in reversed(path[:hits]):
            self.resident.move_to_end(key)
        for key in path[hits:]:
            if len(self.resident)==self.capacity:
                self.resident.popitem(last=False)
            self.resident[key] = None
        for key in reversed(path):
            self.resident.move_to_end(key)
        return hits*BLOCK


def replay(requests, capacity, horizon=None, kib=64):
    cache = Cache(capacity,horizon,kib)
    warm = len(requests)//5
    totals = [0]*10
    saved = [0]*10
    misses = []
    per_tenant = {}
    for i,(now,tenant,length,blocks) in enumerate(requests):
        if length <= 0 or len(blocks)!=length//BLOCK:
            raise ValueError("credit complete blocks only")
        hit = cache.request(now,tenant,blocks)
        if i < warm:
            continue
        group = (i-warm)*10//(len(requests)-warm)
        totals[group] += length
        saved[group] += hit
        misses.append(length-hit)
        part = per_tenant.setdefault(tenant, [0,0])
        part[0] += length
        part[1] += hit
    if not misses:
        raise ValueError("empty evaluation")
    return dict(scored=len(misses), warm=warm, saved=sum(saved), total=sum(totals),
                fraction=sum(saved)/sum(totals), p95=sorted(misses)[(95*len(misses)-1)//100],
                group_saved=saved, group_total=totals, history_bytes=cache.index.itemsize*len(cache.index),
                collisions=cache.replacements, resident=len(cache.resident),
                tenant_misses={k:v-h for k,(v,h) in per_tenant.items()})


def table(requests, locked=None):
    rows = []
    for budget in SIZES:
        base = replay(requests,budget)
        for seconds in HORIZONS if locked is None else (locked,):
            for kib in (64,4):
                arm = replay(requests,budget,seconds,kib)
                if base["group_total"] != arm["group_total"]:
                    raise ValueError("different scored requests")
                groups = [(a-b)/n for a,b,n in zip(arm["group_saved"],base["group_saved"],arm["group_total"]) if n]
                rows.append(dict(capacity=budget,seconds=seconds,kib=kib,lru=base,candidate=arm,
                                 change=arm["fraction"]-base["fraction"],group_change=groups))
    return rows


def select(rows):
    means = {}
    for h in HORIZONS:
        entries = [r for r in rows if r["seconds"]==h and r["kib"]==64]
        if sorted(r["capacity"] for r in entries)!=list(SIZES):
            raise ValueError("incomplete development grid")
        means[h] = statistics.mean(r["change"] for r in entries)
    return max(HORIZONS,key=means.get), means


def stress(horizon):
    from prefix import generate, replay as old
    output = []
    for active in (8,64):
        for seed in range(10):
            trace = generate(seed,active)
            numbered = {}
            rows = []
            for t,(tenant,blocks) in enumerate(trace):
                path = tuple(numbered.setdefault(blocks[:i+1],len(numbered)+1) for i in range(len(blocks)))
                rows.append((t*100,tenant,len(path)*BLOCK,path))
            for cap in (128,512):
                baseline = replay(rows,cap)
                candidate = replay(rows,cap,horizon)
                output.append(dict(seed=seed,active=active,capacity=cap,change=candidate["fraction"]-baseline["fraction"],
                                   lru=baseline,candidate=candidate,old_second_use=old(trace,cap,"twice")["hit"]))
    return output


def save(name, report):
    p = Path(name)
    tmp = p.with_suffix('.tmp')
    tmp.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    tmp.replace(p)


def study(folder):
    start = time.monotonic()
    dev, sig = load(folder,"conversation_trace.jsonl")
    grid = table(dev)
    horizon,means = select(grid)
    print("locked",horizon,means,flush=True)
    save("runs/frozen.json",dict(seconds=horizon,means=means))
    held, other = load(folder,"toolagent_trace.jsonl")
    clean, _ = load(folder,"toolagent_trace.jsonl",sig)
    synthetic, _ = load(folder,"synthetic_trace.jsonl")
    panels = dict(conversation=grid, toolagent=table(held,horizon),
                  filtered=table(clean,horizon),synthetic=table(synthetic,horizon))
    complete = []
    for name in ("toolagent","filtered"):
        complete.extend(r["change"] for r in panels[name] if r["kib"]==64)
    if len(complete)!=6:
        raise ValueError("missing contrasts")
    record = dict(seconds=horizon,development=means,shared_triples=sum((sig&other).values()),
                  excluded=len(held)-len(clean),advance=all(v>0 for v in complete),panels=panels)
    save("results/recorded.json",record)
    print("panels",time.monotonic()-start,flush=True)
    save("results/tenant.json",stress(horizon))
    print("total",time.monotonic()-start,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("folder",type=Path)
    study(parser.parse_args().folder)

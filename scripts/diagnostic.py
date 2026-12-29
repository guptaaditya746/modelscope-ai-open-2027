"""Post-selection checks. Slow leaf reference, capacity effects and history collisions."""
import argparse
import json
from pathlib import Path
import random

from recorded import BLOCK, Cache, load, replay, SIZES, save


def reference(requests, cap, horizon):
    """Use explicit leaf selection and dictionary history instead of ordered eviction."""
    actual = Cache(cap,horizon)
    age = {}
    parent = {}
    memory = {}
    for step,(now,namespace,_,path) in enumerate(requests):
        path = path[:cap]
        lineage = [(namespace,block) for block in path]
        n = 0
        for key in lineage:
            if key not in age:
                break
            n += 1
        repeat = []
        for depth,key in enumerate(lineage):
            slot = hash(key)%4096
            prev,t = memory.get(slot,(None,0))
            repeat.append(horizon is None or (prev==key and now-t<=horizon*1000))
            memory[slot] = key,now
            parent[key] = lineage[depth-1] if depth else None
        keep = set(lineage[:n])
        for depth,key in enumerate(lineage):
            if depth>=n and not repeat[depth]:
                break
            keep.add(key)
            age[key] = (step,-depth)
        while len(age)>cap:
            internal = {parent[x] for x in age}
            victim = min((k for k in age if k not in internal and k not in keep),key=age.get)
            del age[victim]
        observed = actual.request(now,namespace,path)
        if observed != n*BLOCK or set(age)!={(k >> 32,k & 0xffffffff) for k in actual.resident}:
            raise AssertionError((step,n,observed))
    return len(requests)


def relabel(rows,seed):
    """Permute offline block IDs bijectively and preserve all reuse relationships."""
    rng = random.Random(seed)
    ids = sorted({b for _,_,_,path in rows for b in path})
    perm = ids.copy()
    rng.shuffle(perm)
    mapping = dict(zip(ids,perm))
    return [(t,z,n,tuple(mapping[b] for b in p)) for t,z,n,p in rows]


def run(root):
    primary = json.loads(Path("results/recorded.json").read_text())
    seconds = primary["seconds"]
    dev, sig = load(root,"conversation_trace.jsonl")
    study = []
    for name,exclude in (("toolagent",None),("filtered",sig)):
        trace,_ = load(root,"toolagent_trace.jsonl",exclude)
        rows = [r for r in primary["panels"][name] if r["kib"]==64]
        if len(rows)!=3:
            raise ValueError("incomplete study")
        for r in rows:
            cap = r["capacity"]
            if json.loads(json.dumps(replay(trace,cap))) != r["lru"] or json.loads(json.dumps(replay(trace,cap,seconds))) != r["candidate"]:
                raise ValueError("primary replay changed")
            changes = []
            for salt in range(10):
                sample = relabel(trace,720+salt)
                alternative = replay(sample,cap,seconds)
                changes.append(alternative["fraction"] - r["lru"]["fraction"])
            study.append(dict(panel=name,capacity=cap,permuted=changes,
                              long_history=replay(trace,cap,86400)["fraction"]-r["lru"]["fraction"],
                              lru_missed_tokens=r["lru"]["total"]-r["lru"]["saved"]))
            print(name,cap,flush=True)
    ref = {}
    for cap in (1,17,128):
        for h in (None,seconds):
            ref[f"{cap}-{h}"] = reference(dev[:800],cap,h)
    save("results/diagnostic.json",dict(replay=study,reference=ref))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("folder",type=Path)
    run(p.parse_args().folder)

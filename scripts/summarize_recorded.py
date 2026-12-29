"""Regenerate the trace report, diagnostics and paired change figure."""
from pathlib import Path
import json
import statistics
from xml.sax.saxutils import escape

NAMES = {"conversation":"Conversation","toolagent":"Tool-agent","filtered":"Overlap removed","synthetic":"Synthetic"}


def selected(data):
    for name in NAMES:
        arms = [r for r in data["panels"][name] if r["kib"]==64 and r["seconds"]==data["seconds"]]
        if len(arms)!=3:
            raise ValueError("unmatched locked contrasts")
        yield name,arms


def plot(data):
    lines=['<svg xmlns="http://www.w3.org/2000/svg" width="980" height="486" viewBox="0 0 980 486">',
           '<title>Token reuse change against LRU on recorded and synthetic traces</title>',
           '<rect width="980" height="486" fill="#ffffff"/>',
           '<g fill="#132f40" font-family="sans-serif" font-size="16">',
           '<text x="24" y="35" font-size="23" font-weight="bold">The observed gain depends on which traffic is replayed</text>',
           '<text x="24" y="62">Change in reused input tokens versus LRU, percentage points. Both policies use the same block budget.</text>']
    for i,(name,arms) in enumerate(selected(data)):
        x=180+228*i
        lines.append(f'<text x="{x}" y="104" text-anchor="middle" font-weight="bold">{escape(NAMES[name])}</text>')
        for j,r in enumerate(arms):
            value=100*r["change"]
            y=169+j*108
            if i==0:
                lines.append(f'<text x="18" y="{y+6}" font-weight="bold">{r["capacity"]}</text>')
            x=180+228*i
            endpoint=x+value*31
            color="#006862" if value>0 else "#ab391d"
            lines.append(f'<path d="M{x} {y-33} V{y+33}" stroke="#708695" stroke-width="1.5"/>')
            lines.append(f'<path d="M{x} {y} H{endpoint:.2f}" stroke="{color}" stroke-width="14"/>')
            lines.append(f'<text x="{x}" y="{y-17}" fill="{color}" font-weight="bold" text-anchor="middle">{value:+.3f}</text>')
    lines.append('<text x="18" y="104">Blocks</text>')
    lines.append('<text x="24" y="458">Right of zero favors bounded admission. The filtered replay removes matching request signatures before warm-up.</text>')
    return "\n".join(lines+['</g>','</svg>',''])


def render(data,diagnostic,tenant):
    rows = dict(selected(data))
    seconds = data['seconds']
    lines = ["# Second-use admission on recorded requests","",
             f"The {seconds}-second filter passed {sum(r['change']>0 for key in ('toolagent','filtered') for r in rows[key])}/6 required contrasts. "
             "Keep LRU as the default. Positive deltas mean more prompt tokens reused.",
             "", "![Changes by workload and capacity](../docs/figures/recorded.svg)", "",
             "## Decision table","",
             "| Workload | Block slots | Warm / scored | LRU | Filter | Change (pp) | Saved tokens vs LRU | p95 missed tokens, LRU → filter | Positive groups / 10 |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for name, grid in rows.items():
        for r in grid:
            a,b = r["lru"],r["candidate"]
            lines.append(f'| {NAMES[name]} | {r["capacity"]:,} | {a["warm"]:,} / {a["scored"]:,} | {100*a["fraction"]:.3f}% | {100*b["fraction"]:.3f}% | {100*r["change"]:+.3f} | {b["saved"]-a["saved"]:+,} | {a["p95"]:,} → {b["p95"]:,} | {sum(x>0 for x in r["group_change"])} |')
    lines.extend(["","The denominator is the sum of input lengths. Each prefix hit credits 512 tokens. Groups are consecutive request deciles after warm-up, sharing the same evolving state. They show temporal variation within a trace. The p95 is over requests and uses residual prompt tokens.", "",
                  f'The two recorded files share {data["shared_triples"]:,} arrival/input/output triples with multiplicity. The filter excluded {data["excluded"]:,} tool-agent rows matching any development signature. The remaining requests have a very different LRU hit rate. The change in mix prevents treating the gap between panels as a causal estimate of overlap.',
                  "", "## Development and memory","",
                  "Mean development changes at 64 KiB, equally weighted across capacities: "+", ".join(f"{h} s ({100*x:+.3f} pp)" for h,x in data["development"].items())+".",
                  "", "| Workload | Capacity | 4 KiB | 64 KiB | 64 KiB collisions |", "|---|---:|---:|---:|---:|"])
    for name, grid in rows.items():
        for r in grid:
            smaller=next(x for x in data["panels"][name] if x["seconds"]==seconds and x["capacity"]==r["capacity"] and x["kib"]==4)
            lines.append(f'| {NAMES[name]} | {r["capacity"]} | {100*smaller["change"]:+.3f} | {100*r["change"]:+.3f} | {r["candidate"]["collisions"]:,} |')
    lines.extend(["","## Post-hoc checks","",
                  "History collisions depend on block identifiers. Ten deterministic relabelings preserve prefix equality and request order. The range is a stress test. The 24-hour column keeps the same table and removes expiry within the recorded time range.",
                  "", "| Workload | Capacity | Relabeled range (pp) | 24 h (pp) |", "|---|---:|---:|---:|"])
    for row in diagnostic["replay"]:
        low,high=min(row["permuted"]),max(row["permuted"])
        lines.append(f'| {NAMES[row["panel"]]} | {row["capacity"]} | {100*low:+.3f} to {100*high:+.3f} | {100*row["long_history"]:+.3f} |')
    lines.extend(["", f'An independent implementation selected the oldest eligible leaf explicitly. It agreed on hits and resident identities in {sum(diagnostic["reference"].values()):,} request checks across three capacities with and without admission filtering.',
                  "", "## Tenant stress test","",
                  "Four synthetic tenants use disjoint namespaces, a shared cache and simulated interarrival times of 100 ms. Ten paired seeds per setting. The worst tenant is the one with the largest absolute count of missed tokens within a run. The previously published second-use simulator averages over its entire trace with different eviction and no history limit, so its score stays out of these contrasts.",
                  "", "| Active slots | Capacity | Mean change (pp) | Paired seed range (pp) | Worst-tenant misses decreased |",
                  "|---:|---:|---:|---:|---:|"])
    for active,cap in sorted({(x["active"],x["capacity"]) for x in tenant}):
        group = [r for r in tenant if r["active"]==active and r["capacity"]==cap]
        delta = [100*r["change"] for r in group]
        wins = sum(max(r["candidate"]["tenant_misses"].values())<max(r["lru"]["tenant_misses"].values()) for r in group)
        lines.append(f'| {active} | {cap} | {statistics.mean(delta):+.3f} | {min(delta):+.3f} to {max(delta):+.3f} | {wins}/{len(group)} |')
    return "\n".join(lines)+"\n"


if __name__=="__main__":
    data,check,tenants=[json.loads(Path(f"results/{x}.json").read_text()) for x in ("recorded","diagnostic","tenant")]
    Path("results/recorded.md").write_text(render(data,check,tenants))
    Path("docs/figures/recorded.svg").write_text(plot(data))

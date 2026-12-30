"""Draw docs/figures/agentx.png from results/agentx.json (needs matplotlib)."""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

COLORS = {"sglang_like": "#2a6fdb", "sglang_like_nochunk": "#7fb0f0", "token_lru": "#e07b00",
          "naive": "#9a9a9a"}
LABELS = {"sglang_like": "SGLang-like: whole-node LRU + chunk boundaries (frozen)",
          "sglang_like_nochunk": "same, without chunk boundaries",
          "token_lru": "token-level LRU", "naive": "naive (no trace namespace)"}
MARKERS = ["o", "s", "^", "D"]


def pool(row):
    """Real pool size(s) of the server runs; SGLang can give less than requested."""
    p = sorted(set(row["server_pool_tokens"]))
    return f"{p[0]:,}" if len(p) == 1 else " / ".join(f"{x:,}" for x in p)


def main():
    res = json.loads(Path("results/agentx.json").read_text())
    group = "heldout" if "heldout" in res else "dev"
    sizes = res[group]["sizes"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 6.4))

    # Left: one point per held-out trace and cache size, real (x) against SGLang-like simulator (y).
    for k, row in enumerate(sizes):
        real = row["real_per_trace_mean"]
        sim = row["sims"]["sglang_like"]["per_trace"]
        xs = [100 * real[t] for t in real]
        ys = [100 * sim[t] for t in real]
        ax1.scatter(xs, ys, s=22, marker=MARKERS[k], alpha=0.75, label=f"{pool(row)} tokens")
    ax1.plot([0, 100], [0, 100], color="black", lw=1)
    ax1.fill_between([0, 100], [-2, 98], [2, 102], color="green", alpha=0.15, label="±2 pp band")
    ax1.set_xlim(0, 100)
    ax1.set_ylim(0, 100)
    ax1.set_xlabel("Real SGLang hit rate per trace (%)")
    ax1.set_ylabel("Simulated hit rate per trace (%)")
    ax1.set_title(f"{'Held-out' if group == 'heldout' else 'Development'} traces: SGLang-like simulator vs real server")
    ax1.legend(title="cache size", fontsize=8, loc="upper left")

    # Right: signed error per cache size for each simulator, with the ±2 pp pass band.
    x = range(len(sizes))
    width = 0.2
    for j, name in enumerate(COLORS):
        errs = [row["sims"][name]["error_pp"] for row in sizes]
        bars = ax2.bar([i + (j - 1.5) * width for i in x], errs, width, color=COLORS[name], label=LABELS[name])
        for b, e in zip(bars, errs):
            if abs(e) < 0.005:
                continue  # exact zeros are stated once in the title instead
            ax2.annotate(f"{e:+.2f}", (b.get_x() + b.get_width() / 2, e), ha="center",
                         va="bottom" if e >= 0 else "top", fontsize=7)
    ax2.axhspan(-2, 2, color="green", alpha=0.15)
    ax2.axhline(0, color="black", lw=0.8)
    ax2.set_yscale("symlog", linthresh=2)  # linear inside ±2 pp, log outside (naive errors are large)
    ticks = [-3, -2, -1, 0, 1, 2, 5, 10, 25]
    ax2.set_yticks(ticks)
    ax2.set_yticklabels([f"{t:+d}" if t else "0" for t in ticks])
    ax2.set_ylim(-4, 40)
    ax2.set_xticks(list(x))
    ax2.set_xticklabels([f"{pool(r)}\nreal {100 * r['real_mean']:.1f}%" for r in sizes])
    ax2.set_xlabel("Cache size in tokens (and real hit rate, mean of 3 server runs)")
    ax2.set_ylabel("Simulated minus real hit rate (pp)")
    ax2.set_title("Error per cache size (green = within ±2 pp)\nfrozen simulator: 0.00 pp at every size (no bar)",
                  fontsize=10)
    ax2.legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=2)
    fig.suptitle("AgentX Weka traces (first 100, scaled: 1 block = 1 token), Qwen2.5-0.5B on SGLang 1.0.1, LRU",
                 fontsize=11)
    fig.tight_layout()
    Path("docs/figures").mkdir(parents=True, exist_ok=True)
    fig.savefig("docs/figures/agentx.png", dpi=130)


if __name__ == "__main__":
    main()

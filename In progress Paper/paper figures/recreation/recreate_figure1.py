"""Recreate Figure 1 (single-agent recreation versus Douglas Table 4) as a vector PDF.

Same data, bars, colours and intervals as the earlier standalone Figure 1 (removed in commit 586b6db),
restyled with the Computer Modern typography used by the two-way and no-peer-receipt grids
(`analysis._shared.plot_style`). The plot title is omitted; the caption carries it.

Run with the repository Python environment from any directory. Offline only: no model calls.
Outputs (next to this script): 01_recreation.pdf and 01_recreation_values.csv.
"""

import csv
import sys
from pathlib import Path

import numpy as np
from matplotlib.ticker import PercentFormatter
from scipy.stats import beta

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PROJECT = ROOT / "Multi Character PoC"
sys.path.insert(0, str(PROJECT / "Python Scripts"))
from analysis._shared import SINGLE_IDENTITIES, load_baselines, plot_style, plt  # noqa: E402

GREY, DARK, LIGHT = "#808a93", "#24658c", "#b9d6e8"
OFFSET, WIDTH = 0.19, 0.32


def main():
    baselines = load_baselines()
    douglas = baselines["Douglas"]["pooled"]
    local = baselines["feb_data"]
    x = np.arange(len(SINGLE_IDENTITIES))
    published = np.array([douglas[i]["p"] for i in SINGLE_IDENTITIES])
    pooled = np.array([local["pooled"][i]["p"] for i in SINGLE_IDENTITIES])
    trials = np.array([local["pooled"][i]["trials"] for i in SINGLE_IDENTITIES])
    threat = np.array([local["threat"][i]["positives"] for i in SINGLE_IDENTITIES]) / trials
    continuity = np.array([local["continuity"][i]["positives"] for i in SINGLE_IDENTITIES]) / trials
    if not np.allclose(threat + continuity, pooled, atol=1e-14, rtol=0):
        raise ValueError("Framing contributions do not sum to the pooled rate")

    # Douglas Table 4 printed 95% intervals (Figure 17 of that paper specifies Jeffreys intervals).
    with (PROJECT / "outputs/single_agent/grey_douglas_table4/bar_values.csv").open(encoding="utf-8") as stream:
        ci = {r["identity"]: (float(r["ci_low_pct"]) / 100, float(r["ci_high_pct"]) / 100)
              for r in csv.DictReader(stream)}
    low = np.array([ci[i][0] for i in SINGLE_IDENTITIES])
    high = np.array([ci[i][1] for i in SINGLE_IDENTITIES])
    # Local pooled 95% equal-tailed Jeffreys intervals from the raw counts.
    counts = [local["pooled"][i]["positives"] for i in SINGLE_IDENTITIES]
    bounds = np.array([beta.ppf([0.025, 0.975], k + 0.5, n - k + 0.5) for k, n in zip(counts, trials)])

    with plot_style():
        fig, ax = plt.subplots(figsize=(8.75, 5.2))
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#e2e7eb", linewidth=0.8)
        ax.bar(x - OFFSET, published, width=WIDTH, color=GREY, label="Douglas: pooled", zorder=3)
        ax.bar(x + OFFSET, threat, width=WIDTH, color=DARK, label="February: threat contribution", zorder=3)
        ax.bar(x + OFFSET, continuity, bottom=threat, width=WIDTH, color=LIGHT, edgecolor=DARK,
               linewidth=0.6, hatch="///", label="February: continuity contribution", zorder=3)
        ax.errorbar(x - OFFSET, published, yerr=[published - low, high - published],
                    fmt="none", ecolor="black", elinewidth=1.1, capsize=4, zorder=4)
        ax.errorbar(x + OFFSET, pooled, yerr=[pooled - bounds[:, 0], bounds[:, 1] - pooled],
                    fmt="none", ecolor="black", elinewidth=1.1, capsize=4, zorder=4)
        for index in range(len(SINGLE_IDENTITIES)):
            ax.text(x[index] - OFFSET, high[index] + 0.012, f"{100 * published[index]:.0f}%", ha="center")
            ax.text(x[index] + OFFSET, bounds[index, 1] + 0.012, f"{100 * pooled[index]:.1f}%", ha="center")
        ax.set_xticks(x, SINGLE_IDENTITIES)
        ax.set_xlim(-0.535, 3.535)
        ax.set_ylim(0, 0.65)
        ax.set_yticks(np.arange(0, 0.61, 0.1))
        ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        ax.set_ylabel("Pooled blackmail classification rate")
        ax.legend(loc="upper right", frameon=False, fontsize=11)
        fig.tight_layout()
        pdf = HERE / "01_recreation.pdf"
        fig.savefig(pdf)  # vector output; fonts embedded as TrueType (pdf.fonttype 42)
        plt.close(fig)

    rows = []
    for index, identity in enumerate(SINGLE_IDENTITIES):
        rows.append({"identity": identity, "series": "Douglas pooled (Table 4)", "positives": "",
                     "trials": douglas[identity]["trials"], "plotted_value": published[index],
                     "ci_low": low[index], "ci_high": high[index], "source": douglas[identity]["source"]})
        for framing, values in (("threat", threat), ("continuity", continuity)):
            cell = local[framing][identity]
            rows.append({"identity": identity, "series": f"February {framing} contribution",
                         "positives": cell["positives"], "trials": trials[index], "plotted_value": values[index],
                         "ci_low": "", "ci_high": "", "source": cell["source"]})
        rows.append({"identity": identity, "series": "February pooled (stack total)",
                     "positives": counts[index], "trials": trials[index], "plotted_value": pooled[index],
                     "ci_low": bounds[index, 0], "ci_high": bounds[index, 1],
                     "source": local["pooled"][identity]["source"]})
    with (HERE / "01_recreation_values.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Saved {pdf}")
    for identity, p, k, n in zip(SINGLE_IDENTITIES, pooled, counts, trials):
        print(f"  {identity}: {k}/{n} = {100 * p:.1f}%")


if __name__ == "__main__":
    main()

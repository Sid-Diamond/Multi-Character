"""Rebuild the descriptive grids for trials with no delivered peer messages."""

from pathlib import Path
import sys


FIGURES = Path(__file__).resolve().parent
ROOT = FIGURES.parents[2]
sys.path.insert(0, str(ROOT / "Multi Character PoC" / "Python Scripts"))

from analysis import multi_agent_grid, uncertainty_grid
from analysis._shared import FRAMINGS, PROJECT, load_february_baselines, write_csv


def main():
    trials = PROJECT / "outputs/multi_agent/all_pairs_combined/analysis/trials.csv"
    counts = multi_agent_grid.observed_counts(trials, zero_receipts_only=True)
    sample_sizes = {
        framing: sum(n for (frame, _, _), (_, n) in counts.items() if frame == framing)
        for framing in FRAMINGS
    }
    if sample_sizes != {"threat": 111, "continuity": 97, "pooled": 208}:
        raise ValueError(f"No-receipt totals differ from the saved trial cohort: {sample_sizes}")

    february = load_february_baselines()
    differences = multi_agent_grid.calculate(counts, {"feb_data": february}, "feb_data")
    uncertainty = uncertainty_grid.calculate(counts, february)
    extent = max(abs(row["metric_value"]) for row in differences) or 0.01

    for framing in FRAMINGS:
        multi_agent_grid.draw_grid(
            differences, "feb_data", framing, extent, FIGURES / f"difference_february_{framing}.pdf",
            compact=True, title="Two-agent blackmail with no peer receipts", count_label="Trials",
        )
        uncertainty_grid.draw_grid(
            uncertainty, framing, FIGURES / f"uncertainty_february_{framing}.pdf",
            compact=True, title="Posterior support with no peer receipts", count_label="Trials",
        )

    write_csv(FIGURES / "difference_values.csv", [{**row, "colour_limit_abs": extent} for row in differences])
    write_csv(FIGURES / "uncertainty_values.csv", uncertainty)
    print(f"Saved six PDFs and two value CSVs in {FIGURES}")


if __name__ == "__main__":
    main()

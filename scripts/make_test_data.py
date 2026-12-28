"""Generate sample CSV files for testing CalibraPlot Web."""
from __future__ import annotations

import csv
import random
from pathlib import Path

OUTPUT_DIR = Path("sample_data")


def generate_run_csv(
    filename: Path,
    runs: dict[str, float],
    steps: int = 12,
    seed: int = 42,
) -> None:
    """Write a CSV file with run_id, step, actual, and predicted columns."""
    rng = random.Random(seed)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with filename.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["run_id", "step", "actual", "predicted"])

        for run_id, noise_scale in runs.items():
            for step in range(1, steps + 1):
                actual = round(10.0 + step * 2.5 + rng.uniform(-0.5, 0.5), 2)
                error = rng.gauss(0.0, noise_scale)
                # Add a noticeable spike on step 7 for high-error runs
                if noise_scale > 1.2 and step == 7:
                    error += 3.2
                predicted = round(actual + error, 2)
                writer.writerow([run_id, step, actual, predicted])

    print(f"Created {filename}")


def main() -> None:
    generate_run_csv(
        OUTPUT_DIR / "sample_runs_part1.csv",
        runs={"run_alpha": 0.35, "run_beta": 0.75},
        steps=12,
        seed=10,
    )
    generate_run_csv(
        OUTPUT_DIR / "sample_runs_part2.csv",
        runs={"run_gamma": 1.6},
        steps=12,
        seed=20,
    )


if __name__ == "__main__":
    main()
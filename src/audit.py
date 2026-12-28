"""CalibraPlot Web — Matplotlib & NumPy Error-Audit Engine."""
from __future__ import annotations

import base64
import csv
import io
import math
from typing import Dict, List, Tuple

import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg as FigureCanvas
from matplotlib.figure import Figure
from matplotlib.gridspec import GridSpec

REQUIRED_COLUMNS = {"run_id", "step", "actual", "predicted"}


def load_records_from_streams(
    file_streams: List[Tuple[str, io.TextIOBase]],
) -> Dict[str, Dict[str, np.ndarray]]:
    """Parse one or more CSV streams into sorted NumPy arrays grouped by run_id."""
    temp: Dict[str, List[Tuple[float, float, float]]] = {}

    for filename, stream in file_streams:
        reader = csv.DictReader(stream)
        if not reader.fieldnames:
            raise ValueError(f"'{filename}' is empty or missing a header row.")

        # Normalize header names to handle leading/trailing whitespace
        header_map = {col.strip(): col for col in reader.fieldnames if col}
        missing = REQUIRED_COLUMNS - set(header_map.keys())
        if missing:
            missing_str = ", ".join(sorted(missing))
            raise ValueError(
                f"'{filename}' is missing required column(s): {missing_str}. "
                f"Expected: run_id, step, actual, predicted."
            )

        for row_num, row in enumerate(reader, start=2):
            run_id_raw = row.get(header_map["run_id"])
            step_raw = row.get(header_map["step"])
            actual_raw = row.get(header_map["actual"])
            pred_raw = row.get(header_map["predicted"])

            # Skip completely blank rows
            if all(v is None or str(v).strip() == "" for v in (run_id_raw, step_raw, actual_raw, pred_raw)):
                continue

            run_id = (run_id_raw or "").strip()
            if not run_id:
                raise ValueError(f"'{filename}' row {row_num}: 'run_id' cannot be empty.")

            try:
                step = float(str(step_raw).strip())
                actual = float(str(actual_raw).strip())
                predicted = float(str(pred_raw).strip())
            except (TypeError, ValueError) as exc:
                raise ValueError(
                    f"'{filename}' row {row_num}: 'step', 'actual', and 'predicted' must be valid numbers."
                ) from exc

            if not (math.isfinite(step) and math.isfinite(actual) and math.isfinite(predicted)):
                raise ValueError(
                    f"'{filename}' row {row_num}: numeric values must be finite (no NaN or Infinity)."
                )

            temp.setdefault(run_id, []).append((step, actual, predicted))

    if not temp:
        raise ValueError("No valid data rows were found in the uploaded CSV file(s).")

    grouped: Dict[str, Dict[str, np.ndarray]] = {}
    for run_id, rows in temp.items():
        rows.sort(key=lambda item: item[0])
        arr = np.asarray(rows, dtype=np.float64)
        steps = arr[:, 0]
        actual = arr[:, 1]
        predicted = arr[:, 2]
        errors = predicted - actual
        abs_errors = np.abs(errors)

        grouped[run_id] = {
            "steps": steps,
            "actual": actual,
            "predicted": predicted,
            "errors": errors,
            "abs_errors": abs_errors,
        }

    return grouped


def compute_metrics(run_data: Dict[str, np.ndarray]) -> Dict[str, float]:
    """Compute summary error metrics for a single run using NumPy."""
    errors = run_data["errors"]
    abs_errors = run_data["abs_errors"]
    steps = run_data["steps"]

    mae = float(np.mean(abs_errors))
    rmse = float(np.sqrt(np.mean(np.square(errors))))
    p90 = float(np.percentile(abs_errors, 90))
    max_idx = int(np.argmax(abs_errors))

    return {
        "mae": round(mae, 3),
        "rmse": round(rmse, 3),
        "p90": round(p90, 3),
        "max_step": float(steps[max_idx]),
        "max_error": round(float(errors[max_idx]), 3),
    }


def _style_axis(ax) -> None:
    """Apply consistent grid and spine styling to an Axes object (thread-safe)."""
    ax.set_facecolor("#FFFFFF")
    for spine in ax.spines.values():
        spine.set_edgecolor("#CBD5E1")
        spine.set_linewidth(0.9)
    ax.grid(True, color="#E2E8F0", linestyle="--", linewidth=0.6)
    ax.set_axisbelow(True)
    ax.tick_params(labelsize=8.8, colors="#334155")


def generate_report_base64(
    grouped: Dict[str, Dict[str, np.ndarray]],
    threshold: float = 1.0,
) -> Tuple[str, Dict[str, Dict[str, float]]]:
    """Generate a 3-panel diagnostic GridSpec report and return (base64_png, metrics)."""
    if not grouped:
        raise ValueError("Cannot generate a report from empty data.")
    if not math.isfinite(threshold) or threshold <= 0:
        raise ValueError("Threshold must be a finite number greater than 0.")

    run_ids = sorted(grouped.keys())
    metrics = {rid: compute_metrics(grouped[rid]) for rid in run_ids}
    all_errors = np.concatenate([grouped[rid]["errors"] for rid in run_ids])

    # Use OO Figure + FigureCanvasAgg for thread-safe web rendering
    fig = Figure(figsize=(11.5, 7.2), dpi=120, facecolor="#F8F9FA")
    canvas = FigureCanvas(fig)
    gs = GridSpec(2, 2, figure=fig, height_ratios=[1.0, 1.25], hspace=0.40, wspace=0.25)

    # Panel 1: Run-wise MAE Comparison
    ax_bar = fig.add_subplot(gs[0, 0])
    _style_axis(ax_bar)
    maes = np.array([metrics[rid]["mae"] for rid in run_ids], dtype=np.float64)
    colors = ["#0EA5E9" if m <= threshold else "#EF4444" for m in maes]
    bars = ax_bar.bar(run_ids, maes, color=colors, width=0.55)
    ax_bar.axhline(
        threshold,
        color="#DC2626",
        linestyle="--",
        linewidth=1.2,
        label=f"Threshold ({threshold:g})",
    )
    ax_bar.set_title("Run-wise MAE Comparison", fontsize=11, fontweight="bold", pad=10)
    ax_bar.set_ylabel("MAE", fontsize=9.5)
    ax_bar.legend(frameon=False, fontsize=8.5)

    max_height = max(threshold, float(np.max(maes)), 0.1)
    y_offset = max_height * 0.04
    ax_bar.set_ylim(0, max_height * 1.22)
    for bar, m in zip(bars, maes):
        ax_bar.text(
            bar.get_x() + bar.get_width() / 2.0,
            bar.get_height() + y_offset,
            f"{m:.2f}",
            ha="center",
            va="bottom",
            fontsize=8.5,
            fontweight="bold",
            color="#0F172A",
        )

    # Rotate x-tick labels if there are many runs
    if len(run_ids) > 5:
        ax_bar.tick_params(axis="x", rotation=25)

    # Panel 2: Residual Distribution Histogram
    ax_hist = fig.add_subplot(gs[0, 1])
    _style_axis(ax_hist)
    bins = min(20, max(4, int(np.sqrt(all_errors.size)) * 2))
    ax_hist.hist(all_errors, bins=bins, color="#334155", edgecolor="#FFFFFF", alpha=0.9)
    ax_hist.axvline(0.0, color="#0F172A", linestyle="-", linewidth=1.2, label="Zero Error")
    mean_err = float(np.mean(all_errors))
    ax_hist.axvline(
        mean_err,
        color="#0EA5E9",
        linestyle="--",
        linewidth=1.2,
        label=f"Mean ({mean_err:+.2f})",
    )
    ax_hist.set_title("Residual Distribution (Predicted - Actual)", fontsize=11, fontweight="bold", pad=10)
    ax_hist.set_xlabel("Error", fontsize=9.5)
    ax_hist.set_ylabel("Count", fontsize=9.5)
    ax_hist.legend(frameon=False, fontsize=8.5)

    # Panel 3: Step-by-Step Error Trajectory
    ax_traj = fig.add_subplot(gs[1, :])
    _style_axis(ax_traj)
    ax_traj.axhspan(
        -threshold,
        threshold,
        color="#DCFCE7",
        alpha=0.65,
        label=f"Acceptable Band (±{threshold:g})",
    )
    ax_traj.axhline(0.0, color="#64748B", linewidth=1.0)

    for rid in run_ids:
        steps = grouped[rid]["steps"]
        errs = grouped[rid]["errors"]
        m = metrics[rid]
        (line,) = ax_traj.plot(
            steps,
            errs,
            marker="o",
            markersize=4.5,
            linewidth=2.0,
            label=f"{rid} (MAE={m['mae']:.2f}, RMSE={m['rmse']:.2f}, P90={m['p90']:.2f})",
        )
        # Place annotation above positive errors and below negative errors
        y_shift = 10 if m["max_error"] >= 0 else -14
        ax_traj.annotate(
            f"{rid} max: {m['max_error']:+.2f}",
            xy=(m["max_step"], m["max_error"]),
            xytext=(0, y_shift),
            textcoords="offset points",
            ha="center",
            fontsize=7.8,
            color=line.get_color(),
            fontweight="bold",
        )

    ax_traj.set_title("Step-by-Step Error Trajectory", fontsize=11, fontweight="bold", pad=10)
    ax_traj.set_xlabel("Step", fontsize=9.5)
    ax_traj.set_ylabel("Residual Error", fontsize=9.5)
    ax_traj.legend(loc="best", frameon=True, facecolor="#FFFFFF", edgecolor="#CBD5E1", fontsize=8.2)

    fig.suptitle(
        "CalibraPlot (ErrorAudit-MPL) — Diagnostic Report",
        fontsize=14.5,
        fontweight="bold",
        color="#0F172A",
        y=0.97,
    )

    buf = io.BytesIO()
    canvas.print_png(buf)
    buf.seek(0)
    img_base64 = base64.b64encode(buf.read()).decode("utf-8")
    return img_base64, metrics
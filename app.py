"""CalibraPlot Web — Flask application server."""
from __future__ import annotations

import io
import math
from typing import List, Tuple

from flask import Flask, jsonify, render_template, request

from src.audit import generate_report_base64, load_records_from_streams

app = Flask(__name__)
# Limit total upload size to 16 MB
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024


@app.route("/")
def home():
    """Render the main CalibraPlot interface."""
    return render_template("index.html")


@app.route("/api/analyze", methods=["POST"])
def analyze():
    """Accept uploaded CSV files, run error audit, and return report + metrics."""
    files = request.files.getlist("files")
    if not files or all(not f.filename for f in files):
        return jsonify({"error": "Please upload at least one CSV file or folder."}), 400

    raw_threshold = request.form.get("threshold", "1.0").strip()
    try:
        threshold = float(raw_threshold)
        if not math.isfinite(threshold) or threshold <= 0:
            raise ValueError("Threshold must be greater than 0.")
    except ValueError:
        return jsonify({"error": "Threshold must be a valid number greater than 0."}), 400

    streams: List[Tuple[str, io.TextIOBase]] = []
    for f in files:
        if f.filename and f.filename.lower().endswith(".csv"):
            # utf-8-sig automatically strips Excel BOM if present
            content = f.read().decode("utf-8-sig", errors="replace")
            streams.append((f.filename, io.StringIO(content)))

    if not streams:
        return jsonify({"error": "Only .csv files are accepted."}), 400

    try:
        grouped = load_records_from_streams(streams)
        img_base64, metrics = generate_report_base64(grouped, threshold=threshold)
        return jsonify(
            {
                "image": f"data:image/png;base64,{img_base64}",
                "metrics": metrics,
                "threshold": threshold,
                "files_count": len(streams),
            }
        )
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception:
        app.logger.exception("Unexpected error while generating diagnostic report.")
        return jsonify({"error": "An unexpected server error occurred while generating the report."}), 500


@app.errorhandler(413)
def file_too_large(_err):
    """Return a clean JSON error when uploads exceed MAX_CONTENT_LENGTH."""
    return jsonify({"error": "Uploaded files exceed the 16 MB total size limit."}), 413


if __name__ == "__main__":
    app.run(debug=False, host="127.0.0.1", port=5000)
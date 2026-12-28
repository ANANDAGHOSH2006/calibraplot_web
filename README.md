# CalibraPlot Web (ErrorAudit-MPL)

A lightweight **Flask**, **Matplotlib**, and **NumPy** web application for auditing prediction errors. Upload one or more CSV files (or an entire folder), set an acceptable error threshold, and instantly generate a 3-panel diagnostic report with summary metrics and print-friendly formatting.

## Screenshots

### Home Page (Upload & Threshold Bar)
![CalibraPlot Home Page](docs/home.png)

### Generated 3-Panel Diagnostic Report
![CalibraPlot Diagnostic Report](docs/report.png)



## Features

- **Batch CSV & Folder Upload:** Upload individual `.csv` files or an entire directory at once.
- **3-Panel Diagnostic Report (Matplotlib):**
  - **Run-wise MAE Comparison:** Bar chart highlighting runs that pass (`<= threshold`) or exceed your threshold.
  - **Residual Distribution:** Histogram of prediction errors (`predicted - actual`) with zero-error and mean markers.
  - **Step-by-Step Error Trajectory:** Line plot per run with acceptable error band shading and max-error annotations.
- **Summary Metrics (NumPy):** Automatically computes `MAE`, `RMSE`, `P90`, and `Max Error` for each run.
- **Thread-Safe & Validated:** Uses Matplotlib's object-oriented `FigureCanvasAgg` backend, validates CSV inputs (rejecting missing columns, blank `run_id`s, or non-finite values), handles UTF-8 BOM (`utf-8-sig`), prevents XSS with safe DOM rendering, and enforces a 16 MB upload limit.
- **Print-Ready View:** Built-in **Print** button hides UI controls via `@media print` for clean PDF or paper exports.
- **Included Test Suite & Data Generator:** Comes with automated `unittest` coverage and a CLI script to generate realistic sample CSV datasets.

---

## Project Structure
```text
calibraplot_web/
├── requirements.txt         # Python dependencies
├── .gitignore               # Git ignore rules
├── README.md                # Project documentation
├── app.py                   # Flask web server & /api/analyze endpoint
├── docs/                    # Screenshots for README (optional)
│   ├── home.png
│   └── report.png
├── src/
│   ├── __init__.py          # Package docstring
│   └── audit.py             # Matplotlib + NumPy report & metrics engine
├── templates/
│   └── index.html           # Home page, Send button, report view, Print & Refresh
├── static/
│   ├── style.css            # Modern clean layout & print styles
│   └── script.js            # File upload, Send API call, Print & Refresh logic
├── scripts/
│   └── make_test_data.py    # CLI script to generate sample CSV test files
└── tests/
    └── tests_web.py         # Automated Flask API & validation test suite
```
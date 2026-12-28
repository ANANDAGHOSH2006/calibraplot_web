"""Automated tests for CalibraPlot Web (Flask API and audit engine)."""
from __future__ import annotations

import io
import unittest

from app import app


class TestCalibraPlotWeb(unittest.TestCase):
    def setUp(self) -> None:
        app.config["TESTING"] = True
        self.client = app.test_client()

    def test_home_page_loads(self) -> None:
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"CalibraPlot", response.data)

    def test_analyze_valid_csv(self) -> None:
        csv_data = (
            "run_id,step,actual,predicted\n"
            "run_a,1,10.0,10.5\n"
            "run_a,2,12.0,11.5\n"
            "run_b,1,10.0,13.0\n"
        )
        data = {
            "files": (io.BytesIO(csv_data.encode("utf-8")), "test.csv"),
            "threshold": "1.0",
        }
        response = self.client.post(
            "/api/analyze",
            data=data,
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertTrue(payload["image"].startswith("data:image/png;base64,"))
        self.assertIn("run_a", payload["metrics"])
        self.assertIn("run_b", payload["metrics"])
        self.assertEqual(payload["metrics"]["run_a"]["mae"], 0.5)
        self.assertEqual(payload["metrics"]["run_b"]["mae"], 3.0)

    def test_analyze_no_file(self) -> None:
        response = self.client.post("/api/analyze", data={})
        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.get_json())

    def test_analyze_invalid_threshold(self) -> None:
        csv_data = "run_id,step,actual,predicted\nrun_a,1,10,11\n"
        data = {
            "files": (io.BytesIO(csv_data.encode("utf-8")), "test.csv"),
            "threshold": "-5",
        }
        response = self.client.post(
            "/api/analyze",
            data=data,
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("Threshold", response.get_json()["error"])

    def test_analyze_missing_columns(self) -> None:
        bad_csv = "run_id,step,actual\nrun_a,1,10\n"
        data = {
            "files": (io.BytesIO(bad_csv.encode("utf-8")), "bad.csv"),
            "threshold": "1.0",
        }
        response = self.client.post(
            "/api/analyze",
            data=data,
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("missing required column", response.get_json()["error"])


if __name__ == "__main__":
    unittest.main()
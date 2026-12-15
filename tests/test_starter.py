import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

import fetch_flashscore  # noqa: E402

SAMPLE_ROW = {
    "id": "x2AeYM1m",
    "url": "https://www.flashscore.com/match/football/flamurtari-GSOlR98g/besa-kavaje-KISc88wJ/?mid=x2AeYM1m",
    "sport": "football",
    "league": {
        "name": "Kategoria e Parë",
        "country": "Albania",
        "fullName": "ALBANIA: Kategoria e Parë",
    },
    "startTime": "2026-12-15T15:00:00Z",
    "status": "finished",
    "stage": "finished",
    "home": {"id": "GSOlR98g", "name": "Flamurtari", "shortName": "FLA"},
    "away": {"id": "KISc88wJ", "name": "Besa Kavaje", "shortName": "BES"},
    "homeScore": 2,
    "awayScore": 3,
    "winner": "away",
    "scrapedAt": "2026-12-15T20:25:41.551274+00:00",
}


class FlashscoreStarterTests(unittest.TestCase):
    def test_build_input_normalizes_and_clamps(self) -> None:
        payload = fetch_flashscore.build_input(
            sports=["Soccer", "Tennis", "tennis"],
            days=[-9, 0, 3],
            status="live",
            leagues=[" Premier League ", ""],
            include_details=True,
            include_odds=True,
            detail_parts=["info", "statistics"],
            max_items=500,
        )
        self.assertEqual(payload["sports"], ["football", "tennis"])
        self.assertEqual(payload["days"], [-7, 0, 3])
        self.assertEqual(payload["status"], "live")
        self.assertEqual(payload["leagues"], ["Premier League"])
        self.assertTrue(payload["includeDetails"])
        self.assertTrue(payload["includeOdds"])
        self.assertEqual(payload["detailParts"], ["info", "statistics"])
        self.assertEqual(payload["maxItems"], 500)

    def test_build_input_rejects_unknown_values(self) -> None:
        with self.assertRaises(ValueError):
            fetch_flashscore.build_input(sports=["curling"])
        with self.assertRaises(ValueError):
            fetch_flashscore.build_input(status="paused")
        with self.assertRaises(ValueError):
            fetch_flashscore.build_input(detail_parts=["odds"])

    def test_build_run_url_encodes_caps(self) -> None:
        url = fetch_flashscore.build_run_url(max_charge_usd=0.5, timeout_secs=120)
        self.assertIn("/acts/benthepythondev~flashscore-scraper/run-sync-get-dataset-items?", url)
        self.assertIn("maxTotalChargeUsd=0.5000", url)
        self.assertIn("timeout=120", url)
        self.assertNotIn("?", fetch_flashscore.build_run_url())

    def test_flatten_and_csv(self) -> None:
        flat = fetch_flashscore.flatten_row(SAMPLE_ROW)
        self.assertEqual(flat["league"], "ALBANIA: Kategoria e Parë")
        self.assertEqual(flat["home"], "Flamurtari")
        self.assertEqual(flat["away"], "Besa Kavaje")
        self.assertEqual(flat["homeScore"], 2)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "matches.csv"
            fetch_flashscore.write_csv([SAMPLE_ROW], str(path))
            with path.open(encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "x2AeYM1m")
        self.assertEqual(rows[0]["country"], "Albania")

    def test_python_cli_dry_run(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(ROOT / "python" / "fetch_flashscore.py"), "--sports", "football,tennis", "--days", "-1,0", "--leagues", "premier league", "--details", "--dry-run"],
            capture_output=True, text=True, check=True,
        )
        preview = json.loads(proc.stdout)
        self.assertEqual(preview["input"]["sports"], ["football", "tennis"])
        self.assertEqual(preview["input"]["days"], [-1, 0])
        self.assertEqual(preview["input"]["leagues"], ["premier league"])
        self.assertTrue(preview["input"]["includeDetails"])

    def test_node_cli_dry_run(self) -> None:
        proc = subprocess.run(
            ["node", str(ROOT / "node" / "fetch_flashscore.mjs"), "--sports", "football,tennis", "--days", "-1,0", "--odds", "--dry-run"],
            capture_output=True, text=True, check=True,
        )
        preview = json.loads(proc.stdout)
        self.assertEqual(preview["input"]["sports"], ["football", "tennis"])
        self.assertEqual(preview["input"]["days"], [-1, 0])
        self.assertTrue(preview["input"]["includeOdds"])

    def test_node_csv_helper(self) -> None:
        proc = subprocess.run(
            ["node", "--input-type=module", "-e",
             f"import {{toCsv, flattenRow}} from {json.dumps(str(ROOT / 'node' / 'fetch_flashscore.mjs'))};"
             f"const row = {json.dumps(SAMPLE_ROW)}; console.log(JSON.stringify({{flat: flattenRow(row), csv: toCsv([row])}}));"],
            capture_output=True, text=True, check=True, cwd=str(ROOT),
        )
        result = json.loads(proc.stdout)
        self.assertEqual(result["flat"]["home"], "Flamurtari")
        self.assertEqual(result["flat"]["league"], "ALBANIA: Kategoria e Parë")
        self.assertIn("Flamurtari,Besa Kavaje,2,3,away", result["csv"])


if __name__ == "__main__":
    unittest.main()

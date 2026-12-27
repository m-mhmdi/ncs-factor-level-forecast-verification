import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import pandas as pd

from ncs_forecasts.pipeline import run
from ncs_forecasts.data import match_records, read_records
from ncs_forecasts.release import EXCEL_URL, SNAPSHOT, public_workbook
from tests.fixtures import synthetic_records


class PublicReleaseTests(unittest.TestCase):
    @patch("ncs_forecasts.release.urlopen", side_effect=AssertionError("Unexpected download"))
    def test_included_data_are_the_default(self, fetch):
        with public_workbook() as path:
            self.assertEqual(path, SNAPSHOT)
            records = read_records(path)
            self.assertEqual(records.shape, (1995, 41))
            pairs = match_records(records)
        fetch.assert_not_called()
        self.assertEqual(len(pairs), 1048)
        self.assertEqual(pairs.target.nunique(), 931)
        self.assertEqual(pairs.discovery.sum(), 337)
        self.assertEqual(pairs.attrs["audit"]["missing_optional_columns"], [])

    def test_missing_or_modified_snapshot(self):
        with tempfile.TemporaryDirectory() as folder:
            test_file = Path(folder) / "snapshot.csv"
            with patch("ncs_forecasts.release.SNAPSHOT", test_file):
                with self.assertRaisesRegex(FileNotFoundError, "complete repository"):
                    with public_workbook():
                        self.fail("Missing data should be reported.")
                test_file.write_text("wrong file", encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "has changed"):
                    with public_workbook():
                        self.fail("A changed input requires an explicit choice.")

    @patch("ncs_forecasts.release.urlopen")
    def test_temporary_download(self, fetch):
        stream = io.BytesIO()
        with ZipFile(stream, "w") as archive:
            archive.writestr("xl/workbook.xml", "<workbook/>")
        stream.seek(0)
        fetch.return_value = stream
        with public_workbook(latest=True) as path:
            self.assertTrue(path.exists())
            fetch.assert_called_once_with(EXCEL_URL, timeout=45)
        self.assertFalse(path.exists())

    @patch("ncs_forecasts.release.urlopen")
    def test_download_failure_has_manual_alternative(self, fetch):
        fetch.return_value = io.BytesIO(b"<html>Unavailable</html>")
        with self.assertRaisesRegex(OSError, "--input"):
            with public_workbook(latest=True):
                self.fail("A website error page is not an Excel workbook.")

    @patch("ncs_forecasts.release.urlopen")
    def test_single_workbook_end_to_end(self, fetch):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            source = folder / "released.xlsx"
            synthetic_records().to_excel(source, sheet_name="Data", index=False)
            with public_workbook(source) as workbook:
                out = run(workbook, output=folder / "results")
            fetch.assert_not_called()
            manifest = json.loads((out / "run.json").read_text())
            self.assertEqual(manifest["sample"]["matched_targets"], 240)
            self.assertEqual(len(pd.read_csv(out / "tables/Table_S1.csv")), 15)
            self.assertEqual(len(pd.read_csv(out / "tables/Table_S2.csv")), 54)
            self.assertEqual(
                {p.name for p in (out / "figures").iterdir()},
                {f"Figure_{i}.{ext}" for i in range(1, 9) for ext in ("png", "pdf")},
            )
            self.assertFalse(list(out.rglob("*.xlsx")))
            with self.assertRaisesRegex(ValueError, "empty output"):
                run(source, output=out)


if __name__ == "__main__":
    unittest.main()

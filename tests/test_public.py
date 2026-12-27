import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import pandas as pd

from ncs_forecasts.pipeline import run
from ncs_forecasts.release import EXCEL_URL, public_workbook
from tests.fixtures import synthetic_records


class PublicReleaseTests(unittest.TestCase):
    @patch("ncs_forecasts.release.urlopen")
    def test_temporary_download(self, fetch):
        stream = io.BytesIO()
        with ZipFile(stream, "w") as archive:
            archive.writestr("xl/workbook.xml", "<workbook/>")
        stream.seek(0)
        fetch.return_value = stream
        with public_workbook() as path:
            self.assertTrue(path.exists())
            fetch.assert_called_once_with(EXCEL_URL, timeout=45)
        self.assertFalse(path.exists())

    @patch("ncs_forecasts.release.urlopen")
    def test_download_failure_has_manual_alternative(self, fetch):
        fetch.return_value = io.BytesIO(b"<html>Unavailable</html>")
        with self.assertRaisesRegex(OSError, "--input"):
            with public_workbook():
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

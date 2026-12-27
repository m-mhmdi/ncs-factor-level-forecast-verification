"""Download the public prognosis and result workbook from NOD FactPages."""

from contextlib import contextmanager
from http.client import HTTPException
from pathlib import Path
from shutil import copyfileobj
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import BadZipFile, ZipFile

FACTPAGES = "https://factpages.sodir.no/en/wellbore/miscellaneous/prognosisresults"
FILENAME = "PrognosisResultData_Released.xlsx"
EXCEL_URL = f"https://factpages.sodir.no/pbl/wellbore_general/{FILENAME}"


def download_release(directory):
    """Save the release in a new directory and check the Excel container."""
    path = Path(directory) / FILENAME
    with urlopen(EXCEL_URL, timeout=45) as response, path.open("xb") as output:
        copyfileobj(response, output)
    with ZipFile(path) as archive:
        if "xl/workbook.xml" not in archive.namelist():
            raise BadZipFile("The response was not an Excel workbook.")
    return path


@contextmanager
def public_workbook(path=None):
    """Use a local copy when supplied, otherwise fetch a temporary copy."""
    if path is not None:
        yield Path(path).expanduser()
        return
    with TemporaryDirectory() as folder:
        try:
            workbook = download_release(folder)
        except (OSError, HTTPException, BadZipFile) as exc:
            raise OSError(
                f"Could not download the NOD workbook. Select Excel at {FACTPAGES} "
                "and use --input with the downloaded file."
            ) from exc
        yield workbook

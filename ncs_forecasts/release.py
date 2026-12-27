"""Select the bundled NOD records, a saved file or a new public release."""

from contextlib import contextmanager
from hashlib import sha256
from http.client import HTTPException
from pathlib import Path
from shutil import copyfileobj
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import BadZipFile, ZipFile

FACTPAGES = "https://factpages.sodir.no/en/wellbore/miscellaneous/prognosisresults"
FILENAME = "PrognosisResultData_Released.xlsx"
EXCEL_URL = f"https://factpages.sodir.no/pbl/wellbore_general/{FILENAME}"

SNAPSHOT = Path(__file__).parent / "datasets" / "nod_public_2026-12-27.csv"
SNAPSHOT_SHA256 = "6d0516827bde0a442f2a48354629b4c6c8a4d86b60ee2c05428fb4770a80a355"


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
def public_workbook(path=None, *, latest=False):
    """Use the dated public extract unless another source is requested."""
    if path is not None:
        if latest:
            raise ValueError("Choose one input source.")
        yield Path(path).expanduser()
        return
    if not latest:
        if not SNAPSHOT.is_file():
            raise FileNotFoundError(
                f"Missing {SNAPSHOT.name}. Download the complete repository or use --input."
            )
        if sha256(SNAPSHOT.read_bytes()).hexdigest() != SNAPSHOT_SHA256:
            raise ValueError(
                f"{SNAPSHOT.name} has changed. Restore the original file or use --input "
                "to analyse a different public release."
            )
        yield SNAPSHOT
        return
    with TemporaryDirectory() as folder:
        try:
            workbook = download_release(folder)
        except (OSError, HTTPException, BadZipFile) as exc:
            raise OSError(
                f"Could not download the NOD workbook ({exc}). Omit --latest to use the "
                f"included data, or select Excel at {FACTPAGES} "
                "and use --input with the downloaded file."
            ) from exc
        yield workbook

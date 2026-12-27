# Factor-level verification of exploration volume forecasts

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/m-mhmdi/ncs-factor-level-forecast-verification/blob/main/analysis.ipynb)

This repository analyses pre-drill forecasts of the **inputs to hydrocarbon volume estimates** on the Norwegian Continental Shelf. It covers gross rock volume, net-to-gross ratio, hydrocarbon saturation, porosity, inverse oil and gas formation volume factors, prospect area and gross reservoir thickness.

The code applies the methods of *Optimistic and Overconfident: Factor-Level Verification of Exploration Volume Forecasts on the Norwegian Continental Shelf* by Mostafa Mohammadi, Reidar B. Bratvold and Nestor Cardozo to the publicly released data.

## Run in Google Colab

**The public data are included.** You can run the analysis without downloading or uploading a dataset.

1. Click **Open in Colab** above and sign in to Google if prompted.
2. Leave both boxes unchecked and select **Runtime → Run all**.

Colab retrieves the code and the [public data extract](ncs_forecasts/datasets/nod_public_2026-12-27.csv) together from GitHub. The first run installs the required packages. You should see **1,048 matched pairs for 931 targets**, followed by the figures and tables. The last cell downloads the results as a ZIP file.

For Figure 9 and Table 4, tick **include_models** before running. Leave **use_saved_workbook** unchecked unless you want to supply a different public release.

## What the results represent

The Norwegian Offshore Directorate (NOD) supplies the public data. The paper's main analysis used a more complete confidential dataset, so the sample sizes and numerical results can differ. Figure numbers correspond to the analyses in the paper. **Figure S1 is excluded** because it compares the two datasets. Both supplementary tables can be calculated from public data.

| Run | Results |
| --- | --- |
| Default | Figures 1–8, Tables 1–3, Supplementary Tables S1 and S2 |
| With `include_models` | Also Figure 9, Table 4 and the scores for each cross-validation repeat |
| Reference | [Table A1. Definitions of geological descriptors](docs/Table_A1.csv) |

The full model comparison uses 20 repeats of grouped five-fold cross-validation. It takes longer than the descriptive analysis. Results include CSV tables, PDF and PNG figures and `run.json` with input counts, the file fingerprint and software versions.

## Run on your computer

Download the repository using **Code → Download ZIP**, extract the archive, and open a terminal in the folder containing this README. These commands use Python 3.12.

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m ncs_forecasts
```

**macOS or Linux**

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m ncs_forecasts
```

Open the new folder under `results/`. To include the models, append `--models --jobs 2` to the last command. You can also open [analysis.ipynb](analysis.ipynb) in Jupyter with the project dependencies installed.

## Using a different public release

The default run uses the same data each time, even if NOD FactPages is unavailable. These options are only for readers who want to use a different release.

- **Colab** — Download the Excel file from [NOD FactPages](https://factpages.sodir.no/en/wellbore/miscellaneous/prognosisresults), tick **use_saved_workbook** and choose the file when prompted. Only upload public data.
- **Command line** — Append `--input "path/to/released.xlsx"` to use a local file, or `--latest` to request the current public workbook from NOD.

## Data source and reproducibility

The Norwegian Offshore Directorate distributes the public [prognosis and result data](https://factpages.sodir.no/en/wellbore/miscellaneous/prognosisresults) under the [Norwegian Licence for Open Government Data (NLOD)](https://data.norge.no/nlod/en/2.0). We retrieved the Excel workbook on 27 December 2026, selected the 41 fields used by this analysis and saved the 1,995 prognosis and result records as a CSV file. The extract excludes the workbook's secondary header, operator names and free-text comments.

The [data notes](docs/data.md) describe the extract, checksums and sample counts. The [methods](docs/methods.md) explain the common samples, statistical measures and model settings.

Run `python -m unittest discover -s tests -v` for offline tests. Run `python -m ncs_forecasts --help` for all options.

# Factor-level verification of exploration volume forecasts

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/m-mhmdi/ncs-factor-level-forecast-verification/blob/main/analysis.ipynb)

This repository analyses pre-drill forecasts of the **inputs to hydrocarbon volume estimates** on the Norwegian Continental Shelf. It covers gross rock volume, net-to-gross ratio, hydrocarbon saturation, porosity, inverse oil and gas formation volume factors, prospect area and gross reservoir thickness.

The code applies the methods of *Optimistic and Overconfident: Factor-Level Verification of Exploration Volume Forecasts on the Norwegian Continental Shelf* by Mostafa Mohammadi, Reidar B. Bratvold and Nestor Cardozo to the publicly released data.

## Run in a browser

1. Click **Open in Colab** above. Sign in to Google if prompted.
2. For the full analysis, tick **include_models** in the first cell. Leave it unchecked for the shorter descriptive analysis.
3. Select **Runtime → Run all**. The notebook downloads the public workbook, displays the figures and tables, and downloads the results as a ZIP file.

No local Python installation, VS Code or GitHub account is needed for the browser workflow. If you prefer to supply a saved public workbook, select **Excel** on [NOD FactPages](https://factpages.sodir.no/en/wellbore/miscellaneous/prognosisresults), tick **use_saved_workbook**, and choose the file when prompted.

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

Open the new folder under `results/`. To include the models, append `--models --jobs 2` to the final command. To use a saved copy, append `--input "path/to/released.xlsx"`. You can also open [analysis.ipynb](analysis.ipynb) in Jupyter with the project dependencies installed.

## Reproducibility

The public workbook can change. To repeat an analysis with the same input, retain the public Excel file and use the saved-workbook option. The [data notes](docs/data.md) list the sample counts for the release used in the study. The [methods](docs/methods.md) explain the common samples, statistical measures and model settings.

From the analysis environment, run `python -m unittest discover -s tests -v` for offline tests with synthetic records. Run `python -m ncs_forecasts --help` for all options.

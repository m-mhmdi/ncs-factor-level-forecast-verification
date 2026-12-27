# Data and preparation

## Public workbook

The analysis downloads the [public Excel release](https://factpages.sodir.no/pbl/wellbore_general/PrognosisResultData_Released.xlsx) linked from [NOD FactPages](https://factpages.sodir.no/en/wellbore/miscellaneous/prognosisresults). NOD maintains the source. No drilling records are included in the repository.

For a repeatable analysis, save a dated copy of the Excel release outside the repository and supply the same file on subsequent runs. The reader accepts the `Data` sheet or an equivalent UTF-8 comma-separated file with the same headers. Fractions must be on a 0–1 scale. Dates must be Excel dates or year-first strings.

A forecast describes one well–prospect target. The pair key consists of `Well name` and `Prospect name`. The column `Prognosis - Result` distinguishes `PROGNOSIS` from `RESULT`. The result supplies `Discovery?` and `Completion date`. Repeated forecasts of the same target share the result and retain separate pair IDs. Missing keys and multiple results for one key must be resolved before matching. Unmatched records are counted in `run.json`.

## Input factors

Each prefix below takes the suffix ` Mean` for the reported central estimate, with optional ` Min` and ` Max` for forecast bounds. The field name alone does not identify the statistical meaning of a central estimate. Use the same units in the two records of each pair.

| Analysis field | NOD prefix | Quantity |
| --- | --- | --- |
| `GRV` | `Rock Vol` | Gross rock volume |
| `N/G` | `Net Gross` | Net-to-gross ratio |
| `S_HC` | `Water Sat` | Hydrocarbon saturation, 1 − water saturation |
| `phi` | `Porosity` | Porosity, ϕ |
| `1/Bo` | `Bo Inv` | Inverse oil formation volume factor, already inverted |
| `1/Bg` | `Bg` | Inverse gas formation volume factor, calculated as 1/Bg |
| `Area` | `Area` | Prospect area |
| `Thickness` | `Reservoir Thickness` | Gross reservoir thickness |

`Fractile Reservoir Min` and `Fractile Reservoir Max` record exceedance probabilities. `Main Phase` is used for the phase transition table. Changes in phase do not disqualify otherwise comparable positive paired values of the same factor.

## Geological descriptors

The analysis takes the following fields from the prognosis record. Definitions and source notes appear in [Table A1](Table_A1.csv).

| Descriptor | Source field |
| --- | --- |
| Play | `NPD Play` |
| Trap type | `Trap Type` |
| Structural element | `Structural element/ Province` |
| Stratigraphic age at total depth | `Stratigraphic age at TD` |
| Chronostratigraphy | `Reservoir Chron` |
| Reservoir lithostratigraphic unit | `Reservoir Lithos` |
| Depth | `Top Prospect Depth Mean` |
| Pressure | `Pressure Reservoir` |
| Temperature | `Temp Reservoir` |

Text labels are normalised for spacing, punctuation and case. Trap codes and descriptions are grouped as structural or stratigraphic when identifiable. Missing optional columns are recorded in the manifest. The full model comparison requires all nine descriptors.

## Released-data check

The public workbook used for the supplementary comparison yielded 1,048 matched pairs for 931 distinct targets. Of these, 337 pairs represented reported discoveries. The counts below can be checked against `tables/Table_1.csv`.

| Factor | Usable central pairs | Usable ranges |
| --- | ---: | ---: |
| GRV | 256 | 205 |
| N/G | 285 | 249 |
| Hydrocarbon saturation | 288 | 251 |
| Porosity | 292 | 256 |
| Inverse oil formation volume factor | 119 | 88 |
| Inverse gas formation volume factor | 122 | 93 |
| Prospect area | 189 | 100 |
| Gross reservoir thickness | 280 | 164 |

In this release, 172 pairs have usable central estimates for GRV, prospect area and gross reservoir thickness. Of these, 73 have usable ranges for all three factors. These are the two sample sizes in the public version of Figure 3.

Twelve of the 16 settings in Table 3 meet the group criteria. Table S2 reports 54 possible associations. Five of the categorical tests have fewer than two eligible groups and are left blank. The multiple-testing adjustment uses the remaining 49 tests.

The SHA-256 digest of this public Excel file was `49af32551b7adf52754c7e8e74e608b1a4e651a17f5ba423ff8f15e3418f3030`. The digest identifies the exact workbook bytes. Re-saving the workbook or downloading a fresh export can change the digest even when the data values agree.

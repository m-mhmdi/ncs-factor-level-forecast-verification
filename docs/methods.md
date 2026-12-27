# Analysis definitions

## Forecast verification

Each factor uses reported discoveries with a known well-completion year and positive, finite central estimates before and after drilling. There is no commerciality filter. A forecast for one factor can remain eligible when another factor is missing. The verification target is the operator's post-drill assessment. It can change as further information becomes available.

For a forecast `F` and its reported result `Y`, the signed log error is `e = ln(Y/F)`. Negative values indicate overestimation. We calculate four diagnostics.

- **Bias** — median of `e` across pairs.
- **Typical error magnitude** — median of `|e|`.
- **Interval coverage** — percentage of results between the two forecast bounds, including ties.
- **Discrimination** — Spearman's rank correlation of `F` and `Y`.

Transform the two endpoints as well as the central values for hydrocarbon saturation and inverse gas formation volume factor. Sort transformed endpoints into increasing order and discard missing, nonfinite or equal bounds. There is no interval imputation. The documented P₁₀–P₉₀ subset requires increasing source endpoints and reservoir exceedance probabilities of 0.90 and 0.10 for the lower and upper endpoints, respectively. Nominal 80% coverage applies to this subset.

Figure 3 uses the intersection of eligible pair IDs for GRV, area and thickness. Panels A, B and D share the central-estimate sample. Panel C uses the subset with a valid range for **all three** inputs. Every bar within each panel has the same denominator. `geometry_common.csv` reports both sample sizes.

Figure 4 groups completion years in fixed five-year periods. A point requires at least 15 pairs for central estimates or 15 usable ranges for coverage. Dashed lines bridge gaps. The CSV retains all nonempty periods, including those below the plotting threshold.

Figure 5 and Table S1 use one intersection per factor pair for post-drill estimates, forecasts and signed errors. Panel C subtracts the post-drill correlation from the forecast correlation. Magnitude labels change at absolute correlations of 0.10, 0.30 and 0.50.

## Geological conditioning

Table S2 includes six factors and nine pre-drill descriptors. Numeric tests use signed Spearman correlations. Categorical tests retain categories with at least 15 pairs and use Kruskal–Wallis tests. For `k` retained categories, the effect size is

```text
ε² = [SS_between − (k − 1) × MS_within] / SS_total
```

Negative estimates are retained in the table. The Benjamini–Hochberg correction is applied once across all estimable tests. Figure 6 displays the three modelled factors and marks q < 0.10. The numeric panel shows absolute correlations. Signed values are in Table S2.

Figure 7 measures overlap among descriptors across all matched pairs, including non-discoveries. It uses bias-corrected Cramér's V for two categorical descriptors, absolute Spearman correlation for two numeric descriptors and `sqrt(max(ε², 0))` for mixed pairs. Categorical levels need at least 15 records. The 15 most frequent levels are ranked before pairwise removal of missing values. Missing values can occupy a place in this ranking. Ties at the cutoff are settled by sorting normalised labels alphabetically.

Figure 8 uses pre-drill categories and numeric quantile groups. Numeric decile boundaries that coincide are merged. Each displayed group has at least 15 observations. Groups with fewer than 30 are exploratory. Open marker area increases with sample size. Diamonds and whiskers show unweighted medians and interquartile ranges across groups. Table 3 recalculates the estimates for the settings named in the paper. An unavailable or ineligible setting has a blank estimate and the status “No eligible group”.

## Out-of-sample comparisons

For GRV, N/G and hydrocarbon saturation, the model inputs are `ln(F)` alone or `ln(F)` and the nine pre-drill descriptors. Separate regressors predict signed log error and `ln(Y)`. Each of the 20 repeats has five folds. All forecasts sharing a well–prospect target stay in the same fold. The group allocation balances pair counts and randomises ties using seed 42 plus the repeat index.

Imputation, encoding and scaling are fitted on training rows within each fold. Numeric inputs use median imputation. Categorical inputs use the most frequent training level and one-hot encoding with unseen levels ignored. Numeric inputs are standardised for ridge regression.

| Model | Settings |
| --- | --- |
| Ridge | L₂ penalty coefficient 1 |
| Random forest | 500 trees, minimum leaf size 10, square-root feature subsampling |
| Histogram gradient boosting | 500 iterations, learning rate 0.05, at most 15 leaves, minimum leaf size 10, L₂ penalty 1 |

For signed log errors, the reference prediction is the training-fold mean. Test R² skill is one minus the ratio of pooled model squared error to pooled reference squared error over all held-out folds and repeats. The gap equals training skill minus test skill.

For discrimination, pool the out-of-fold predictions within each repeat, calculate Spearman's ρ against reported values and average ρ across repeats. The baseline is the original forecast correlation. Figure 9 selects the maximum score separately for each task, factor and predictor set. Table 4 reports every fitted model family. The optional depth and temperature analyses are saved separately.

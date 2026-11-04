# HDDA run report

Status: **primary_complete**. Full study complete: **True**.

Figures and tables are generated from saved records. A partial run has no completed confirmatory conclusions.

## Transfer

| Source | Group | CCA | Minimal CCA | Ridge | Chance |
|---|---|---:|---:|---:|---:|
| pe_text | published | 1.000 | 0.967 | 1.000 | 0.283 |
| pe_text | random_00 | 0.933 | 0.910 | 1.000 | 0.283 |
| pe_text | random_01 | 1.000 | 0.994 | 1.000 | 0.283 |
| mpnet_text | published | 0.950 | 0.946 | 0.911 | 0.283 |
| mpnet_text | random_00 | 0.933 | 0.960 | 0.950 | 0.283 |
| mpnet_text | random_01 | 0.950 | 0.931 | 1.000 | 0.283 |
| pe_video | published | 0.950 | 0.979 | 1.000 | 0.283 |
| pe_video | random_00 | 0.933 | 0.927 | 0.950 | 0.283 |
| pe_video | random_01 | 1.000 | 0.983 | 1.000 | 0.283 |

## Statistical output

See `summary.json` for raw and Holm-adjusted p-values, differences, and permutation counts.
Missing permutations produce null p-values, never an approximate confirmatory result.

Regroupings reuse activities and windows. Wilcoxon tests are descriptive sensitivity tests, not independent population replications.

H3 compares the tuned PCA/ridge CCA family against full-rank minimal-ridge CCA. It does not isolate a single ridge penalty.
The supervised LDA reference uses all-class labels from other participants. Its LOPO task differs from record-based zero-shot evaluation.

## Artifacts

- `transfer.csv`: one row per completed five-fold grouping
- `observed/`: chosen parameters, inner scores, test indices, predictions and confusion matrices
- `h1/`, `null/`: indexed permutation assignments and statistics
- `lopo/`, `supervised_lda.json`: participant robustness and supervised reference
- `figures/`: PCA, correlations, H1 null histograms, transfer, confusion and canonical coefficients

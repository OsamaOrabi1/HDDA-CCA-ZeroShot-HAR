# HDDA run report

Status: **primary_complete**. Full study complete: **True**.

Figures and tables are generated from saved records. A partial run has no completed confirmatory conclusions.

## Transfer

| Source | Group | CCA | Minimal CCA | Ridge | Chance |
|---|---|---:|---:|---:|---:|
| pe_text | published | 0.422 | 0.458 | 0.470 | 0.283 |
| pe_text | random_00 | 0.545 | 0.471 | 0.568 | 0.283 |
| pe_text | random_01 | 0.432 | 0.431 | 0.397 | 0.283 |
| pe_text | random_02 | 0.432 | 0.476 | 0.536 | 0.283 |
| pe_text | random_03 | 0.492 | 0.438 | 0.496 | 0.283 |
| pe_text | random_04 | 0.425 | 0.410 | 0.442 | 0.283 |
| pe_text | random_05 | 0.568 | 0.557 | 0.520 | 0.283 |
| pe_text | random_06 | 0.564 | 0.498 | 0.572 | 0.283 |
| pe_text | random_07 | 0.556 | 0.596 | 0.491 | 0.283 |
| pe_text | random_08 | 0.540 | 0.438 | 0.461 | 0.283 |
| pe_text | random_09 | 0.495 | 0.538 | 0.472 | 0.283 |
| mpnet_text | published | 0.549 | 0.543 | 0.543 | 0.283 |
| mpnet_text | random_00 | 0.585 | 0.511 | 0.582 | 0.283 |
| mpnet_text | random_01 | 0.463 | 0.488 | 0.421 | 0.283 |
| mpnet_text | random_02 | 0.599 | 0.569 | 0.540 | 0.283 |
| mpnet_text | random_03 | 0.550 | 0.487 | 0.580 | 0.283 |
| mpnet_text | random_04 | 0.491 | 0.359 | 0.464 | 0.283 |
| mpnet_text | random_05 | 0.576 | 0.597 | 0.550 | 0.283 |
| mpnet_text | random_06 | 0.599 | 0.567 | 0.542 | 0.283 |
| mpnet_text | random_07 | 0.571 | 0.581 | 0.574 | 0.283 |
| mpnet_text | random_08 | 0.513 | 0.481 | 0.448 | 0.283 |
| mpnet_text | random_09 | 0.597 | 0.540 | 0.562 | 0.283 |
| pe_video | published | 0.454 | 0.580 | 0.434 | 0.283 |
| pe_video | random_00 | 0.530 | 0.540 | 0.558 | 0.283 |
| pe_video | random_01 | 0.442 | 0.339 | 0.377 | 0.283 |
| pe_video | random_02 | 0.491 | 0.494 | 0.500 | 0.283 |
| pe_video | random_03 | 0.606 | 0.502 | 0.497 | 0.283 |
| pe_video | random_04 | 0.511 | 0.505 | 0.484 | 0.283 |
| pe_video | random_05 | 0.490 | 0.575 | 0.477 | 0.283 |
| pe_video | random_06 | 0.530 | 0.520 | 0.511 | 0.283 |
| pe_video | random_07 | 0.570 | 0.586 | 0.457 | 0.283 |
| pe_video | random_08 | 0.516 | 0.463 | 0.485 | 0.283 |
| pe_video | random_09 | 0.604 | 0.536 | 0.499 | 0.283 |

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

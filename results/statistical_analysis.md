# Statistical Analysis — Final ImageBench v2 Experiment

**Input dataset:** `final_experiment_2026-12-15_165543.csv`  
**Records:** 800 total, 800 successful, 0 failed  
**Design:** 10 images x 4 formats x 10 trials x 2 cache modes (target 800)  
**Analysis date:** 2026-12-15

## LCP candidate validity

LCP summary statistics use **only observations in which the final LCP element was the expected image**. An H1, another element, a different URL or a missing entry is never replaced by image load time and is never counted as a valid image LCP.

| Format | Cache | Successful records | Valid image LCP | Valid % | No entry | Wrong element |
|---|---|---:|---:|---:|---:|---:|
| JPEG | cold | 100 | 100 | 100.0% | 0 | 0 |
| JPEG | warm | 100 | 100 | 100.0% | 0 | 0 |
| PNG | cold | 100 | 100 | 100.0% | 0 | 0 |
| PNG | warm | 100 | 100 | 100.0% | 0 | 0 |
| WebP | cold | 100 | 100 | 100.0% | 0 | 0 |
| WebP | warm | 100 | 100 | 100.0% | 0 | 0 |
| AVIF | cold | 100 | 100 | 100.0% | 0 | 0 |
| AVIF | warm | 100 | 100 | 100.0% | 0 | 0 |

## Descriptive results

Values are mean ± sample SD, with the 95 % confidence interval of the mean in brackets. LCP values are conditional on a valid image candidate.

### Cold cache

| Metric | JPEG | PNG | WebP | AVIF |
|---|---:|---:|---:|---:|
| Page load time (ms) | 44.20 ± 9.52 [42.32, 46.09] | 44.33 ± 10.36 [42.28, 46.39] | 44.69 ± 11.63 [42.38, 47.00] | 46.52 ± 16.68 [43.21, 49.83] |
| First Contentful Paint (ms) | 82.96 ± 23.08 [78.38, 87.54] | 79.72 ± 21.28 [75.50, 83.94] | 80.52 ± 23.56 [75.84, 85.20] | 95.16 ± 49.51 [85.34, 104.98] |
| Largest Contentful Paint (valid image candidates) (ms) | 85.00 ± 23.55 [80.33, 89.67] | 80.88 ± 22.68 [76.38, 85.38] | 82.12 ± 24.67 [77.23, 87.01] | 96.64 ± 51.28 [86.46, 106.82] |
| Image resource duration (ms) | 6.75 ± 2.39 [6.28, 7.22] | 6.30 ± 2.02 [5.91, 6.70] | 6.09 ± 2.08 [5.68, 6.50] | 6.50 ± 2.93 [5.92, 7.09] |
| Transfer size (bytes) | 40460.00 ± 20630.73 [36366.41, 44553.59] | 11526.90 ± 3524.29 [10827.61, 12226.19] | 17512.20 ± 11340.07 [15262.08, 19762.32] | 4374.10 ± 2056.65 [3966.02, 4782.18] |
| Encoded body size (bytes) | 40160.00 ± 20630.73 [36066.41, 44253.59] | 11226.90 ± 3524.29 [10527.61, 11926.19] | 17212.20 ± 11340.07 [14962.08, 19462.32] | 4074.10 ± 2056.65 [3666.02, 4482.18] |
| Decoded HTTP body size (bytes) | 40160.00 ± 20630.73 [36066.41, 44253.59] | 11226.90 ± 3524.29 [10527.61, 11926.19] | 17212.20 ± 11340.07 [14962.08, 19462.32] | 4074.10 ± 2056.65 [3666.02, 4482.18] |
| Decoded pixel buffer size (bytes) | 2880000.00 ± 0.00 [2880000.00, 2880000.00] | 2976000.00 ± 289450.89 [2918566.66, 3033433.34] | 2976000.00 ± 289450.89 [2918566.66, 3033433.34] | 2880000.00 ± 0.00 [2880000.00, 2880000.00] |

### Warm cache

| Metric | JPEG | PNG | WebP | AVIF |
|---|---:|---:|---:|---:|
| Page load time (ms) | 40.83 ± 13.25 [38.20, 43.46] | 40.00 ± 10.50 [37.92, 42.08] | 38.30 ± 9.30 [36.46, 40.15] | 38.12 ± 8.84 [36.37, 39.87] |
| First Contentful Paint (ms) | 70.96 ± 21.88 [66.62, 75.30] | 65.36 ± 18.90 [61.61, 69.11] | 65.08 ± 19.10 [61.29, 68.87] | 72.00 ± 26.17 [66.81, 77.19] |
| Largest Contentful Paint (valid image candidates) (ms) | 75.68 ± 28.48 [70.03, 81.33] | 67.12 ± 21.56 [62.84, 71.40] | 67.16 ± 22.67 [62.66, 71.66] | 75.24 ± 32.09 [68.87, 81.61] |
| Image resource duration (ms) | 2.90 ± 1.48 [2.61, 3.19] | 2.77 ± 1.63 [2.44, 3.09] | 2.56 ± 1.40 [2.29, 2.84] | 2.54 ± 1.05 [2.34, 2.75] |
| Transfer size (bytes) | 0.00 ± 0.00 [0.00, 0.00] | 0.00 ± 0.00 [0.00, 0.00] | 0.00 ± 0.00 [0.00, 0.00] | 0.00 ± 0.00 [0.00, 0.00] |
| Encoded body size (bytes) | 40160.00 ± 20630.73 [36066.41, 44253.59] | 11226.90 ± 3524.29 [10527.61, 11926.19] | 17212.20 ± 11340.07 [14962.08, 19462.32] | 4074.10 ± 2056.65 [3666.02, 4482.18] |
| Decoded HTTP body size (bytes) | 40160.00 ± 20630.73 [36066.41, 44253.59] | 11226.90 ± 3524.29 [10527.61, 11926.19] | 17212.20 ± 11340.07 [14962.08, 19462.32] | 4074.10 ± 2056.65 [3666.02, 4482.18] |
| Decoded pixel buffer size (bytes) | 2880000.00 ± 0.00 [2880000.00, 2880000.00] | 2976000.00 ± 289450.89 [2918566.66, 3033433.34] | 2976000.00 ± 289450.89 [2918566.66, 3033433.34] | 2880000.00 ± 0.00 [2880000.00, 2880000.00] |

## Inferential tests

Each image contributes one block (the mean of its 10 trials) to a Friedman repeated-measures test across the four formats. Friedman is the non-parametric alternative to one-way repeated-measures ANOVA. It was chosen because the timing distributions are bounded, skewed and heteroscedastic, and with 10 blocks the normality and sphericity assumptions required by parametric RM-ANOVA are not defensible. Post-hoc pairwise Wilcoxon signed-rank tests use Holm correction within each metric and cache-mode family. Effect sizes are rank-biserial correlations (positive means the first-named format is larger).

| Cache | Metric | Friedman χ² | df | p | Kendall's W |
|---|---|---:|---:|---:|---:|
| cold | Page load time | 2.160 | 3 | 0.54 | 0.072 |
| cold | First Contentful Paint | 13.800 | 3 | 0.00319 | 0.460 |
| cold | Largest Contentful Paint (valid image candidates) | 10.560 | 3 | 0.0144 | 0.352 |
| cold | Image resource duration | 5.400 | 3 | 0.145 | 0.180 |
| cold | Transfer size | 28.920 | 3 | 2.33e-06 | 0.964 |
| cold | Encoded body size | 28.920 | 3 | 2.33e-06 | 0.964 |
| cold | Decoded HTTP body size | 28.920 | 3 | 2.33e-06 | 0.964 |
| cold | Decoded pixel buffer size | 3.000 | 3 | 0.392 | 0.100 |
| warm | Page load time | 6.600 | 3 | 0.0858 | 0.220 |
| warm | First Contentful Paint | 10.030 | 3 | 0.0183 | 0.334 |
| warm | Largest Contentful Paint (valid image candidates) | 9.545 | 3 | 0.0229 | 0.318 |
| warm | Image resource duration | 2.520 | 3 | 0.472 | 0.084 |
| warm | Transfer size | nan | 3 | nan | nan |
| warm | Encoded body size | 28.920 | 3 | 2.33e-06 | 0.964 |
| warm | Decoded HTTP body size | 28.920 | 3 | 2.33e-06 | 0.964 |
| warm | Decoded pixel buffer size | 3.000 | 3 | 0.392 | 0.100 |

### Pairwise comparisons for primary metrics

#### Cold cache — Page load time

| Comparison | Median difference | 95 % bootstrap CI | Rank-biserial | p (raw) | p (Holm) |
|---|---:|---|---:|---:|---:|
| JPEG vs PNG | -2.17 | [-4.75, 4.92] | -0.09 | 0.846 | 1 |
| JPEG vs WebP | 2.00 | [-8.03, 4.96] | -0.13 | 0.77 | 1 |
| JPEG vs AVIF | -1.38 | [-7.29, 2.40] | -0.45 | 0.232 | 1 |
| PNG vs WebP | -0.01 | [-4.09, 4.52] | -0.05 | 0.922 | 1 |
| PNG vs AVIF | -4.13 | [-5.75, 1.32] | -0.45 | 0.232 | 1 |
| WebP vs AVIF | -2.04 | [-4.79, 2.04] | -0.42 | 0.275 | 1 |

#### Cold cache — First Contentful Paint

| Comparison | Median difference | 95 % bootstrap CI | Rank-biserial | p (raw) | p (Holm) |
|---|---:|---|---:|---:|---:|
| JPEG vs PNG | 4.80 | [-5.20, 10.80] | 0.36 | 0.334 | 1 |
| JPEG vs WebP | 4.80 | [-7.40, 14.00] | 0.16 | 0.676 | 1 |
| JPEG vs AVIF | -7.40 | [-23.60, 0.80] | -0.73 | 0.041 | 0.164 |
| PNG vs WebP | -0.40 | [-5.40, 3.80] | -0.20 | 0.621 | 1 |
| PNG vs AVIF | -17.40 | [-22.80, -6.80] | -0.93 | 0.00586 | 0.0293 |
| WebP vs AVIF | -16.00 | [-20.60, -7.60] | -1.00 | 0.00195 | 0.0117 |

#### Cold cache — Largest Contentful Paint (valid image candidates)

| Comparison | Median difference | 95 % bootstrap CI | Rank-biserial | p (raw) | p (Holm) |
|---|---:|---|---:|---:|---:|
| JPEG vs PNG | 7.00 | [-5.00, 12.40] | 0.44 | 0.24 | 0.721 |
| JPEG vs WebP | 7.60 | [-9.20, 11.20] | 0.18 | 0.646 | 0.984 |
| JPEG vs AVIF | -7.40 | [-27.20, 3.00] | -0.60 | 0.105 | 0.422 |
| PNG vs WebP | -3.20 | [-4.61, 3.20] | -0.27 | 0.492 | 0.984 |
| PNG vs AVIF | -16.80 | [-27.20, -6.00] | -0.87 | 0.0117 | 0.0586 |
| WebP vs AVIF | -15.40 | [-23.00, -4.40] | -1.00 | 0.00195 | 0.0117 |

#### Cold cache — Image resource duration

| Comparison | Median difference | 95 % bootstrap CI | Rank-biserial | p (raw) | p (Holm) |
|---|---:|---|---:|---:|---:|
| JPEG vs PNG | 0.72 | [-0.45, 1.32] | 0.42 | 0.275 | 1 |
| JPEG vs WebP | 0.91 | [-0.13, 1.62] | 0.56 | 0.131 | 0.654 |
| JPEG vs AVIF | 0.72 | [-0.79, 1.35] | 0.16 | 0.695 | 1 |
| PNG vs WebP | 0.23 | [-0.38, 0.70] | 0.35 | 0.375 | 1 |
| PNG vs AVIF | -0.28 | [-0.50, 0.24] | -0.27 | 0.492 | 1 |
| WebP vs AVIF | -0.26 | [-0.94, 0.20] | -0.60 | 0.105 | 0.633 |

#### Cold cache — Transfer size

| Comparison | Median difference | 95 % bootstrap CI | Rank-biserial | p (raw) | p (Holm) |
|---|---:|---|---:|---:|---:|
| JPEG vs PNG | 20929.50 | [17917.50, 38458.50] | 1.00 | 0.00195 | 0.0117 |
| JPEG vs WebP | 19788.00 | [15626.00, 29809.50] | 1.00 | 0.00195 | 0.0117 |
| JPEG vs AVIF | 28837.00 | [23292.00, 45193.00] | 1.00 | 0.00195 | 0.0117 |
| PNG vs WebP | -2358.50 | [-8904.50, -971.00] | -0.89 | 0.00977 | 0.0117 |
| PNG vs AVIF | 7381.00 | [5597.50, 8889.00] | 1.00 | 0.00195 | 0.0117 |
| WebP vs AVIF | 10138.00 | [8154.00, 14995.00] | 1.00 | 0.00195 | 0.0117 |

#### Warm cache — Page load time

| Comparison | Median difference | 95 % bootstrap CI | Rank-biserial | p (raw) | p (Holm) |
|---|---:|---|---:|---:|---:|
| JPEG vs PNG | -0.56 | [-2.43, 3.38] | 0.02 | 1 | 1 |
| JPEG vs WebP | 1.28 | [-0.88, 6.94] | 0.45 | 0.232 | 0.93 |
| JPEG vs AVIF | 2.33 | [-0.39, 8.41] | 0.60 | 0.105 | 0.527 |
| PNG vs WebP | 1.14 | [-1.46, 4.89] | 0.35 | 0.375 | 1 |
| PNG vs AVIF | 1.46 | [0.58, 2.90] | 0.67 | 0.0645 | 0.387 |
| WebP vs AVIF | 1.78 | [-3.71, 3.49] | 0.20 | 0.625 | 1 |

#### Warm cache — First Contentful Paint

| Comparison | Median difference | 95 % bootstrap CI | Rank-biserial | p (raw) | p (Holm) |
|---|---:|---|---:|---:|---:|
| JPEG vs PNG | 7.40 | [0.00, 10.80] | 0.78 | 0.0391 | 0.156 |
| JPEG vs WebP | 7.40 | [0.40, 11.20] | 0.71 | 0.0488 | 0.156 |
| JPEG vs AVIF | -2.20 | [-6.80, 7.60] | -0.13 | 0.77 | 1 |
| PNG vs WebP | -0.40 | [-6.00, 6.40] | 0.05 | 0.9 | 1 |
| PNG vs AVIF | -4.80 | [-12.60, -1.60] | -0.89 | 0.00977 | 0.0586 |
| WebP vs AVIF | -2.60 | [-13.60, -0.80] | -0.85 | 0.0156 | 0.0781 |

#### Warm cache — Largest Contentful Paint (valid image candidates)

| Comparison | Median difference | 95 % bootstrap CI | Rank-biserial | p (raw) | p (Holm) |
|---|---:|---|---:|---:|---:|
| JPEG vs PNG | 13.60 | [-1.60, 16.80] | 0.75 | 0.0371 | 0.148 |
| JPEG vs WebP | 10.40 | [4.40, 13.80] | 0.67 | 0.0645 | 0.193 |
| JPEG vs AVIF | 0.00 | [-8.60, 9.20] | 0.04 | 0.939 | 1 |
| PNG vs WebP | -0.60 | [-6.00, 8.80] | -0.02 | 1 | 1 |
| PNG vs AVIF | -5.60 | [-16.40, 0.00] | -0.87 | 0.0195 | 0.117 |
| WebP vs AVIF | -4.80 | [-15.80, -0.20] | -0.80 | 0.0215 | 0.117 |

#### Warm cache — Image resource duration

| Comparison | Median difference | 95 % bootstrap CI | Rank-biserial | p (raw) | p (Holm) |
|---|---:|---|---:|---:|---:|
| JPEG vs PNG | 0.20 | [-0.41, 0.65] | 0.24 | 0.557 | 1 |
| JPEG vs WebP | 0.47 | [0.16, 0.55] | 0.67 | 0.0645 | 0.387 |
| JPEG vs AVIF | -0.01 | [-0.16, 0.94] | 0.27 | 0.492 | 1 |
| PNG vs WebP | 0.20 | [-0.17, 0.66] | 0.38 | 0.322 | 1 |
| PNG vs AVIF | 0.30 | [-0.64, 0.83] | 0.25 | 0.51 | 1 |
| WebP vs AVIF | -0.18 | [-0.53, 0.64] | -0.02 | 1 | 1 |

#### Warm cache — Transfer size

| Comparison | Median difference | 95 % bootstrap CI | Rank-biserial | p (raw) | p (Holm) |
|---|---:|---|---:|---:|---:|
| JPEG vs PNG | 0.00 | [0.00, 0.00] | 0.00 | 1 | 1 |
| JPEG vs WebP | 0.00 | [0.00, 0.00] | 0.00 | 1 | 1 |
| JPEG vs AVIF | 0.00 | [0.00, 0.00] | 0.00 | 1 | 1 |
| PNG vs WebP | 0.00 | [0.00, 0.00] | 0.00 | 1 | 1 |
| PNG vs AVIF | 0.00 | [0.00, 0.00] | 0.00 | 1 | 1 |
| WebP vs AVIF | 0.00 | [0.00, 0.00] | 0.00 | 1 | 1 |

### Cold versus warm cache

| Metric | Format | Median cold − warm | 95 % bootstrap CI | Rank-biserial | p (raw) | p (Holm) |
|---|---|---:|---|---:|---:|---:|
| Page load time | JPEG | 3.23 | [-0.79, 8.17] | 0.67 | 0.0645 | 0.0742 |
| First Contentful Paint | JPEG | 9.20 | [4.00, 18.80] | 1.00 | 0.00195 | 0.00781 |
| Largest Contentful Paint (valid image candidates) | JPEG | 7.60 | [0.60, 18.40] | 0.82 | 0.0195 | 0.0195 |
| Image resource duration | JPEG | 3.59 | [3.08, 4.71] | 1.00 | 0.00195 | 0.00781 |
| Transfer size | JPEG | 32514.50 | [27644.50, 49630.00] | 1.00 | 0.00195 | 0.00781 |
| Encoded body size | JPEG | 0.00 | [0.00, 0.00] | 0.00 | 1 | 1 |
| Decoded HTTP body size | JPEG | 0.00 | [0.00, 0.00] | 0.00 | 1 | 1 |
| Decoded pixel buffer size | JPEG | 0.00 | [0.00, 0.00] | 0.00 | 1 | 1 |
| Page load time | PNG | 4.79 | [1.81, 8.58] | 0.75 | 0.0371 | 0.0742 |
| First Contentful Paint | PNG | 14.40 | [10.40, 19.60] | 1.00 | 0.00195 | 0.00781 |
| Largest Contentful Paint (valid image candidates) | PNG | 10.80 | [8.40, 18.60] | 1.00 | 0.00195 | 0.00781 |
| Image resource duration | PNG | 3.90 | [2.69, 4.33] | 1.00 | 0.00195 | 0.00781 |
| Transfer size | PNG | 11352.50 | [8053.00, 13487.00] | 1.00 | 0.00195 | 0.00781 |
| Encoded body size | PNG | 0.00 | [0.00, 0.00] | 0.00 | 1 | 1 |
| Decoded HTTP body size | PNG | 0.00 | [0.00, 0.00] | 0.00 | 1 | 1 |
| Decoded pixel buffer size | PNG | 0.00 | [0.00, 0.00] | 0.00 | 1 | 1 |
| Page load time | WebP | 3.37 | [1.58, 13.09] | 1.00 | 0.00195 | 0.00781 |
| First Contentful Paint | WebP | 13.80 | [9.40, 25.20] | 1.00 | 0.00195 | 0.00781 |
| Largest Contentful Paint (valid image candidates) | WebP | 15.60 | [8.80, 21.60] | 0.96 | 0.00391 | 0.0117 |
| Image resource duration | WebP | 3.62 | [3.05, 3.80] | 1.00 | 0.00195 | 0.00781 |
| Transfer size | WebP | 13867.00 | [10888.00, 20043.00] | 1.00 | 0.00195 | 0.00781 |
| Encoded body size | WebP | 0.00 | [0.00, 0.00] | 0.00 | 1 | 1 |
| Decoded HTTP body size | WebP | 0.00 | [0.00, 0.00] | 0.00 | 1 | 1 |
| Decoded pixel buffer size | WebP | 0.00 | [0.00, 0.00] | 0.00 | 1 | 1 |
| Page load time | AVIF | 8.76 | [4.17, 12.84] | 1.00 | 0.00195 | 0.00781 |
| First Contentful Paint | AVIF | 22.80 | [9.60, 33.60] | 1.00 | 0.00391 | 0.00781 |
| Largest Contentful Paint (valid image candidates) | AVIF | 20.80 | [6.40, 35.40] | 0.95 | 0.00586 | 0.0117 |
| Image resource duration | AVIF | 3.76 | [3.09, 5.19] | 1.00 | 0.00195 | 0.00781 |
| Transfer size | AVIF | 3729.00 | [2734.00, 5221.00] | 1.00 | 0.00195 | 0.00781 |
| Encoded body size | AVIF | 0.00 | [0.00, 0.00] | 0.00 | 1 | 1 |
| Decoded HTTP body size | AVIF | 0.00 | [0.00, 0.00] | 0.00 | 1 | 1 |
| Decoded pixel buffer size | AVIF | 0.00 | [0.00, 0.00] | 0.00 | 1 | 1 |

## Interpretation

- **Cold cache, Page load time:** lowest median was AVIF (41.55), highest was PNG (41.95); Friedman p = 0.54, Kendall's W = 0.072.
- **Cold cache, First Contentful Paint:** lowest median was WebP (78.00), highest was AVIF (94.00); Friedman p = 0.00319, Kendall's W = 0.460.
- **Cold cache, Largest Contentful Paint (valid image candidates):** lowest median was PNG (80.00), highest was AVIF (94.00); Friedman p = 0.0144, Kendall's W = 0.352.
- **Cold cache, Image resource duration:** lowest median was WebP (5.60), highest was JPEG (6.25); Friedman p = 0.145, Kendall's W = 0.180.
- **Warm cache, Page load time:** lowest median was AVIF (36.20), highest was PNG (37.50); Friedman p = 0.0858, Kendall's W = 0.220.
- **Warm cache, First Contentful Paint:** lowest median was WebP (56.00), highest was JPEG (64.00); Friedman p = 0.0183, Kendall's W = 0.334.
- **Warm cache, Largest Contentful Paint (valid image candidates):** lowest median was WebP (56.00), highest was JPEG (64.00); Friedman p = 0.0229, Kendall's W = 0.318.
- **Warm cache, Image resource duration:** lowest median was AVIF (2.30), highest was JPEG (2.55); Friedman p = 0.472, Kendall's W = 0.084.

- **Cold transfer size:** AVIF had the smallest mean image transfer (4374 bytes); JPEG had the largest (40460 bytes).
- **Smallest file did not paint first:** AVIF had the smallest cold transfer (4374 bytes) but the latest cold FCP (95.16 ms vs 79.72–82.96 ms) and the latest cold image LCP (96.64 ms vs 80.88–85.00 ms). Image resource duration was similar across formats, so the difference is consistent with decode/paint cost rather than transfer time, particularly on the 2-core Celeron test machine.
- **LCP validity:** all formats produced a valid image LCP candidate in every successful observation. Cross-format LCP comparison is therefore supported for this benchmark configuration.

## Assumptions, multiple comparisons and practical significance

- The image is the experimental unit for the Friedman test (n = 10 blocks). Trials are technical repeats and are averaged, which avoids pretending that 100 correlated trial-level observations are 100 independent subjects.
- Holm correction is applied within each metric × cache-mode family (six pairwise comparisons), and separately within each metric family for the four cold-versus-warm comparisons. No family-wise correction is applied across different metrics, because each metric answers a different research question.
- Statistical significance is not the same as practical importance. Differences of a few milliseconds on localhost, or a few kilobytes on a synthetic dataset, should not be translated directly into user-perceived benefit.
- The bootstrap confidence intervals for median paired differences use 10,000 resamples and are descriptive; they do not correct for multiple comparisons.

## Limitations

- Localhost removes most network latency. Page load time and image resource duration are dominated by browser scheduling, decode and paint costs rather than by transfer time.
- The 10 synthetic images are not a probability sample of web images. Flat-colour graphics favour PNG and penalise JPEG.
- The benchmark display is 600 x 400 CSS pixels (natural 1200 x 800) so that all formats remain above Chromium's 0.05 bits-per-displayed-pixel LCP eligibility threshold. A 1200 x 800 display would make 8 of 10 AVIF variants ineligible for LCP; that behaviour is documented separately and is not treated as a timing result.
- One browser engine, one operating system and one machine were used. The results should not be generalised to Firefox, Safari, mobile devices or real network conditions without replication.

# Statistical analysis (ImageBench V2)

- **Input:** `imagebench_v2_2026-12-15_181001.csv`
- **Records:** 800; successful 800; failed 0
- **Valid image LCP:** 800 / 800 (100.0%)
- **Images:** 10; formats: JPEG, PNG, WebP, AVIF; cache modes: cold, warm

All inference uses **image blocks** (the mean of the ten trials per image), so the repeated unit is the image, not the individual trial. Trials are technical replicates and are not treated as independent observations.

## 1. Data validation

| Check | Result |
|---|---|
| Planned measurements | 800 |
| Successful | 800 |
| Failed | 0 |
| Valid image LCP | 800 |
| Duplicate (image, format, cache, trial) keys | 0 |
| Required fields with missing values | 0 |
| Extreme outliers flagged (retained) | 87 |

Records per format: JPEG 200, PNG 200, WebP 200, AVIF 200.

Records per cache mode: cold 400, warm 400.

| Format | Cold | Warm |
|---|---:|---:|
| JPEG | 100 | 100 |
| PNG | 100 | 100 |
| WebP | 100 | 100 |
| AVIF | 100 | 100 |

Records per image: 01=80, 02=80, 03=80, 04=80, 05=80, 06=80, 07=80, 08=80, 09=80, 10=80.

No duplicate measurement keys were found.

No required field was missing in any successful record.

### Outliers

87 individual trial values are extreme outliers (outside Q1 - 3 x IQR or Q3 + 3 x IQR) computed **within each image x format x cache group**, where the ten trials are directly comparable. They are listed in `outliers.csv` and were **retained**: browser timing measurements are right-skewed, and deleting slow trials would bias the comparison in favour of whichever format happened to be measured last. Robust summaries (median, rank-based tests) are reported alongside means for this reason. Pooling different images would flag genuine file-size differences as outliers, which is why the grouping is per image.

## 2. Descriptive statistics

### Page load time (ms)

| Format | Cache | n | Mean | Median | SD | Min | Max | 95% CI |
|---|---|---:|---:|---:|---:|---:|---:|---|
| JPEG | cold | 100 | 40.21 | 38.70 | 7.66 | 32.10 | 95.30 | 38.69 – 41.73 |
| JPEG | warm | 100 | 35.06 | 34.30 | 4.40 | 28.10 | 64.00 | 34.19 – 35.94 |
| PNG | cold | 100 | 38.95 | 38.25 | 4.83 | 32.30 | 62.20 | 38.00 – 39.91 |
| PNG | warm | 100 | 34.49 | 33.50 | 5.14 | 27.90 | 62.30 | 33.47 – 35.51 |
| WebP | cold | 100 | 39.12 | 37.65 | 5.82 | 29.20 | 72.10 | 37.96 – 40.27 |
| WebP | warm | 100 | 34.74 | 33.90 | 5.53 | 27.30 | 67.70 | 33.64 – 35.83 |
| AVIF | cold | 100 | 40.21 | 37.80 | 9.25 | 30.30 | 91.50 | 38.37 – 42.05 |
| AVIF | warm | 100 | 34.60 | 33.80 | 4.28 | 27.90 | 52.30 | 33.75 – 35.45 |

### First Contentful Paint (ms)

| Format | Cache | n | Mean | Median | SD | Min | Max | 95% CI |
|---|---|---:|---:|---:|---:|---:|---:|---|
| JPEG | cold | 100 | 77.00 | 80.00 | 21.63 | 48.00 | 188.00 | 72.71 – 81.29 |
| JPEG | warm | 100 | 61.44 | 56.00 | 14.55 | 44.00 | 96.00 | 58.55 – 64.33 |
| PNG | cold | 100 | 71.36 | 74.00 | 15.24 | 48.00 | 136.00 | 68.34 – 74.38 |
| PNG | warm | 100 | 58.76 | 52.00 | 13.13 | 44.00 | 104.00 | 56.15 – 61.37 |
| WebP | cold | 100 | 74.04 | 80.00 | 16.55 | 48.00 | 116.00 | 70.76 – 77.32 |
| WebP | warm | 100 | 61.72 | 56.00 | 17.23 | 40.00 | 108.00 | 58.30 – 65.14 |
| AVIF | cold | 100 | 82.08 | 84.00 | 26.26 | 48.00 | 144.00 | 76.87 – 87.29 |
| AVIF | warm | 100 | 65.24 | 56.00 | 21.88 | 44.00 | 124.00 | 60.90 – 69.58 |

### Largest Contentful Paint (valid image candidates) (ms)

| Format | Cache | n | Mean | Median | SD | Min | Max | 95% CI |
|---|---|---:|---:|---:|---:|---:|---:|---|
| JPEG | cold | 100 | 81.24 | 88.00 | 24.03 | 48.00 | 188.00 | 76.47 – 86.01 |
| JPEG | warm | 100 | 65.28 | 56.00 | 20.38 | 44.00 | 116.00 | 61.24 – 69.32 |
| PNG | cold | 100 | 72.72 | 76.00 | 16.96 | 48.00 | 136.00 | 69.36 – 76.08 |
| PNG | warm | 100 | 60.08 | 52.00 | 15.87 | 44.00 | 108.00 | 56.93 – 63.23 |
| WebP | cold | 100 | 74.96 | 80.00 | 17.63 | 48.00 | 116.00 | 71.46 – 78.46 |
| WebP | warm | 100 | 64.08 | 56.00 | 21.27 | 40.00 | 124.00 | 59.86 – 68.30 |
| AVIF | cold | 100 | 83.52 | 84.00 | 28.22 | 48.00 | 144.00 | 77.92 – 89.12 |
| AVIF | warm | 100 | 67.44 | 56.00 | 26.26 | 44.00 | 144.00 | 62.23 – 72.65 |

### Image resource duration (ms)

| Format | Cache | n | Mean | Median | SD | Min | Max | 95% CI |
|---|---|---:|---:|---:|---:|---:|---:|---|
| JPEG | cold | 100 | 6.12 | 5.80 | 1.87 | 3.60 | 15.50 | 5.74 – 6.49 |
| JPEG | warm | 100 | 2.62 | 2.25 | 1.17 | 1.00 | 5.60 | 2.39 – 2.85 |
| PNG | cold | 100 | 5.78 | 5.40 | 1.77 | 2.80 | 13.30 | 5.43 – 6.13 |
| PNG | warm | 100 | 2.43 | 2.20 | 1.06 | 1.10 | 6.90 | 2.22 – 2.64 |
| WebP | cold | 100 | 5.62 | 5.40 | 1.38 | 3.00 | 10.50 | 5.34 – 5.89 |
| WebP | warm | 100 | 2.36 | 2.10 | 0.98 | 1.20 | 6.20 | 2.16 – 2.55 |
| AVIF | cold | 100 | 5.61 | 5.40 | 1.99 | 2.90 | 19.00 | 5.21 – 6.00 |
| AVIF | warm | 100 | 2.49 | 2.20 | 1.06 | 1.10 | 5.60 | 2.28 – 2.70 |

### Transfer size (bytes)

| Format | Cache | n | Mean | Median | SD | Min | Max | 95% CI |
|---|---|---:|---:|---:|---:|---:|---:|---|
| JPEG | cold | 100 | 40460.00 | 32514.50 | 20630.73 | 20720.00 | 94283.00 | 36366.41 – 44553.59 |
| JPEG | warm | 100 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 – 0.00 |
| PNG | cold | 100 | 11526.90 | 11352.50 | 3524.29 | 7655.00 | 19627.00 | 10827.61 – 12226.19 |
| PNG | warm | 100 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 – 0.00 |
| WebP | cold | 100 | 17512.20 | 13867.00 | 11340.07 | 6740.00 | 48810.00 | 15262.08 – 19762.32 |
| WebP | warm | 100 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 – 0.00 |
| AVIF | cold | 100 | 4374.10 | 3729.00 | 2056.65 | 2094.00 | 9235.00 | 3966.02 – 4782.18 |
| AVIF | warm | 100 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 – 0.00 |

### Decoded HTTP body size (bytes)

| Format | Cache | n | Mean | Median | SD | Min | Max | 95% CI |
|---|---|---:|---:|---:|---:|---:|---:|---|
| JPEG | cold | 100 | 40160.00 | 32214.50 | 20630.73 | 20420.00 | 93983.00 | 36066.41 – 44253.59 |
| JPEG | warm | 100 | 40160.00 | 32214.50 | 20630.73 | 20420.00 | 93983.00 | 36066.41 – 44253.59 |
| PNG | cold | 100 | 11226.90 | 11052.50 | 3524.29 | 7355.00 | 19327.00 | 10527.61 – 11926.19 |
| PNG | warm | 100 | 11226.90 | 11052.50 | 3524.29 | 7355.00 | 19327.00 | 10527.61 – 11926.19 |
| WebP | cold | 100 | 17212.20 | 13567.00 | 11340.07 | 6440.00 | 48510.00 | 14962.08 – 19462.32 |
| WebP | warm | 100 | 17212.20 | 13567.00 | 11340.07 | 6440.00 | 48510.00 | 14962.08 – 19462.32 |
| AVIF | cold | 100 | 4074.10 | 3429.00 | 2056.65 | 1794.00 | 8935.00 | 3666.02 – 4482.18 |
| AVIF | warm | 100 | 4074.10 | 3429.00 | 2056.65 | 1794.00 | 8935.00 | 3666.02 – 4482.18 |

LCP statistics include valid image candidates only; the LCP validity table below shows that every record qualified in this run.

## 3. Percentage difference relative to PNG

### Cold cache

| Metric | JPEG | WebP | AVIF |
|---|---:|---:|---:|
| Page load time | +3.2% | +0.4% | +3.2% |
| First Contentful Paint | +7.9% | +3.8% | +15.0% |
| Largest Contentful Paint (valid image candidates) | +11.7% | +3.1% | +14.9% |
| Image resource duration | +5.9% | -2.8% | -2.9% |
| Transfer size | +251.0% | +51.9% | -62.1% |
| Encoded body size | +257.7% | +53.3% | -63.7% |
| Decoded HTTP body size | +257.7% | +53.3% | -63.7% |

### Warm cache

| Metric | JPEG | WebP | AVIF |
|---|---:|---:|---:|
| Page load time | +1.7% | +0.7% | +0.3% |
| First Contentful Paint | +4.6% | +5.0% | +11.0% |
| Largest Contentful Paint (valid image candidates) | +8.7% | +6.7% | +12.2% |
| Image resource duration | +7.7% | -3.1% | +2.5% |
| Transfer size | n/a | n/a | n/a |
| Encoded body size | +257.7% | +53.3% | -63.7% |
| Decoded HTTP body size | +257.7% | +53.3% | -63.7% |

Percentages are computed from means; negative values are faster/smaller than PNG.

## 4. Inferential statistics

### 4.1 Friedman tests (four formats, ten image blocks)

| Metric | Cache | χ² | p | Kendall's W | Result |
|---|---|---:|---:|---:|---|
| Page load time | cold | 2.52 | 0.4717 | 0.084 | not significant |
| Page load time | warm | 0.6 | 0.8964 | 0.02 | not significant |
| First Contentful Paint | cold | 8.04 | 0.0452 | 0.268 | significant |
| First Contentful Paint | warm | 5.16 | 0.1604 | 0.172 | not significant |
| Largest Contentful Paint (valid image candidates) | cold | 8.04 | 0.0452 | 0.268 | significant |
| Largest Contentful Paint (valid image candidates) | warm | 8.9694 | 0.0297 | 0.299 | significant |
| Image resource duration | cold | 4.56 | 0.2070 | 0.152 | not significant |
| Image resource duration | warm | 3.12 | 0.3735 | 0.104 | not significant |
| Transfer size | cold | 28.92 | < 0.0001 | 0.964 | significant |
| Transfer size | warm | 0.0 | 1.0000 | 0.0 | degenerate (all values equal) |
| Encoded body size | cold | 28.92 | < 0.0001 | 0.964 | significant |
| Encoded body size | warm | 28.92 | < 0.0001 | 0.964 | significant |
| Decoded HTTP body size | cold | 28.92 | < 0.0001 | 0.964 | significant |
| Decoded HTTP body size | warm | 28.92 | < 0.0001 | 0.964 | significant |

### 4.2 Holm-corrected pairwise Wilcoxon tests

Significant contrasts after Holm correction (α = 0.05):

| Metric | Cache | Comparison | Median diff | 95% CI of median diff | p (Holm) | r |
|---|---|---|---:|---|---:|---:|
| First Contentful Paint | cold | PNG vs AVIF | -12.0 | -17.2 to -4.8 | 0.0352 | -0.9273 |
| Largest Contentful Paint (valid image candidates) | cold | PNG vs AVIF | -12.2 | -17.2 to -4.8 | 0.0352 | -0.9273 |
| Transfer size | cold | JPEG vs PNG | 20929.5 | 17917.5 to 36496.0 | 0.0117 | 1.0 |
| Transfer size | cold | JPEG vs WebP | 19788.0 | 15626.0 to 29809.5 | 0.0117 | 1.0 |
| Transfer size | cold | JPEG vs AVIF | 28837.0 | 23292.0 to 45193.0 | 0.0117 | 1.0 |
| Transfer size | cold | PNG vs WebP | -2358.5 | -8904.5 to -971.0 | 0.0117 | -0.8909 |
| Transfer size | cold | PNG vs AVIF | 7381.0 | 5597.5 to 8889.0 | 0.0117 | 1.0 |
| Transfer size | cold | WebP vs AVIF | 10138.0 | 8154.0 to 14995.0 | 0.0117 | 1.0 |
| Encoded body size | cold | JPEG vs PNG | 20929.5 | 17917.5 to 38458.5 | 0.0117 | 1.0 |
| Encoded body size | cold | JPEG vs WebP | 19788.0 | 15626.0 to 29809.5 | 0.0117 | 1.0 |
| Encoded body size | cold | JPEG vs AVIF | 28837.0 | 23292.0 to 45193.0 | 0.0117 | 1.0 |
| Encoded body size | cold | PNG vs WebP | -2358.5 | -8904.5 to -971.0 | 0.0117 | -0.8909 |
| Encoded body size | cold | PNG vs AVIF | 7381.0 | 5806.0 to 8844.5 | 0.0117 | 1.0 |
| Encoded body size | cold | WebP vs AVIF | 10138.0 | 8154.0 to 14418.0 | 0.0117 | 1.0 |
| Encoded body size | warm | JPEG vs PNG | 20929.5 | 17917.5 to 38458.5 | 0.0117 | 1.0 |
| Encoded body size | warm | JPEG vs WebP | 19788.0 | 15626.0 to 29809.5 | 0.0117 | 1.0 |
| Encoded body size | warm | JPEG vs AVIF | 28837.0 | 23292.0 to 45193.0 | 0.0117 | 1.0 |
| Encoded body size | warm | PNG vs WebP | -2358.5 | -8904.5 to -971.0 | 0.0117 | -0.8909 |
| Encoded body size | warm | PNG vs AVIF | 7381.0 | 5597.5 to 8889.0 | 0.0117 | 1.0 |
| Encoded body size | warm | WebP vs AVIF | 10138.0 | 8154.0 to 14995.0 | 0.0117 | 1.0 |
| Decoded HTTP body size | cold | JPEG vs PNG | 20929.5 | 17917.5 to 38458.5 | 0.0117 | 1.0 |
| Decoded HTTP body size | cold | JPEG vs WebP | 19788.0 | 15626.0 to 29809.5 | 0.0117 | 1.0 |
| Decoded HTTP body size | cold | JPEG vs AVIF | 28837.0 | 23292.0 to 42293.5 | 0.0117 | 1.0 |
| Decoded HTTP body size | cold | PNG vs WebP | -2358.5 | -8748.5 to -971.0 | 0.0117 | -0.8909 |
| Decoded HTTP body size | cold | PNG vs AVIF | 7381.0 | 5597.5 to 8844.5 | 0.0117 | 1.0 |
| Decoded HTTP body size | cold | WebP vs AVIF | 10138.0 | 8154.0 to 14995.0 | 0.0117 | 1.0 |
| Decoded HTTP body size | warm | JPEG vs PNG | 20929.5 | 18052.5375 to 38458.5 | 0.0117 | 1.0 |
| Decoded HTTP body size | warm | JPEG vs WebP | 19788.0 | 15626.0 to 29809.5 | 0.0117 | 1.0 |
| Decoded HTTP body size | warm | JPEG vs AVIF | 28837.0 | 23292.0 to 45193.0 | 0.0117 | 1.0 |
| Decoded HTTP body size | warm | PNG vs WebP | -2358.5 | -8904.5 to -971.0 | 0.0117 | -0.8909 |
| Decoded HTTP body size | warm | PNG vs AVIF | 7381.0 | 5597.5 to 8889.0 | 0.0117 | 1.0 |
| Decoded HTTP body size | warm | WebP vs AVIF | 10138.0 | 8154.0 to 14995.0 | 0.0117 | 1.0 |

Complete results, including non-significant contrasts, are in `statistical_tests.csv`. p-values marked `pHolm` are adjusted within each metric x cache family of six comparisons.

### 4.3 Two-way within-subject aligned-rank ANOVA (format x cache)

A rank-based two-way ANOVA is used because the timing distributions are right-skewed and sphericity/normality of raw millisecond values cannot be assumed. Effects are tested against their own within-subject error terms.

| Metric | Effect | F | df | p | Partial η² (ranks) |
|---|---|---:|---|---:|---:|
| Page load time | format | 1.2525 | 3, 27 | 0.3104 | 0.1222 |
| Page load time | cache | 81.3611 | 1, 9 | < 0.0001 | 0.9004 |
| Page load time | interaction | 0.3411 | 3, 27 | 0.7958 | 0.0365 |
| First Contentful Paint | format | 5.3546 | 3, 27 | 0.0050 | 0.373 |
| First Contentful Paint | cache | 146.9672 | 1, 9 | < 0.0001 | 0.9423 |
| First Contentful Paint | interaction | 0.1511 | 3, 27 | 0.9281 | 0.0165 |
| Largest Contentful Paint (valid image candidates) | format | 5.1448 | 3, 27 | 0.0061 | 0.3637 |
| Largest Contentful Paint (valid image candidates) | cache | 126.2458 | 1, 9 | < 0.0001 | 0.9335 |
| Largest Contentful Paint (valid image candidates) | interaction | 0.1657 | 3, 27 | 0.9186 | 0.0181 |
| Image resource duration | format | 1.3337 | 3, 27 | 0.2841 | 0.1291 |
| Image resource duration | cache | 266.3122 | 1, 9 | < 0.0001 | 0.9673 |
| Image resource duration | interaction | 0.4438 | 3, 27 | 0.7236 | 0.047 |
| Transfer size | format | 139.5576 | 3, 27 | < 0.0001 | 0.9394 |
| Transfer size | cache | 706.3151 | 1, 9 | < 0.0001 | 0.9874 |
| Transfer size | interaction | 139.5576 | 3, 27 | < 0.0001 | 0.9394 |
| Encoded body size | format | 139.5576 | 3, 27 | < 0.0001 | 0.9394 |
| Encoded body size | cache | n/a | 1, 9 | n/a | n/a |
| Encoded body size | interaction | n/a | 3, 27 | n/a | n/a |
| Decoded HTTP body size | format | 139.5576 | 3, 27 | < 0.0001 | 0.9394 |
| Decoded HTTP body size | cache | n/a | 1, 9 | n/a | n/a |
| Decoded HTTP body size | interaction | n/a | 3, 27 | n/a | n/a |

A non-significant format x cache interaction means the rank order of formats is stable across cache conditions; the separate cold and warm analyses above remain the primary evidence. For transfer size the interaction term is degenerate: every warm-cache observation has a transfer size of zero, so the cold/warm contrast is identical for all four formats and the interaction statistic repeats the format effect. It should not be interpreted as evidence about format behaviour under caching.

### 4.4 Cold versus warm cache

| Metric | Format | Median cold − warm | p | r |
|---|---|---:|---:|---:|
| Page load time | JPEG | 5.31 | 0.0039 | 0.9636 |
| Page load time | PNG | 4.4 | 0.0020 | 1.0 |
| Page load time | WebP | 4.945 | 0.0098 | 0.8909 |
| Page load time | AVIF | 6.55 | 0.0059 | 0.9273 |
| First Contentful Paint | JPEG | 16.0 | 0.0039 | 0.9636 |
| First Contentful Paint | PNG | 12.8 | 0.0020 | 1.0 |
| First Contentful Paint | WebP | 12.8 | 0.0039 | 1.0 |
| First Contentful Paint | AVIF | 19.0 | 0.0039 | 0.9636 |
| Largest Contentful Paint (valid image candidates) | JPEG | 16.6 | 0.0039 | 0.9636 |
| Largest Contentful Paint (valid image candidates) | PNG | 12.4 | 0.0039 | 0.9636 |
| Largest Contentful Paint (valid image candidates) | WebP | 12.2 | 0.0098 | 0.8909 |
| Largest Contentful Paint (valid image candidates) | AVIF | 19.6 | 0.0098 | 0.8909 |
| Image resource duration | JPEG | 3.585 | 0.0020 | 1.0 |
| Image resource duration | PNG | 3.395 | 0.0020 | 1.0 |
| Image resource duration | WebP | 3.43 | 0.0020 | 1.0 |
| Image resource duration | AVIF | 2.85 | 0.0020 | 1.0 |
| Transfer size | JPEG | 32514.5 | 0.0020 | 1.0 |
| Transfer size | PNG | 11352.5 | 0.0020 | 1.0 |
| Transfer size | WebP | 13867.0 | 0.0020 | 1.0 |
| Transfer size | AVIF | 3729.0 | 0.0020 | 1.0 |
| Encoded body size | JPEG | 0.0 | 1.0000 | 0.0 |
| Encoded body size | PNG | 0.0 | 1.0000 | 0.0 |
| Encoded body size | WebP | 0.0 | 1.0000 | 0.0 |
| Encoded body size | AVIF | 0.0 | 1.0000 | 0.0 |
| Decoded HTTP body size | JPEG | 0.0 | 1.0000 | 0.0 |
| Decoded HTTP body size | PNG | 0.0 | 1.0000 | 0.0 |
| Decoded HTTP body size | WebP | 0.0 | 1.0000 | 0.0 |
| Decoded HTTP body size | AVIF | 0.0 | 1.0000 | 0.0 |

## 5. LCP validity

| Format | Cache | Success records | Valid image LCP | Valid % | LCP elements observed |
|---|---|---:|---:|---:|---|
| JPEG | cold | 100 | 100 | 100.0% | `{"IMG": 100}` |
| JPEG | warm | 100 | 100 | 100.0% | `{"IMG": 100}` |
| PNG | cold | 100 | 100 | 100.0% | `{"IMG": 100}` |
| PNG | warm | 100 | 100 | 100.0% | `{"IMG": 100}` |
| WebP | cold | 100 | 100 | 100.0% | `{"IMG": 100}` |
| WebP | warm | 100 | 100 | 100.0% | `{"IMG": 100}` |
| AVIF | cold | 100 | 100 | 100.0% | `{"IMG": 100}` |
| AVIF | warm | 100 | 100 | 100.0% | `{"IMG": 100}` |

Every successful observation produced an `<img>` LCP candidate whose URL matched the expected image resource. No heading, body or other element was accepted as an image LCP, and no missing LCP was replaced by image load time.

## 6. Assumptions

Shapiro-Wilk tests on the ten image-block means are reported in `assumption_checks.csv`. With n = 10 blocks the test has low power, so the rank-based Friedman/Wilcoxon analysis is treated as the primary inference and the parametric aligned-rank ANOVA as a supporting interaction test.

## 7. Files

- `statistical_summary.csv`
- `statistical_tests.csv`
- `two_way_art_anova.csv`
- `percent_differences.csv`
- `paired_image_means.csv`
- `lcp_validity.csv`
- `outliers.csv`
- `missing_values.csv`
- `assumption_checks.csv`


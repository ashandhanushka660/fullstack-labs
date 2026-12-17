# Historical versus corrected experiment

The historical run used `benchmark.html` at a 1200 x 800 image display with an H1 heading present. The corrected run used `benchmark-v2.html` at a 600 x 400 display with no text. The corrected dataset also fixes the PNG colour mode. Differences between the two runs therefore combine design, display-size and dataset effects and must not be interpreted as a pure format effect.

| Format | Cache | Metric | Original mean | Final mean | Original median | Final median |
|---|---|---|---:|---:|---:|---:|
| JPEG | cold | pageLoadTime | 44.439 | 44.205 | 40.95 | 41.65 |
| JPEG | cold | fcp | 76.32 | 82.96 | 68.0 | 84.0 |
| JPEG | cold | lcp | 93.0 | 85.0 | 82.0 | 88.0 |
| JPEG | cold | imageLoadTime | 5.935 | 6.749 | 5.65 | 6.25 |
| JPEG | cold | transferSize | 40460.0 | 40460.0 | 32514.5 | 32514.5 |
| JPEG | warm | pageLoadTime | 36.484 | 40.832 | 36.5 | 36.7 |
| JPEG | warm | fcp | 74.24 | 70.96 | 76.0 | 64.0 |
| JPEG | warm | lcp | 80.44 | 75.68 | 76.0 | 64.0 |
| JPEG | warm | imageLoadTime | 2.476 | 2.901 | 2.3 | 2.55 |
| JPEG | warm | transferSize | 0.0 | 0.0 | 0.0 | 0.0 |
| PNG | cold | pageLoadTime | 43.325 | 44.332 | 40.65 | 41.95 |
| PNG | cold | fcp | 71.96 | 79.72 | 68.0 | 80.0 |
| PNG | cold | lcp | 84.84 | 80.88 | 80.0 | 80.0 |
| PNG | cold | imageLoadTime | 5.784 | 6.305 | 5.3 | 5.8 |
| PNG | cold | transferSize | 13603.7 | 11526.9 | 12950.5 | 11352.5 |
| PNG | warm | pageLoadTime | 36.428 | 40.002 | 36.5 | 37.5 |
| PNG | warm | fcp | 72.2 | 65.36 | 72.0 | 60.0 |
| PNG | warm | lcp | 76.36 | 67.12 | 76.0 | 60.0 |
| PNG | warm | imageLoadTime | 2.346 | 2.765 | 2.2 | 2.3 |
| PNG | warm | transferSize | 0.0 | 0.0 | 0.0 | 0.0 |
| WebP | cold | pageLoadTime | 43.964 | 44.69 | 41.55 | 41.7 |
| WebP | cold | fcp | 73.28 | 80.52 | 68.0 | 78.0 |
| WebP | cold | lcp | 90.44 | 82.12 | 84.0 | 80.0 |
| WebP | cold | imageLoadTime | 5.755 | 6.089 | 5.5 | 5.6 |
| WebP | cold | transferSize | 17513.0 | 17512.2 | 13867.0 | 13867.0 |
| WebP | warm | pageLoadTime | 35.899 | 38.304 | 35.65 | 36.2 |
| WebP | warm | fcp | 76.72 | 65.08 | 76.0 | 56.0 |
| WebP | warm | lcp | 80.64 | 67.16 | 76.0 | 56.0 |
| WebP | warm | imageLoadTime | 2.399 | 2.564 | 2.2 | 2.3 |
| WebP | warm | transferSize | 0.0 | 0.0 | 0.0 | 0.0 |
| AVIF | cold | pageLoadTime | 45.072 | 46.523 | 41.45 | 41.55 |
| AVIF | cold | fcp | 74.24 | 95.16 | 64.0 | 94.0 |
| AVIF | cold | lcp | 77.24 | 96.64 | 72.0 | 94.0 |
| AVIF | cold | imageLoadTime | 5.906 | 6.505 | 5.5 | 5.7 |
| AVIF | cold | transferSize | 4374.1 | 4374.1 | 3729.0 | 3729.0 |
| AVIF | warm | pageLoadTime | 36.902 | 38.121 | 37.0 | 36.2 |
| AVIF | warm | fcp | 76.88 | 72.0 | 72.0 | 60.0 |
| AVIF | warm | lcp | 78.24 | 75.24 | 76.0 | 60.0 |
| AVIF | warm | imageLoadTime | 2.361 | 2.545 | 2.25 | 2.3 |
| AVIF | warm | transferSize | 0.0 | 0.0 | 0.0 | 0.0 |

## LCP validity

| Format | Cache | Historical valid image LCP | Corrected valid image LCP |
|---|---|---:|---:|
| JPEG | cold | 100/100 (100%) | 100/100 (100.0%) |
| JPEG | warm | 100/100 (100%) | 100/100 (100.0%) |
| PNG | cold | 100/100 (100%) | 100/100 (100.0%) |
| PNG | warm | 100/100 (100%) | 100/100 (100.0%) |
| WebP | cold | 100/100 (100%) | 100/100 (100.0%) |
| WebP | warm | 100/100 (100%) | 100/100 (100.0%) |
| AVIF | cold | 20/100 (20%) | 100/100 (100.0%) |
| AVIF | warm | 20/100 (20%) | 100/100 (100.0%) |

The key change is not the absolute LCP value but the validity of the candidate. The historical AVIF LCP figures are not comparable to the other formats because 80 % of them referred to the H1. The corrected run records only observations in which the image itself was the final LCP candidate.

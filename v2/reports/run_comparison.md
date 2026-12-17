# Run-to-run consistency check

- **Earlier run:** `final_experiment_2026-12-15_165543.csv` (800 records)
- **V2 run:** `imagebench_v2_2026-12-15_181001.csv` (800 records)
- **Benchmark page identical:** True (`7c4fbdbb08484b31...`)

Both runs use the same ten images, four formats, two cache modes, ten trials and the same randomisation seed. This table is a replication check; it is not a second experiment with a different treatment.

## Page load time and paint medians

| Metric | Format | Cache | Earlier median | V2 median | Δ | Earlier mean | V2 mean |
|---|---|---|---:|---:|---:|---:|---:|
| pageLoadTime | JPEG | cold | 41.65 | 38.7 | -2.95 | 44.205 | 40.208 |
| pageLoadTime | JPEG | warm | 36.7 | 34.3 | -2.4 | 40.832 | 35.064 |
| pageLoadTime | PNG | cold | 41.95 | 38.25 | -3.7 | 44.332 | 38.955 |
| pageLoadTime | PNG | warm | 37.5 | 33.5 | -4.0 | 40.002 | 34.489 |
| pageLoadTime | WebP | cold | 41.7 | 37.65 | -4.05 | 44.69 | 39.117 |
| pageLoadTime | WebP | warm | 36.2 | 33.9 | -2.3 | 38.304 | 34.737 |
| pageLoadTime | AVIF | cold | 41.55 | 37.8 | -3.75 | 46.523 | 40.21 |
| pageLoadTime | AVIF | warm | 36.2 | 33.8 | -2.4 | 38.121 | 34.6 |
| fcp | JPEG | cold | 84.0 | 80.0 | -4.0 | 82.96 | 77.0 |
| fcp | JPEG | warm | 64.0 | 56.0 | -8.0 | 70.96 | 61.44 |
| fcp | PNG | cold | 80.0 | 74.0 | -6.0 | 79.72 | 71.36 |
| fcp | PNG | warm | 60.0 | 52.0 | -8.0 | 65.36 | 58.76 |
| fcp | WebP | cold | 78.0 | 80.0 | +2.0 | 80.52 | 74.04 |
| fcp | WebP | warm | 56.0 | 56.0 | +0.0 | 65.08 | 61.72 |
| fcp | AVIF | cold | 94.0 | 84.0 | -10.0 | 95.16 | 82.08 |
| fcp | AVIF | warm | 60.0 | 56.0 | -4.0 | 72.0 | 65.24 |
| lcp | JPEG | cold | 88.0 | 88.0 | +0.0 | 85.0 | 81.24 |
| lcp | JPEG | warm | 64.0 | 56.0 | -8.0 | 75.68 | 65.28 |
| lcp | PNG | cold | 80.0 | 76.0 | -4.0 | 80.88 | 72.72 |
| lcp | PNG | warm | 60.0 | 52.0 | -8.0 | 67.12 | 60.08 |
| lcp | WebP | cold | 80.0 | 80.0 | +0.0 | 82.12 | 74.96 |
| lcp | WebP | warm | 56.0 | 56.0 | +0.0 | 67.16 | 64.08 |
| lcp | AVIF | cold | 94.0 | 84.0 | -10.0 | 96.64 | 83.52 |
| lcp | AVIF | warm | 60.0 | 56.0 | -4.0 | 75.24 | 67.44 |

## Summary of differences

- Page load median differences range -4.05 to -2.30 ms.
- FCP median differences range -10.00 to +2.00 ms.
- LCP median differences range -10.00 to +0.00 ms.

Byte metrics (transfer size) are identical in structure across runs: cold transfer is a fixed property of each file, and warm transfer is zero for every format. The complete table, including transfer size, is in `run_comparison.csv`.

The consistency check supports the interpretation that the absence of a page-load advantage, and the ordering of the significant paint metrics, are stable features of this environment rather than artefacts of a single run. The 2-4 ms session-level shift in absolute timings also shows why absolute milliseconds should not be compared across sessions; only within-session comparisons are meaningful.


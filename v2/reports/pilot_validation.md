# Pilot validation

- **CSV:** `pilot_v2_2026-12-15_180318.csv`
- **JSON:** `pilot_v2_2026-12-15_180318.json`
- **Generated:** 2026-12-15T18:09:56.511864+00:00
- **Result:** **PASSED**
- **Checks:** 17; **failures:** 0
- **Records:** 240; successful 240; failed 0
- **Valid image LCP:** 240/240 (100.0%)

| # | Check | Result | Detail |
|---:|---|---|---|
| 1 | Planned records accounted for | PASS | 240 records, expected 240 |
| 2 | All measurements successful | PASS | 240 successful, 0 failed |
| 3 | Every image URL maps to the correct format | PASS | 0 mismatches |
| 4 | Encoded body size equals file size | PASS | 0 mismatches |
| 5 | Natural dimensions are 1200 x 800 | PASS | 0 mismatches |
| 6 | Image HTTP status is 200 (or cache hit with 0 transfer) | PASS | 0 unexpected statuses |
| 7 | At least 95% of records have a valid image LCP | PASS | 240/240 = 100.0% |
| 8 | Every format has valid image LCP records | PASS | JPEG 60/60, PNG 60/60, WebP 60/60, AVIF 60/60 |
| 9 | No format-specific LCP failure (each format >= 95%) | PASS | JPEG 100.0%, PNG 100.0%, WebP 100.0%, AVIF 100.0% |
| 10 | Cold records show transferSize > 0 | PASS | 0 violations of 120 |
| 11 | Warm records show transferSize = 0 | PASS | 0 violations of 120 |
| 12 | Warm records report a cache delivery type | PASS | {"cache": 120} |
| 13 | No duplicate trial records | PASS | 0 duplicates |
| 14 | Trial numbering is contiguous | PASS | trials [1, 2, 3] |
| 15 | No required field is missing | PASS | 0 missing values |
| 16 | CSV and JSON reload consistently | PASS | CSV 240 rows; JSON 240 records |
| 17 | Runner recorded metadata | PASS | Chromium 160.0.8195.19 on Intel(R) Celeron(R) CPU 3865U @ 1.80GHz |

## Per-format LCP validity

| Format | Valid image LCP | Total | Percent |
|---|---:|---:|---:|
| JPEG | 60 | 60 | 100.0% |
| PNG | 60 | 60 | 100.0% |
| WebP | 60 | 60 | 100.0% |
| AVIF | 60 | 60 | 100.0% |

## Decision

All acceptance criteria were met. The full 800-measurement experiment may proceed. The pilot data are retained as validation evidence and are not pooled with the full run.


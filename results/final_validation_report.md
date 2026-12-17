# Final Validation Report

- **CSV:** `final_experiment_2026-12-15_165543.csv`
- **JSON:** `final_experiment_2026-12-15_165543.json`
- **Generated:** 2026-12-15T22:46:42
- **Result:** PASSED
- **Checks:** 53; **failures:** 0

## Checks

| Check | Result | Detail |
|---|---|---|
| CSV exists | PASS | /home/ashan/research paper assingment/research/website/results/final_experiment_2026-12-15_165543.csv |
| JSON exists | PASS | /home/ashan/research paper assingment/research/website/results/final_experiment_2026-12-15_165543.json |
| CSV parses | PASS | 800 data rows |
| JSON parses | PASS | 800 records |
| CSV and JSON record counts agree | PASS | CSV=800, JSON=800 |
| JSON totalRecords matches | PASS | declared=800, actual=800 |
| Expected total measurements | PASS | expected 800, found 800 |
| Records for jpeg | PASS | 200 (expected 200) |
| Records for png | PASS | 200 (expected 200) |
| Records for webp | PASS | 200 (expected 200) |
| Records for avif | PASS | 200 (expected 200) |
| Records for cold cache | PASS | 400 (expected 400) |
| Records for warm cache | PASS | 400 (expected 400) |
| Records for jpeg / cold | PASS | 100 (expected 100) |
| Records for jpeg / warm | PASS | 100 (expected 100) |
| Records for png / cold | PASS | 100 (expected 100) |
| Records for png / warm | PASS | 100 (expected 100) |
| Records for webp / cold | PASS | 100 (expected 100) |
| Records for webp / warm | PASS | 100 (expected 100) |
| Records for avif / cold | PASS | 100 (expected 100) |
| Records for avif / warm | PASS | 100 (expected 100) |
| No unexpected formats | PASS | [] |
| No unexpected cache modes | PASS | [] |
| Expected number of images | PASS | 10 images: ['01_sunset_landscape', '02_mountain_lake', '03_city_night', '04_stylized_portrait', '05_product_bottle', '06_product_shoe', '07_food_still_life', '08_floral_illustration', '09_geometric_graphic', '10_transparent_abstract'] |
| Records for image 01_sunset_landscape | PASS | 80 (expected 80) |
| Records for image 02_mountain_lake | PASS | 80 (expected 80) |
| Records for image 03_city_night | PASS | 80 (expected 80) |
| Records for image 04_stylized_portrait | PASS | 80 (expected 80) |
| Records for image 05_product_bottle | PASS | 80 (expected 80) |
| Records for image 06_product_shoe | PASS | 80 (expected 80) |
| Records for image 07_food_still_life | PASS | 80 (expected 80) |
| Records for image 08_floral_illustration | PASS | 80 (expected 80) |
| Records for image 09_geometric_graphic | PASS | 80 (expected 80) |
| Records for image 10_transparent_abstract | PASS | 80 (expected 80) |
| No duplicate conditions | PASS | 0 duplicates |
| Execution order is a unique 1..N sequence | PASS | count=800, unique=800, min=1, max=800 |
| No failed trials | PASS | 0 failed |
| No missing required values | PASS | all present |
| All images returned HTTP 200 | PASS | 0 non-200 records |
| All images are 1200x800 | PASS | 0 dimension errors |
| All LCP candidates are the expected image | PASS | 0 invalid; 800/800 valid |
| Cold-cache observations transferred data | PASS | 0 cold records with transferSize<=0 |
| Warm-cache observations show zero transfer | PASS | 0 warm records with transferSize!=0 |
| All cache states valid | PASS | 0 invalid |
| Encoded body size matches file size | PASS | 0 mismatches |
| No negative timing or size values | PASS | 0 negative values |
| Page load times within 0–60 s | PASS | 0 out-of-range values |
| LCP candidate size records the displayed image | PASS | min=240000.0, max=240000.0 |
| Trial numbers are 1..10 | PASS | [1, 2, 3, 4, 5, 6, 7, 8, 9, 10] |
| Timestamps parse | PASS | 800/800 parsed |
| Single browser version | PASS | ['160.0.8195.19'] |
| Metadata expectedMeasurements | PASS | 800 (expected 800) |
| Metadata successfulRecords | PASS | 800 (actual 800) |

## Records by format and cache mode

| Format | Cache | Records | Valid image LCP | Valid % | Mean page load (ms) | Mean transfer (B) |
|---|---|---:|---:|---:|---:|---:|
| jpeg | cold | 100 | 100 | 100.0% | 44.20 | 40460 |
| jpeg | warm | 100 | 100 | 100.0% | 40.83 | 0 |
| png | cold | 100 | 100 | 100.0% | 44.33 | 11527 |
| png | warm | 100 | 100 | 100.0% | 40.00 | 0 |
| webp | cold | 100 | 100 | 100.0% | 44.69 | 17512 |
| webp | warm | 100 | 100 | 100.0% | 38.30 | 0 |
| avif | cold | 100 | 100 | 100.0% | 46.52 | 4374 |
| avif | warm | 100 | 100 | 100.0% | 38.12 | 0 |

## Interpretation rule

The experiment is considered valid for the final report only if this report says PASSED. A failed check must be investigated and the affected records must not be silently excluded.

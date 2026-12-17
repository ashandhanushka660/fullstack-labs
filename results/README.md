# Results directory index

All outputs of the corrected ImageBench v2 experiment live here. The historical run is preserved separately and is never mixed with the final data.

## Final data

| File | Contents |
|---|---|
| `final_experiment_*.csv` / `.json` | Raw 800-measurement final experiment (one record per image x format x cache mode x trial) |
| `pilot_*.csv` / `.json` | Validated 80-measurement pilots |
| `dataset_manifest_v2.csv` | Corrected dataset: file sizes, colour modes, MD5 hashes |
| `lcp_eligibility_analysis.csv` | Encoded bits per displayed CSS pixel for every variant at 1200x800 and 600x400 |

## Statistical analysis

| File | Contents |
|---|---|
| `final_statistical_summary.csv` | Descriptive statistics (n, mean, median, SD, min, max, 95% CI) per format, cache mode and metric |
| `lcp_validity.csv` | Valid image LCP counts and anomaly reasons per format and cache mode |
| `paired_image_means.csv` | Image-level means used as repeated-measures blocks |
| `statistical_tests.csv` | Friedman tests, Holm-corrected Wilcoxon post-hoc tests, effect sizes, bootstrap CIs, cold-vs-warm tests |
| `statistical_analysis.md` | Human-readable statistical report |

## Image quality

| File | Contents |
|---|---|
| `image_quality_results.csv` | Per-image PSNR, SSIM, size reduction and alpha status |
| `compression_summary.csv` | Per-format totals, compression ratio, mean PSNR/SSIM, bits per pixel |
| `image_quality_analysis.md` | Human-readable quality and compression report |

## Figures

`figures/` contains 13 charts at 200 dpi: file size, compression savings, cold/warm page load, cold/warm FCP, valid LCP, cold/warm image resource duration, transfer size, PSNR, SSIM and LCP validity.

## Reports

| File | Contents |
|---|---|
| `FINAL_RESEARCH_RESULTS_REPORT.md` | Complete research report |
| `project_audit.md` | Audit of the original project and the root cause of the AVIF LCP anomaly |
| `statistical_analysis.md` | Statistical methods and results |
| `image_quality_analysis.md` | Quality/compression methods and results |
| `REPRODUCIBILITY.md` | Environment, commands and acceptance criteria |
| `RUN_LOG.md` | Command/decision log |
| `final_validation_report.md` | Automated validation of the final dataset |
| `original_vs_final_comparison.md` / `.csv` | Descriptive comparison with the historical run |

## Historical data (preserved, not used for final LCP conclusions)

`original_experiment/` contains the unmodified historical CSV, JSON and summary. Its AVIF LCP values are invalid for cross-format comparison: 160 of 200 AVIF observations reported the H1 as the final LCP element because the AVIF images fell below Chromium's 0.05 bits-per-displayed-pixel LCP eligibility threshold at a 1200x800 display.

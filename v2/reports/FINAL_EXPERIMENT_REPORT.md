# Final experiment report

**Comparative Evaluation of JPEG, PNG, WebP and AVIF on Web Page Load Time, with a Format Recommendation Tool**

Run `run_2026-12-15T18-10-01-878Z` · 2026-12-15T18:27:51.160Z · validation **PASSED** (53 checks, 0 failures)

## 1. Research objective

Measure whether the encoded image format changes browser page-loading performance for identical visual content under identical page structure, and convert the measured evidence into a conditional format recommendation that does not simply pick the smallest file.

## 2. Experimental design

| Item | Value |
|---|---|
| Images | 10 |
| Formats | JPEG, PNG, WebP, AVIF |
| Cache modes | cold, warm |
| Trials per condition | 10 |
| Planned measurements | 800 |
| Successful | 800 |
| Failed | 0 |
| Valid image-LCP | 800 |

Every image is tested in every format under both cache states. The execution order is a seeded Fisher-Yates shuffle over the complete condition list, and results are written atomically after every record, so the run is resumable without duplicating measurements.

## 3. Dataset

Ten procedurally generated 1200 x 800 PNG illustrations: nine RGB and one RGBA (`10_transparent_abstract.png`). The dataset is deliberately synthetic and flat-colour; it is not a photographic corpus. All 40 converted variants passed decode, dimension and MIME validation (see `DATASET_VALIDATION.md`).

## 4. Image conversion

| Format | Setting | Total bytes | Mean PSNR | Mean SSIM |
|---|---|---:|---:|---:|
| JPEG | quality 85, optimize, progressive | 401,600 | 40.05 | 0.9835 |
| PNG | lossless, optimize | 112,269 | lossless | 1.0000 |
| WebP | quality 80, method 6 | 172,122 | 40.85 | 0.9901 |
| AVIF | libaom-av1 CRF 30, yuv420p | 40,741 | 41.74 | 0.9926 |

The settings are not quality-equivalent: they are the project's documented deployment presets, so size and fidelity describe these configurations rather than the theoretical efficiency of each codec. Full detail is in `CONVERSION_AUDIT.md`.

## 5. Experimental environment

| Component | Value |
|---|---|
| Operating system | Linux 7.0.0-44-generic (x64) |
| CPU | Intel(R) Celeron(R) CPU 3865U @ 1.80GHz (2 logical CPUs) |
| Total memory | 11.09 GiB |
| Node.js | v24.22.1 |
| Browser | Playwright Chromium (headless) 160.0.8195.19 |
| Browser user agent | `Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) HeadlessChrome/160.0.8195.19 Safari/537.36` |
| Viewport | 1365 x 900 CSS px, DPR 1 |
| Natural image size | 1200 x 800 |
| CSS display size | 600 x 400 |
| Observation window | 1000 ms after image load |
| Server | `http://127.0.0.1:3002` (local Express, dataset `/home/ashan/research paper assingment/research/dataset/converted_v2`) |
| Randomisation | Seeded Fisher-Yates shuffle over the full condition list, seed 20261215 |

Timings are specific to this low-power machine; the methodology, not the absolute milliseconds, is what should reproduce elsewhere.

## 6. Testing procedure

1. The server starts with `IMAGEBENCH_DATASET` pointing at `dataset/converted_v2`; the benchmark page is served `no-store` and images are served `immutable`.
2. Cold: fresh context per measurement, image `transferSize > 0` required.
3. Warm: one context per format, image primed before each measurement, `transferSize = 0` required.
4. The page inserts the image dynamically after the LCP observer is installed; the run waits for the load event and observes for 1000 ms.
5. The record stores paint timings, LCP candidate evidence, Resource Timing bytes and the cache indicators.
6. Interrupted runs resume from the JSON without duplicating completed keys.

## 7. Performance metrics

Page load time, DOMContentLoaded, FCP, valid-image LCP, image resource duration, transfer size, encoded body size and decoded body size. All timings are milliseconds and all sizes are bytes. LCP is used only when the final candidate is the expected `<img>`; missing values are never coerced to zero.

## 8. Data validation

The full run passed **53** automated checks with **0** failures (`full_validation_report.md`). Every format produced exactly 100 cold and 100 warm successful records; there were no duplicate keys, no missing required fields, no HTTP errors, no dimension mismatches and no invalid LCP candidates.

| Format | Cache | Success | Valid image LCP | Valid % |
|---|---|---:|---:|---:|
| JPEG | cold | 100 | 100 | 100.0% |
| JPEG | warm | 100 | 100 | 100.0% |
| PNG | cold | 100 | 100 | 100.0% |
| PNG | warm | 100 | 100 | 100.0% |
| WebP | cold | 100 | 100 | 100.0% |
| WebP | warm | 100 | 100 | 100.0% |
| AVIF | cold | 100 | 100 | 100.0% |
| AVIF | warm | 100 | 100 | 100.0% |

The pilot passed before the full run; see `pilot_validation.md`.

## 9. Statistical analysis

Inference uses ten image blocks per condition (the mean of the trials), not individual trials. Friedman tests compare the four formats; pairwise Wilcoxon signed-rank tests are Holm-corrected within each metric x cache family; a rank-transform two-way within-subject ANOVA tests the format x cache interaction.

| Metric | Cache | χ² | p | Kendall's W |
|---|---|---:|---:|---:|
| Page load | cold | 2.52 | 0.4717 | 0.084 |
| Page load | warm | 0.6 | 0.8964 | 0.02 |
| FCP | cold | 8.04 | 0.0452 | 0.268 |
| FCP | warm | 5.16 | 0.1604 | 0.172 |
| Valid LCP | cold | 8.04 | 0.0452 | 0.268 |
| Valid LCP | warm | 8.9694 | 0.0297 | 0.299 |
| Transfer size | cold | 28.92 | < 0.0001 | 0.964 |
| Transfer size | warm | 0.0 | 1.0000 | 0.0 |

Significant pairwise contrasts after Holm correction:

| Metric | Cache | Comparison | Median difference | p (Holm) | r |
|---|---|---|---:|---:|---:|
| FCP | cold | PNG vs AVIF | -12.0 | 0.0352 | -0.9273 |
| Valid LCP | cold | PNG vs AVIF | -12.2 | 0.0352 | -0.9273 |
| Transfer size | cold | JPEG vs PNG | 20929.5 | 0.0117 | 1.0 |
| Transfer size | cold | JPEG vs WebP | 19788.0 | 0.0117 | 1.0 |
| Transfer size | cold | JPEG vs AVIF | 28837.0 | 0.0117 | 1.0 |
| Transfer size | cold | PNG vs WebP | -2358.5 | 0.0117 | -0.8909 |
| Transfer size | cold | PNG vs AVIF | 7381.0 | 0.0117 | 1.0 |
| Transfer size | cold | WebP vs AVIF | 10138.0 | 0.0117 | 1.0 |

### Format x cache interaction

| Metric | Effect | F | df | p | Partial η² |
|---|---|---:|---|---:|---:|
| Page load | format | 1.2525 | 3, 27 | 0.3104 | 0.1222 |
| Page load | cache | 81.3611 | 1, 9 | < 0.0001 | 0.9004 |
| Page load | interaction | 0.3411 | 3, 27 | 0.7958 | 0.0365 |
| FCP | format | 5.3546 | 3, 27 | 0.0050 | 0.373 |
| FCP | cache | 146.9672 | 1, 9 | < 0.0001 | 0.9423 |
| FCP | interaction | 0.1511 | 3, 27 | 0.9281 | 0.0165 |
| Valid LCP | format | 5.1448 | 3, 27 | 0.0061 | 0.3637 |
| Valid LCP | cache | 126.2458 | 1, 9 | < 0.0001 | 0.9335 |
| Valid LCP | interaction | 0.1657 | 3, 27 | 0.9186 | 0.0181 |
| Transfer size | format | 139.5576 | 3, 27 | < 0.0001 | 0.9394 |
| Transfer size | cache | 706.3151 | 1, 9 | < 0.0001 | 0.9874 |
| Transfer size | interaction | 139.5576 | 3, 27 | < 0.0001 | 0.9394 |

## 10. Key findings

1. **Page load time was not significantly affected by format.** Cold medians ranged from 37.65 to 38.70 ms (spread 1.05 ms), and the Friedman test was not significant (p = 0.4717).
2. **The smallest file did not paint first.** AVIF transferred 4374 bytes cold versus 40460 bytes for JPEG, yet its mean cold FCP was 82.08 ms and mean cold LCP 83.52 ms, versus 71.36–77.00 ms FCP for the other formats.
3. **The AVIF penalty is decode/paint, not transfer.** Cold image resource durations were 5.61–6.12 ms across formats, while the mean interval from image response end to FCP was 46.4 ms for AVIF versus 36.3–40.9 ms for the other formats. The difference is concentrated in AVIF's upper tail, which is consistent with decode/raster cost on this 2-core Celeron CPU.
4. **Transfer size differences were large and statistically clear.** All six cold pairwise comparisons survived Holm correction, with AVIF smallest and JPEG largest.
5. **Caching reduced absolute timings without a format-specific effect.** Warm page load and warm FCP remained non-significant; warm LCP was significant overall (p = 0.0297) but no pairwise contrast survived Holm correction; warm transfer size was zero for every format. The format x cache interaction was not significant for the timing metrics. The cold and warm LCP orderings (PNG, WebP, JPEG, AVIF) were identical, and the only warm FCP ordering difference was a 0.3 ms WebP/JPEG swap that is within noise.
6. **LCP validity was complete.** Every successful record produced the expected `<img>` as the final LCP candidate, so the historical AVIF defect did not recur.

## 11. Limitations

- Localhost has no latency, loss or bandwidth limit; transfer-size savings cannot become measured time savings.
- Ten synthetic illustrations, not photographs; JPEG is heavily penalised.
- One browser, OS, CPU and viewport; decode cost is hardware-specific.
- Encoder settings are not quality-matched.
- Ten image blocks limit power; non-significant results are inconclusive.
- Only one transparent image, and only a white background was tested.
- The 600 x 400 display is a controlled LCP-eligibility choice, not a typical layout.

## 12. Reproducibility

All commands, versions and acceptance criteria are in `REPRODUCIBILITY_CHECKLIST.md` and `../README.md`. The run analysed here is `results/imagebench_v2_2026-12-15_181001.json`. Every table and figure in this report is regenerated from the saved CSV by the scripts in `../src/`; no number is typed by hand.

### Figures

- `figures/01_file_size_comparison.png`
- `figures/02_transfer_size_comparison.png`
- `figures/03_cold_page_load_time.png`
- `figures/04_warm_page_load_time.png`
- `figures/05_cold_fcp.png`
- `figures/06_warm_fcp.png`
- `figures/07_valid_lcp_by_format.png`
- `figures/08_lcp_validity_by_format.png`
- `figures/09_image_resource_duration.png`
- `figures/10_format_performance_by_category.png`
- `figures/11_cold_vs_warm_comparison.png`


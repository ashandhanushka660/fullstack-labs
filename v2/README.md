# ImageBench V2 - final research evidence package

**Title:** Comparative Evaluation of JPEG, PNG, WebP and AVIF on Web Page Load Time, with a Format Recommendation Tool

**Full run:** `run_2026-12-15T18-10-01-878Z`  
**Started:** 2026-12-15T18:10:01.887Z  
**Completed:** 2026-12-15T18:27:51.160Z

## 1. Objective

Quantify how four web image formats affect page loading in a controlled browser experiment, establish whether measured differences are statistically credible, and turn the evidence into a conditional format recommendation.

## 2. Design at a glance

| Item | Value |
|---|---|
| Images | 10 |
| Formats | JPEG, PNG, WebP, AVIF |
| Cache modes | Cold, warm |
| Trials per image x format x cache | 10 |
| Planned measurements | 800 |
| Successful measurements | 800 |
| Failed measurements | 0 |
| Valid image-LCP records | 800 / 800 |
| Automated validation | 53 checks, 0 failures, **PASSED** |

## 3. Layout

```
website/v2/
├── README.md                 this file
├── server.js                 V2 server (port 3002, serves the V2 public page)
├── public/benchmark-v2.html  controlled image-only benchmark page
├── src/                      runner, validators, analysis, figures, report builder
├── results/                  pilot and full-run CSV/JSON (incremental, timestamped)
└── reports/                  reports, tables and figures
    └── figures/              chart PNGs
```

## 4. Reports

- `reports/FINAL_EXPERIMENT_REPORT.md` - complete research report (12 sections)
- `reports/EXPERIMENT_METHODOLOGY.md` - design, LCP methodology, metrics, threats to validity
- `reports/STATISTICAL_ANALYSIS.md` - descriptive and inferential statistics
- `reports/DATASET_VALIDATION.md` - file-by-file dataset validation
- `reports/CONVERSION_AUDIT.md` - encoder versions, settings, transparency behaviour
- `reports/RECOMMENDATION_ANALYSIS.md` - evidence-labelled recommendation and sensitivity
- `reports/pilot_validation.md` - pilot acceptance criteria and outcome
- `reports/full_validation_report.md` - 53-check validation of the full run
- `reports/REPRODUCIBILITY_CHECKLIST.md` - command-by-command reproduction checklist
- `reports/ENVIRONMENT.md` - software and hardware environment report
- `reports/run_comparison.md` - run-to-run consistency check against the earlier validated run
- `reports/PRESERVATION_CHECK.md` - byte-level proof that original artefacts are unchanged

## 5. Data files

| File | Contents |
|---|---|
| `results/dataset_manifest_v2.csv` | 7,488 bytes |
| `results/imagebench_v2_2026-12-15_181001.csv` | 515,379 bytes |
| `results/imagebench_v2_2026-12-15_181001.json` | 1,606,309 bytes |
| `results/pilot_v2_2026-12-15_180318.csv` | 154,871 bytes |
| `results/pilot_v2_2026-12-15_180318.json` | 483,892 bytes |

## 6. Figures

- `reports/figures/01_file_size_comparison.png`
- `reports/figures/02_transfer_size_comparison.png`
- `reports/figures/03_cold_page_load_time.png`
- `reports/figures/04_warm_page_load_time.png`
- `reports/figures/05_cold_fcp.png`
- `reports/figures/06_warm_fcp.png`
- `reports/figures/07_valid_lcp_by_format.png`
- `reports/figures/08_lcp_validity_by_format.png`
- `reports/figures/09_image_resource_duration.png`
- `reports/figures/10_format_performance_by_category.png`
- `reports/figures/11_cold_vs_warm_comparison.png`

## 7. How to interpret the CSV

One row = one measured navigation. Key columns:

| Column | Meaning |
|---|---|
| `image`, `format`, `cacheMode`, `trial` | condition identifiers |
| `status` | `success` or `failed`; failures are retained with `error` |
| `executionOrder` | random position in the seeded execution order |
| `pageLoadTime` | navigation `loadEventEnd` minus `startTime` (ms) |
| `fcp`, `lcp` | paint timings (ms); `lcp` is only valid when `lcpIsExpectedImage` is true |
| `lcpElement`, `lcpUrl`, `lcpSize`, `lcpEntryCount` | LCP candidate evidence |
| `lcpIsExpectedImage` | true only when the final LCP candidate is the expected `<img>` |
| `imageLoadTime` | Resource Timing duration for the image (not pure download time) |
| `transferSize`, `encodedBodySize`, `decodedBodySize` | bytes; 0 transfer on warm hits |
| `naturalWidth`, `naturalHeight` | decoded dimensions (must be 1200 x 800) |
| `encodedMatchesFile` | encoded body size equals the file on disk |
| `encodedBitsPerDisplayedPixel` | LCP eligibility diagnostic vs the 0.05 threshold |

## 8. Environment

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

## 9. Reproduce

```bash
cd ~/"research paper assingment"/research/website/v2
# terminal 1
node server.js
# terminal 2
node src/run-experiment-v2.js --mode pilot
node src/run-experiment-v2.js --mode full

/home/ashan/research\ paper\ assingment/research/.venv/bin/python src/analyze-quality-v2.py
/home/ashan/research\ paper\ assingment/research/.venv/bin/python src/analyze-results-v2.py
/home/ashan/research\ paper\ assingment/research/.venv/bin/python src/generate-figures-v2.py
/home/ashan/research\ paper\ assingment/research/.venv/bin/python src/validate-results-v2.py
/home/ashan/research\ paper\ assingment/research/.venv/bin/python src/recommendation.py
/home/ashan/research\ paper\ assingment/research/.venv/bin/python src/build-v2-reports.py
```

Full detail, including dataset validation and pilot gating, is in `reports/REPRODUCIBILITY_CHECKLIST.md`.

## 10. Limitations

- Localhost: no network latency, loss or bandwidth cap. Timings reflect browser scheduling, decode and paint, not real-world transfer.
- Ten synthetic flat-colour illustrations, one transparent image; not photographs.
- One browser engine, one OS, one CPU (2-core Celeron), one viewport.
- Encoder settings are format-specific, not quality-matched.
- Ten image blocks limit statistical power; non-significant results are inconclusive, not proof of equality.
- The 600 x 400 CSS display is required to keep all variants LCP-eligible under Chromium's 0.05 bits-per-displayed-pixel rule.
- Historical results in `website/results/` remain a separate archived dataset and are not pooled with the V2 data.


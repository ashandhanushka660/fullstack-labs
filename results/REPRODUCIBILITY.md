# Reproducibility Guide — ImageBench Final Experiment

This document describes how to reproduce the corrected final experiment, the image-quality analysis, the statistical analysis, the figures and the validation report from the files in this repository.

---

## 1. Environment

Observed environment used for the final experiment:

| Component | Version / value |
|---|---|
| Operating system | Ubuntu-family Linux |
| Node.js | v24.22.1 |
| npm | 10.8.2 |
| Playwright | 1.66.0 |
| Playwright Chromium | 160.0.8195.19 |
| FFmpeg | 8.0.1 (with `libaom-av1`) |
| Python | 3.14.4 (project virtual environment) |
| Pillow | 13.0.0 |
| pillow-avif-plugin | 1.6.0 |
| NumPy | 2.5.5 |
| SciPy | 1.18.1 |
| Matplotlib | 3.11.2 |

The browser is always launched headless by Playwright. The benchmark viewport is 1365 x 900 CSS pixels at device scale factor 1. The image is displayed at 600 x 400 CSS pixels; its natural dimensions are 1200 x 800.

---

## 2. Directory layout

```
research/
├── dataset/
│   ├── original/                 # 10 original 1200x800 PNGs (never modified)
│   ├── converted/                # historical dataset (preserved, not used for final)
│   └── converted_v2/             # corrected final dataset (PNG colour mode fixed)
├── website/
│   ├── server.js                 # Express server; PORT and IMAGEBENCH_DATASET overrides
│   ├── public/
│   │   ├── benchmark.html        # historical benchmark (preserved)
│   │   ├── benchmark-v2.html     # corrected controlled benchmark
│   │   └── benchmark-image-only.html
│   ├── src/
│   │   ├── run-experiment.js     # historical runner (preserved)
│   │   ├── run-experiment-v2.js  # final runner
│   │   └── diagnose-lcp.js       # diagnostic only, not final data
│   ├── results/                  # all outputs
│   └── *.py                      # analysis and validation scripts
├── convert_images.py             # historical conversion (preserved)
└── convert_images_v2.py          # corrected conversion
```

The historical results are preserved in `website/results/original_experiment/` and are never overwritten by the v2 pipeline.

---

## 3. Installation

### 3.1 Node dependencies and Chromium

```bash
cd ~/"research paper assingment"/research/website
npm install
npx playwright install chromium
```

### 3.2 Python virtual environment

From the project root:

```bash
cd ~/"research paper assingment"/research
python3 -m venv .venv
.venv/bin/pip install pillow pillow-avif-plugin numpy scipy matplotlib
```

`pillow-avif-plugin` is required to decode AVIF files in the quality analysis. `numpy`, `scipy` and `matplotlib` are analysis-only dependencies. They are not involved in browser measurements.

---

## 4. Dataset preparation

The original PNGs in `dataset/original/` are never modified.

To regenerate the corrected dataset:

```bash
cd ~/"research paper assingment"/research
.venv/bin/python convert_images_v2.py --force
```

This writes `dataset/converted_v2/{jpeg,png,webp,avif}/` and `website/results/dataset_manifest_v2.csv`.

JPEG, WebP and AVIF settings are unchanged from the historical conversion. PNG is lossless and now preserves the source colour mode: RGB for the nine opaque images and RGBA for `10_transparent_abstract.png`. JPEG and AVIF composite transparent pixels onto white because the configured encoders in this pipeline do not carry alpha.

Nominal settings (format-specific, not quality-equivalent):

| Format | Setting |
|---|---|
| JPEG | quality 85, optimize, progressive |
| PNG | lossless, `optimize=True` |
| WebP | quality 80, method 6 |
| AVIF | libaom-av1, CRF 30, still picture, cpu-used 6, yuv420p |

---

## 5. Start the server

The historical application can remain on port 3000. The corrected experiment uses port 3001 and the corrected dataset:

```bash
cd ~/"research paper assingment"/research/website
PORT=3001 \
IMAGEBENCH_DATASET="$PWD/../dataset/converted_v2" \
node server.js
```

or, equivalently:

```bash
npm run start:v2
```

Verify:

```bash
curl http://127.0.0.1:3001/api/status
curl http://127.0.0.1:3001/api/images
```

The image route must return the correct `Content-Type`, `Content-Length`, and:

```
Cache-Control: public, max-age=31536000, immutable
```

The benchmark page must return:

```
Cache-Control: no-store
```

---

## 6. Run the pilot

Always run the pilot before the full experiment:

```bash
cd ~/"research paper assingment"/research/website
node src/run-experiment-v2.js \
  --trials 1 \
  --pilot \
  --base-url http://127.0.0.1:3001 \
  --dataset ../dataset/converted_v2
```

Expected: 10 images x 4 formats x 1 trial x 2 cache modes = **80 measurements**.

Pilot acceptance criteria:

- 80 successful measurements and 0 failures.
- 80/80 valid image LCP candidates (the final LCP element is the target `<img>` and its URL is the expected image URL).
- All cold records have `transferSize > 0`.
- All warm records have `transferSize = 0` and `deliveryType = cache`.
- All images report 1200 x 800 natural dimensions and HTTP 200.
- `encodedBodySize` matches the file size.

The script exits with a non-zero status and prints `PILOT VALIDATION FAILED` if any criterion fails.

A validated pilot produced:

```
PILOT COMPLETED
Expected measurements: 80
Successful measurements: 80
Failed measurements: 0
LCP image candidates: 80
PILOT VALIDATION PASSED
```

---

## 7. Run the full experiment

```bash
cd ~/"research paper assingment"/research/website
node src/run-experiment-v2.js \
  --trials 10 \
  --base-url http://127.0.0.1:3001 \
  --dataset ../dataset/converted_v2
```

Expected: 10 images x 4 formats x 10 trials x 2 cache modes = **800 measurements**.

Defaults used by the runner:

| Parameter | Value |
|---|---|
| Seed | 20261215 |
| Randomisation | Seeded Fisher–Yates shuffle over the complete 800-condition list |
| Viewport | 1365 x 900 |
| Display size | 600 x 400 CSS pixels |
| Natural size | 1200 x 800 |
| Observation period | 1000 ms after image load |
| Cold cache | New browser context for every measurement |
| Warm cache | Reusable context per format; image primed before every measurement |
| Output | `results/final_experiment_YYYYMMDD_HHMMSS.csv` and `.json` |
| Saving | Atomic CSV+JSON write after every record |

To resume an interrupted run:

```bash
node src/run-experiment-v2.js \
  --resume results/final_experiment_YYYYMMDD_HHMMSS.json \
  --base-url http://127.0.0.1:3001 \
  --dataset ../dataset/converted_v2
```

The runner skips conditions that already have a successful record and retains failed records. It does not overwrite the historical files.

---

## 8. Image-quality analysis

```bash
cd ~/"research paper assingment"/research/website
../.venv/bin/python analyze-image-quality.py
```

Outputs:

- `results/image_quality_results.csv`
- `results/compression_summary.csv`
- `results/image_quality_analysis.md`

PSNR and SSIM are computed on RGB pixels after compositing both reference and test images onto white. Alpha preservation is reported separately. PNG is lossless and therefore has no finite PSNR.

---

## 9. Statistical analysis

After the full run, select the produced CSV explicitly or let the script choose the newest `final_experiment_*.csv`:

```bash
cd ~/"research paper assingment"/research/website
../.venv/bin/python analyze-final-results.py results/final_experiment_YYYYMMDD_HHMMSS.csv
```

Outputs:

- `results/final_statistical_summary.csv`
- `results/statistical_tests.csv`
- `results/paired_image_means.csv`
- `results/lcp_validity.csv`
- `results/statistical_analysis.md`

The analysis reports descriptive statistics with 95 % confidence intervals, LCP validity counts, Friedman repeated-measures tests across the four formats at the image-block level, Holm-corrected pairwise Wilcoxon signed-rank tests, rank-biserial effect sizes, bootstrap confidence intervals for median paired differences, and cold-versus-warm comparisons.

---

## 10. Figures

```bash
cd ~/"research paper assingment"/research/website
../.venv/bin/python generate-figures.py
```

Outputs go to `results/figures/` at 200 dpi:

- `file_size_comparison.png`
- `compression_savings.png`
- `cold_page_load_time.png`
- `warm_page_load_time.png`
- `cold_fcp.png`
- `warm_fcp.png`
- `valid_lcp_comparison.png`
- `cold_image_resource_duration.png`
- `warm_image_resource_duration.png`
- `transfer_size_comparison.png`
- `psnr_comparison.png`
- `ssim_comparison.png`
- `lcp_validity_by_format.png`

The figures read the CSV outputs, not hard-coded numbers.

## 10a. Report assembly

```bash
cd ~/"research paper assingment"/research/website
../.venv/bin/python compare-original-final.py
../.venv/bin/python build-final-report.py
```

`compare-original-final.py` writes `results/original_vs_final_comparison.csv` and `.md`. `build-final-report.py` writes `results/FINAL_RESEARCH_RESULTS_REPORT.md`, reading all numbers from the analysis CSV/JSON files rather than hard-coding them.

---

## 11. Validation

```bash
cd ~/"research paper assingment"/research/website
../.venv/bin/python validate-final-results.py results/final_experiment_YYYYMMDD_HHMMSS.csv
```

Output: `results/final_validation_report.md`.

The validator checks:

- expected total number of measurements;
- records per format, per cache mode and per format x cache mode;
- duplicate conditions;
- missing required values;
- failed trials;
- image HTTP errors;
- natural dimensions;
- invalid LCP candidates;
- cold and warm cache-state correctness;
- encoded body size versus file size;
- negative values and implausible timings;
- execution-order uniqueness;
- CSV/JSON consistency;
- browser-version consistency.

The validation report must say **PASSED** before the final numbers are used in the research report. The validator exits non-zero on failure.

---

## 12. Complete one-command sequence

```bash
cd ~/"research paper assingment"/research

# 1. Corrected dataset (only if it does not already exist)
.venv/bin/python convert_images_v2.py

# 2. Server (separate terminal)
cd website
PORT=3001 IMAGEBENCH_DATASET="$PWD/../dataset/converted_v2" node server.js

# 3. Pilot
node src/run-experiment-v2.js --trials 1 --pilot \
  --base-url http://127.0.0.1:3001 --dataset ../dataset/converted_v2

# 4. Full experiment
node src/run-experiment-v2.js --trials 10 \
  --base-url http://127.0.0.1:3001 --dataset ../dataset/converted_v2

# 5. Quality
../.venv/bin/python analyze-image-quality.py

# 6. Statistics (replace with the produced filename)
../.venv/bin/python analyze-final-results.py results/final_experiment_YYYYMMDD_HHMMSS.csv

# 7. Figures
../.venv/bin/python generate-figures.py

# 8. Validation
../.venv/bin/python validate-final-results.py results/final_experiment_YYYYMMDD_HHMMSS.csv

# 9. Historical comparison and final report assembly
../.venv/bin/python compare-original-final.py
../.venv/bin/python build-final-report.py
```

---

## 13. Output locations

All final outputs are in `website/results/`:

```
results/
├── original_experiment/                 # preserved historical CSV/JSON/summary
├── final_experiment_*.csv
├── final_experiment_*.json
├── final_statistical_summary.csv
├── statistical_tests.csv
├── paired_image_means.csv
├── lcp_validity.csv
├── compression_summary.csv
├── image_quality_results.csv
├── dataset_manifest_v2.csv
├── lcp_eligibility_analysis.csv
├── project_audit.md
├── statistical_analysis.md
├── image_quality_analysis.md
├── FINAL_RESEARCH_RESULTS_REPORT.md
├── REPRODUCIBILITY.md
├── final_validation_report.md
└── figures/
```

---

## 14. Known limitations

- Localhost latency is negligible; page load and image-duration differences reflect browser overhead, decode and paint, not real internet transfer.
- The 10 source images are synthetic illustrations, not photographs. Flat-colour graphics favour PNG and penalise JPEG.
- Chromium's LCP low-entropy heuristic (0.05 bits per displayed CSS pixel) makes 8 of 10 AVIF variants ineligible for LCP at a 1200 x 800 display. The final benchmark uses a 600 x 400 display so all formats are eligible. This is a controlled design choice and is documented in the audit and statistical analysis.
- Encoder settings are format-specific and are not quality-matched.
- Only one browser engine, OS, machine and viewport were tested.
- Only one image contains alpha, so alpha conclusions are anecdotal.
- The reported measurements are descriptive of this controlled local experiment; they should not be presented as universal real-world page-speed rankings.

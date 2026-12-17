# Reproducibility checklist

Generated 2026-12-15T18:30:39.154684+00:00 for run `run_2026-12-15T18-10-01-878Z`.

## 1. Status

| Requirement | Status | Evidence |
|---|---|---|
| Project inspected before modification; historical `website/results/` untouched | PASS | No file under `website/results/` was written by the V2 pipeline. |
| V2 implementation is independent (`website/v2/`) | PASS | Separate server, page, runner, results and reports. |
| Dataset validation passed | PASS | `DATASET_VALIDATION.md`, `dataset_validation.csv`, `dataset_validation.json` |
| Conversion audit written with encoder versions | PASS | `CONVERSION_AUDIT.md` (raw output in `conversion_audit.md` / `.json`) |
| Pilot passed | PASS | `pilot_validation.md` |
| Full experiment completed | PASS | 800 / 800 records |
| Full validation passed | PASS | 53 checks, 0 failures |
| Statistical analysis ran from the saved CSV | PASS | `STATISTICAL_ANALYSIS.md` |
| All figures generated | PASS | 11 PNG figures |
| Recommendation analysis written | PASS | `RECOMMENDATION_ANALYSIS.md` |
| Reports written | PASS | four required reports |
| Original data preserved | PASS | `PRESERVATION_CHECK.md`: 100 files byte-identical to the pre-V2 archive. |

## 2. Environment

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
| Python | 3.14.4 |
| Pillow | 13.0.0 |
| pillow-avif-plugin | 1.6.0 |
| FFmpeg | ffmpeg version 8.0.1-3ubuntu2 |

## 3. Commands, in order

```bash
cd ~/"research paper assingment"/research

# 0. dataset (already present; read-only validation)
.venv/bin/python website/v2/src/validate-dataset.py
.venv/bin/python website/v2/src/conversion-audit.py

# 1. server (terminal 1)
cd website/v2 && node server.js

# 2. pilot gate (terminal 2) - must print PILOT VALIDATION PASSED
node src/run-experiment-v2.js --mode pilot
.venv/bin/python src/validate-pilot.py

# 3. full experiment
node src/run-experiment-v2.js --mode full

# 4. validation and analysis
.venv/bin/python src/validate-results-v2.py
.venv/bin/python src/analyze-quality-v2.py
.venv/bin/python src/analyze-results-v2.py
.venv/bin/python src/generate-figures-v2.py
.venv/bin/python src/recommendation.py
.venv/bin/python src/build-v2-reports.py
```

The Python interpreter above is `/home/ashan/research paper assingment/research/.venv/bin/python`.

## 4. Acceptance criteria

- 800/800 planned measurements recorded, 0 failed.
- 100% valid image-LCP per format and cache mode.
- Cold `transferSize > 0`, warm `transferSize = 0` for every record.
- 1200 x 800 natural size and HTTP 200 (or cache hit) for every record.
- `encodedBodySize` equals the file size.
- No duplicate (image, format, cache, trial) keys.
- `full_validation_report.md` says PASSED.

Observed: 800 successful, 0 failed, 800 valid image LCP, validation PASSED (53 checks, 0 failures).

## 5. Verification of preservation

The V2 pipeline only reads `dataset/original/`, `dataset/converted/` and `website/results/`. It writes exclusively to `website/v2/results/` and `website/v2/reports/`. Illustrations, historical results and the shared analysis outputs are therefore unchanged.


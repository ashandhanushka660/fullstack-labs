# Project Audit — ImageBench

**Project:** Comparative Evaluation of JPEG, PNG, WebP and AVIF on Web Page Load Time  
**Audit date:** 2026-12-15  
**Auditor:** research engineering / QA pass  
**Scope:** dataset, conversion pipeline, Express server, benchmark pages, Playwright experiment runner, historical results, analysis scripts, reproducibility.

---

## 1. Audit verdict

| Area | Verdict | Summary |
|---|---|---|
| Original dataset completeness | Pass | 10/10 originals present; 10 variants per format in the historical converted set |
| Image dimensions and decode integrity | Pass | All 40 historical and all 40 corrected variants are 1200 x 800 and decode successfully |
| Converted-dataset construction | **Problem (fixed in v2)** | Every historical PNG was stored as RGBA, including nine sources with no alpha |
| Encoder-setting comparability | **Problem (documented, not equalised)** | JPEG q85, WebP q80, AVIF CRF 30 and lossless PNG are not quality-equivalent |
| MIME types and cache headers | Pass | Correct `Content-Type`; images immutable; benchmark HTML `no-store` |
| Historical experiment record integrity | Pass | 800 success / 0 failure records; files preserved unchanged |
| Historical LCP measurement validity | **Fail for AVIF** | AVIF image was the final LCP candidate in only 40/200 observations; 160/200 reported the H1 |
| Root cause of AVIF LCP anomaly | **Identified** | Chromium 112+ low-entropy image heuristic: 0.05 bits per displayed CSS pixel |
| Historical statistical analysis | **Incomplete** | No LCP-validity separation, no confidence intervals, no inferential tests, no effect sizes |
| Reproducibility | **Incomplete (fixed in v2)** | No seed, no resume, no pilot gate, no validation report, hard-coded analysis input |
| Corrected benchmark (v2) | Pass | Controlled single-image page, no competing text, observer registered before insertion |
| Corrected pilot | Pass | 80/80 successful; 80/80 valid image LCP candidates; cold/warm cache states correct |

The historical 800-measurement dataset is retained and is **not** used for the final cross-format LCP conclusion. It remains usable as historical evidence for file transfer, cache behaviour, FCP and image resource timing, with the AVIF LCP limitation stated explicitly.

---

## 2. Environment actually observed

| Component | Observed value |
|---|---|
| Operating system | Linux (Ubuntu-family), kernel reported by `os.type()` / `os.release()` |
| Node.js | v24.22.1 |
| npm | 10.8.2 |
| Playwright | 1.66.0 |
| Playwright Chromium | 160.0.8195.19 |
| FFmpeg | 8.0.1 |
| Python (virtual environment) | 3.14.4 |
| Pillow | 13.0.0 |
| pillow-avif-plugin | 1.6.0 |
| Server | Express 5.3.0 |
| Historical server | `http://127.0.0.1:3000` (left running) |
| Corrected benchmark server | `http://127.0.0.1:3001`, dataset override supported |

Additional Python packages installed into the project virtual environment for analysis: NumPy 2.5.5, SciPy 1.18.1, Matplotlib 3.11.2. These are analysis-only dependencies and do not affect browser measurements.

---

## 3. Dataset audit

### 3.1 Originals

`dataset/original/` contains 10 PNG files, all 1200 x 800. Nine are RGB; `10_transparent_abstract.png` is RGBA with real transparency. `README.txt` correctly states that the images are procedurally generated illustrations, not photographs. This is a material external-validity limitation and is disclosed in every downstream report.

### 3.2 Historical converted dataset (`dataset/converted/`, preserved)

Verified totals:

| Format | Files | Total bytes | Total KiB |
|---|---:|---:|---:|
| JPEG | 10 | 401,600 | 392.19 |
| PNG | 10 | 133,037 | 129.92 |
| WebP | 10 | 172,130 | 168.10 |
| AVIF | 10 | 40,741 | 39.79 |

The previously reported aggregate values were therefore correct for this directory. All files are 1200 x 800 and decode with Pillow. The apparent contradiction that JPEG is larger than lossless PNG is genuine for this dataset: the source images are flat-colour synthetic graphics with large uniform regions, which are easy for PNG and expensive for JPEG at quality 85.

**Defect found:** the conversion script opened every source as RGBA and wrote PNG from the RGBA image. Consequently all ten historical PNGs are RGBA, even though nine sources are RGB. The constant opaque alpha channel inflates the decoded surface by 33 % (3,840,000 bytes instead of 2,880,000 bytes per image) and slightly changes compressed size. This is a conversion bug, not a PNG property.

### 3.3 Corrected dataset (`dataset/converted_v2/`)

A corrected dataset was generated without modifying the historical one:

| Format | Files | Total bytes | Difference vs historical |
|---|---:|---:|---:|
| JPEG | 10 | 401,600 | 0 (bit-identical) |
| PNG | 10 | 112,269 | −20,768 bytes |
| WebP | 10 | 172,122 | −8 bytes (pixel-identical bitstream variation on image 10) |
| AVIF | 10 | 40,741 | 0 (bit-identical) |

PNG now stores RGB for the nine opaque sources and RGBA for the one transparent source. JPEG and AVIF files are byte-identical to the historical set, confirming that only the PNG colour-mode defect was corrected. The WebP difference is 8 bytes on the single RGBA image; decoded pixels are identical (`ImageChops.difference` bounding box is `None`).

Encoder settings are unchanged and remain format-specific:

- JPEG: quality 85, `optimize=True`, progressive.
- PNG: lossless, `optimize=True`.
- WebP: quality 80, method 6, alpha preserved where present.
- AVIF: FFmpeg `libaom-av1`, `-still-picture 1`, CRF 30, `-cpu-used 6`, `yuv420p`.

JPEG and AVIF composite transparent sources onto white; PNG and WebP preserve alpha. This is a real capability difference, but it is also a confound for the one transparent image and is documented rather than hidden.

### 3.4 Integrity checks

- All 80 variants (historical + corrected) decode without error.
- All are 1200 x 800.
- All MIME responses match the actual encoding:
  - JPEG → `image/jpeg`
  - PNG → `image/png`
  - WebP → `image/webp`
  - AVIF → `image/avif`
- AVIF decodes both in Pillow (with `pillow-avif-plugin`) and in Chromium; the pilot loaded all ten AVIF variants successfully.
- No truncated or zero-byte files were found.

---

## 4. Server and API audit

`website/server.js` was inspected before modification.

Correct behaviour:

- `/api/status`, `/api/images`, `/api/config` return valid JSON.
- `/images/:format/:filename` validates the format, blocks path traversal, checks file existence, sets the correct MIME type, and sends `Cache-Control: public, max-age=31536000, immutable`.
- `/benchmark.html` is served with `Cache-Control: no-store`, preventing the HTML document from being reused between measurements.
- Static files are served after the explicit routes.

Issues and corrective changes:

- The server previously hard-coded port 3000 and `dataset/converted`. It now accepts `PORT` and `IMAGEBENCH_DATASET` environment overrides. Defaults are unchanged, so the historical app on port 3000 continues to behave exactly as before.
- The explicit no-store route now covers `benchmark.html`, `benchmark-v2.html` and `benchmark-image-only.html`.
- `/api/images` enumerates every file in a format directory. This is acceptable for the controlled dataset; it would expose stray files if the directory were used as a general upload location.
- No response logging exists. Timing measurements do not depend on it, but there is no server-side verification of number of requests. Browser Resource Timing is used instead.

---

## 5. Historical benchmark implementation audit

### 5.1 `public/benchmark.html`

- Contains an `<h1>` and two `<p>` elements. These are valid LCP candidates and compete directly with the image.
- The image is present in the initial HTML with `loading="eager"`, `fetchpriority="high"`, `decoding="async"`, `max-width:100%`.
- The displayed size at the 1365 x 900 viewport is 1200 x 800 (the image is smaller than the viewport, so `max-width` does not scale it down).
- A `PerformanceObserver` is installed in `<head>` with `buffered: true`, which is correct in principle. The Playwright runner also installs an init script observer, creating duplicate observers.
- The observer stores only the latest `startTime`; it does **not** record the LCP element, URL, or candidate size. The historical CSV nevertheless contains `lcpElement` and `lcpUrl`, because the runner's init script observer captured them separately.
- There is no explicit validity check that the final candidate is the target image.

### 5.2 `public/benchmark-image-only.html`

- No rendered text and a fixed 1200 x 800 image, but it is unused by the historical runner.
- It does not install an LCP observer at all, so it cannot be used as-is for LCP measurement.

### 5.3 `src/run-experiment.js`

Good properties:

- Creates a fresh browser context for every cold measurement.
- Reuses one context per format for warm measurements.
- Records image HTTP status, natural dimensions, transfer/encoded/decoded sizes.
- Writes CSV and JSON atomically after every record, so a crash preserves completed data.
- Records failed trials instead of dropping them.

Weaknesses:

- No LCP candidate size, no explicit LCP-validity flag, and no anomaly reason.
- No `decodedPixelBytes` (the browser's `decodedBodySize` is the decoded HTTP payload size, not the decoded pixel buffer).
- Warm priming happens only on trial 1 for each image; later trials assume the cache entry survives. It is not verified.
- No cache-state verification or retry. A warm observation with `transferSize > 0` would still be recorded as a warm success.
- No seeded randomisation; the seed and execution order are not reproducible.
- No resume support.
- Formats are shuffled within each image/trial block, but all cold trials precede all warm trials and images are processed sequentially. This is partial counterbalancing, not full randomisation.
- No pilot gate and no automated validation.

---

## 6. Historical experiment data audit

Files inspected:

- `results/imagebench_2026-12-15T15-40-25.855Z.csv` / `.json` — 800 records.
- `results/statistical_summary.csv` — descriptive summary.
- `results/imagebench_2026-12-15T15-39-12.806Z.csv` / `.json` — an earlier 16-record partial run.

Copies of all five files are preserved byte-for-byte in `results/original_experiment/` (verified with MD5). The originals remain in `results/` and were not modified.

Basic integrity:

- 800 records, all `status = success`.
- 100 records per format per cache mode.
- Cold: 400/400 records with `transferSize > 0`.
- Warm: 400/400 records with `transferSize = 0`.
- All `naturalWidth` / `naturalHeight` values are 1200 / 800.
- All image HTTP statuses are 200.
- No duplicate (image, format, cache mode, trial) tuples were found.

### 6.1 LCP anomaly

| Format | Cache | Final LCP element = IMG | Final LCP element = H1 | Image-LCP validity |
|---|---|---:|---:|---:|
| JPEG | cold | 100 | 0 | 100 % |
| JPEG | warm | 100 | 0 | 100 % |
| PNG | cold | 100 | 0 | 100 % |
| PNG | warm | 100 | 0 | 100 % |
| WebP | cold | 100 | 0 | 100 % |
| WebP | warm | 100 | 0 | 100 % |
| AVIF | cold | 20 | 80 | 20 % |
| AVIF | warm | 20 | 80 | 20 % |

Per-image AVIF breakdown: images 01–08 produced `H1` in all 20 observations each; images 09 and 10 produced `IMG` in all 20 observations each. The 160 AVIF `lcp` values where the element is `H1` are valid page-level LCP values for the H1, but they are **not image LCP values** and cannot be compared with the image LCP values of the other formats.

### 6.2 Root cause: Chromium low-entropy image heuristic

Chromium 112+ ignores images whose encoded size is below **0.05 bits per displayed CSS pixel** when selecting an LCP candidate. The metric uses encoded bytes and the displayed area (CSS pixels), not the natural pixel count.

Bits per displayed pixel (BPP) at a 1200 x 800 display for the AVIF variants:

| Image | AVIF bytes | BPP at 1200 x 800 | Eligible at 0.05? | Historical LCP element |
|---|---:|---:|---|---|
| 01_sunset_landscape | 3,305 | 0.02754 | No | H1 |
| 02_mountain_lake | 3,408 | 0.02840 | No | H1 |
| 03_city_night | 3,996 | 0.03330 | No | H1 |
| 04_stylized_portrait | 2,434 | 0.02028 | No | H1 |
| 05_product_bottle | 1,794 | 0.01495 | No | H1 |
| 06_product_shoe | 2,304 | 0.01920 | No | H1 |
| 07_food_still_life | 4,723 | 0.03936 | No | H1 |
| 08_floral_illustration | 3,450 | 0.02875 | No | H1 |
| 09_geometric_graphic | 8,935 | 0.07446 | Yes | IMG |
| 10_transparent_abstract | 6,392 | 0.05327 | Yes | IMG |

The match is exact: the two AVIF images above 0.05 are precisely the two images that produced image LCP in the historical experiment. This is not a decode failure, a timing bug, or an AVIF-format problem. It is a browser eligibility heuristic that disproportionately excludes highly compressible images.

Additional diagnostics performed during this audit:

1. Dynamic insertion of the image into an empty page — still 2/10 AVIF image LCP candidates at 1200 x 800; 10/10 at 600 x 400.
2. `decoding="sync"` instead of `async` — no change.
3. `--disable-features=ExcludeLowEntropyImagesFromLCP` and `--enable-features=ExcludeLowEntropyImagesFromLCP:min_bpp/0` in Chromium 160 — no change; the heuristic is effectively fixed in this build.
4. `elementtiming`-style render timing was not required once the display-size correction was validated.

### 6.3 Consequence for the historical dataset

- File size, transfer size, encoded/decoded body size, cache indicators, FCP, page load time and image resource duration remain usable descriptive measurements.
- Cross-format LCP must not be inferred from the historical AVIF values. Replacing missing image LCP with image load time, as sometimes suggested, would be invalid.
- The historical statistical summary mixes H1-LCP and image-LCP values for AVIF and is therefore **not** a valid cross-format LCP summary.

---

## 7. Historical analysis script audit

`website/analyze-results.py`:

- Hard-codes `results/imagebench_2026-12-15T15-40-25.855Z.csv`.
- Requires exactly 800 records and no failures; reasonable as a guard, but not configurable.
- Computes count, mean, median, sample SD, min, max only.
- No 95 % confidence intervals, no effect sizes, no paired tests, no multiple-comparison control.
- Does not distinguish valid image LCP from H1 LCP, so its AVIF LCP column is invalid.
- Writes a flat `statistical_summary.csv` with no LCP-validity column.
- Contains no chart generation.

---

## 8. Reproducibility audit

Missing in the historical pipeline:

- No random seed or recorded execution order.
- No resume capability.
- No pilot validation gate.
- No validation script for the final dataset.
- No environment snapshot written into the results metadata.
- No documented commands for analysis and figures.
- The analysis script depends on one hard-coded filename.

Present:

- Incremental atomic writes.
- Per-record timestamps.
- Browser version and OS fields in JSON metadata.
- Failed records retained.

---

## 9. Corrective actions implemented

1. **Preserved historical data.** Original CSV/JSON/summary copied to `results/original_experiment/`; originals left in place; MD5 verified.
2. **Preserved the historical converted dataset.** `dataset/converted/` was not modified.
3. **Created `dataset/converted_v2/`** with the PNG colour-mode defect corrected and all other encoders reproduced.
4. **Created `public/benchmark-v2.html`.** It has no rendered text, installs the LCP observer in `<head>`, creates and appends the image dynamically with an identical procedure for every format, and records all LCP entries with element, URL, size and timing.
5. **Selected a 600 x 400 CSS display size** (natural size remains 1200 x 800). At 600 x 400, the minimum AVIF BPP is 0.0598, so all 40 variants are above Chromium's 0.05 eligibility threshold. This is a controlled display-size correction, not an image-content change; it is recorded in metadata and reported as a limitation.
6. **Created `src/run-experiment-v2.js`** with:
   - seeded global Fisher–Yates randomisation of all conditions;
   - cold: new browser context per measurement;
   - warm: reusable context per format, priming before every measurement, cache-state verification and up to three setup attempts;
   - LCP element/URL/size/entry-count/validity recording;
   - navigation timing, FCP, image resource timing, transfer/encoded/decoded sizes, decoded pixel buffer size, HTTP status, cache indicator;
   - incremental atomic CSV and JSON output after every record;
   - resume support;
   - pilot mode with automated validation.
7. **Created `src/diagnose-lcp.js`** to isolate and document the entropy phenomenon. This tool is diagnostic only and its one-run values are not final research data.
8. **Corrected conversion script** `convert_images_v2.py` and dataset manifest `results/dataset_manifest_v2.csv`.
9. **Pilot run** (1 trial x 10 images x 4 formats x 2 cache modes = 80 measurements): 80/80 success, 80/80 image LCP candidates, 0 failures, all cold transfers non-zero, all warm transfers zero. Pilot validation passed twice (before and after the decoded-pixel field was added).

---

## 10. Residual limitations that remain after correction

- Localhost has negligible network latency, so page load and image duration differences are dominated by decode/paint and browser overhead, not by real-world transfer time.
- The dataset is synthetic. Flat regions and hard edges favour PNG and penalise JPEG; results do not generalise directly to photographs.
- The 600 x 400 display size was chosen to keep all formats LCP-eligible. It changes the LCP candidate area relative to the original 1200 x 800 layout.
- Encoder settings are format-specific and not quality-matched. PSNR/SSIM describe the quality actually obtained, not equal-quality efficiency.
- Only one browser engine, one OS, one machine and one viewport were tested.
- Only one source image contains alpha, so alpha-handling conclusions are anecdotal.
- Chromium's low-entropy heuristic is a real deployment behaviour. On pages where an extremely small AVIF is displayed very large, the image may not be the LCP candidate at all. This is reported as a practical finding, not treated as a measurement failure.

---

## 11. Audit conclusion

The historical experiment infrastructure was functional but not scientifically adequate for cross-format LCP comparison. The AVIF anomaly was reproducible and has a specific, documented browser cause. The corrected v2 benchmark removes competing LCP candidates, equalises insertion and decoding policy across formats, records candidate validity explicitly, and uses a display size at which all formats are eligible. The pilot passed. The corrected pipeline is therefore cleared for the final 800-measurement run.

---

## 12. Post-audit validation outcome

The full corrected run was completed after this audit. Verified outcome:

| Check | Result |
|---|---|
| Planned measurements | 800 |
| Successful measurements | 800 |
| Failed measurements | 0 |
| Valid image LCP candidates | 800/800 (100% for every format and cache mode) |
| Cold `transferSize > 0` | 100% |
| Warm `transferSize = 0` | 100% |
| Natural dimensions 1200 x 800 | 100% |
| HTTP status 200 | 100% |
| Automated validation | 53 checks, 0 failures, **PASSED** |

The corrected design therefore removed the LCP-validity defect identified in Section 6. It did not remove the underlying browser behaviour: Chromium's low-entropy heuristic still applies, which is why the display size is a documented design parameter rather than an incidental layout choice. The measured timing results are reported in `FINAL_RESEARCH_RESULTS_REPORT.md`; in particular, the smallest encoded format (AVIF) did not produce the earliest FCP/LCP on this low-power test machine, so the audit's warning against assuming an AVIF speed win was borne out by the final data.

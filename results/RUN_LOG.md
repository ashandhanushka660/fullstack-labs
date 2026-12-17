# Execution Log

This log records the commands and decisions used to produce the final results package. It is a human-readable companion to the raw experiment metadata.

---

## 1. Audit and diagnosis

| Step | Command / action | Result |
|---|---|---|
| Check server | `curl http://127.0.0.1:3000/api/status` | Running; historical app available |
| Check browser | `npx playwright --version` | 1.66.0; Chromium 160.0.8195.19 installed |
| Inspect images | Pillow script over all original and converted files | 10 originals, 40 historical variants, 40 corrected variants; all 1200 x 800 and decodable |
| Verify historical sizes | Sum of file sizes | JPEG 401,600; PNG 133,037; WebP 172,130; AVIF 40,741 bytes |
| Historical LCP audit | Group historical CSV by format, cache, element | AVIF image LCP 40/200; AVIF H1 LCP 160/200; other formats 200/200 image |
| Root-cause diagnostic | `src/diagnose-lcp.js` with dynamic insertion, sync/async decoding, feature flags | 1200 x 800 AVIF: 2/10 image candidates; 600 x 400 AVIF: 10/10 |
| BPP calculation | Encoded bytes × 8 / displayed CSS area | Exactly separates eligible AVIF 09–10 from ineligible AVIF 01–08 |
| Preserve historical data | `cp -p` to `results/original_experiment/` | MD5 identical to originals |
| Corrected conversion | `.venv/bin/python convert_images_v2.py` | `dataset/converted_v2/`; PNG colour mode fixed |

The diagnostic one-run timings are **not** final research data and are not used in any statistical result.

---

## 2. Corrected benchmark

Files created:

- `public/benchmark-v2.html`
- `src/run-experiment-v2.js`
- `src/diagnose-lcp.js`
- `analyze-image-quality.py`
- `analyze-final-results.py`
- `generate-figures.py`
- `validate-final-results.py`

Server changes:

- `server.js` accepts `PORT` and `IMAGEBENCH_DATASET` overrides.
- `benchmark-v2.html` is served with `Cache-Control: no-store`.

## 3. Pilot

Command:

```bash
cd website
node src/run-experiment-v2.js --trials 1 --pilot \
  --base-url http://127.0.0.1:3001 --dataset ../dataset/converted_v2
```

Result:

- 80 expected, 80 successful, 0 failed.
- 80/80 valid image LCP candidates.
- Cold transfer sizes > 0; warm transfer sizes = 0.
- All dimensions 1200 x 800; all HTTP 200.
- `PILOT VALIDATION PASSED`.

Pilot output files:

- `results/pilot_2026-12-15_165026.csv` / `.json` (first pilot, before the decoded-pixel field was added)
- `results/pilot_2026-12-15_165340.csv` / `.json` (final validated pilot)

## 4. Full experiment

Command:

```bash
cd website
node src/run-experiment-v2.js --trials 10 \
  --base-url http://127.0.0.1:3001 --dataset ../dataset/converted_v2
```

Output:

- `results/final_experiment_2026-12-15_165543.csv`
- `results/final_experiment_2026-12-15_165543.json`

## 5. Analysis commands

```bash
cd website
../.venv/bin/python analyze-image-quality.py
../.venv/bin/python analyze-final-results.py results/final_experiment_2026-12-15_165543.csv
../.venv/bin/python generate-figures.py
../.venv/bin/python validate-final-results.py results/final_experiment_2026-12-15_165543.csv
```

## 6. Final run outcome

The full run finished with:

- 800 expected measurements, 800 successful, 0 failed.
- 800/800 valid image LCP candidates (100% for every format and cache mode).
- All cold records with `transferSize > 0`; all warm records with `transferSize = 0`.
- All images 1200 x 800, HTTP 200, and `encodedBodySize` equal to the file size.

`validate-final-results.py` ran 53 checks with 0 failures and produced `final_validation_report.md` with result **PASSED**.

Key measured outcomes:

- Encoded totals: JPEG 401,600 B; PNG 112,269 B; WebP 172,122 B; AVIF 40,741 B.
- Cold page load medians within 2.32 ms of each other; Friedman p = 0.54 (not significant).
- Cold FCP: AVIF slowest (mean 95.16 ms); PNG vs AVIF Holm p = 0.029, WebP vs AVIF Holm p = 0.012.
- Cold valid LCP: AVIF slowest (mean 96.64 ms); WebP vs AVIF Holm p = 0.012, PNG vs AVIF Holm p = 0.059.
- Cold transfer size: all six pairwise comparisons significant after Holm correction (AVIF smallest).
- Cold vs warm differences significant for almost every format and metric.

The AVIF decode penalty is a genuine result on this 2-core Celeron machine, not a measurement artifact: image resource duration was nearly equal across formats, while paint times were not.

## 7. Notes

- The historical server on port 3000 was left running and was not used for the final measurements.
- The corrected server on port 3001 used `dataset/converted_v2`.
- No original image or historical result file was modified; MD5 checks confirm the preserved historical files are byte-identical.
- The full run wrote CSV and JSON atomically after every record, so an interruption would not lose completed measurements.

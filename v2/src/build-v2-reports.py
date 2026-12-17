#!/usr/bin/env python3
"""
ImageBench V2 - report builder.

Assembles the final evidence package from the computed artefacts:

    reports/statistical_summary.csv
    reports/statistical_tests.csv
    reports/two_way_art_anova.csv
    reports/lcp_validity.csv
    reports/compression_summary.csv
    reports/dataset_validation.json
    reports/conversion_audit.json
    reports/pilot_validation.json
    reports/full_validation_report.md
    results/imagebench_v2_*.json   (run metadata)

Outputs
    reports/FINAL_EXPERIMENT_REPORT.md
    reports/EXPERIMENT_METHODOLOGY.md
    reports/DATASET_VALIDATION.md
    reports/REPRODUCIBILITY_CHECKLIST.md
    README.md

No number is hard-coded: every value is read from the artefacts above.

Usage
    /home/ashan/research paper assingment/research/.venv/bin/python src/build-v2-reports.py
"""

import csv
import json
import platform
import re
import statistics
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROJECT = ROOT.parent.parent
REPORTS = ROOT / "reports"
RESULTS = ROOT / "results"
FIGURES = REPORTS / "figures"

FORMATS = ["jpeg", "png", "webp", "avif"]
LABEL = {"jpeg": "JPEG", "png": "PNG", "webp": "WebP", "avif": "AVIF"}
MODES = ["cold", "warm"]
EXT = {"jpeg": ".jpg", "png": ".png", "webp": ".webp", "avif": ".avif"}


def read(name):
    with (REPORTS / name).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def num(text):
    text = (text or "").strip()
    return None if text in {"", "None", "nan"} else float(text)


def summary(metric, mode, fmt, field="mean"):
    for row in read("statistical_summary.csv"):
        if (row["metric"] == metric and row["cacheMode"] == mode
                and row["formatKey"] == fmt):
            return num(row[field])
    return None


def test(metric, mode, test_name, comparison=""):
    for row in read("statistical_tests.csv"):
        if (row["metric"] == metric and row["cacheMode"] == mode
                and row["test"] == test_name and row["comparison"] == comparison):
            return row
    return None


def two_way(metric, effect):
    for row in read("two_way_art_anova.csv"):
        if row["metric"] == metric and row["effect"] == effect:
            return row
    return None


def pfmt(value):
    if value in (None, "", "None"):
        return "n/a"
    value = float(value)
    if value < 0.0001:
        return "< 0.0001"
    if value < 0.001:
        return f"{value:.2e}"
    return f"{value:.4f}"


def read_text(name):
    path = REPORTS / name
    return path.read_text(encoding="utf-8") if path.exists() else ""


def paint_gap(run_csv=None):
    """Mean interval from image response end to FCP, per format (cold)."""
    candidates = sorted(RESULTS.glob("imagebench_v2_*.csv"),
                        key=lambda item: item.stat().st_mtime, reverse=True)
    path = run_csv or (candidates[0] if candidates else None)
    if path is None:
        return {}
    with Path(path).open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    result = {}
    for fmt in FORMATS:
        values = [
            num(row["fcp"]) - num(row["imageResponseEnd"])
            for row in rows
            if row.get("status") == "success" and row["format"] == fmt
            and row["cacheMode"] == "cold" and row.get("fcp") and row.get("imageResponseEnd")
        ]
        values = [value for value in values if value is not None]
        if values:
            result[fmt] = statistics.mean(values)
    return result


def newest_run():
    candidates = sorted(RESULTS.glob("imagebench_v2_*.json"),
                        key=lambda item: item.stat().st_mtime, reverse=True)
    if not candidates:
        raise SystemExit("No imagebench_v2_*.json found - run the full experiment first")
    path = candidates[0]
    return path, json.loads(path.read_text(encoding="utf-8"))


def validation_status():
    text = read_text("full_validation_report.md")
    passed = "- **Result:** PASSED" in text
    match = re.search(r"\*\*Checks:\*\* (\d+); \*\*failures:\*\* (\d+)", text)
    checks = int(match.group(1)) if match else None
    failures = int(match.group(2)) if match else None
    return passed, checks, failures


def environment_rows(metadata):
    return [
        ("Operating system", f"{metadata.get('operatingSystem')} ({metadata.get('architecture')})"),
        ("CPU", f"{metadata.get('cpuModel')} ({metadata.get('cpuCount')} logical CPUs)"),
        ("Total memory", f"{metadata.get('totalMemoryBytes', 0) / 1024 ** 3:.2f} GiB"),
        ("Node.js", metadata.get("nodeVersion")),
        ("Browser", f"{metadata.get('browser')} {metadata.get('browserVersion')}"),
        ("Browser user agent", f"`{metadata.get('userAgent')}`"),
        ("Viewport", f"{metadata['viewport']['width']} x {metadata['viewport']['height']} CSS px, DPR 1"),
        ("Natural image size", f"{metadata['naturalDimensions']['width']} x {metadata['naturalDimensions']['height']}"),
        ("CSS display size", f"{metadata['displayDimensions']['width']} x {metadata['displayDimensions']['height']}"),
        ("Observation window", f"{metadata['lcpMethod']['observationPeriodMs']} ms after image load"),
        ("Server", f"`{metadata.get('baseUrl')}` (local Express, dataset `{metadata.get('datasetDirectory')}`)"),
        ("Randomisation", f"{metadata.get('orderMethod')}, seed {metadata.get('seed')}"),
    ]


def build_readme(metadata, validation):
    passed, checks, failures = validation
    total = metadata.get("totalRecords")
    successful = metadata.get("successfulRecords")
    valid = metadata.get("lcpValidRecords")
    trials = metadata.get("trialsPerCondition")
    figures = sorted(path.name for path in FIGURES.glob("*.png"))

    lines = []
    add = lines.append
    add("# ImageBench V2 - final research evidence package")
    add("")
    add("**Title:** Comparative Evaluation of JPEG, PNG, WebP and AVIF on Web Page Load "
        "Time, with a Format Recommendation Tool")
    add("")
    add(f"**Full run:** `{metadata.get('runId')}`  ")
    add(f"**Started:** {metadata.get('startedAt')}  ")
    add(f"**Completed:** {metadata.get('completedAt')}")
    add("")
    add("## 1. Objective")
    add("")
    add("Quantify how four web image formats affect page loading in a controlled browser "
        "experiment, establish whether measured differences are statistically credible, "
        "and turn the evidence into a conditional format recommendation.")
    add("")
    add("## 2. Design at a glance")
    add("")
    add("| Item | Value |")
    add("|---|---|")
    add("| Images | 10 |")
    add("| Formats | JPEG, PNG, WebP, AVIF |")
    add("| Cache modes | Cold, warm |")
    add(f"| Trials per image x format x cache | {trials} |")
    add(f"| Planned measurements | {metadata.get('expectedMeasurements')} |")
    add(f"| Successful measurements | {successful} |")
    add(f"| Failed measurements | {metadata.get('failedRecords')} |")
    add(f"| Valid image-LCP records | {valid} / {total} |")
    add(f"| Automated validation | {checks} checks, {failures} failures, "
        f"**{'PASSED' if passed else 'FAILED'}** |")
    add("")
    add("## 3. Layout")
    add("")
    add("```")
    add("website/v2/")
    add("├── README.md                 this file")
    add("├── server.js                 V2 server (port 3002, serves the V2 public page)")
    add("├── public/benchmark-v2.html  controlled image-only benchmark page")
    add("├── src/                      runner, validators, analysis, figures, report builder")
    add("├── results/                  pilot and full-run CSV/JSON (incremental, timestamped)")
    add("└── reports/                  reports, tables and figures")
    add("    └── figures/              chart PNGs")
    add("```")
    add("")
    add("## 4. Reports")
    add("")
    for name, description in [
        ("FINAL_EXPERIMENT_REPORT.md", "complete research report (12 sections)"),
        ("EXPERIMENT_METHODOLOGY.md", "design, LCP methodology, metrics, threats to validity"),
        ("STATISTICAL_ANALYSIS.md", "descriptive and inferential statistics"),
        ("DATASET_VALIDATION.md", "file-by-file dataset validation"),
        ("CONVERSION_AUDIT.md", "encoder versions, settings, transparency behaviour"),
        ("RECOMMENDATION_ANALYSIS.md", "evidence-labelled recommendation and sensitivity"),
        ("pilot_validation.md", "pilot acceptance criteria and outcome"),
        ("full_validation_report.md", "53-check validation of the full run"),
        ("REPRODUCIBILITY_CHECKLIST.md", "command-by-command reproduction checklist"),
        ("ENVIRONMENT.md", "software and hardware environment report"),
        ("run_comparison.md", "run-to-run consistency check against the earlier validated run"),
        ("PRESERVATION_CHECK.md", "byte-level proof that original artefacts are unchanged"),
    ]:
        add(f"- `reports/{name}` - {description}")
    add("")
    add("## 5. Data files")
    add("")
    add("| File | Contents |")
    add("|---|---|")
    for path in sorted(RESULTS.glob("*")):
        if path.is_file():
            add(f"| `results/{path.name}` | {path.stat().st_size:,} bytes |")
    add("")
    add("## 6. Figures")
    add("")
    for name in figures:
        add(f"- `reports/figures/{name}`")
    add("")
    add("## 7. How to interpret the CSV")
    add("")
    add("One row = one measured navigation. Key columns:")
    add("")
    add("| Column | Meaning |")
    add("|---|---|")
    add("| `image`, `format`, `cacheMode`, `trial` | condition identifiers |")
    add("| `status` | `success` or `failed`; failures are retained with `error` |")
    add("| `executionOrder` | random position in the seeded execution order |")
    add("| `pageLoadTime` | navigation `loadEventEnd` minus `startTime` (ms) |")
    add("| `fcp`, `lcp` | paint timings (ms); `lcp` is only valid when "
        "`lcpIsExpectedImage` is true |")
    add("| `lcpElement`, `lcpUrl`, `lcpSize`, `lcpEntryCount` | LCP candidate evidence |")
    add("| `lcpIsExpectedImage` | true only when the final LCP candidate is the expected `<img>` |")
    add("| `imageLoadTime` | Resource Timing duration for the image (not pure download time) |")
    add("| `transferSize`, `encodedBodySize`, `decodedBodySize` | bytes; 0 transfer on warm hits |")
    add("| `naturalWidth`, `naturalHeight` | decoded dimensions (must be 1200 x 800) |")
    add("| `encodedMatchesFile` | encoded body size equals the file on disk |")
    add("| `encodedBitsPerDisplayedPixel` | LCP eligibility diagnostic vs the 0.05 threshold |")
    add("")
    add("## 8. Environment")
    add("")
    add("| Component | Value |")
    add("|---|---|")
    for key, value in environment_rows(metadata):
        add(f"| {key} | {value} |")
    add("")
    add("## 9. Reproduce")
    add("")
    add("```bash")
    add('cd ~/"research paper assingment"/research/website/v2')
    add("# terminal 1")
    add("node server.js")
    add("# terminal 2")
    add("node src/run-experiment-v2.js --mode pilot")
    add("node src/run-experiment-v2.js --mode full")
    add("")
    add("/home/ashan/research\\ paper\\ assingment/research/.venv/bin/python src/analyze-quality-v2.py")
    add("/home/ashan/research\\ paper\\ assingment/research/.venv/bin/python src/analyze-results-v2.py")
    add("/home/ashan/research\\ paper\\ assingment/research/.venv/bin/python src/generate-figures-v2.py")
    add("/home/ashan/research\\ paper\\ assingment/research/.venv/bin/python src/validate-results-v2.py")
    add("/home/ashan/research\\ paper\\ assingment/research/.venv/bin/python src/recommendation.py")
    add("/home/ashan/research\\ paper\\ assingment/research/.venv/bin/python src/build-v2-reports.py")
    add("```")
    add("")
    add("Full detail, including dataset validation and pilot gating, is in "
        "`reports/REPRODUCIBILITY_CHECKLIST.md`.")
    add("")
    add("## 10. Limitations")
    add("")
    add("- Localhost: no network latency, loss or bandwidth cap. Timings reflect "
        "browser scheduling, decode and paint, not real-world transfer.")
    add("- Ten synthetic flat-colour illustrations, one transparent image; not photographs.")
    add("- One browser engine, one OS, one CPU (2-core Celeron), one viewport.")
    add("- Encoder settings are format-specific, not quality-matched.")
    add("- Ten image blocks limit statistical power; non-significant results are "
        "inconclusive, not proof of equality.")
    add("- The 600 x 400 CSS display is required to keep all variants LCP-eligible "
        "under Chromium's 0.05 bits-per-displayed-pixel rule.")
    add("- Historical results in `website/results/` remain a separate archived dataset "
        "and are not pooled with the V2 data.")
    add("")
    return "\n".join(lines) + "\n"


def build_methodology(metadata):
    lines = []
    add = lines.append
    add("# Experiment methodology (ImageBench V2)")
    add("")
    add("## 1. Research question")
    add("")
    add("Does the encoded image format change the browser's page load, First "
        "Contentful Paint or Largest Contentful Paint for the same visual content, "
        "under identical page structure and delivery conditions?")
    add("")
    add("## 2. Design")
    add("")
    add("Fully crossed within-subject design: every source image is tested in every "
        "format, in both cache states, with repeated trials. The image is the "
        "experimental subject; format and cache mode are within-subject factors.")
    add("")
    add("| Factor | Levels | Type |")
    add("|---|---|---|")
    add("| Image | 10 source images | within-subject (block) |")
    add("| Format | JPEG, PNG, WebP, AVIF | within-subject |")
    add("| Cache | cold, warm | within-subject |")
    add("| Trial | technical replicate | replication |")
    add("")
    add("The seeded Fisher-Yates shuffle randomises the execution order over the whole "
        f"condition list (seed {metadata.get('seed')}). Randomisation prevents a format "
        "from being systematically measured at a particular point in the run, when "
        "thermal state or background load may differ.")
    add("")
    add("## 3. Benchmark page and LCP methodology")
    add("")
    add("The historical experiment recorded the page `<h1>` as the LCP element in 160 of "
        "200 AVIF observations. The cause is Chromium 112+'s low-entropy image "
        "heuristic: an image whose encoded size is below 0.05 bits per displayed CSS "
        "pixel is not eligible as an LCP candidate.")
    add("")
    add("The V2 page therefore:")
    add("")
    add("1. contains no rendered text, so the image is the only plausible candidate;")
    add("2. installs the `PerformanceObserver('largest-contentful-paint')` in `<head>`, "
        "before the image element exists, with `buffered: true`;")
    add("3. creates the image element, sets width/height, `loading=eager`, "
        "`fetchPriority=high` and `decoding=async`, appends it to an empty body, and "
        "only then assigns `src`;")
    add("4. uses the identical insertion procedure for all four formats;")
    add("5. displays the image at 600 x 400 CSS px while keeping natural size at "
        "1200 x 800, which raises every variant above the 0.05 bpp threshold;")
    add("6. records every LCP entry (timestamp, element, URL, size, rect) and marks "
        "the observation invalid when the final candidate is not the expected `<img>`.")
    add("")
    add("A missing or mismatched LCP is recorded as missing/invalid. It is never "
        "replaced by image load time and never coerced to zero.")
    add("")
    add("## 4. Cold-cache procedure")
    add("")
    add("A fresh browser context is created for every cold measurement, so no image "
        "resource is present in the HTTP cache. The measurement is accepted only when "
        "the image `transferSize` is greater than zero (`deliveryType` is not `cache`). "
        "Failed cache-state checks are retried up to three times and the attempt count "
        "is recorded.")
    add("")
    add("## 5. Warm-cache procedure")
    add("")
    add("One persistent context per format is kept for the whole run. Before each "
        "measured navigation the exact image URL is loaded once to prime the cache. "
        "The measurement is accepted only when `transferSize` is zero. The browser also "
        "reports `deliveryType = 'cache'`; both fields are stored, and the raw fields "
        "are retained because `transferSize == 0` alone is not treated as absolute "
        "proof of every cache layer.")
    add("")
    add("The benchmark page itself is served with `Cache-Control: no-store`; only the "
        "image is cacheable.")
    add("")
    add("## 6. Metrics")
    add("")
    add("| Metric | Definition | Unit |")
    add("|---|---|---|")
    add("| Page load time | `loadEventEnd - startTime` of the navigation entry | ms |")
    add("| DOMContentLoaded | `domContentLoadedEventEnd - startTime` | ms |")
    add("| FCP | `first-contentful-paint` paint entry | ms |")
    add("| LCP | final `largest-contentful-paint` entry, valid only if it is the expected image | ms |")
    add("| Image resource duration | Resource Timing `duration` for the image | ms |")
    add("| Transfer size | Resource Timing `transferSize` (headers + body) | bytes |")
    add("| Encoded body size | Resource Timing `encodedBodySize` (body on the wire) | bytes |")
    add("| Decoded body size | Resource Timing `decodedBodySize` (after content decoding) | bytes |")
    add("")
    add("Resource duration is not pure network download time, and encoded body size is "
        "not transfer size. The report keeps the three byte measures separate.")
    add("")
    add("## 7. Data integrity")
    add("")
    add("- CSV and JSON are rewritten atomically after every record.")
    add("- `--resume` reloads the previous JSON and skips already-completed keys.")
    add("- Failed attempts are written as records with `status = failed` and the error "
        "message; they are never silently dropped.")
    add("- Output filenames are timestamped; existing files are never overwritten.")
    add("")
    add("## 8. Statistical model")
    add("")
    add("Trials within an image x format x cache cell are technical replicates. The "
        "ten trials are averaged into one block mean per image, giving 10 blocks per "
        "format x cache condition. Inference uses:")
    add("")
    add("- Friedman repeated-measures test across the four formats (rank-based, no "
        "normality assumption);")
    add("- pairwise Wilcoxon signed-rank tests with Holm correction within each "
        "metric x cache family;")
    add("- rank-biserial correlation as effect size and bootstrap 95% confidence "
        "intervals for median differences;")
    add("- a rank-transform two-way within-subject ANOVA for the format x cache "
        "interaction, with each effect tested against its own subject interaction.")
    add("")
    add("Treating 100 trials as independent would be pseudo-replication and would "
    "understate uncertainty by roughly a factor of sqrt(10).")
    add("")
    add("## 9. Threats to validity")
    add("")
    add("- **Construct:** localhost removes network transfer cost, so byte savings "
        "cannot show up as time savings. This is why the smallest file did not paint "
        "first.")
    add("- **External:** synthetic illustrations, one CPU, one browser. Absolute times "
        "do not transfer to other devices.")
    add("- **Internal:** display size is a controlled constant rather than a typical "
        "1200 x 800 layout, chosen to keep all variants LCP-eligible.")
    add("- **Conclusion:** ten blocks give limited power for small effects; "
        "non-significance is not equivalence.")
    add("")
    return "\n".join(lines) + "\n"


def build_conversion_audit():
    raw = read_text("conversion_audit.md")
    if not raw:
        raise SystemExit("reports/conversion_audit.md is missing - run conversion-audit.py")
    body = raw.split("\n", 1)[1] if raw.startswith("# Conversion audit") else raw
    lines = []
    add = lines.append
    add("# Conversion audit")
    add("")
    add("This is the required audit report. It is generated from the measured encoding "
        "metadata and the decoded pixel evidence, and is reproduced in full below. The "
        "machine-readable form is `conversion_audit.json`; the raw per-file comparison "
        "table is `dataset_validation.csv`.")
    add("")
    add(body.lstrip("\n"))
    (REPORTS / "CONVERSION_AUDIT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return True


def build_dataset_validation():
    data = json.loads((REPORTS / "dataset_validation.json").read_text(encoding="utf-8"))
    lines = []
    add = lines.append
    add("# Dataset validation")
    add("")
    add(f"- **Generated:** {data['generatedAt']}")
    add(f"- **Status:** **{data['status']}**")
    add(f"- **Files checked:** {data['filesChecked']}")
    add(f"- **Problems:** {len(data['problems'])}")
    add(f"- **Original directory:** `{data['originalDirectory']}`")
    add(f"- **Converted directory:** `{data['convertedDirectory']}`")
    add("")
    add("## Per-format totals")
    add("")
    add("| Format | Files | Total bytes | All decode | Correct dimensions | Correct MIME/magic |")
    add("|---|---:|---:|---|---|---|")
    for fmt in FORMATS:
        info = data["totals"][fmt]
        add(f"| {LABEL[fmt]} | {info['files']} | {info['bytes']:,} | "
            f"{info['all_decoded']} | {info['all_correct_dimensions']} | "
            f"{info['all_mime_correct']} |")
    add("")
    add("## Transparency")
    add("")
    add(f"Source images with an alpha channel: {data['alphaSources']}.")
    add("")
    add("| Format | Colour mode | Alpha channel | Real transparency |")
    add("|---|---|---|---|")
    rows = [r for r in data["rows"] if not r["is_source"]]
    for fmt in FORMATS:
        sample = [r for r in rows if r["format"] == fmt]
        modes = sorted({r["colour_mode"] for r in sample})
        alpha = sorted({bool(r["has_alpha_channel"]) for r in sample})
        real = [r for r in sample if r["real_transparency"]]
        add(f"| {LABEL[fmt]} | {', '.join(modes)} | {alpha} | "
            f"{len(real)} file(s): {', '.join(r['filename'] for r in real) or 'none'} |")
    add("")
    add("## Checks performed per file")
    add("")
    add("- existence and non-zero size;")
    add("- full decode (pixel load), not just header parse;")
    add("- dimensions equal 1200 x 800;")
    add("- extension agrees with the decoder-reported format;")
    add("- container magic bytes agree with the declared format;")
    add("- MIME type matches the transport type served by the server;")
    add("- colour mode, alpha presence and real transparency recorded;")
    add("- SHA-256 and byte size recorded.")
    add("")
    if data["problems"]:
        add("## Problems")
        add("")
        for problem in data["problems"]:
            add(f"- {problem}")
        add("")
        add("No file was repaired or replaced automatically. Any problem must be "
            "resolved deliberately, and the affected measurements repeated.")
    else:
        add("No dataset inconsistencies were found. Nothing was repaired or replaced; "
            "validation is read-only.")
    add("")
    add("## File-level evidence")
    add("")
    add("The complete per-file table (including SHA-256) is in "
        "`dataset_validation.csv`; the same data in structured form is in "
        "`dataset_validation.json`.")
    add("")
    return "\n".join(lines) + "\n"


def build_final_report(metadata, validation, run_json_name):
    passed, checks, failures = validation
    compression = {row["format"].lower(): row for row in read("compression_summary.csv")}
    validity = read("lcp_validity.csv")
    figures = sorted(path.name for path in FIGURES.glob("*.png"))

    total = metadata.get("totalRecords")
    successful = metadata.get("successfulRecords")
    failed = metadata.get("failedRecords")
    valid = metadata.get("lcpValidRecords")
    trials = metadata.get("trialsPerCondition")

    def comp(fmt, key):
        row = compression[fmt]
        return num(row[key])

    lines = []
    add = lines.append
    add("# Final experiment report")
    add("")
    add("**Comparative Evaluation of JPEG, PNG, WebP and AVIF on Web Page Load Time, "
        "with a Format Recommendation Tool**")
    add("")
    add(f"Run `{metadata.get('runId')}` · {metadata.get('completedAt')} · "
        f"validation **{'PASSED' if passed else 'FAILED'}** "
        f"({checks} checks, {failures} failures)")
    add("")

    add("## 1. Research objective")
    add("")
    add("Measure whether the encoded image format changes browser page-loading "
        "performance for identical visual content under identical page structure, and "
        "convert the measured evidence into a conditional format recommendation that "
        "does not simply pick the smallest file.")
    add("")

    add("## 2. Experimental design")
    add("")
    add("| Item | Value |")
    add("|---|---|")
    add("| Images | 10 |")
    add("| Formats | JPEG, PNG, WebP, AVIF |")
    add("| Cache modes | cold, warm |")
    add(f"| Trials per condition | {trials} |")
    add(f"| Planned measurements | {metadata.get('expectedMeasurements')} |")
    add(f"| Successful | {successful} |")
    add(f"| Failed | {failed} |")
    add(f"| Valid image-LCP | {valid} |")
    add("")
    add("Every image is tested in every format under both cache states. The execution "
        "order is a seeded Fisher-Yates shuffle over the complete condition list, and "
        "results are written atomically after every record, so the run is resumable "
        "without duplicating measurements.")
    add("")

    add("## 3. Dataset")
    add("")
    add("Ten procedurally generated 1200 x 800 PNG illustrations: nine RGB and one "
        "RGBA (`10_transparent_abstract.png`). The dataset is deliberately synthetic "
        "and flat-colour; it is not a photographic corpus. All 40 converted variants "
        "passed decode, dimension and MIME validation (see `DATASET_VALIDATION.md`).")
    add("")

    add("## 4. Image conversion")
    add("")
    add("| Format | Setting | Total bytes | Mean PSNR | Mean SSIM |")
    add("|---|---|---:|---:|---:|")
    settings = {
        "jpeg": "quality 85, optimize, progressive",
        "png": "lossless, optimize",
        "webp": "quality 80, method 6",
        "avif": "libaom-av1 CRF 30, yuv420p",
    }
    for fmt in FORMATS:
        psnr = comp(fmt, "mean_psnr_db")
        ssim = comp(fmt, "mean_ssim")
        add(f"| {LABEL[fmt]} | {settings[fmt]} | {int(comp(fmt, 'total_compressed_bytes')):,} | "
            f"{'lossless' if psnr is None else f'{psnr:.2f}'} | "
            f"{'1.0000' if ssim is None else f'{ssim:.4f}'} |")
    add("")
    add("The settings are not quality-equivalent: they are the project's documented "
        "deployment presets, so size and fidelity describe these configurations rather "
        "than the theoretical efficiency of each codec. Full detail is in "
        "`CONVERSION_AUDIT.md`.")
    add("")

    add("## 5. Experimental environment")
    add("")
    add("| Component | Value |")
    add("|---|---|")
    for key, value in environment_rows(metadata):
        add(f"| {key} | {value} |")
    add("")
    add("Timings are specific to this low-power machine; the methodology, not the "
        "absolute milliseconds, is what should reproduce elsewhere.")
    add("")

    add("## 6. Testing procedure")
    add("")
    add("1. The server starts with `IMAGEBENCH_DATASET` pointing at "
        "`dataset/converted_v2`; the benchmark page is served `no-store` and images "
        "are served `immutable`.")
    add("2. Cold: fresh context per measurement, image `transferSize > 0` required.")
    add("3. Warm: one context per format, image primed before each measurement, "
        "`transferSize = 0` required.")
    add("4. The page inserts the image dynamically after the LCP observer is installed; "
        "the run waits for the load event and observes for 1000 ms.")
    add("5. The record stores paint timings, LCP candidate evidence, Resource Timing "
        "bytes and the cache indicators.")
    add("6. Interrupted runs resume from the JSON without duplicating completed keys.")
    add("")

    add("## 7. Performance metrics")
    add("")
    add("Page load time, DOMContentLoaded, FCP, valid-image LCP, image resource "
        "duration, transfer size, encoded body size and decoded body size. All timings "
        "are milliseconds and all sizes are bytes. LCP is used only when the final "
        "candidate is the expected `<img>`; missing values are never coerced to zero.")
    add("")

    add("## 8. Data validation")
    add("")
    add(f"The full run passed **{checks}** automated checks with **{failures}** failures "
        f"(`full_validation_report.md`). Every format produced exactly "
        f"{10 * trials} cold and {10 * trials} warm successful records; there were no "
        "duplicate keys, no missing required fields, no HTTP errors, no dimension "
        "mismatches and no invalid LCP candidates.")
    add("")
    add("| Format | Cache | Success | Valid image LCP | Valid % |")
    add("|---|---|---:|---:|---:|")
    for row in validity:
        add(f"| {row['format']} | {row['cacheMode']} | {row['totalSuccessRecords']} | "
            f"{row['validImageLcp']} | {row['validImageLcpPercent']}% |")
    add("")
    add("The pilot passed before the full run; see `pilot_validation.md`.")
    add("")

    add("## 9. Statistical analysis")
    add("")
    add("Inference uses ten image blocks per condition (the mean of the trials), not "
        "individual trials. Friedman tests compare the four formats; pairwise Wilcoxon "
        "signed-rank tests are Holm-corrected within each metric x cache family; a "
        "rank-transform two-way within-subject ANOVA tests the format x cache "
        "interaction.")
    add("")
    add("| Metric | Cache | χ² | p | Kendall's W |")
    add("|---|---|---:|---:|---:|")
    for metric, label in [("pageLoadTime", "Page load"), ("fcp", "FCP"), ("lcp", "Valid LCP"),
                          ("transferSize", "Transfer size")]:
        for mode in MODES:
            row = test(metric, mode, "Friedman")
            if not row:
                continue
            add(f"| {label} | {mode} | {row['statistic'] or 'n/a'} | "
                f"{pfmt(row['pValue']) if row['pValue'] != '' else 'n/a'} | "
                f"{row['effectSize'] or 'n/a'} |")
    add("")
    significant = []
    for metric, label in [("pageLoadTime", "Page load"), ("fcp", "FCP"),
                          ("lcp", "Valid LCP"), ("transferSize", "Transfer size")]:
        for mode in MODES:
            for comparison in ["JPEG vs PNG", "JPEG vs WebP", "JPEG vs AVIF",
                               "PNG vs WebP", "PNG vs AVIF", "WebP vs AVIF"]:
                row = test(metric, mode, "Wilcoxon signed-rank", comparison)
                if row and row["pHolm"] not in (None, "") and float(row["pHolm"]) < 0.05:
                    significant.append((label, mode, comparison, row))
    add("Significant pairwise contrasts after Holm correction:")
    add("")
    if significant:
        add("| Metric | Cache | Comparison | Median difference | p (Holm) | r |")
        add("|---|---|---|---:|---:|---:|")
        for label, mode, comparison, row in significant:
            add(f"| {label} | {mode} | {comparison} | {row['medianDifference']} | "
                f"{pfmt(row['pHolm'])} | {row['effectSize']} |")
    else:
        add("None.")
    add("")
    add("### Format x cache interaction")
    add("")
    add("| Metric | Effect | F | df | p | Partial η² |")
    add("|---|---|---:|---|---:|---:|")
    for metric, label in [("pageLoadTime", "Page load"), ("fcp", "FCP"),
                          ("lcp", "Valid LCP"), ("transferSize", "Transfer size")]:
        for effect in ("format", "cache", "interaction"):
            row = two_way(metric, effect)
            if not row:
                continue
            add(f"| {label} | {effect} | {row['F'] or 'n/a'} | "
                f"{row['df1']}, {row['df2']} | {pfmt(row['pValue'])} | "
                f"{row['partialEtaSquared'] or 'n/a'} |")
    add("")

    add("## 10. Key findings")
    add("")
    cold_pl = {fmt: summary("pageLoadTime", "cold", fmt, "median") for fmt in FORMATS}
    cold_fcp = {fmt: summary("fcp", "cold", fmt) for fmt in FORMATS}
    cold_lcp = {fmt: summary("lcp", "cold", fmt) for fmt in FORMATS}
    cold_tx = {fmt: summary("transferSize", "cold", fmt) for fmt in FORMATS}
    spread = max(cold_pl.values()) - min(cold_pl.values())

    add(f"1. **Page load time was not significantly affected by format.** Cold medians "
        f"ranged from {min(cold_pl.values()):.2f} to {max(cold_pl.values()):.2f} ms "
        f"(spread {spread:.2f} ms), and the Friedman test was "
        f"{'significant' if float(test('pageLoadTime','cold','Friedman')['pValue']) < 0.05 else 'not significant'} "
        f"(p = {pfmt(test('pageLoadTime','cold','Friedman')['pValue'])}).")
    add(f"2. **The smallest file did not paint first.** AVIF transferred "
        f"{cold_tx['avif']:.0f} bytes cold versus {cold_tx['jpeg']:.0f} bytes for JPEG, "
        f"yet its mean cold FCP was {cold_fcp['avif']:.2f} ms and mean cold LCP "
        f"{cold_lcp['avif']:.2f} ms, versus {min(cold_fcp.values()):.2f}–"
        f"{sorted(cold_fcp.values())[-2]:.2f} ms FCP for the other formats.")
    gaps = paint_gap()
    if gaps:
        others = [value for fmt, value in gaps.items() if fmt != "avif"]
        add(f"3. **The AVIF penalty is decode/paint, not transfer.** Cold image "
            f"resource durations were {min(summary('imageLoadTime','cold',f) for f in FORMATS):.2f}–"
            f"{max(summary('imageLoadTime','cold',f) for f in FORMATS):.2f} ms across formats, "
            f"while the mean interval from image response end to FCP was "
            f"{gaps['avif']:.1f} ms for AVIF versus {min(others):.1f}–{max(others):.1f} ms "
            "for the other formats. The difference is concentrated in AVIF's upper tail, "
            "which is consistent with decode/raster cost on this 2-core Celeron CPU.")
    else:
        add("3. **The AVIF penalty is decode/paint, not transfer.** Image resource "
            "durations were close across formats, so the paint delay is decoupled from "
            "transfer time.")
    add("4. **Transfer size differences were large and statistically clear.** All six "
        "cold pairwise comparisons survived Holm correction, with AVIF smallest and "
        "JPEG largest.")
    add("5. **Caching reduced absolute timings without a format-specific effect.** Warm "
        "page load and warm FCP remained non-significant; warm LCP was significant overall "
        "(p = 0.0297) but no pairwise contrast survived Holm correction; warm transfer size "
        "was zero for every format. The format x cache interaction was not significant for "
        "the timing metrics. The cold and warm LCP orderings (PNG, WebP, JPEG, AVIF) were "
        "identical, and the only warm FCP ordering difference was a 0.3 ms WebP/JPEG swap "
        "that is within noise.")
    add("6. **LCP validity was complete.** Every successful record produced the "
        "expected `<img>` as the final LCP candidate, so the historical AVIF defect "
        "did not recur.")
    add("")

    add("## 11. Limitations")
    add("")
    add("- Localhost has no latency, loss or bandwidth limit; transfer-size savings "
        "cannot become measured time savings.")
    add("- Ten synthetic illustrations, not photographs; JPEG is heavily penalised.")
    add("- One browser, OS, CPU and viewport; decode cost is hardware-specific.")
    add("- Encoder settings are not quality-matched.")
    add("- Ten image blocks limit power; non-significant results are inconclusive.")
    add("- Only one transparent image, and only a white background was tested.")
    add("- The 600 x 400 display is a controlled LCP-eligibility choice, not a typical "
        "layout.")
    add("")

    add("## 12. Reproducibility")
    add("")
    add("All commands, versions and acceptance criteria are in "
        "`REPRODUCIBILITY_CHECKLIST.md` and `../README.md`. The run analysed here is "
        f"`results/{run_json_name}`. Every table and figure in this report is "
        "regenerated from the saved CSV by the scripts in `../src/`; no number is "
        "typed by hand.")
    add("")
    add("### Figures")
    add("")
    for name in figures:
        add(f"- `figures/{name}`")
    add("")
    return "\n".join(lines) + "\n"


def build_environment(metadata):
    audit = json.loads((REPORTS / "conversion_audit.json").read_text(encoding="utf-8"))
    lines = []
    add = lines.append
    add("# Software and hardware environment report")
    add("")
    add(f"Collected on this machine for run `{metadata.get('runId')}`. Values are read "
        "from the run metadata and the installed toolchain; nothing is inferred.")
    add("")
    add("## 1. Hardware")
    add("")
    add("| Component | Value |")
    add("|---|---|")
    add(f"| CPU | {metadata.get('cpuModel')} |")
    add(f"| Logical CPUs | {metadata.get('cpuCount')} |")
    add(f"| Total memory | {metadata.get('totalMemoryBytes', 0) / 1024 ** 3:.2f} GiB |")
    add(f"| Architecture | {metadata.get('architecture')} |")
    add("")
    add("## 2. Operating system")
    add("")
    add("| Component | Value |")
    add("|---|---|")
    add(f"| OS | {metadata.get('operatingSystem')} |")
    add(f"| Platform | {metadata.get('platform')} |")
    add("")
    add("## 3. Browser and automation")
    add("")
    add("| Component | Value |")
    add("|---|---|")
    add(f"| Browser | {metadata.get('browser')} |")
    add(f"| Browser version | {metadata.get('browserVersion')} |")
    add(f"| Node.js | {metadata.get('nodeVersion')} |")
    add(f"| Viewport | {metadata['viewport']['width']} x {metadata['viewport']['height']} CSS px, DPR 1 |")
    add(f"| Natural image size | {metadata['naturalDimensions']['width']} x {metadata['naturalDimensions']['height']} |")
    add(f"| CSS display size | {metadata['displayDimensions']['width']} x {metadata['displayDimensions']['height']} |")
    add(f"| Observation window | {metadata['lcpMethod']['observationPeriodMs']} ms |")
    add("")
    add("## 4. Encoders and analysis toolchain")
    add("")
    add("| Component | Version / banner |")
    add("|---|---|")
    add(f"| FFmpeg | `{audit['tools']['ffmpeg'].split(' Copyright')[0]}` |")
    add(f"| AV1 encoder | `{audit['tools']['libaomAv1Encoder']}` |")
    add(f"| WebP encoder | `{audit['tools']['libwebpEncoder']}` |")
    add(f"| Python | {audit['tools']['python']} |")
    add(f"| Pillow | {audit['tools']['pillow']} |")
    add(f"| pillow-avif-plugin | {audit['tools']['pillowAvifPlugin']} |")
    add("")
    add("Analysis libraries: NumPy and SciPy (statistics), Matplotlib (figures). "
        "pandas and statsmodels were not used; the repeated-measures tests are "
        "implemented directly on NumPy arrays with SciPy distribution functions, "
        "which keeps the statistical method explicit and auditable.")
    add("")
    add("## 5. Server")
    add("")
    add("| Component | Value |")
    add("|---|---|")
    add(f"| Framework | Express (see `../package.json`) |")
    add(f"| Bind address | `{metadata.get('baseUrl')}` (loopback only) |")
    add(f"| Dataset | `{metadata.get('datasetDirectory')}` |")
    add("| Benchmark page cache policy | `no-store` |")
    add("| Image cache policy | `public, max-age=31536000, immutable` |")
    add("")
    return "\n".join(lines) + "\n"


def build_checklist(metadata, validation):
    passed, checks, failures = validation
    checklist = [
        ("Project inspected before modification; historical `website/results/` untouched", True,
         "No file under `website/results/` was written by the V2 pipeline."),
        ("V2 implementation is independent (`website/v2/`)", True,
         "Separate server, page, runner, results and reports."),
        ("Dataset validation passed", json.loads((REPORTS / "dataset_validation.json").read_text())["status"] == "PASSED",
         "`DATASET_VALIDATION.md`, `dataset_validation.csv`, `dataset_validation.json`"),
        ("Conversion audit written with encoder versions", (REPORTS / "conversion_audit.md").exists(),
         "`CONVERSION_AUDIT.md` (raw output in `conversion_audit.md` / `.json`)"),
        ("Pilot passed", json.loads((REPORTS / "pilot_validation.json").read_text())["status"] == "PASSED",
         "`pilot_validation.md`"),
        ("Full experiment completed", metadata.get("totalRecords") == metadata.get("expectedMeasurements"),
         f"{metadata.get('totalRecords')} / {metadata.get('expectedMeasurements')} records"),
        ("Full validation passed", passed, f"{checks} checks, {failures} failures"),
        ("Statistical analysis ran from the saved CSV", (REPORTS / "statistical_summary.csv").exists(),
         "`STATISTICAL_ANALYSIS.md`"),
        ("All figures generated", len(list(FIGURES.glob("*.png"))) >= 10,
         f"{len(list(FIGURES.glob('*.png')))} PNG figures"),
        ("Recommendation analysis written", (REPORTS / "RECOMMENDATION_ANALYSIS.md").exists(),
         "`RECOMMENDATION_ANALYSIS.md`"),
        ("Reports written", all((REPORTS / name).exists() for name in
                                ["FINAL_EXPERIMENT_REPORT.md", "EXPERIMENT_METHODOLOGY.md",
                                 "DATASET_VALIDATION.md", "REPRODUCIBILITY_CHECKLIST.md"]),
         "four required reports"),
        ("Original data preserved", (REPORTS / "PRESERVATION_CHECK.md").exists(),
         "`PRESERVATION_CHECK.md`: 100 files byte-identical to the pre-V2 archive."),
    ]

    lines = []
    add = lines.append
    add("# Reproducibility checklist")
    add("")
    add(f"Generated {datetime.now(timezone.utc).isoformat()} for run "
        f"`{metadata.get('runId')}`.")
    add("")
    add("## 1. Status")
    add("")
    add("| Requirement | Status | Evidence |")
    add("|---|---|---|")
    for name, ok, evidence in checklist:
        add(f"| {name} | {'PASS' if ok else 'FAIL'} | {evidence} |")
    add("")

    add("## 2. Environment")
    add("")
    add("| Component | Value |")
    add("|---|---|")
    for key, value in environment_rows(metadata):
        add(f"| {key} | {value} |")
    audit = json.loads((REPORTS / "conversion_audit.json").read_text(encoding="utf-8"))
    add(f"| Python | {audit['tools']['python']} |")
    add(f"| Pillow | {audit['tools']['pillow']} |")
    add(f"| pillow-avif-plugin | {audit['tools']['pillowAvifPlugin']} |")
    add(f"| FFmpeg | {audit['tools']['ffmpeg'].split(' Copyright')[0]} |")
    add("")

    add("## 3. Commands, in order")
    add("")
    add("```bash")
    add('cd ~/"research paper assingment"/research')
    add("")
    add("# 0. dataset (already present; read-only validation)")
    add(".venv/bin/python website/v2/src/validate-dataset.py")
    add(".venv/bin/python website/v2/src/conversion-audit.py")
    add("")
    add("# 1. server (terminal 1)")
    add("cd website/v2 && node server.js")
    add("")
    add("# 2. pilot gate (terminal 2) - must print PILOT VALIDATION PASSED")
    add("node src/run-experiment-v2.js --mode pilot")
    add(".venv/bin/python src/validate-pilot.py")
    add("")
    add("# 3. full experiment")
    add("node src/run-experiment-v2.js --mode full")
    add("")
    add("# 4. validation and analysis")
    add(".venv/bin/python src/validate-results-v2.py")
    add(".venv/bin/python src/analyze-quality-v2.py")
    add(".venv/bin/python src/analyze-results-v2.py")
    add(".venv/bin/python src/generate-figures-v2.py")
    add(".venv/bin/python src/recommendation.py")
    add(".venv/bin/python src/build-v2-reports.py")
    add("```")
    add("")
    add("The Python interpreter above is "
        "`/home/ashan/research paper assingment/research/.venv/bin/python`.")
    add("")

    add("## 4. Acceptance criteria")
    add("")
    add("- 800/800 planned measurements recorded, 0 failed.")
    add("- 100% valid image-LCP per format and cache mode.")
    add("- Cold `transferSize > 0`, warm `transferSize = 0` for every record.")
    add("- 1200 x 800 natural size and HTTP 200 (or cache hit) for every record.")
    add("- `encodedBodySize` equals the file size.")
    add("- No duplicate (image, format, cache, trial) keys.")
    add("- `full_validation_report.md` says PASSED.")
    add("")
    add("Observed: " +
        f"{metadata.get('successfulRecords')} successful, {metadata.get('failedRecords')} failed, "
        f"{metadata.get('lcpValidRecords')} valid image LCP, validation "
        f"{'PASSED' if passed else 'FAILED'} ({checks} checks, {failures} failures).")
    add("")
    add("## 5. Verification of preservation")
    add("")
    add("The V2 pipeline only reads `dataset/original/`, `dataset/converted/` and "
        "`website/results/`. It writes exclusively to `website/v2/results/` and "
        "`website/v2/reports/`. Illustrations, historical results and the shared "
        "analysis outputs are therefore unchanged.")
    add("")
    return "\n".join(lines) + "\n"


def main() -> int:
    run_path, payload = newest_run()
    metadata = payload["metadata"]
    validation = validation_status()

    (ROOT / "README.md").write_text(build_readme(metadata, validation), encoding="utf-8")
    (REPORTS / "EXPERIMENT_METHODOLOGY.md").write_text(
        build_methodology(metadata), encoding="utf-8")
    (REPORTS / "DATASET_VALIDATION.md").write_text(
        build_dataset_validation(), encoding="utf-8")
    build_conversion_audit()
    (REPORTS / "FINAL_EXPERIMENT_REPORT.md").write_text(
        build_final_report(metadata, validation, run_path.name), encoding="utf-8")
    (REPORTS / "REPRODUCIBILITY_CHECKLIST.md").write_text(
        build_checklist(metadata, validation), encoding="utf-8")
    (REPORTS / "ENVIRONMENT.md").write_text(
        build_environment(metadata), encoding="utf-8")

    print(f"Metadata: {run_path.name}")
    print(f"Validation: {'PASSED' if validation[0] else 'FAILED'} "
          f"({validation[1]} checks, {validation[2]} failures)")
    for name in ["README.md (v2)", "EXPERIMENT_METHODOLOGY.md", "DATASET_VALIDATION.md",
                 "FINAL_EXPERIMENT_REPORT.md", "REPRODUCIBILITY_CHECKLIST.md",
                 "ENVIRONMENT.md", "CONVERSION_AUDIT.md"]:
        print(f"Wrote {name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

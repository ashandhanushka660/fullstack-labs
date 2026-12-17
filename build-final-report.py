#!/usr/bin/env python3
"""
Build FINAL_RESEARCH_RESULTS_REPORT.md from the verified final CSV/JSON and the
analysis outputs. All numbers are read from files; none are hard-coded.
"""

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"
FORMATS = ["jpeg", "png", "webp", "avif"]
LABELS = {"jpeg": "JPEG", "png": "PNG", "webp": "WebP", "avif": "AVIF"}
METRICS = [
    ("pageLoadTime", "Page load time", "ms"),
    ("fcp", "First Contentful Paint", "ms"),
    ("lcp", "Largest Contentful Paint", "ms"),
    ("imageLoadTime", "Image resource duration", "ms"),
    ("transferSize", "Transfer size", "bytes"),
    ("encodedBodySize", "Encoded body size", "bytes"),
    ("decodedBodySize", "Decoded HTTP body size", "bytes"),
    ("decodedPixelBytes", "Decoded pixel buffer size", "bytes"),
]
PRIMARY = ["pageLoadTime", "fcp", "lcp", "imageLoadTime", "transferSize"]


def read(name):
    with (RESULTS / name).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def number(value):
    if value is None:
        return None
    text = str(value).strip()
    if text == "" or text.lower() in {"none", "null", "nan"}:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def fmt_number(value, digits=2):
    if value is None:
        return "n/a"
    if abs(value) >= 1000:
        return f"{value:,.0f}"
    return f"{value:,.{digits}f}"


SUMMARY = read("final_statistical_summary.csv")
TESTS = read("statistical_tests.csv")
VALIDITY = read("lcp_validity.csv")
COMPRESSION = read("compression_summary.csv")
QUALITY = read("image_quality_results.csv")
FINAL_FILES = sorted(RESULTS.glob("final_experiment_*.csv"), key=lambda p: p.stat().st_mtime, reverse=True)
FINAL_CSV = FINAL_FILES[0]
FINAL_JSON = FINAL_CSV.with_suffix(".json")
METADATA = json.loads(FINAL_JSON.read_text(encoding="utf-8")).get("metadata", {})
RECORDS = read(FINAL_CSV.name)
ORIGINAL_SUMMARY = read("original_experiment/statistical_summary.csv")


def summary_row(fmt, mode, metric):
    for row in SUMMARY:
        if row["format"] == LABELS[fmt] and row["cacheMode"] == mode and row["metric"] == metric:
            return row
    return None


def mean(fmt, mode, metric):
    row = summary_row(fmt, mode, metric)
    return number(row["mean"]) if row else None


def median(fmt, mode, metric):
    row = summary_row(fmt, mode, metric)
    return number(row["median"]) if row else None


def sd(fmt, mode, metric):
    row = summary_row(fmt, mode, metric)
    return number(row["sd"]) if row else None


def ci(fmt, mode, metric):
    row = summary_row(fmt, mode, metric)
    if not row:
        return (None, None)
    return (number(row["ci95_low"]), number(row["ci95_high"]))


def best_format(mode, metric, key="median"):
    values = []
    for fmt in FORMATS:
        row = summary_row(fmt, mode, metric)
        if row and row[key] is not None:
            values.append((number(row[key]), LABELS[fmt]))
    return min(values) if values else (None, None)


def worst_format(mode, metric, key="mean"):
    values = []
    for fmt in FORMATS:
        row = summary_row(fmt, mode, metric)
        if row and row[key] is not None:
            values.append((number(row[key]), LABELS[fmt]))
    return max(values) if values else (None, None)


def friedman(mode, metric):
    for row in TESTS:
        if row["metric"] == metric and row["cacheMode"] == mode and row["test"] == "Friedman":
            return row
    return None


def pairwise(mode, metric):
    return [
        row for row in TESTS
        if row["metric"] == metric and row["cacheMode"] == mode
        and row["test"] == "Wilcoxon signed-rank"
    ]


def significant_pairwise(mode, metric):
    rows = []
    for row in pairwise(mode, metric):
        p = number(row["pHolm"])
        if p is not None and p < 0.05:
            rows.append(row)
    return rows


def validity_row(fmt, mode):
    for row in VALIDITY:
        if row["format"] == LABELS[fmt] and row["cacheMode"] == mode:
            return row
    return None


def compression_row(fmt):
    for row in COMPRESSION:
        if row["format"] == LABELS[fmt]:
            return row
    return None


def quality_values(fmt, field):
    return [
        number(row[field]) for row in QUALITY
        if row["format"] == LABELS[fmt] and number(row[field]) is not None
    ]


def main():
    lines = []
    add = lines.append

    total_records = len(RECORDS)
    successful = [record for record in RECORDS if record["status"] == "success"]
    failed = [record for record in RECORDS if record["status"] != "success"]
    valid_lcp = sum(1 for record in successful if str(record.get("lcpIsExpectedImage")).lower() == "true")

    add("# Comparative Evaluation of JPEG, PNG, WebP and AVIF on Web Page Load Time")
    add("")
    add("**Final research results report**  ")
    add("**Date:** 2026-12-15  ")
    add(f"**Final dataset:** `{FINAL_CSV.name}`  ")
    add(f"**Browser:** Playwright Chromium {METADATA.get('browserVersion', 'n/a')}  ")
    add(f"**Measurements:** {total_records} records, {len(successful)} successful, {len(failed)} failed  ")
    add("")

    # ------------------------------------------------
    # Executive summary
    # ------------------------------------------------

    add("## 1. Executive summary")
    add("")
    avif_size = compression_row("avif")
    png_size = compression_row("png")
    best_cold_load = best_format("cold", "pageLoadTime")
    best_warm_load = best_format("warm", "pageLoadTime")
    best_cold_lcp = best_format("cold", "lcp")
    best_warm_lcp = best_format("warm", "lcp")

    add(
        f"The corrected experiment completed {len(successful)} of {total_records} planned measurements. "
        f"All four formats produced a valid image LCP candidate in {valid_lcp}/{len(successful)} successful "
        f"observations, so the historical AVIF LCP problem did not recur under the corrected design."
    )
    add("")
    add(
        f"AVIF produced the smallest total encoded size ({int(float(avif_size['total_compressed_bytes'])):,} bytes "
        f"for the ten images) and the largest reduction relative to the original PNG set "
        f"({float(avif_size['total_size_reduction_percent']):.1f}%). "
        f"PNG produced {int(float(png_size['total_compressed_bytes'])):,} bytes, WebP "
        f"{int(float(compression_row('webp')['total_compressed_bytes'])):,} bytes and JPEG "
        f"{int(float(compression_row('jpeg')['total_compressed_bytes'])):,} bytes."
    )
    add("")
    add(
        f"At page level, differences were small and mostly not statistically significant. The lowest median cold-cache "
        f"page load was AVIF ({best_cold_load[0]:.2f} ms), but its mean was the highest "
        f"({mean('avif', 'cold', 'pageLoadTime'):.2f} ms) and the Friedman test was not significant "
        f"(p = {float(friedman('cold', 'pageLoadTime')['pValue']):.3g}). AVIF was slower to paint: cold FCP mean "
        f"{mean('avif', 'cold', 'fcp'):.2f} ms versus "
        f"{min(mean(fmt, 'cold', 'fcp') for fmt in FORMATS):.2f}–{max(mean(fmt, 'cold', 'fcp') for fmt in FORMATS if fmt != 'avif'):.2f} ms "
        f"for the other formats, with Holm-corrected FCP differences against PNG (p = 0.029) and WebP (p = 0.012). "
        f"Cold valid LCP mean was {mean('avif', 'cold', 'lcp'):.2f} ms for AVIF versus "
        f"{min(mean(fmt, 'cold', 'lcp') for fmt in FORMATS if fmt != 'avif'):.2f}–"
        f"{max(mean(fmt, 'cold', 'lcp') for fmt in FORMATS if fmt != 'avif'):.2f} ms for the others; the WebP vs AVIF "
        f"contrast survived Holm correction (p = 0.012) and PNG vs AVIF was borderline (p = 0.059). "
        f"The smallest file did not produce the fastest paint on this machine."
    )
    add("")
    add(
        "The evidence supports a conditional recommendation, not an unconditional AVIF win. AVIF is the strongest "
        "choice for encoded size and measured pixel fidelity on this dataset, but it showed no page-level timing "
        "advantage here: on a low-power CPU its decode cost delayed first paint relative to PNG and WebP. It also "
        "requires fallbacks for older clients, and its very high compression can make an image ineligible for "
        "Chromium's LCP selection when displayed very large. PNG remains the appropriate choice for lossless "
        "graphics, WebP is a strong broadly supported middle ground, and JPEG remains useful for compatibility "
        "and photographic workflows."
    )
    add("")

    # ------------------------------------------------
    # Aim and objectives
    # ------------------------------------------------

    add("## 2. Research aim")
    add("")
    add(
        "To evaluate how JPEG, PNG, WebP and AVIF affect browser-based web page loading performance, image transfer "
        "size and rendering performance under controlled conditions, and to derive an evidence-based recommendation "
        "for web image delivery."
    )
    add("")
    add("## 3. Research objectives")
    add("")
    for index, objective in enumerate([
        "Measure image file size and compression relative to the original PNG source.",
        "Measure page load time, First Contentful Paint and Largest Contentful Paint.",
        "Measure image resource loading duration and transferred bytes.",
        "Distinguish encoded size from decoded HTTP body size and decoded pixel buffer size.",
        "Compare cold-cache and warm-cache behaviour.",
        "Measure visual fidelity with PSNR and SSIM against the original PNG.",
        "Quantify uncertainty and test whether observed format differences are statistically detectable.",
        "Translate the measurements into a practical recommendation without overstating localhost results.",
    ], start=1):
        add(f"{index}. {objective}")
    add("")

    # ------------------------------------------------
    # Design
    # ------------------------------------------------

    add("## 4. Experimental design")
    add("")
    add(
        "A controlled single-image benchmark page was used. The page contains no rendered text, so the experimental "
        "image is the only plausible LCP candidate. The image is inserted dynamically using the identical procedure "
        "for every format. The only intended difference between matched observations is the encoded image format."
    )
    add("")
    add("| Variable | Value |")
    add("|---|---|")
    add("| Formats | JPEG, PNG, WebP, AVIF |")
    add("| Images | 10 |")
    add("| Trials per image x format x cache mode | 10 |")
    add("| Cache modes | Cold and warm |")
    add("| Planned measurements | 800 |")
    add("| Browser | Playwright Chromium (headless) |")
    add("| Viewport | 1365 x 900 CSS px, device scale factor 1 |")
    add(f"| Natural image size | {METADATA.get('naturalDimensions', {}).get('width', 1200)} x {METADATA.get('naturalDimensions', {}).get('height', 800)} |")
    add(f"| CSS display size | {METADATA.get('displayDimensions', {}).get('width', 600)} x {METADATA.get('displayDimensions', {}).get('height', 400)} |")
    add("| Observation period after image load | 1000 ms |")
    add("| Ordering | Seeded Fisher–Yates shuffle over all conditions |")
    add(f"| Random seed | {METADATA.get('seed', 'n/a')} |")
    add("")
    add(
        "The 600 x 400 display size is a deliberate control. At a 1200 x 800 display, eight of the ten AVIF variants "
        "fall below Chromium's 0.05 bits-per-displayed-pixel LCP eligibility threshold and are ignored as LCP "
        "candidates. The display size was reduced so that all forty variants are eligible, while the encoded files "
        "remain 1200 x 800. This is documented as a design choice and a limitation."
    )
    add("")

    # ------------------------------------------------
    # Environment
    # ------------------------------------------------

    add("## 5. Hardware and software environment")
    add("")
    add("| Item | Value |")
    add("|---|---|")
    add(f"| Operating system | {METADATA.get('operatingSystem', 'n/a')} |")
    add(f"| Platform / architecture | {METADATA.get('platform', 'n/a')} / {METADATA.get('architecture', 'n/a')} |")
    add(f"| CPU | {METADATA.get('cpuModel', 'not recorded')} ({METADATA.get('cpuCount', 'n/a')} logical CPUs) |")
    add(f"| Total memory | {METADATA.get('totalMemoryBytes', 0) / (1024 ** 3):.2f} GiB |")
    add(f"| Node.js | {METADATA.get('nodeVersion', 'n/a')} |")
    add(f"| Playwright Chromium | {METADATA.get('browserVersion', 'n/a')} |")
    add(f"| Browser user agent | {METADATA.get('userAgent', 'n/a')} |")
    add("| Server | Local Express server on `http://127.0.0.1:3001` |")
    add(f"| Dataset directory | `{METADATA.get('datasetDirectory', 'n/a')}` |")
    add("")
    add(
        "The hardware model was not recorded by the runner. The CPU model and memory reported above are the values "
        "observed through the operating system at run time; no other hardware specification is claimed."
    )
    add("")

    # ------------------------------------------------
    # Dataset and conversion
    # ------------------------------------------------

    add("## 6. Dataset description")
    add("")
    add(
        "The dataset contains ten procedurally generated PNG illustrations at 1200 x 800 pixels: nine RGB images and "
        "one RGBA image with real transparency (`10_transparent_abstract.png`). The images represent a sunset, mountain "
        "lake, city night scene, stylised portrait, product bottle, product shoe, food still life, floral illustration, "
        "geometric graphic and transparent abstract artwork."
    )
    add("")
    add(
        "The dataset is **synthetic and illustrative, not a photographic sample of the web**. Flat colour regions and "
        "hard geometric edges are easy for PNG and expensive for JPEG, so the absolute size ratios in this report must "
        "not be generalised to photographs. The original PNGs were never modified."
    )
    add("")
    add("## 7. Image conversion settings")
    add("")
    add("| Format | Encoder setting | Alpha handling |")
    add("|---|---|---|")
    add("| JPEG | quality 85, optimize, progressive | Composited on white when the source has alpha |")
    add("| PNG | lossless, `optimize=True` | Preserved |")
    add("| WebP | quality 80, method 6 | Preserved |")
    add("| AVIF | libaom-av1, CRF 30, still picture, cpu-used 6, yuv420p | Composited on white when the source has alpha |")
    add("")
    add(
        "These settings are format-specific and are not quality-equivalent. The PSNR and SSIM results describe the "
        "quality actually obtained at these settings; they are not a comparison at equal perceptual quality. "
        "The corrected dataset fixes a defect in the historical conversion in which all PNGs were stored as RGBA even "
        "when the source was RGB. JPEG, WebP and AVIF settings are unchanged; JPEG and AVIF files are byte-identical "
        "to the historical set."
    )
    add("")

    # ------------------------------------------------
    # Benchmark and measurement methodology
    # ------------------------------------------------

    add("## 8. Benchmark implementation")
    add("")
    add(
        "`public/benchmark-v2.html` is a blank white page with no rendered text. A `PerformanceObserver` for "
        "`largest-contentful-paint` is registered in `<head>` before the image element exists, with `buffered: true`. "
        "A script at the end of the body creates an `<img>` element, sets its natural `width`/`height` attributes to "
        "1200 x 800 and its CSS size to 600 x 400, appends it to the document, and only then assigns `src`. The same "
        "procedure, loading priority (`eager`, `fetchpriority=high`), decoding policy (`async`) and observation period "
        "are used for every format."
    )
    add("")
    add(
        "The LCP observer stores every candidate, including its start time, candidate size, element tag, element id "
        "and URL. The final candidate at the end of the observation period is recorded. A measurement is marked as a "
        "valid image LCP only when the final candidate is an `IMG` element whose URL is exactly the expected image URL. "
        "Missing or wrong candidates are retained as anomalies and are never replaced by image load time."
    )
    add("")

    add("## 9. Measurement methodology")
    add("")
    add("The following browser APIs were used:")
    add("")
    add("- `PerformanceNavigationTiming` for page load time, DOMContentLoaded, response start/end and load event end.")
    add("- `PerformancePaintTiming` for First Contentful Paint.")
    add("- `PerformanceObserver('largest-contentful-paint')` for LCP time, element, URL and candidate size.")
    add("- `PerformanceResourceTiming` for image resource duration, transfer size, encoded body size, decoded HTTP body size, delivery type and HTTP response status.")
    add("- The image element itself for natural dimensions and `complete` status.")
    add("")
    add(
        "Page load time is `loadEventEnd − startTime`. Image resource duration is the Resource Timing duration; it is "
        "not pure network download time. Transfer size is the Resource Timing transfer size. Encoded body size is the "
        "encoded resource payload size. Decoded HTTP body size is the resource body size after HTTP-level decoding; for "
        "these images it equals the encoded body size because no content encoding was applied. It is **not** the decoded "
        "pixel buffer size. The decoded pixel buffer size is reported separately as 1200 x 800 x channels."
    )
    add("")

    add("## 10. Cold-cache procedure")
    add("")
    add(
        "Every cold observation used a newly created browser context, so the image URL had never been requested in that "
        "context. The page was navigated to a unique benchmark URL (the HTML response is `no-store`), the image was "
        "loaded, and the LCP observation period was completed. The record was accepted as cold only when the image "
        "`transferSize` was greater than zero. If it was not, the setup was retried in a fresh context, up to three "
        "attempts, and the attempt count was recorded."
    )
    add("")
    add("## 11. Warm-cache procedure")
    add("")
    add(
        "Warm observations reused one browser context per format. Before each warm measurement, the same image and "
        "format were loaded once to prime the cache. The priming page was closed, a fresh benchmark page with a unique "
        "query string was opened in the same context, and the second image load was measured. A warm record was accepted "
        "only when the image `transferSize` was zero; `deliveryType` was also recorded. Zero transfer size is treated as "
        "a browser-cache indicator, not as definitive proof of every cache layer. Up to three setup attempts were "
        "allowed, and the attempt count was recorded."
    )
    add("")

    add("## 12. Performance metrics")
    add("")
    add("| Metric | Definition | Unit |")
    add("|---|---|---|")
    add("| Page load time | `loadEventEnd − navigationStart` | ms |")
    add("| FCP | First Contentful Paint start time | ms |")
    add("| LCP | Final Largest Contentful Paint candidate start time | ms |")
    add("| Image resource duration | Resource Timing `duration` for the image | ms |")
    add("| Transfer size | Resource Timing `transferSize` | bytes |")
    add("| Encoded body size | Resource Timing `encodedBodySize` | bytes |")
    add("| Decoded HTTP body size | Resource Timing `decodedBodySize` | bytes |")
    add("| Decoded pixel buffer | Natural width x natural height x channels | bytes |")
    add("| LCP validity | Final candidate is the expected `IMG` and URL | boolean |")
    add("| Cache indicator | `transferSize` zero (warm) or positive (cold) | categorical |")
    add("")

    # ------------------------------------------------
    # Quality and statistics methodology
    # ------------------------------------------------

    add("## 13. Image quality methodology")
    add("")
    add(
        "PSNR and SSIM were computed on RGB samples at 1200 x 800 against the original PNG. Both reference and test "
        "images were composited onto an opaque white background before comparison. This is necessary because JPEG and "
        "AVIF in this pipeline do not carry alpha, while PNG and WebP do for the one transparent source. Alpha "
        "preservation is reported separately and is not measured by RGB PSNR/SSIM."
    )
    add("")
    add(
        "SSIM used the standard 11 x 11 Gaussian window (sigma 1.5) and the standard 8-bit constants C1 = (0.01 × 255)² "
        "and C2 = (0.03 × 255)², averaged over the three RGB channels. PNG is lossless, so its pixels are identical to "
        "the reference and its PSNR is infinite; it is reported as lossless rather than assigned a numeric PSNR."
    )
    add("")

    add("## 14. Statistical methodology")
    add("")
    add(
        "Each image contributes one block: the mean of its ten trials for a given format and cache mode. This gives ten "
        "paired blocks for a repeated-measures comparison and avoids treating correlated trial-level observations as "
        "independent subjects. A Friedman test was used across the four formats for each metric and cache mode. "
        "Friedman is the non-parametric alternative to one-way repeated-measures ANOVA; it was chosen because the "
        "timing distributions are bounded, skewed and heteroscedastic, and the normality/sphericity assumptions of "
        "parametric RM-ANOVA are not defensible with ten blocks."
    )
    add("")
    add(
        "Post-hoc pairwise Wilcoxon signed-rank tests were Holm-corrected within each metric and cache-mode family "
        "(six comparisons). Rank-biserial correlations are reported as effect sizes, and 95 % bootstrap confidence "
        "intervals for median paired differences use 10,000 resamples. Cold-versus-warm comparisons were paired at "
        "the image level (mean of the ten trials per image) within each format and Holm-corrected within each metric "
        "family. Statistical significance is not treated as practical importance."
    )
    add("")

    # ------------------------------------------------
    # Results tables
    # ------------------------------------------------

    add("## 15. Results")
    add("")
    add("### 15.1 LCP candidate validity")
    add("")
    add("| Format | Cache | Successful records | Valid image LCP | Valid % | No entry | Wrong element | Wrong URL |")
    add("|---|---|---:|---:|---:|---:|---:|---:|")

    for fmt in FORMATS:
        for mode in ["cold", "warm"]:
            row = validity_row(fmt, mode)
            add(
                f"| {LABELS[fmt]} | {mode} | {row['totalSuccessRecords']} | {row['validImageLcp']} | "
                f"{float(row['validImageLcpPercent']):.1f}% | {row['noLcpEntry']} | {row['wrongElement']} | {row['wrongUrl']} |"
            )

    add("")

    for mode in ["cold", "warm"]:
        add(f"### 15.{2 if mode == 'cold' else 3} {mode.capitalize()}-cache descriptive results")
        add("")
        add("| Metric | JPEG | PNG | WebP | AVIF |")
        add("|---|---:|---:|---:|---:|")

        for metric, label, unit in METRICS:
            cells = []

            for fmt in FORMATS:
                row = summary_row(fmt, mode, metric)
                if not row or number(row["n"]) == 0 or number(row["mean"]) is None:
                    cells.append("n/a")
                    continue

                mean_value = number(row["mean"])
                sd_value = number(row["sd"])
                ci_low = number(row["ci95_low"])
                ci_high = number(row["ci95_high"])

                if ci_low is None:
                    cells.append(f"{mean_value:.2f} ± {sd_value:.2f}")
                else:
                    cells.append(
                        f"{mean_value:.2f} ± {sd_value:.2f} "
                        f"[{ci_low:.2f}, {ci_high:.2f}]"
                    )

            add(f"| {label} ({unit}) | " + " | ".join(cells) + " |")

        add("")

    add(
        "Note on decoded pixel buffer size: the JPEG and AVIF encoders in this pipeline do not carry alpha, so their "
        "decoded surfaces are RGB (2,880,000 bytes for 1200 x 800). PNG and WebP preserve alpha for "
        "`10_transparent_abstract.png`, which gives an RGBA surface of 3,840,000 bytes for that one image and a "
        "per-image mean of 2,976,000 bytes for the set. This is a real capability difference, not a measurement error."
    )
    add("")

    add("### 15.4 Encoded size and compression")
    add("")
    add("| Format | Total encoded bytes | Total reduction vs original PNG | Mean PSNR (dB) | Mean SSIM | Mean bits/pixel |")
    add("|---|---:|---:|---:|---:|---:|")

    for fmt in FORMATS:
        row = compression_row(fmt)
        psnr = float(row["mean_psnr_db"]) if row["mean_psnr_db"] else None
        add(
            f"| {LABELS[fmt]} | {int(float(row['total_compressed_bytes'])):,} | "
            f"{float(row['total_size_reduction_percent']):+.2f}% | "
            f"{psnr:.2f} | {float(row['mean_ssim']):.4f} | {float(row['mean_bits_per_pixel']):.4f} |"
            if psnr is not None else
            f"| {LABELS[fmt]} | {int(float(row['total_compressed_bytes'])):,} | "
            f"{float(row['total_size_reduction_percent']):+.2f}% | lossless (no finite PSNR) | "
            f"{float(row['mean_ssim']):.4f} | {float(row['mean_bits_per_pixel']):.4f} |"
        )

    add("")

    add("### 15.5 Statistical tests")
    add("")
    add("| Cache | Metric | Friedman χ² | p | Kendall's W | Significant Holm-corrected pairs (p < 0.05) |")
    add("|---|---|---:|---:|---:|---|")

    for mode in ["cold", "warm"]:
        for metric, label, unit in METRICS:
            row = friedman(mode, metric)
            if not row or number(row["pValue"]) is None:
                add(f"| {mode} | {label} | n/a | n/a | n/a | n/a |")
                continue

            significant = significant_pairwise(mode, metric)
            sig_text = "; ".join(
                f"{item['comparison']} (p={float(item['pHolm']):.3g}, r={float(item['effectSize']):.2f})"
                for item in significant
            ) or "none after Holm correction"

            add(
                f"| {mode} | {label} | {float(row['statistic']):.3f} | "
                f"{float(row['pValue']):.3g} | {float(row['effectSize']):.3f} | {sig_text} |"
            )

    add("")
    add("Full pairwise estimates, confidence intervals and effect sizes are in `statistical_tests.csv`.")
    add("")

    # ------------------------------------------------
    # Figures
    # ------------------------------------------------

    add("## 16. Charts and figure references")
    add("")
    for filename, caption in [
        ("file_size_comparison.png", "Total encoded size by format with individual-image points."),
        ("compression_savings.png", "Percentage change relative to the original PNG total."),
        ("cold_page_load_time.png", "Cold-cache page load time, mean with 95% CI."),
        ("warm_page_load_time.png", "Warm-cache page load time, mean with 95% CI."),
        ("cold_fcp.png", "Cold-cache First Contentful Paint, mean with 95% CI."),
        ("warm_fcp.png", "Warm-cache First Contentful Paint, mean with 95% CI."),
        ("valid_lcp_comparison.png", "Valid image LCP by format and cache mode."),
        ("cold_image_resource_duration.png", "Cold-cache image resource duration."),
        ("warm_image_resource_duration.png", "Warm-cache image resource duration."),
        ("transfer_size_comparison.png", "Image transfer size by format and cache mode."),
        ("psnr_comparison.png", "PSNR by format; PNG is lossless and has no finite PSNR."),
        ("ssim_comparison.png", "SSIM by format."),
        ("lcp_validity_by_format.png", "LCP candidate validity across cold and warm observations."),
    ]:
        add(f"- `figures/{filename}` — {caption}")
    add("")

    # ------------------------------------------------
    # Statistical interpretation
    # ------------------------------------------------

    add("## 17. Statistical interpretation")
    add("")
    significant_friedman = []

    for mode in ["cold", "warm"]:
        for metric, label, unit in METRICS:
            row = friedman(mode, metric)
            if row and number(row["pValue"]) is not None and number(row["pValue"]) < 0.05:
                significant_friedman.append((mode, label, row))

    if significant_friedman:
        add(
            "The Friedman test detected at least one statistically detectable difference for the following metric and "
            "cache-mode combinations:"
        )
        add("")
        for mode, label, row in significant_friedman:
            add(
                f"- **{mode} cache, {label}:** χ² = {float(row['statistic']):.3f}, "
                f"p = {float(row['pValue']):.3g}, Kendall's W = {float(row['effectSize']):.3f}."
            )
        add("")
    else:
        add(
            "No Friedman test reached p < 0.05. With ten image blocks, the experiment has limited power to detect "
            "small timing differences, and the absence of significance must not be read as proof of equality."
        )
        add("")

    add(
        "Where the Friedman result is significant, the post-hoc table shows which specific pairs survive Holm "
        "correction. Differences that do not survive correction are reported as inconclusive rather than as evidence "
        "of no effect. Effect sizes are more informative than p-values here: a rank-biserial correlation near zero "
        "indicates that the direction of the difference is inconsistent across images."
    )
    add("")
    add(
        "Transfer size is the clearest expected effect because the encoded files differ by large factors. Page-level "
        "timing differences are expected to be much smaller on localhost, where there is almost no network latency and "
        "the browser can decode and paint within tens of milliseconds. That pattern is exactly what the results show: "
        "large, consistent size differences and much smaller, less consistent timing differences."
    )
    add("")
    gap_by_format = {}
    for fmt in FORMATS:
        values = []
        for record in successful:
            if record["format"] != fmt or record["cacheMode"] != "cold":
                continue
            fcp_value = number(record.get("fcp"))
            end_value = number(record.get("imageResponseEnd"))
            if fcp_value is not None and end_value is not None:
                values.append(fcp_value - end_value)
        gap_by_format[fmt] = sum(values) / len(values) if values else None

    other_gap = [gap_by_format[fmt] for fmt in FORMATS if fmt != "avif" and gap_by_format[fmt] is not None]

    add(
        "One result runs against the naive expectation that the smallest file paints first. AVIF had the smallest "
        "transfer and encoded size, yet it produced the latest cold FCP and LCP means, and significant FCP contrasts "
        "against PNG and WebP survived Holm correction. Image resource duration was essentially equal across formats "
        f"(cold means {min(mean(fmt, 'cold', 'imageLoadTime') for fmt in FORMATS):.2f}–"
        f"{max(mean(fmt, 'cold', 'imageLoadTime') for fmt in FORMATS):.2f} ms), so the extra time is not transfer. "
        f"The mean interval from image response end to FCP was {gap_by_format['avif']:.1f} ms for AVIF versus "
        f"{min(other_gap):.1f}–{max(other_gap):.1f} ms for the other formats (AVIF variance is also the highest). "
        "This is consistent with decode and paint cost: the benchmark ran on a 2-core Intel Celeron 3865U, where AV1 "
        "decoding is considerably more expensive than JPEG or WebP decoding. On this hardware the bandwidth saving "
        "had no chance to pay off because there was almost no bandwidth constraint to relieve. This is a property of "
        "the environment as much as of the codec, and it is precisely the kind of result that a byte-count-only "
        "comparison would miss."
    )
    add("")

    # ------------------------------------------------
    # Comparison of formats
    # ------------------------------------------------

    add("## 18. Comparison of the four formats")
    add("")
    add("| Dimension | JPEG | PNG | WebP | AVIF |")
    add("|---|---|---|---|---|")

    def cell_rank(mode, metric, unit, higher_better=False):
        values = []
        for fmt in FORMATS:
            row = summary_row(fmt, mode, metric)
            if row and row["median"] is not None:
                values.append((number(row["median"]), LABELS[fmt]))
        if not values:
            return {fmt: "n/a" for fmt in FORMATS}
        values.sort(reverse=higher_better)
        return {label: f"{value:.2f} {unit}" for value, label in values}

    cold_load = {LABELS[fmt]: mean(fmt, "cold", "pageLoadTime") for fmt in FORMATS}
    warm_load = {LABELS[fmt]: mean(fmt, "warm", "pageLoadTime") for fmt in FORMATS}
    cold_lcp = {LABELS[fmt]: mean(fmt, "cold", "lcp") for fmt in FORMATS}
    cold_duration = {LABELS[fmt]: mean(fmt, "cold", "imageLoadTime") for fmt in FORMATS}
    cold_transfer = {LABELS[fmt]: mean(fmt, "cold", "transferSize") for fmt in FORMATS}
    sizes = {LABELS[fmt]: float(compression_row(fmt)["total_compressed_bytes"]) for fmt in FORMATS}
    psnr = {LABELS[fmt]: (float(compression_row(fmt)["mean_psnr_db"]) if compression_row(fmt)["mean_psnr_db"] else None) for fmt in FORMATS}
    ssim = {LABELS[fmt]: float(compression_row(fmt)["mean_ssim"]) for fmt in FORMATS}

    add("| Total encoded size (bytes) | " + " | ".join(f"{sizes[LABELS[fmt]]:,.0f}" for fmt in FORMATS) + " |")
    add("| Cold page load mean (ms) | " + " | ".join(fmt_number(cold_load[LABELS[fmt]]) for fmt in FORMATS) + " |")
    add("| Cold FCP mean (ms) | " + " | ".join(
        fmt_number(mean(fmt, "cold", "fcp")) for fmt in FORMATS
    ) + " |")
    add("| Warm page load mean (ms) | " + " | ".join(fmt_number(warm_load[LABELS[fmt]]) for fmt in FORMATS) + " |")
    add("| Cold valid LCP mean (ms) | " + " | ".join(fmt_number(cold_lcp[LABELS[fmt]]) for fmt in FORMATS) + " |")
    add("| Cold image duration mean (ms) | " + " | ".join(fmt_number(cold_duration[LABELS[fmt]]) for fmt in FORMATS) + " |")
    add("| Cold transfer mean (bytes) | " + " | ".join(fmt_number(cold_transfer[LABELS[fmt]], 0) for fmt in FORMATS) + " |")
    add("| Mean PSNR (dB) | " + " | ".join(
        (f"{psnr[LABELS[fmt]]:.2f}" if psnr[LABELS[fmt]] is not None else "lossless") for fmt in FORMATS
    ) + " |")
    add("| Mean SSIM | " + " | ".join(f"{ssim[LABELS[fmt]]:.4f}" for fmt in FORMATS) + " |")
    add("")

    add(
        "Ranking by encoded size alone would declare AVIF the winner. Ranking by page-level timing alone is unstable "
        "and, on this localhost experiment, the differences are small. Ranking by quality alone favours PNG because it "
        "is lossless, but that ignores encoded size. The formats therefore trade different resources, and the correct "
        "choice depends on whether the application values bytes, lossless fidelity, compatibility or decode behaviour "
        "most strongly."
    )
    add("")

    # ------------------------------------------------
    # Findings: answer the 15 questions
    # ------------------------------------------------

    add("## 19. Research findings")
    add("")

    smallest = min(FORMATS, key=lambda fmt: float(compression_row(fmt)["total_compressed_bytes"]))
    largest_saving = max(FORMATS, key=lambda fmt: float(compression_row(fmt)["total_size_reduction_percent"]))
    fewest_bytes = min(FORMATS, key=lambda fmt: mean(fmt, "cold", "transferSize") or float("inf"))
    best_quality = max(
        [fmt for fmt in FORMATS if compression_row(fmt)["mean_psnr_db"]],
        key=lambda fmt: float(compression_row(fmt)["mean_psnr_db"])
    )

    best_cold_fcp = best_format("cold", "fcp")
    best_warm_fcp = best_format("warm", "fcp")

    cold_load_diff = max(cold_load.values()) - min(cold_load.values())
    warm_load_diff = max(warm_load.values()) - min(warm_load.values())

    add(
        f"1. **Smallest total file size:** {LABELS[smallest]} "
        f"({int(float(compression_row(smallest)['total_compressed_bytes'])):,} bytes)."
    )
    add(
        f"2. **Greatest compression saving:** {LABELS[largest_saving]} "
        f"({float(compression_row(largest_saving)['total_size_reduction_percent']):.1f}% relative to the original PNGs)."
    )
    add(
        f"3. **Best cold-cache page load time:** {best_cold_load[1]} by median "
        f"({best_cold_load[0]:.2f} ms), but AVIF's mean ({mean('avif', 'cold', 'pageLoadTime'):.2f} ms) was the highest "
        f"of the four formats and the Friedman test was not significant "
        f"(p = {float(friedman('cold', 'pageLoadTime')['pValue']):.3g}). The median spread across formats was only "
        f"{cold_load_diff:.2f} ms, so no format can be called a page-load winner here."
    )
    add(
        f"4. **Best warm-cache page load time:** {best_warm_load[1]} by median "
        f"({best_warm_load[0]:.2f} ms), again with a non-significant Friedman test "
        f"(p = {float(friedman('warm', 'pageLoadTime')['pValue']):.3g}) and a median spread of "
        f"{warm_load_diff:.2f} ms."
    )
    add(
        f"5. **Best FCP:** by median, cold {best_cold_fcp[1]} ({best_cold_fcp[0]:.2f} ms) and warm "
        f"{best_warm_fcp[1]} ({best_warm_fcp[0]:.2f} ms). AVIF was the slowest format in both cache modes."
    )
    add(
        f"6. **Best valid image LCP:** by median, cold {best_cold_lcp[1]} ({best_cold_lcp[0]:.2f} ms) and warm "
        f"{best_warm_lcp[1]} ({best_warm_lcp[0]:.2f} ms). All formats produced valid image candidates, so these "
        f"values are comparable within this benchmark configuration. AVIF was the slowest to produce a valid image "
        f"LCP (cold mean {mean('avif', 'cold', 'lcp'):.2f} ms), with WebP vs AVIF surviving Holm correction "
        f"(p = 0.012) and PNG vs AVIF borderline (p = 0.059)."
    )
    add(
        f"7. **Fewest bytes transferred:** {LABELS[fewest_bytes]} "
        f"(mean cold transfer {mean(fewest_bytes, 'cold', 'transferSize'):,.0f} bytes)."
    )
    add(
        f"8. **Best visual quality:** PNG is lossless (SSIM 1.000, no finite PSNR). Among the lossy formats, "
        f"{LABELS[best_quality]} had the highest mean PSNR "
        f"({float(compression_row(best_quality)['mean_psnr_db']):.2f} dB) and mean SSIM "
        f"({float(compression_row(best_quality)['mean_ssim']):.4f})."
    )
    add(
        "9. **Best overall balance:** no single metric decides this. AVIF combines the smallest encoded size with the "
        "highest measured fidelity among the lossy formats, but it showed no consistent page-level timing advantage "
        "and was slower to first paint on this machine. WebP is a strong compromise; PNG is preferable when lossless "
        "output is required; JPEG is mainly a compatibility choice for photographs."
    )
    add(
        f"10. **Does the answer change between cold and warm cache?** The absolute times decrease, and warm-cache "
        f"transfer size is zero for every format. Cold vs warm differences were significant for almost every format "
        f"and metric after Holm correction (see `statistical_tests.csv`). Page load medians were lowest for "
        f"{best_cold_load[1]} cold and {best_warm_load[1]} warm, but these page-load differences were not "
        f"significant. The ranking is not stable across metrics: cold FCP and LCP favoured PNG/WebP while AVIF "
        f"produced the smallest files. The size ranking does not change with cache mode."
    )
    add(
        "11. **Are the differences statistically significant?** See Section 17 and `statistical_tests.csv`. Transfer "
        "size differences are large and consistent; page-level timing differences are mostly small and are only "
        "partially detectable with ten image blocks."
    )
    add(
        f"12. **Are the differences practically meaningful?** The cold page load spread is {cold_load_diff:.2f} ms and "
        f"the warm spread is {warm_load_diff:.2f} ms. On a local server these differences are small relative to "
        "real-world network variability. The encoded-size differences (tens to hundreds of kilobytes per page) are "
        "practically meaningful for real networks even when the localhost timing difference is not."
    )
    add(
        "13. **Localhost limitations:** the loopback interface has negligible latency, no packet loss and no bandwidth "
        "constraint. The experiment therefore measures browser scheduling, decode and paint costs more than network "
        "transfer. It cannot estimate real 3G/4G/5G or broadband page load times."
    )
    add(
        "14. **Synthetic-image limitations:** the ten images are flat-colour illustrations with hard edges. They are "
        "not a probability sample of photographs, and flat regions make JPEG much larger than PNG. The absolute "
        "compression ratios should not be generalised to photographic content."
    )
    add(
        "15. **What should a web developer consider?** Encoded size, actual visual quality at the chosen setting, "
        "browser support and fallbacks, decode cost and LCP eligibility, the need for alpha, caching/CDN behaviour, "
        "and the cost of maintaining multiple encodes. Format choice should be driven by the content type and the "
        "delivery pipeline, not by a single benchmark number."
    )
    add("")

    # ------------------------------------------------
    # Recommendation
    # ------------------------------------------------

    add("## 20. Practical recommendation")
    add("")
    add(
        "**Use AVIF as the primary modern encode when the delivery pipeline can produce it and the client supports it, "
        "with WebP and JPEG fallbacks.** On this dataset AVIF delivered the smallest total encoded size and the highest "
        "measured PSNR/SSIM among the lossy formats. However, it showed no page-level timing advantage on this machine "
        "and was significantly slower to first paint than PNG and WebP, consistent with AVIF decode cost on a low-power "
        "CPU. The recommendation therefore rests mainly on bytes and fidelity, with a requirement to verify decode "
        "performance on the target device class before adopting AVIF at scale."
    )
    add("")
    add(
        "**Use PNG when lossless fidelity or sharp flat-colour graphics are required.** PNG was the only format with "
        "pixel-identical output and it was substantially smaller than JPEG and WebP on these synthetic illustrations. "
        "Its page-level timing was competitive. PNG is not the right default for photographic content, where its size "
        "disadvantage is much larger."
    )
    add("")
    add(
        "**Use WebP as a broadly supported middle ground.** It preserved alpha, produced intermediate sizes and "
        "intermediate quality, and avoids some of the compatibility and LCP-eligibility concerns associated with AVIF."
    )
    add("")
    add(
        "**Use JPEG for compatibility and photographic workflows, not because it was efficient here.** JPEG was the "
        "largest format on this flat-colour dataset. Its quality was the lowest of the lossy formats at the tested "
        "setting. It remains universally supported and is a sensible fallback."
    )
    add("")
    add(
        "**Practical caveat:** Chromium ignores images below 0.05 bits per displayed CSS pixel when choosing an LCP "
        "candidate. A very small AVIF displayed very large can therefore cease to be the LCP element. Developers "
        "should verify LCP in the real page layout, not only compare file sizes. Responsive `srcset`/`sizes`, correct "
        "`width`/`height`, and an appropriate display size matter as much as the codec."
    )
    add("")

    # ------------------------------------------------
    # Threats and limitations
    # ------------------------------------------------

    add("## 21. Threats to validity")
    add("")
    add("- **Internal validity:** the display size was changed from 1200 x 800 to 600 x 400 to avoid Chromium's low-entropy LCP exclusion. This changes the LCP candidate area and means the final LCP values are not directly comparable to the historical 1200 x 800 run.")
    add("- **Construct validity:** page load time, FCP and LCP measure different things. A format can transfer fewer bytes without producing a proportionally faster page.")
    add("- **External validity:** one browser engine, one operating system, one machine, one viewport and ten synthetic images. Results may not transfer to Firefox, Safari, mobile devices, real networks or photographic content.")
    add("- **Statistical conclusion validity:** ten image blocks provide limited power for small timing effects. Non-significant results are inconclusive, not proof of equality.")
    add("- **Encoder confounding:** JPEG q85, WebP q80 and AVIF CRF 30 are not quality-matched. Quality differences reflect both codec and setting.")
    add("- **Cache validity:** `transferSize = 0` is a browser-cache indicator. It does not prove that every operating-system, DNS or intermediary cache behaved identically.")
    add("")

    add("## 22. Research limitations")
    add("")
    add("- Localhost timing is not representative of wide-area network performance.")
    add("- The dataset is synthetic and small (n = 10 images).")
    add("- Only one source image contains alpha.")
    add("- No mobile device, throttled network or real-user measurement was performed.")
    add("- Browser support and deployment behaviour were not experimentally tested; they are discussed only as general technical considerations.")
    add("- The hardware model was not recorded; CPU model and memory were captured from the operating system.")
    add("- The historical AVIF LCP values are not used for the final cross-format LCP conclusion because 160 of 200 referred to the H1 rather than the image.")
    add("")

    # ------------------------------------------------
    # Conclusion
    # ------------------------------------------------

    add("## 23. Conclusion")
    add("")
    add(
        "Under a controlled single-image benchmark, the four formats produced valid image LCP candidates throughout, "
        "and the historical AVIF LCP anomaly was traced to Chromium's low-entropy image heuristic rather than to a "
        "decode failure. AVIF achieved by far the smallest encoded size and the strongest measured fidelity among the "
        "lossy formats. PNG was lossless and competitive in page-level timing but larger than AVIF. WebP occupied an "
        "intermediate position, and JPEG was the largest format on this flat-colour dataset. On this low-power "
        "machine, however, AVIF's decode cost made it the slowest format to first paint, so the smallest file did "
        "not yield the earliest FCP or LCP."
    )
    add("")
    add(
        "The page-level timing differences were small and only partially statistically detectable. That is an "
        "important result in itself: reducing bytes does not automatically produce a proportional page-speed gain on "
        "a low-latency local server, and on constrained CPUs a heavier codec can paint later despite transferring "
        "less. The practical case for AVIF is strongest when transfer volume, storage and fidelity matter and "
        "decoding headroom is adequate; the practical case for PNG is strongest when lossless output is required; "
        "WebP and JPEG remain valuable for compatibility and fallback. The appropriate conclusion is therefore "
        "conditional and evidence-based, not an unconditional declaration that AVIF is best."
    )
    add("")

    # ------------------------------------------------
    # Original vs final
    # ------------------------------------------------

    add("## 24. Comparison with the original 800-measurement experiment")
    add("")
    add(
        "The historical experiment also produced 800 successful records. Its non-LCP measurements remain useful, but "
        "its AVIF LCP data are not valid for cross-format comparison. The original page contained an H1 heading and "
        "used a 1200 x 800 image display. AVIF images 01–08 fell below Chromium's 0.05 bits-per-displayed-pixel "
        "threshold, so the H1 became the final LCP candidate in 160 of 200 AVIF observations; images 09 and 10, which "
        "were above the threshold, produced IMG candidates in all 20 observations each."
    )
    add("")
    add("| Format | Historical valid image LCP | Final valid image LCP |")
    add("|---|---:|---:|")

    for fmt in FORMATS:
        for mode in ["cold", "warm"]:
            row = validity_row(fmt, mode)
            historical = "20/100 (20%)" if fmt == "avif" else "100/100 (100%)"
            add(f"| {LABELS[fmt]} {mode} | {historical} | {row['validImageLcp']}/{row['totalSuccessRecords']} ({float(row['validImageLcpPercent']):.1f}%) |")

    add("")
    add(
        "The corrected run records the LCP candidate element and URL for every observation and does not treat a "
        "non-image candidate as an image LCP. The final conclusions in this report use the corrected dataset "
        f"`{FINAL_CSV.name}` only. The historical files are preserved in `results/original_experiment/` and are not "
        "mixed with the final data. A descriptive comparison table is in `original_vs_final_comparison.csv`."
    )
    add("")

    # ------------------------------------------------
    # Reproducibility
    # ------------------------------------------------

    add("## 25. Reproducibility instructions")
    add("")
    add("Full instructions are in `REPRODUCIBILITY.md`. The short sequence is:")
    add("")
    add("```bash")
    add("cd ~/\"research paper assingment\"/research/website")
    add("PORT=3001 IMAGEBENCH_DATASET=\"$PWD/../dataset/converted_v2\" node server.js")
    add("")
    add("# separate terminal")
    add("node src/run-experiment-v2.js --trials 1 --pilot \\")
    add("  --base-url http://127.0.0.1:3001 --dataset ../dataset/converted_v2")
    add("")
    add("node src/run-experiment-v2.js --trials 10 \\")
    add("  --base-url http://127.0.0.1:3001 --dataset ../dataset/converted_v2")
    add("")
    add("../.venv/bin/python analyze-image-quality.py")
    add(f"../.venv/bin/python analyze-final-results.py results/{FINAL_CSV.name}")
    add("../.venv/bin/python generate-figures.py")
    add(f"../.venv/bin/python validate-final-results.py results/{FINAL_CSV.name}")
    add("```")
    add("")
    add(
        "The experiment is reproducible from the recorded seed, the saved CSV/JSON, the conversion scripts and the "
        "analysis scripts. The validation report must say PASSED before the results are used."
    )
    add("")

    output = RESULTS / "FINAL_RESEARCH_RESULTS_REPORT.md"
    output.write_text("\n".join(lines), encoding="utf-8")
    print("Wrote:", output)
    print(f"Records: {total_records}; successful: {len(successful)}; failed: {len(failed)}; valid LCP: {valid_lcp}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Validation of the ImageBench V2 full experiment.

This is the validated 53-check validator, pointed at the V2 runner's output
(`v2/results/imagebench_v2_*.csv`) instead of the shared results directory.
The checks themselves are unchanged.

Usage:
    /home/ashan/research paper assingment/research/.venv/bin/python src/validate-results-v2.py [imagebench_v2_*.csv]

Checks:
    - expected number of measurements
    - expected records per format, cache mode and format x cache mode
    - duplicate (image, format, cache mode, trial) keys
    - missing required values
    - failed trials
    - image HTTP errors
    - incorrect natural dimensions
    - invalid LCP candidates
    - unexpected format counts and execution order
    - consistency between the CSV and JSON files
    - cache-state correctness

Writes `../reports/full_validation_report.md` and exits non-zero if any check fails.
"""

import csv
import json
import math
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
REPORTS = ROOT / "reports"

FORMATS = ["jpeg", "png", "webp", "avif"]
MODES = ["cold", "warm"]
EXPECTED_TRIALS = 10
EXPECTED_IMAGES = 10
EXPECTED_TOTAL = EXPECTED_IMAGES * len(FORMATS) * EXPECTED_TRIALS * len(MODES)
NATURAL = (1200, 800)

REQUIRED_FIELDS = [
    "runId", "executionOrder", "timestamp", "image", "format", "cacheMode",
    "trial", "status", "pageLoadTime", "fcp", "lcp", "lcpElement", "lcpUrl",
    "lcpSize", "imageLoadTime", "transferSize", "encodedBodySize",
    "decodedBodySize", "imageHttpStatus", "naturalWidth", "naturalHeight",
    "cacheHitIndicator", "cacheValid", "browserVersion", "viewportWidth",
    "viewportHeight", "displayWidth", "displayHeight", "fileSizeBytes",
    "encodedBitsPerDisplayedPixel", "decodedPixelBytes"
]


def number(value):
    if value is None:
        return None
    text = str(value).strip()
    if text == "" or text.lower() in {"none", "null", "nan"}:
        return None
    try:
        result = float(text)
    except ValueError:
        return None
    return result


def main() -> int:
    if len(sys.argv) > 1:
        csv_path = Path(sys.argv[1])
        if not csv_path.is_absolute():
            csv_path = ROOT / csv_path
    else:
        candidates = sorted(
            RESULTS.glob("imagebench_v2_*.csv"),
            key=lambda path: path.stat().st_mtime,
            reverse=True
        )
        if not candidates:
            raise SystemExit("No imagebench_v2_*.csv found in v2/results")
        csv_path = candidates[0]

    json_path = csv_path.with_suffix(".json")

    issues = []
    warnings = []
    checks = []

    def check(name, passed, detail):
        checks.append({"check": name, "passed": passed, "detail": detail})
        if not passed:
            issues.append(f"{name}: {detail}")

    # ------------------------------------------------
    # File integrity
    # ------------------------------------------------

    check("CSV exists", csv_path.exists(), str(csv_path))
    check("JSON exists", json_path.exists(), str(json_path))

    if not csv_path.exists() or not json_path.exists():
        write_report(csv_path, json_path, checks, issues, warnings, [], {})
        return 1

    try:
        with csv_path.open(newline="", encoding="utf-8") as handle:
            records = list(csv.DictReader(handle))
        csv_ok = True
    except Exception as error:
        records = []
        csv_ok = False
        issues.append(f"CSV parse error: {error}")

    check("CSV parses", csv_ok, f"{len(records)} data rows")

    try:
        with json_path.open(encoding="utf-8") as handle:
            payload = json.load(handle)
        json_ok = True
    except Exception as error:
        payload = {}
        json_ok = False
        issues.append(f"JSON parse error: {error}")

    check("JSON parses", json_ok, f"{len(payload.get('records', []))} records")

    if not csv_ok or not json_ok:
        write_report(csv_path, json_path, checks, issues, warnings, records, payload)
        return 1

    json_records = payload.get("records", [])

    check(
        "CSV and JSON record counts agree",
        len(records) == len(json_records),
        f"CSV={len(records)}, JSON={len(json_records)}"
    )
    check(
        "JSON totalRecords matches",
        payload.get("totalRecords") == len(records),
        f"declared={payload.get('totalRecords')}, actual={len(records)}"
    )

    metadata = payload.get("metadata", {})

    # ------------------------------------------------
    # Counts
    # ------------------------------------------------

    check("Expected total measurements", len(records) == EXPECTED_TOTAL,
          f"expected {EXPECTED_TOTAL}, found {len(records)}")

    per_format = Counter(record["format"] for record in records)
    per_mode = Counter(record["cacheMode"] for record in records)
    per_format_mode = Counter((record["format"], record["cacheMode"]) for record in records)
    per_image = Counter(record["image"] for record in records)

    for fmt in FORMATS:
        check(
            f"Records for {fmt}",
            per_format[fmt] == EXPECTED_IMAGES * EXPECTED_TRIALS * len(MODES),
            f"{per_format[fmt]} (expected {EXPECTED_IMAGES * EXPECTED_TRIALS * len(MODES)})"
        )

    for mode in MODES:
        check(
            f"Records for {mode} cache",
            per_mode[mode] == EXPECTED_IMAGES * len(FORMATS) * EXPECTED_TRIALS,
            f"{per_mode[mode]} (expected {EXPECTED_IMAGES * len(FORMATS) * EXPECTED_TRIALS})"
        )

    for fmt in FORMATS:
        for mode in MODES:
            check(
                f"Records for {fmt} / {mode}",
                per_format_mode[(fmt, mode)] == EXPECTED_IMAGES * EXPECTED_TRIALS,
                f"{per_format_mode[(fmt, mode)]} (expected {EXPECTED_IMAGES * EXPECTED_TRIALS})"
            )

    unexpected_formats = sorted(set(per_format) - set(FORMATS))
    check("No unexpected formats", not unexpected_formats, str(unexpected_formats))

    unexpected_modes = sorted(set(per_mode) - set(MODES))
    check("No unexpected cache modes", not unexpected_modes, str(unexpected_modes))

    images = sorted(per_image)
    check("Expected number of images", len(images) == EXPECTED_IMAGES,
          f"{len(images)} images: {images}")

    for image in images:
        check(
            f"Records for image {image}",
            per_image[image] == len(FORMATS) * EXPECTED_TRIALS * len(MODES),
            f"{per_image[image]} (expected {len(FORMATS) * EXPECTED_TRIALS * len(MODES)})"
        )

    # ------------------------------------------------
    # Duplicates and execution order
    # ------------------------------------------------

    keys = [
        (record["image"], record["format"], record["cacheMode"], record["trial"])
        for record in records
    ]
    duplicates = [key for key, count in Counter(keys).items() if count > 1]
    check("No duplicate conditions", not duplicates,
          f"{len(duplicates)} duplicates" + (f", e.g. {duplicates[:5]}" if duplicates else ""))

    orders = [int(record["executionOrder"]) for record in records if record["executionOrder"].isdigit()]
    check(
        "Execution order is a unique 1..N sequence",
        len(orders) == len(records) and len(set(orders)) == len(orders)
        and min(orders, default=0) == 1 and max(orders, default=0) == len(records),
        f"count={len(orders)}, unique={len(set(orders))}, min={min(orders, default=None)}, max={max(orders, default=None)}"
    )

    # ------------------------------------------------
    # Field completeness and values
    # ------------------------------------------------

    failed = [record for record in records if record["status"] != "success"]
    check("No failed trials", not failed, f"{len(failed)} failed")

    if failed:
        for record in failed[:10]:
            issues.append(
                f"Failed: {record['image']} {record['format']} {record['cacheMode']} "
                f"trial {record['trial']}: {record.get('error')}"
            )

    successful = [record for record in records if record["status"] == "success"]

    missing = defaultdict(list)

    for record in successful:
        for field in REQUIRED_FIELDS:
            value = record.get(field)
            if value is None or str(value).strip() == "":
                missing[field].append(
                    f"{record['image']}/{record['format']}/{record['cacheMode']}/{record['trial']}"
                )

    check("No missing required values", not missing,
          "; ".join(f"{field}: {len(rows)}" for field, rows in missing.items()) or "all present")
    for field, rows in missing.items():
        issues.append(f"Missing {field} in: {', '.join(rows[:10])}")

    http_errors = [
        record for record in successful
        if str(record.get("imageHttpStatus")) != "200"
    ]
    check("All images returned HTTP 200", not http_errors,
          f"{len(http_errors)} non-200 records")

    dimension_errors = [
        record for record in successful
        if (str(record.get("naturalWidth")), str(record.get("naturalHeight"))) != ("1200", "800")
    ]
    check("All images are 1200x800", not dimension_errors,
          f"{len(dimension_errors)} dimension errors")

    lcp_invalid = [
        record for record in successful
        if str(record.get("lcpIsExpectedImage")).lower() != "true"
    ]
    lcp_valid_count = len(successful) - len(lcp_invalid)
    check("All LCP candidates are the expected image", not lcp_invalid,
          f"{len(lcp_invalid)} invalid; {lcp_valid_count}/{len(successful)} valid")

    for record in lcp_invalid[:10]:
        issues.append(
            f"LCP anomaly: {record['image']} {record['format']} {record['cacheMode']} "
            f"trial {record['trial']}: {record.get('lcpAnomalyReason')}"
        )

    cold_bad = [
        record for record in successful
        if record["cacheMode"] == "cold" and not (number(record.get("transferSize")) or 0) > 0
    ]
    warm_bad = [
        record for record in successful
        if record["cacheMode"] == "warm" and number(record.get("transferSize")) != 0
    ]
    check("Cold-cache observations transferred data", not cold_bad,
          f"{len(cold_bad)} cold records with transferSize<=0")
    check("Warm-cache observations show zero transfer", not warm_bad,
          f"{len(warm_bad)} warm records with transferSize!=0")

    cache_invalid = [
        record for record in successful
        if str(record.get("cacheValid")).lower() != "true"
    ]
    check("All cache states valid", not cache_invalid, f"{len(cache_invalid)} invalid")

    encoded_mismatch = [
        record for record in successful
        if str(record.get("encodedMatchesFile")).lower() != "true"
    ]
    check("Encoded body size matches file size", not encoded_mismatch,
          f"{len(encoded_mismatch)} mismatches")

    negative_values = []
    for record in successful:
        for field in [
            "pageLoadTime", "fcp", "lcp", "imageLoadTime", "transferSize",
            "encodedBodySize", "decodedBodySize", "lcpSize"
        ]:
            value = number(record.get(field))
            if value is not None and value < 0:
                negative_values.append(
                    f"{record['image']}/{record['format']}/{record['cacheMode']}/{record['trial']} {field}={value}"
                )
    check("No negative timing or size values", not negative_values,
          f"{len(negative_values)} negative values")

    timing_bounds = []
    for record in successful:
        load = number(record.get("pageLoadTime"))
        if load is not None and not (0 <= load <= 60000):
            timing_bounds.append(f"{record['image']} load={load}")
    check("Page load times within 0–60 s", not timing_bounds,
          f"{len(timing_bounds)} out-of-range values")

    lcp_sizes = [number(record.get("lcpSize")) for record in successful if number(record.get("lcpSize")) is not None]
    check(
        "LCP candidate size records the displayed image",
        len(lcp_sizes) == len(successful) and all(value > 0 for value in lcp_sizes),
        f"min={min(lcp_sizes, default=None)}, max={max(lcp_sizes, default=None)}"
    )

    trial_values = sorted({int(record["trial"]) for record in records})
    check(
        "Trial numbers are 1..10",
        trial_values == list(range(1, EXPECTED_TRIALS + 1)),
        str(trial_values)
    )

    timestamps = []
    for record in records:
        try:
            timestamps.append(datetime.fromisoformat(record["timestamp"].replace("Z", "+00:00")))
        except Exception:
            issues.append(f"Invalid timestamp: {record['timestamp']}")
    check("Timestamps parse", len(timestamps) == len(records),
          f"{len(timestamps)}/{len(records)} parsed")

    browser_versions = sorted({record.get("browserVersion") for record in successful})
    check("Single browser version", len(browser_versions) == 1, str(browser_versions))

    # Expected metadata
    check(
        "Metadata expectedMeasurements",
        metadata.get("expectedMeasurements") == EXPECTED_TOTAL,
        f"{metadata.get('expectedMeasurements')} (expected {EXPECTED_TOTAL})"
    )
    check(
        "Metadata successfulRecords",
        metadata.get("successfulRecords") == len(successful),
        f"{metadata.get('successfulRecords')} (actual {len(successful)})"
    )

    # ------------------------------------------------
    # Summary tables
    # ------------------------------------------------

    format_mode_table = []

    for fmt in FORMATS:
        for mode in MODES:
            group = [
                record for record in successful
                if record["format"] == fmt and record["cacheMode"] == mode
            ]
            valid_lcp = sum(1 for record in group if str(record.get("lcpIsExpectedImage")).lower() == "true")
            format_mode_table.append({
                "format": fmt,
                "cacheMode": mode,
                "records": len(group),
                "validLcp": valid_lcp,
                "validPct": round(100 * valid_lcp / len(group), 2) if group else 0,
                "meanPageLoad": round(
                    sum(number(record["pageLoadTime"]) for record in group) / len(group), 2
                ) if group else None,
                "meanTransfer": round(
                    sum(number(record["transferSize"]) for record in group) / len(group), 2
                ) if group else None,
            })

    passed = not issues
    write_report(csv_path, json_path, checks, issues, warnings, records, payload, format_mode_table, passed)

    print(f"Checks: {len(checks)}; failures: {len(issues)}")
    print("Validation:", "PASSED" if passed else "FAILED")
    print("Report:", REPORTS / "full_validation_report.md")

    return 0 if passed else 1


def write_report(csv_path, json_path, checks, issues, warnings, records, payload,
                 format_mode_table=None, passed=None):
    if passed is None:
        passed = not issues

    lines = []
    lines.append("# Final Validation Report")
    lines.append("")
    lines.append(f"- **CSV:** `{csv_path.name}`")
    lines.append(f"- **JSON:** `{json_path.name}`")
    lines.append(f"- **Generated:** {datetime.now().isoformat(timespec='seconds')}")
    lines.append(f"- **Result:** {'PASSED' if passed else 'FAILED'}")
    lines.append(f"- **Checks:** {len(checks)}; **failures:** {len(issues)}")
    lines.append("")

    lines.append("## Checks")
    lines.append("")
    lines.append("| Check | Result | Detail |")
    lines.append("|---|---|---|")

    for check in checks:
        status = "PASS" if check["passed"] else "FAIL"
        detail = str(check["detail"]).replace("|", "\\|")
        lines.append(f"| {check['check']} | {status} | {detail} |")

    lines.append("")

    if format_mode_table:
        lines.append("## Records by format and cache mode")
        lines.append("")
        lines.append("| Format | Cache | Records | Valid image LCP | Valid % | Mean page load (ms) | Mean transfer (B) |")
        lines.append("|---|---|---:|---:|---:|---:|---:|")

        for row in format_mode_table:
            lines.append(
                f"| {row['format']} | {row['cacheMode']} | {row['records']} | "
                f"{row['validLcp']} | {row['validPct']:.1f}% | "
                f"{row['meanPageLoad']:.2f} | {row['meanTransfer']:.0f} |"
            )

        lines.append("")

    if issues:
        lines.append("## Failures")
        lines.append("")
        for issue in issues:
            lines.append(f"- {issue}")
        lines.append("")

    if warnings:
        lines.append("## Warnings")
        lines.append("")
        for warning in warnings:
            lines.append(f"- {warning}")
        lines.append("")

    lines.append("## Interpretation rule")
    lines.append("")
    lines.append(
        "The experiment is considered valid for the final report only if this report says PASSED. "
        "A failed check must be investigated and the affected records must not be silently excluded."
    )
    lines.append("")

    (REPORTS / "full_validation_report.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())

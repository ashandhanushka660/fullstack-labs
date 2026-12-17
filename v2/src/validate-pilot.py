#!/usr/bin/env python3
"""
ImageBench V2 - pilot validation.

Validates a pilot run against the acceptance criteria in the research brief:
all planned records present, all images successful, correct dimensions and
format mapping, at least 95 % valid image-LCP records overall and for every
format, cache state supported by evidence, CSV/JSON consistency, and no
duplicate or missing trial keys.

The pilot must pass before the full experiment is started.

Outputs
    website/v2/reports/pilot_validation.md
    website/v2/reports/pilot_validation.json

Usage
    /home/ashan/research paper assingment/research/.venv/bin/python src/validate-pilot.py [pilot csv]
"""

import csv
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
REPORTS = ROOT / "reports"
PROJECT = ROOT.parent.parent

FORMATS = ["jpeg", "png", "webp", "avif"]
LABELS = {"jpeg": "JPEG", "png": "PNG", "webp": "WebP", "avif": "AVIF"}
EXT = {"jpeg": ".jpg", "png": ".png", "webp": ".webp", "avif": ".avif"}
MODES = ["cold", "warm"]
NATURAL = (1200, 800)
DATASET = PROJECT / "dataset" / "converted_v2"

REQUIRED_FIELDS = [
    "runId", "executionOrder", "timestamp", "image", "format", "cacheMode",
    "trial", "status", "pageLoadTime", "fcp", "lcp", "lcpElement", "lcpUrl",
    "imageLoadTime", "transferSize", "encodedBodySize", "imageHttpStatus",
    "naturalWidth", "naturalHeight", "lcpIsExpectedImage",
]


def truthy(value):
    return str(value).strip().lower() == "true"


def csv_rows(path):
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def main() -> int:
    REPORTS.mkdir(parents=True, exist_ok=True)

    if len(sys.argv) > 1:
        csv_path = Path(sys.argv[1])
        if not csv_path.is_absolute():
            csv_path = ROOT / csv_path
    else:
        candidates = sorted(RESULTS.glob("pilot_v2_*.csv"),
                            key=lambda item: item.stat().st_mtime, reverse=True)
        if not candidates:
            raise SystemExit("No pilot_v2_*.csv found in v2/results")
        csv_path = candidates[0]

    json_path = csv_path.with_suffix(".json")
    rows = csv_rows(csv_path)
    payload = json.loads(json_path.read_text(encoding="utf-8")) if json_path.exists() else {}
    metadata = payload.get("metadata", {})

    checks = []

    def check(name, passed, detail):
        checks.append({"check": name, "passed": bool(passed), "detail": detail})

    successful = [r for r in rows if r.get("status") == "success"]
    failed = [r for r in rows if r.get("status") != "success"]

    expected = metadata.get("expectedMeasurements")
    if expected is None:
        trials = max({int(r["trial"]) for r in rows}) if rows else 0
        expected = 10 * len(FORMATS) * len(MODES) * trials

    check("Planned records accounted for",
          len(rows) == expected,
          f"{len(rows)} records, expected {expected}")

    check("All measurements successful",
          len(successful) == expected and not failed,
          f"{len(successful)} successful, {len(failed)} failed")

    # Format mapping: URL path, extension and encoded size must agree.
    mapping_errors = []
    size_errors = []
    dim_errors = []
    http_errors = []

    for row in successful:
        fmt = row["format"]
        url = row.get("lcpUrl") or row.get("currentSrc") or ""
        src = row.get("currentSrc") or ""

        if f"/images/{fmt}/" not in src or not src.endswith(EXT[fmt]):
            mapping_errors.append(f'{row["image"]} {fmt} -> {src}')
            continue

        expected_name = f'{row["image"]}{EXT[fmt]}'
        if not src.endswith(expected_name):
            mapping_errors.append(f'{row["image"]} {fmt} -> {src}')

        if url and f"/images/{fmt}/" not in url:
            mapping_errors.append(f'{row["image"]} {fmt} LCP url -> {url}')

        path = DATASET / fmt / expected_name
        if path.exists():
            if abs(int(row["encodedBodySize"]) - path.stat().st_size) > 2:
                size_errors.append(f"{expected_name}: {row['encodedBodySize']} vs {path.stat().st_size}")

        if (int(row["naturalWidth"]), int(row["naturalHeight"])) != NATURAL:
            dim_errors.append(f'{row["image"]} {fmt}: {row["naturalWidth"]}x{row["naturalHeight"]}')

        if str(row.get("imageHttpStatus")) not in {"200", "None", ""}:
            http_errors.append(f'{row["image"]} {fmt}: HTTP {row["imageHttpStatus"]}')

    check("Every image URL maps to the correct format", not mapping_errors,
          f"{len(mapping_errors)} mismatches" + (f"; first: {mapping_errors[0]}" if mapping_errors else ""))
    check("Encoded body size equals file size", not size_errors,
          f"{len(size_errors)} mismatches")
    check("Natural dimensions are 1200 x 800", not dim_errors,
          f"{len(dim_errors)} mismatches")
    check("Image HTTP status is 200 (or cache hit with 0 transfer)", not http_errors,
          f"{len(http_errors)} unexpected statuses")

    # LCP validity.
    valid = [r for r in successful if truthy(r.get("lcpIsExpectedImage"))]
    valid_pct = 100 * len(valid) / len(successful) if successful else 0
    check("At least 95% of records have a valid image LCP",
          valid_pct >= 95,
          f"{len(valid)}/{len(successful)} = {valid_pct:.1f}%")

    by_format = Counter(r["format"] for r in valid)
    by_format_total = Counter(r["format"] for r in successful)
    per_format_pct = {
        fmt: 100 * by_format[fmt] / by_format_total[fmt] if by_format_total[fmt] else 0
        for fmt in FORMATS
    }
    check("Every format has valid image LCP records",
          all(by_format[fmt] > 0 for fmt in FORMATS),
          ", ".join(f"{LABELS[f]} {by_format[f]}/{by_format_total[f]}" for f in FORMATS))
    check("No format-specific LCP failure (each format >= 95%)",
          all(value >= 95 for value in per_format_pct.values()),
          ", ".join(f"{LABELS[f]} {per_format_pct[f]:.1f}%" for f in FORMATS))

    # Cache classification evidence.
    cold = [r for r in successful if r["cacheMode"] == "cold"]
    warm = [r for r in successful if r["cacheMode"] == "warm"]
    cold_bad = [r for r in cold if not float(r["transferSize"] or 0) > 0]
    warm_bad = [r for r in warm if float(r["transferSize"] or 0) != 0]
    check("Cold records show transferSize > 0", not cold_bad,
          f"{len(cold_bad)} violations of {len(cold)}")
    check("Warm records show transferSize = 0", not warm_bad,
          f"{len(warm_bad)} violations of {len(warm)}")

    warm_delivery = Counter(r.get("deliveryType") or "unknown" for r in warm)
    check("Warm records report a cache delivery type",
          warm_delivery.get("cache", 0) == len(warm),
          json.dumps(dict(warm_delivery)))

    # Duplicate / missing trial keys.
    keys = Counter((r["image"], r["format"], r["cacheMode"], r["trial"]) for r in rows)
    duplicates = [key for key, count in keys.items() if count > 1]
    check("No duplicate trial records", not duplicates,
          f"{len(duplicates)} duplicates")

    trials = sorted({int(r["trial"]) for r in rows})
    expected_trials = list(range(1, (max(trials) if trials else 0) + 1))
    check("Trial numbering is contiguous", trials == expected_trials,
          f"trials {trials}")

    missing = []
    for row in successful:
        for field in REQUIRED_FIELDS:
            if row.get(field) in (None, "", "None"):
                missing.append(f'{row["image"]}/{row["format"]}/{row["cacheMode"]}/t{row["trial"]}:{field}')
    check("No required field is missing", not missing,
          f"{len(missing)} missing values" + (f"; first: {missing[0]}" if missing else ""))

    # Save / reload consistency.
    csv_ok = len(rows) == len(payload.get("records", []))
    check("CSV and JSON reload consistently",
          bool(payload) and csv_ok,
          f"CSV {len(rows)} rows; JSON {len(payload.get('records', []))} records")

    check("Runner recorded metadata",
          bool(metadata.get("browserVersion")) and bool(metadata.get("cpuModel")),
          f"Chromium {metadata.get('browserVersion')} on {metadata.get('cpuModel')}")

    failed_checks = [check_item for check_item in checks if not check_item["passed"]]

    result = {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "csv": str(csv_path),
        "json": str(json_path),
        "records": len(rows),
        "successful": len(successful),
        "failed": len(failed),
        "validImageLcp": len(valid),
        "validImageLcpPercent": round(valid_pct, 3),
        "perFormatValidPercent": {LABELS[f]: round(per_format_pct[f], 3) for f in FORMATS},
        "checks": checks,
        "checksRun": len(checks),
        "checksFailed": len(failed_checks),
        "status": "PASSED" if not failed_checks else "FAILED",
    }

    (REPORTS / "pilot_validation.json").write_text(
        json.dumps(result, indent=2), encoding="utf-8")

    lines = []
    add = lines.append
    add("# Pilot validation")
    add("")
    add(f"- **CSV:** `{csv_path.name}`")
    add(f"- **JSON:** `{json_path.name}`")
    add(f"- **Generated:** {result['generatedAt']}")
    add(f"- **Result:** **{result['status']}**")
    add(f"- **Checks:** {len(checks)}; **failures:** {len(failed_checks)}")
    add(f"- **Records:** {len(rows)}; successful {len(successful)}; failed {len(failed)}")
    add(f"- **Valid image LCP:** {len(valid)}/{len(successful)} ({valid_pct:.1f}%)")
    add("")
    add("| # | Check | Result | Detail |")
    add("|---:|---|---|---|")
    for index, item in enumerate(checks, 1):
        add(f"| {index} | {item['check']} | {'PASS' if item['passed'] else 'FAIL'} | {item['detail']} |")
    add("")
    add("## Per-format LCP validity")
    add("")
    add("| Format | Valid image LCP | Total | Percent |")
    add("|---|---:|---:|---:|")
    for fmt in FORMATS:
        add(f"| {LABELS[fmt]} | {by_format[fmt]} | {by_format_total[fmt]} | "
            f"{per_format_pct[fmt]:.1f}% |")
    add("")
    add("## Decision")
    add("")
    if failed_checks:
        add("**The pilot did not pass. The full experiment must not be started until "
            "the failing checks are understood and corrected.**")
        for item in failed_checks:
            add(f"- {item['check']}: {item['detail']}")
    else:
        add("All acceptance criteria were met. The full 800-measurement experiment "
            "may proceed. The pilot data are retained as validation evidence and are "
            "not pooled with the full run.")
    add("")

    (REPORTS / "pilot_validation.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"Pilot: {len(rows)} records, {len(successful)} successful, "
          f"{len(valid)} valid image LCP ({valid_pct:.1f}%)")
    print(f"Checks: {len(checks)}; failures: {len(failed_checks)}")
    for item in failed_checks:
        print(f"  FAIL {item['check']}: {item['detail']}")
    print(f"Status: {result['status']}")
    return 0 if not failed_checks else 1


if __name__ == "__main__":
    sys.exit(main())

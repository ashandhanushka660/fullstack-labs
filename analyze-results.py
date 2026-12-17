import csv
import statistics
from collections import defaultdict, Counter
from pathlib import Path

INPUT = Path("results/imagebench_2026-12-15T15-40-25.855Z.csv")
OUTPUT = Path("results/statistical_summary.csv")

if not INPUT.exists():
    raise SystemExit(f"Dataset not found: {INPUT}")

with INPUT.open(newline="", encoding="utf-8") as file:
    records = list(csv.DictReader(file))

if len(records) != 800:
    raise SystemExit(f"Expected 800 records, found {len(records)}")

failed = [r for r in records if r["status"] != "success"]

if failed:
    raise SystemExit(f"Found {len(failed)} failed records. Review them first.")

formats = ["jpeg", "png", "webp", "avif"]
cache_modes = ["cold", "warm"]

metrics = [
    "pageLoadTime",
    "fcp",
    "lcp",
    "imageLoadTime",
    "transferSize",
    "encodedBodySize",
    "decodedBodySize"
]

def numeric_values(rows, metric):
    values = []

    for row in rows:
        try:
            value = float(row[metric])
            if value >= 0:
                values.append(value)
        except (ValueError, TypeError, KeyError):
            pass

    return values

def describe(values):
    if not values:
        return {
            "count": 0,
            "mean": None,
            "median": None,
            "stddev": None,
            "min": None,
            "max": None
        }

    return {
        "count": len(values),
        "mean": round(statistics.mean(values), 3),
        "median": round(statistics.median(values), 3),
        "stddev": round(statistics.stdev(values), 3)
            if len(values) > 1 else 0,
        "min": round(min(values), 3),
        "max": round(max(values), 3)
    }

print("=" * 65)
print("IMAGEBENCH - EXPERIMENTAL STATISTICAL ANALYSIS")
print("=" * 65)

print("Total records:", len(records))
print("Successful:", len(records) - len(failed))
print("Failed:", len(failed))

print("\nRECORD VALIDATION")
print("-" * 65)

valid = True

for format_name in formats:
    for cache in cache_modes:
        group = [
            r for r in records
            if r["format"] == format_name
            and r["cacheMode"] == cache
        ]

        expected = 100
        print(f"{format_name:6} | {cache:4} | {len(group):3} / {expected}")

        if len(group) != expected:
            valid = False

if not valid:
    raise SystemExit("Record distribution is incorrect. Do not finalize analysis.")

print("\nFORMAT AND CACHE PERFORMANCE")
print("-" * 65)

summary_rows = []

for format_name in formats:
    for cache in cache_modes:
        group = [
            r for r in records
            if r["format"] == format_name
            and r["cacheMode"] == cache
        ]

        print(f"\n{format_name.upper()} - {cache.upper()} CACHE")

        for metric in metrics:
            stats = describe(numeric_values(group, metric))

            print(
                f"{metric:20} "
                f"Mean: {str(stats['mean']):>10} "
                f"Median: {str(stats['median']):>10} "
                f"SD: {str(stats['stddev']):>10}"
            )

            summary_rows.append({
                "format": format_name,
                "cacheMode": cache,
                "metric": metric,
                **stats
            })

print("\nLCP CANDIDATE ELEMENTS")
print("-" * 65)

for format_name in formats:
    for cache in cache_modes:
        group = [
            r for r in records
            if r["format"] == format_name
            and r["cacheMode"] == cache
        ]

        counts = Counter(
            r["lcpElement"] or "Unavailable"
            for r in group
        )

        print(format_name, cache, dict(counts))

print("\nCACHE INDICATOR VALIDATION")
print("-" * 65)

for cache in cache_modes:
    group = [r for r in records if r["cacheMode"] == cache]
    counts = Counter(r["cacheHit"] for r in group)
    print(cache, dict(counts))

with OUTPUT.open("w", newline="", encoding="utf-8") as file:
    fieldnames = [
        "format", "cacheMode", "metric",
        "count", "mean", "median", "stddev", "min", "max"
    ]

    writer = csv.DictWriter(file, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(summary_rows)

print("\n" + "=" * 65)
print("ANALYSIS COMPLETED")
print("Summary saved to:", OUTPUT)
print("=" * 65)

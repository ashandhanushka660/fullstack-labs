#!/usr/bin/env python3
"""
Compare the historical 800-measurement experiment with the corrected final
experiment. This is a descriptive comparison only: the benchmark pages,
display sizes, dataset (PNG colour mode) and LCP eligibility differ, so the
two runs are not a controlled before/after experiment.
"""

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"
ORIGINAL = RESULTS / "original_experiment"
FORMATS = ["jpeg", "png", "webp", "avif"]
LABELS = {"jpeg": "JPEG", "png": "PNG", "webp": "WebP", "avif": "AVIF"}
METRICS = ["pageLoadTime", "fcp", "lcp", "imageLoadTime", "transferSize"]


def read(path):
    with Path(path).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def main():
    original = read(ORIGINAL / "statistical_summary.csv")
    final = read(RESULTS / "final_statistical_summary.csv")
    final_validity = read(RESULTS / "lcp_validity.csv")

    original_index = {
        (row["format"], row["cacheMode"], row["metric"]): row
        for row in original
    }
    final_index = {
        (row["format"].lower(), row["cacheMode"], row["metric"]): row
        for row in final
    }

    rows = []

    for fmt in FORMATS:
        for mode in ["cold", "warm"]:
            for metric in METRICS:
                old = original_index.get((fmt, mode, metric))
                new = final_index.get((fmt, mode, metric))

                rows.append({
                    "format": LABELS[fmt],
                    "cacheMode": mode,
                    "metric": metric,
                    "originalN": old["count"] if old else None,
                    "originalMean": old["mean"] if old else None,
                    "originalMedian": old["median"] if old else None,
                    "finalN": new["n"] if new else None,
                    "finalMean": new["mean"] if new else None,
                    "finalMedian": new["median"] if new else None,
                    "note": (
                        "Original AVIF LCP includes 160 H1 candidates; final LCP is valid image LCP only."
                        if fmt == "avif" and metric == "lcp" else ""
                    )
                })

    output_csv = RESULTS / "original_vs_final_comparison.csv"
    with output_csv.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    lines = []
    lines.append("# Historical versus corrected experiment")
    lines.append("")
    lines.append(
        "The historical run used `benchmark.html` at a 1200 x 800 image display with an H1 heading present. "
        "The corrected run used `benchmark-v2.html` at a 600 x 400 display with no text. The corrected dataset also "
        "fixes the PNG colour mode. Differences between the two runs therefore combine design, display-size and "
        "dataset effects and must not be interpreted as a pure format effect."
    )
    lines.append("")
    lines.append("| Format | Cache | Metric | Original mean | Final mean | Original median | Final median |")
    lines.append("|---|---|---|---:|---:|---:|---:|")

    for row in rows:
        lines.append(
            f"| {row['format']} | {row['cacheMode']} | {row['metric']} | "
            f"{row['originalMean'] if row['originalMean'] is not None else 'n/a'} | "
            f"{row['finalMean'] if row['finalMean'] is not None else 'n/a'} | "
            f"{row['originalMedian'] if row['originalMedian'] is not None else 'n/a'} | "
            f"{row['finalMedian'] if row['finalMedian'] is not None else 'n/a'} |"
        )

    lines.append("")
    lines.append("## LCP validity")
    lines.append("")
    lines.append("| Format | Cache | Historical valid image LCP | Corrected valid image LCP |")
    lines.append("|---|---|---:|---:|")

    for row in final_validity:
        lines.append(
            f"| {row['format']} | {row['cacheMode']} | "
            f"{'20/100 (20%)' if row['format'] == 'AVIF' else '100/100 (100%)'} | "
            f"{row['validImageLcp']}/{row['totalSuccessRecords']} "
            f"({float(row['validImageLcpPercent']):.1f}%) |"
        )

    lines.append("")
    lines.append(
        "The key change is not the absolute LCP value but the validity of the candidate. The historical AVIF LCP "
        "figures are not comparable to the other formats because 80 % of them referred to the H1. The corrected run "
        "records only observations in which the image itself was the final LCP candidate."
    )
    lines.append("")

    (RESULTS / "original_vs_final_comparison.md").write_text("\n".join(lines), encoding="utf-8")

    print("Wrote:", output_csv)
    print("Wrote:", RESULTS / "original_vs_final_comparison.md")


if __name__ == "__main__":
    main()

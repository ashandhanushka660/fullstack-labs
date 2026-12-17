#!/usr/bin/env python3
"""Print the key numbers needed for the final research report."""

import csv
from pathlib import Path

RESULTS = Path(__file__).resolve().parent / "results"


def read(name):
    with (RESULTS / name).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def main():
    summary = read("final_statistical_summary.csv")
    validity = read("lcp_validity.csv")
    tests = read("statistical_tests.csv")
    compression = read("compression_summary.csv")
    quality = read("image_quality_results.csv")

    print("=== LCP VALIDITY ===")
    for row in validity:
        print(row["format"], row["cacheMode"], row["validImageLcp"], "/", row["totalSuccessRecords"], row["validImageLcpPercent"])

    print("\n=== DESCRIPTIVE (mean / median / sd / ci) ===")
    for mode in ["cold", "warm"]:
        print(f"\n-- {mode} --")
        for metric in ["pageLoadTime", "fcp", "lcp", "imageLoadTime", "transferSize", "encodedBodySize", "decodedBodySize"]:
            print(metric)
            for row in summary:
                if row["cacheMode"] == mode and row["metric"] == metric:
                    print(f"  {row['format']:5} n={row['n']:>3} mean={row['mean']} median={row['median']} sd={row['sd']} ci=[{row['ci95_low']},{row['ci95_high']}]")

    print("\n=== FRIEDMAN ===")
    for row in tests:
        if row["test"] == "Friedman":
            print(row["cacheMode"], row["metric"], "chi2", row["statistic"], "p", row["pValue"], "W", row["effectSize"], "n", row["nBlocks"])

    print("\n=== SIGNIFICANT POSTHOC (Holm < 0.05) ===")
    for row in tests:
        if row["test"] == "Wilcoxon signed-rank" and row["cacheMode"] in ("cold", "warm"):
            try:
                p = float(row["pHolm"])
            except (TypeError, ValueError):
                continue
            if p < 0.05:
                print(row["cacheMode"], row["metric"], row["comparison"], "medianDiff", row["medianDifference"], "CI", row["differenceCi95Low"], row["differenceCi95High"], "r", row["effectSize"], "p_holm", row["pHolm"])

    print("\n=== COLD VS WARM SIGNIFICANT ===")
    for row in tests:
        if row["cacheMode"] == "cold vs warm":
            try:
                p = float(row["pHolm"])
            except (TypeError, ValueError):
                continue
            if p < 0.05:
                print(row["metric"], row["comparison"], "medianDiff", row["medianDifference"], "r", row["effectSize"], "p_holm", row["pHolm"])

    print("\n=== COMPRESSION ===")
    for row in compression:
        print(row["format"], row["total_compressed_bytes"], row["total_size_reduction_percent"], row["mean_psnr_db"], row["mean_ssim"], row["mean_bits_per_pixel"])

    print("\n=== QUALITY PER IMAGE RANGES ===")
    for fmt in ["JPEG", "PNG", "WebP", "AVIF"]:
        rows = [row for row in quality if row["format"] == fmt]
        psnr = [float(row["psnr_db"]) for row in rows if row["psnr_db"]]
        ssim = [float(row["ssim"]) for row in rows]
        print(fmt, "psnr", (min(psnr), max(psnr)) if psnr else None, "ssim", (min(ssim), max(ssim)), "bytes", (min(int(row["compressed_size_bytes"]) for row in rows), max(int(row["compressed_size_bytes"]) for row in rows)))


if __name__ == "__main__":
    main()

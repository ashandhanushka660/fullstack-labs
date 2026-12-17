#!/usr/bin/env python3
"""
ImageBench V2 - figures.

Generates the required chart set from the computed CSV outputs (never from
hard-coded numbers). All figures are PNG at 200 dpi in ../reports/figures/.

Charts
    01 file_size_comparison.png            average encoded file size by format
    02 transfer_size_comparison.png        cold transfer size by format
    03 cold_page_load_time.png             cold page load time
    04 warm_page_load_time.png             warm page load time
    05 cold_fcp.png                        cold First Contentful Paint
    06 warm_fcp.png                        warm First Contentful Paint
    07 valid_lcp_by_format.png             valid image LCP, cold and warm
    08 lcp_validity_by_format.png          share of valid image-LCP records
    09 image_resource_duration.png         image resource duration, cold and warm
    10 format_performance_by_category.png  cold LCP by image category x format
    11 cold_vs_warm_comparison.png         page load time cold vs warm

Usage
    /home/ashan/research paper assingment/research/.venv/bin/python src/generate-figures-v2.py
"""

import csv
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"
FIGURES.mkdir(parents=True, exist_ok=True)

FORMATS = ["jpeg", "png", "webp", "avif"]
LABEL = {"jpeg": "JPEG", "png": "PNG", "webp": "WebP", "avif": "AVIF"}
COLOR = {"jpeg": "#3B6EA8", "png": "#D17A22", "webp": "#2E8B57", "avif": "#B23A48"}

CATEGORY = {
    "01_sunset_landscape": "Photographic",
    "02_mountain_lake": "Photographic",
    "03_city_night": "Photographic",
    "07_food_still_life": "Photographic",
    "04_stylized_portrait": "People & product",
    "05_product_bottle": "People & product",
    "06_product_shoe": "People & product",
    "08_floral_illustration": "Illustration & graphic",
    "09_geometric_graphic": "Illustration & graphic",
    "10_transparent_abstract": "Transparency",
}

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.titlesize": 12,
    "axes.titleweight": "bold",
    "axes.labelsize": 10,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "grid.linestyle": "--",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.dpi": 200,
    "savefig.dpi": 200,
    "savefig.bbox": "tight",
})


def read(name):
    with (REPORTS / name).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def value(row, key):
    text = (row.get(key) or "").strip()
    return None if text in {"", "None", "nan"} else float(text)


def summary(metric, mode, key="mean"):
    rows = read("statistical_summary.csv")
    result = {}
    for row in rows:
        if row["metric"] == metric and row["cacheMode"] == mode:
            result[row["formatKey"]] = {
                "value": value(row, key),
                "low": value(row, "ci95_low"),
                "high": value(row, "ci95_high"),
                "median": value(row, "median"),
                "n": int(row["n"]),
            }
    return result


def bar_with_error(ax, data, log=False):
    xs = np.arange(len(FORMATS))
    means = [data[fmt]["value"] for fmt in FORMATS]
    errors = []
    for fmt in FORMATS:
        item = data[fmt]
        low, high = item["low"], item["high"]
        errors.append(0 if low is None or high is None else max(item["value"] - low, high - item["value"]))

    bars = ax.bar(xs, means, yerr=errors, capsize=5,
                  color=[COLOR[fmt] for fmt in FORMATS],
                  edgecolor="#222", linewidth=0.6,
                  error_kw={"elinewidth": 1, "ecolor": "#333"})
    ax.set_xticks(xs)
    ax.set_xticklabels([LABEL[fmt] for fmt in FORMATS])

    top = max(m + e for m, e in zip(means, errors))
    for bar, mean, error in zip(bars, means, errors):
        ax.text(bar.get_x() + bar.get_width() / 2, mean + error + top * 0.02,
                f"{mean:.1f}" if mean >= 10 else f"{mean:.2f}",
                ha="center", va="bottom", fontsize=8)

    if log:
        ax.set_yscale("log")


def save(fig, name):
    path = FIGURES / name
    fig.savefig(path)
    plt.close(fig)
    print(f"Wrote {path}")


# 01 - encoded file size
def fig_file_size():
    rows = read("compression_summary.csv")
    totals = {}
    for row in rows:
        key = row["format"].lower()
        totals[key] = (float(row["total_compressed_bytes"]) / 1024,
                       float(row["mean_psnr_db"]) if row["mean_psnr_db"] else None)

    fig, ax = plt.subplots(figsize=(7, 4.2))
    xs = np.arange(len(FORMATS))
    values = [totals[fmt][0] for fmt in FORMATS]
    bars = ax.bar(xs, values, color=[COLOR[fmt] for fmt in FORMATS],
                  edgecolor="#222", linewidth=0.6)
    ax.set_xticks(xs)
    ax.set_xticklabels([LABEL[fmt] for fmt in FORMATS])
    ax.set_ylabel("Total encoded size (KB, 10 images)")
    ax.set_title("Average encoded file size by format")
    top = max(values)
    for bar, val, fmt in zip(bars, values, FORMATS):
        ax.text(bar.get_x() + bar.get_width() / 2, val + top * 0.02,
                f"{val:.1f} KB\n({val / 10:.1f} KB avg)", ha="center", va="bottom", fontsize=8)
    ax.set_ylim(0, top * 1.2)
    save(fig, "01_file_size_comparison.png")


# 02 - cold transfer size
def fig_transfer_size():
    data = summary("transferSize", "cold")
    fig, ax = plt.subplots(figsize=(7, 4.2))
    bar_with_error(ax, data)
    ax.set_ylabel("Transfer size (bytes)")
    ax.set_title("Cold-cache transfer size by format")
    save(fig, "02_transfer_size_comparison.png")


# 03/04 - page load time
def fig_page_load(mode, name, title):
    data = summary("pageLoadTime", mode)
    fig, ax = plt.subplots(figsize=(7, 4.2))
    bar_with_error(ax, data)
    ax.set_ylabel("Page load time (ms)")
    ax.set_title(title)
    save(fig, name)


# 05/06 - FCP
def fig_fcp(mode, name, title):
    data = summary("fcp", mode)
    fig, ax = plt.subplots(figsize=(7, 4.2))
    bar_with_error(ax, data)
    ax.set_ylabel("First Contentful Paint (ms)")
    ax.set_title(title)
    save(fig, name)


# 07 - valid image LCP
def fig_lcp():
    cold = summary("lcp", "cold")
    warm = summary("lcp", "warm")
    xs = np.arange(len(FORMATS))
    width = 0.38

    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    cold_means = [cold[fmt]["value"] for fmt in FORMATS]
    warm_means = [warm[fmt]["value"] for fmt in FORMATS]
    cold_err = [max(cold[f]["value"] - cold[f]["low"], cold[f]["high"] - cold[f]["value"])
                for f in FORMATS]
    warm_err = [max(warm[f]["value"] - warm[f]["low"], warm[f]["high"] - warm[f]["value"])
                for f in FORMATS]

    ax.bar(xs - width / 2, cold_means, width, yerr=cold_err, capsize=4,
           label="Cold", color=[COLOR[f] for f in FORMATS], edgecolor="#222", linewidth=0.6)
    ax.bar(xs + width / 2, warm_means, width, yerr=warm_err, capsize=4,
           label="Warm", color=[COLOR[f] for f in FORMATS], edgecolor="#222",
           linewidth=0.6, alpha=0.55, hatch="//")

    ax.set_xticks(xs)
    ax.set_xticklabels([LABEL[f] for f in FORMATS])
    ax.set_ylabel("Largest Contentful Paint (ms)")
    ax.set_title("Valid image LCP by format (cold vs warm)")
    handles, labels = ax.get_legend_handles_labels()
    ax.legend([handles[0], handles[1]], ["Cold cache", "Warm cache"], frameon=False)
    save(fig, "07_valid_lcp_by_format.png")


# 08 - LCP validity percentage
def fig_validity():
    rows = read("lcp_validity.csv")
    fig, ax = plt.subplots(figsize=(7, 4.0))
    xs = np.arange(len(FORMATS))
    width = 0.38
    for offset, mode, alpha, hatch in ((-width / 2, "cold", 1.0, None),
                                       (width / 2, "warm", 0.55, "//")):
        values = []
        for fmt in FORMATS:
            row = next(r for r in rows
                       if r["format"] == LABEL[fmt] and r["cacheMode"] == mode)
            values.append(float(row["validImageLcpPercent"]))
        bars = ax.bar(xs + offset, values, width, color=[COLOR[f] for f in FORMATS],
                      edgecolor="#222", linewidth=0.6, alpha=alpha, hatch=hatch)
        for bar, val in zip(bars, values):
            ax.text(bar.get_x() + bar.get_width() / 2, val + 1.5, f"{val:.0f}%",
                    ha="center", va="bottom", fontsize=8)

    ax.set_xticks(xs)
    ax.set_xticklabels([LABEL[f] for f in FORMATS])
    ax.set_ylim(0, 112)
    ax.set_ylabel("Valid image-LCP records (%)")
    ax.set_title("LCP candidate validity by format")
    ax.legend([plt.Rectangle((0, 0), 1, 1, fc="#888"),
               plt.Rectangle((0, 0), 1, 1, fc="#888", alpha=0.55, hatch="//")],
              ["Cold cache", "Warm cache"], frameon=False, loc="lower right")
    save(fig, "08_lcp_validity_by_format.png")


# 09 - image resource duration
def fig_image_duration():
    cold = summary("imageLoadTime", "cold")
    warm = summary("imageLoadTime", "warm")
    xs = np.arange(len(FORMATS))
    width = 0.38

    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    ax.bar(xs - width / 2, [cold[f]["value"] for f in FORMATS], width,
           yerr=[max(cold[f]["value"] - cold[f]["low"], cold[f]["high"] - cold[f]["value"]) for f in FORMATS],
           capsize=4, color=[COLOR[f] for f in FORMATS], edgecolor="#222", linewidth=0.6)
    ax.bar(xs + width / 2, [warm[f]["value"] for f in FORMATS], width,
           yerr=[max(warm[f]["value"] - warm[f]["low"], warm[f]["high"] - warm[f]["value"]) for f in FORMATS],
           capsize=4, color=[COLOR[f] for f in FORMATS], edgecolor="#222",
           linewidth=0.6, alpha=0.55, hatch="//")
    ax.set_xticks(xs)
    ax.set_xticklabels([LABEL[f] for f in FORMATS])
    ax.set_ylabel("Image resource duration (ms)")
    ax.set_title("Image resource duration by format")
    ax.legend([plt.Rectangle((0, 0), 1, 1, fc="#888"),
               plt.Rectangle((0, 0), 1, 1, fc="#888", alpha=0.55, hatch="//")],
              ["Cold cache", "Warm cache"], frameon=False)
    save(fig, "09_image_resource_duration.png")


# 10 - cold LCP by image category
def fig_category():
    rows = read("paired_image_means.csv")
    grouped = defaultdict(lambda: defaultdict(list))
    for row in rows:
        if row["metric"] != "lcp" or row["cacheMode"] != "cold":
            continue
        category = CATEGORY.get(row["image"], "Other")
        grouped[category][row["format"]].append(float(row["mean"]))

    categories = ["Photographic", "People & product", "Illustration & graphic", "Transparency"]
    categories = [c for c in categories if c in grouped]

    fig, ax = plt.subplots(figsize=(8, 4.4))
    xs = np.arange(len(categories))
    width = 0.2

    for index, fmt in enumerate(FORMATS):
        means = [float(np.mean(grouped[c][LABEL[fmt]])) for c in categories]
        ax.bar(xs + (index - 1.5) * width, means, width, label=LABEL[fmt],
               color=COLOR[fmt], edgecolor="#222", linewidth=0.5)

    ax.set_xticks(xs)
    ax.set_xticklabels(categories, fontsize=9)
    ax.set_ylabel("Mean valid image LCP (ms)")
    ax.set_title("Cold-cache LCP by image category and format")
    ax.legend(frameon=False, ncol=4, fontsize=8)
    save(fig, "10_format_performance_by_category.png")


# 11 - cold vs warm
def fig_cache():
    cold = summary("pageLoadTime", "cold")
    warm = summary("pageLoadTime", "warm")
    xs = np.arange(len(FORMATS))
    width = 0.38

    fig, ax = plt.subplots(figsize=(7, 4.2))
    ax.bar(xs - width / 2, [cold[f]["value"] for f in FORMATS], width,
           label="Cold", color="#4C72B0", edgecolor="#222", linewidth=0.6)
    ax.bar(xs + width / 2, [warm[f]["value"] for f in FORMATS], width,
           label="Warm", color="#DD8452", edgecolor="#222", linewidth=0.6)
    ax.set_xticks(xs)
    ax.set_xticklabels([LABEL[f] for f in FORMATS])
    ax.set_ylabel("Page load time (ms)")
    ax.set_title("Cold-cache versus warm-cache page load time")
    ax.legend(frameon=False)
    save(fig, "11_cold_vs_warm_comparison.png")


def main() -> int:
    fig_file_size()
    fig_transfer_size()
    fig_page_load("cold", "03_cold_page_load_time.png",
                  "Cold-cache page load time by format")
    fig_page_load("warm", "04_warm_page_load_time.png",
                  "Warm-cache page load time by format")
    fig_fcp("cold", "05_cold_fcp.png", "Cold-cache First Contentful Paint by format")
    fig_fcp("warm", "06_warm_fcp.png", "Warm-cache First Contentful Paint by format")
    fig_lcp()
    fig_validity()
    fig_image_duration()
    fig_category()
    fig_cache()

    count = len(list(FIGURES.glob("*.png")))
    print(f"Figures in {FIGURES}: {count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

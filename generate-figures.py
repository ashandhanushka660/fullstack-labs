#!/usr/bin/env python3
"""
Generate research figures for the final ImageBench v2 experiment.

Uses matplotlib only (no seaborn). All figures are saved under
website/results/figures/ at 200 dpi.

Inputs:
    final_statistical_summary.csv
    compression_summary.csv
    image_quality_results.csv
    lcp_validity.csv
"""

import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"
FIGURES = RESULTS / "figures"
FIGURES.mkdir(parents=True, exist_ok=True)

FORMATS = ["jpeg", "png", "webp", "avif"]
LABELS = {"jpeg": "JPEG", "png": "PNG", "webp": "WebP", "avif": "AVIF"}
COLORS = {"jpeg": "#3B6EA8", "png": "#D17A22", "webp": "#2E8B57", "avif": "#B23A48"}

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


def read_csv(path):
    with Path(path).open(newline="", encoding="utf-8") as handle:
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


SUMMARY = read_csv(RESULTS / "final_statistical_summary.csv")
COMPRESSION = read_csv(RESULTS / "compression_summary.csv")
QUALITY = read_csv(RESULTS / "image_quality_results.csv")
VALIDITY = read_csv(RESULTS / "lcp_validity.csv")


def summary_value(fmt, mode, metric, field):
    for row in SUMMARY:
        if row["format"] == LABELS[fmt] and row["cacheMode"] == mode and row["metric"] == metric:
            return number(row[field])
    return None


def summary_row(fmt, mode, metric):
    for row in SUMMARY:
        if row["format"] == LABELS[fmt] and row["cacheMode"] == mode and row["metric"] == metric:
            return row
    return None


def save(fig, filename):
    path = FIGURES / filename
    fig.savefig(path)
    plt.close(fig)
    print("Wrote:", path)


def bar_metric(mode, metric, ylabel, title, filename, note=None):
    means = []
    errors_low = []
    errors_high = []
    counts = []

    for fmt in FORMATS:
        row = summary_row(fmt, mode, metric)

        if row is None:
            means.append(0)
            errors_low.append(0)
            errors_high.append(0)
            counts.append(0)
            continue

        mean = number(row["mean"]) or 0
        sd = number(row["sd"]) or 0
        ci_low = number(row["ci95_low"])
        ci_high = number(row["ci95_high"])

        means.append(mean)
        if ci_low is not None and ci_high is not None:
            errors_low.append(max(0, mean - ci_low))
            errors_high.append(max(0, ci_high - mean))
        else:
            errors_low.append(sd)
            errors_high.append(sd)
        counts.append(int(float(row["n"])))

    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    x = np.arange(len(FORMATS))
    bars = ax.bar(
        x, means, width=0.62,
        color=[COLORS[fmt] for fmt in FORMATS],
        edgecolor="black", linewidth=0.6,
        yerr=[errors_low, errors_high], capsize=5,
        error_kw={"elinewidth": 1, "ecolor": "#333333"}
    )

    for index, (bar, mean, count) in enumerate(zip(bars, means, counts)):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            mean + errors_high[index],
            f"{mean:.1f}\n(n={count})",
            ha="center", va="bottom", fontsize=8
        )

    ax.set_xticks(x)
    ax.set_xticklabels([LABELS[fmt] for fmt in FORMATS])
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.set_ylim(0, max(means) * 1.28 if max(means) > 0 else 1)

    if note:
        ax.text(
            0.02, 0.96, note, transform=ax.transAxes,
            ha="left", va="top", fontsize=8,
            bbox={"boxstyle": "round,pad=0.3", "facecolor": "#F4F4F4", "edgecolor": "#CCCCCC"}
        )

    save(fig, filename)


# --------------------------------------------------
# 1. File size
# --------------------------------------------------

comp_by_label = {row["format"]: row for row in COMPRESSION}
totals = [number(comp_by_label[LABELS[fmt]]["total_compressed_bytes"]) for fmt in FORMATS]

fig, ax = plt.subplots(figsize=(7.2, 4.6))
x = np.arange(len(FORMATS))
bars = ax.bar(
    x, totals, width=0.62,
    color=[COLORS[fmt] for fmt in FORMATS],
    edgecolor="black", linewidth=0.6
)

for bar, total in zip(bars, totals):
    ax.text(
        bar.get_x() + bar.get_width() / 2,
        bar.get_height(),
        f"{total:,.0f} B\n({total / 1024:.1f} KiB)",
        ha="center", va="bottom", fontsize=8
    )

# Per-image points
rng = np.random.default_rng(7)
for position, fmt in enumerate(FORMATS):
    sizes = [
        number(row["compressed_size_bytes"])
        for row in QUALITY if row["format"] == LABELS[fmt]
    ]
    jitter = rng.uniform(-0.13, 0.13, size=len(sizes))
    ax.scatter(
        position + jitter, sizes, s=18,
        color="black", alpha=0.55, zorder=3, linewidths=0
    )

ax.set_xticks(x)
ax.set_xticklabels([LABELS[fmt] for fmt in FORMATS])
ax.set_ylabel("Total encoded size for 10 images (bytes)")
ax.set_title("Total encoded image size by format")
ax.set_ylim(0, max(totals) * 1.22)
ax.text(
    0.02, 0.96,
    "Bars: total of 10 images. Dots: individual images.",
    transform=ax.transAxes, ha="left", va="top", fontsize=8,
    bbox={"boxstyle": "round,pad=0.3", "facecolor": "#F4F4F4", "edgecolor": "#CCCCCC"}
)
save(fig, "file_size_comparison.png")

# --------------------------------------------------
# 2. Compression savings vs original PNG
# --------------------------------------------------

original_total = sum(number(row["original_size_bytes"]) for row in QUALITY if row["format"] == "JPEG")
savings = [
    (1 - number(comp_by_label[LABELS[fmt]]["total_compressed_bytes"]) / original_total) * 100
    for fmt in FORMATS
]

fig, ax = plt.subplots(figsize=(7.2, 4.4))
bars = ax.bar(
    x, savings, width=0.62,
    color=[COLORS[fmt] for fmt in FORMATS],
    edgecolor="black", linewidth=0.6
)
ax.axhline(0, color="black", linewidth=0.8)

for bar, saving in zip(bars, savings):
    va = "bottom" if saving >= 0 else "top"
    ax.text(
        bar.get_x() + bar.get_width() / 2,
        saving,
        f"{saving:+.1f}%",
        ha="center", va=va, fontsize=9
    )

ax.set_xticks(x)
ax.set_xticklabels([LABELS[fmt] for fmt in FORMATS])
ax.set_ylabel("Change relative to original PNG total (%)")
ax.set_title("Compression saving relative to the 10 original PNGs")
ax.set_ylim(min(savings) * 1.25, max(savings) * 1.55)
ax.text(
    0.02, 0.96,
    f"Original PNG total: {original_total:,.0f} bytes. Positive = smaller.",
    transform=ax.transAxes, ha="left", va="top", fontsize=8,
    bbox={"boxstyle": "round,pad=0.3", "facecolor": "#F4F4F4", "edgecolor": "#CCCCCC"}
)
save(fig, "compression_savings.png")

# --------------------------------------------------
# 3-6. Page load and FCP
# --------------------------------------------------

bar_metric(
    "cold", "pageLoadTime", "Page load time (ms)",
    "Cold-cache page load time by format",
    "cold_page_load_time.png",
    "Mean with 95% CI. Fresh browser context per measurement."
)
bar_metric(
    "warm", "pageLoadTime", "Page load time (ms)",
    "Warm-cache page load time by format",
    "warm_page_load_time.png",
    "Mean with 95% CI. Image primed in the same context before measurement."
)
bar_metric(
    "cold", "fcp", "First Contentful Paint (ms)",
    "Cold-cache First Contentful Paint by format",
    "cold_fcp.png",
    "Mean with 95% CI. Empty page: first paint is the image."
)
bar_metric(
    "warm", "fcp", "First Contentful Paint (ms)",
    "Warm-cache First Contentful Paint by format",
    "warm_fcp.png",
    "Mean with 95% CI. Empty page: first paint is the image."
)

# --------------------------------------------------
# 7. Valid LCP comparison
# --------------------------------------------------

fig, ax = plt.subplots(figsize=(7.6, 4.6))
width = 0.36
cold = [summary_value(fmt, "cold", "lcp", "mean") or 0 for fmt in FORMATS]
warm = [summary_value(fmt, "warm", "lcp", "mean") or 0 for fmt in FORMATS]

cold_err_low = []
cold_err_high = []
warm_err_low = []
warm_err_high = []

for fmt in FORMATS:
    for mode, low, high in (
        ("cold", cold_err_low, cold_err_high),
        ("warm", warm_err_low, warm_err_high),
    ):
        row = summary_row(fmt, mode, "lcp")
        mean = number(row["mean"]) if row else None
        ci_low = number(row["ci95_low"]) if row else None
        ci_high = number(row["ci95_high"]) if row else None
        if mean is None:
            low.append(0)
            high.append(0)
        else:
            low.append(max(0, mean - ci_low) if ci_low is not None else 0)
            high.append(max(0, ci_high - mean) if ci_high is not None else 0)

ax.bar(
    x - width / 2, cold, width,
    label="Cold cache", color=[COLORS[fmt] for fmt in FORMATS],
    edgecolor="black", linewidth=0.6, alpha=0.95,
    yerr=[cold_err_low, cold_err_high], capsize=4
)
ax.bar(
    x + width / 2, warm, width,
    label="Warm cache", color=[COLORS[fmt] for fmt in FORMATS],
    edgecolor="black", linewidth=0.6, alpha=0.55, hatch="//",
    yerr=[warm_err_low, warm_err_high], capsize=4
)

for position, (cold_value, warm_value) in enumerate(zip(cold, warm)):
    cold_top = cold_value + (cold_err_high[position] if cold_err_high[position] else 0)
    warm_top = warm_value + (warm_err_high[position] if warm_err_high[position] else 0)
    ax.text(position - width / 2, cold_top, f"{cold_value:.0f}", ha="center", va="bottom", fontsize=8)
    ax.text(position + width / 2, warm_top, f"{warm_value:.0f}", ha="center", va="bottom", fontsize=8)

ax.set_xticks(x)
ax.set_xticklabels([LABELS[fmt] for fmt in FORMATS])
ax.set_ylabel("Largest Contentful Paint (ms)")
ax.set_title("Valid image LCP by format and cache mode")
ax.set_ylim(0, max(cold + warm) * 1.3)

ax.text(
    0.02, 0.96,
    "Valid image LCP candidates: 200/200 for every format",
    transform=ax.transAxes, ha="left", va="top", fontsize=8,
    bbox={"boxstyle": "round,pad=0.3", "facecolor": "#F4F4F4", "edgecolor": "#CCCCCC"}
)
ax.legend(frameon=False, loc="upper right", fontsize=8)
save(fig, "valid_lcp_comparison.png")

# --------------------------------------------------
# 8-9. Image resource duration
# --------------------------------------------------

bar_metric(
    "cold", "imageLoadTime", "Image resource duration (ms)",
    "Cold-cache image resource duration by format",
    "cold_image_resource_duration.png",
    "Mean with 95% CI. Resource Timing duration, not pure download time."
)
bar_metric(
    "warm", "imageLoadTime", "Image resource duration (ms)",
    "Warm-cache image resource duration by format",
    "warm_image_resource_duration.png",
    "Mean with 95% CI. Resource Timing duration, not pure download time."
)

# --------------------------------------------------
# 10. Transfer size
# --------------------------------------------------

fig, ax = plt.subplots(figsize=(7.6, 4.6))
cold_transfer = [summary_value(fmt, "cold", "transferSize", "mean") or 0 for fmt in FORMATS]
warm_transfer = [summary_value(fmt, "warm", "transferSize", "mean") or 0 for fmt in FORMATS]

cold_err = []
for fmt in FORMATS:
    row = summary_row(fmt, "cold", "transferSize")
    mean = number(row["mean"]) if row else 0
    ci_low = number(row["ci95_low"]) if row else None
    ci_high = number(row["ci95_high"]) if row else None
    cold_err.append(max(0, mean - ci_low) if ci_low is not None else 0)

ax.bar(
    x - width / 2, cold_transfer, width,
    color=[COLORS[fmt] for fmt in FORMATS],
    edgecolor="black", linewidth=0.6,
    yerr=cold_err, capsize=4, label="Cold cache"
)
ax.bar(
    x + width / 2, warm_transfer, width,
    color=[COLORS[fmt] for fmt in FORMATS],
    edgecolor="black", linewidth=0.6, alpha=0.55, hatch="//",
    label="Warm cache"
)

for position, value in enumerate(cold_transfer):
    ax.text(
        position - width / 2, value + cold_err[position],
        f"{value:,.0f}", ha="center", va="bottom", fontsize=8
    )

ax.set_xticks(x)
ax.set_xticklabels([LABELS[fmt] for fmt in FORMATS])
ax.set_ylabel("Mean transfer size (bytes)")
ax.set_title("Image transfer size by format and cache mode")
ax.set_ylim(0, max(cold_transfer) * 1.35)
ax.text(
    0.02, 0.96,
    "Warm-cache transferSize = 0 for all formats (cache indicator).",
    transform=ax.transAxes, ha="left", va="top", fontsize=8,
    bbox={"boxstyle": "round,pad=0.3", "facecolor": "#F4F4F4", "edgecolor": "#CCCCCC"}
)
ax.legend(frameon=False, loc="upper right", fontsize=8)
save(fig, "transfer_size_comparison.png")

# --------------------------------------------------
# 11. PSNR
# --------------------------------------------------

fig, ax = plt.subplots(figsize=(7.4, 4.6))
psnr_means = []
psnr_min = []
psnr_max = []

for fmt in FORMATS:
    label = LABELS[fmt]
    values = [number(row["psnr_db"]) for row in QUALITY if row["format"] == label]
    values = [value for value in values if value is not None]
    if values:
        psnr_means.append(float(np.mean(values)))
        psnr_min.append(float(np.min(values)))
        psnr_max.append(float(np.max(values)))
    else:
        psnr_means.append(None)
        psnr_min.append(None)
        psnr_max.append(None)

finite_positions = [index for index, value in enumerate(psnr_means) if value is not None]
finite_values = [psnr_means[index] for index in finite_positions]

ax.bar(
    finite_positions, finite_values, width=0.62,
    color=[COLORS[FORMATS[index]] for index in finite_positions],
    edgecolor="black", linewidth=0.6,
    yerr=[
        [psnr_means[index] - psnr_min[index] for index in finite_positions],
        [psnr_max[index] - psnr_means[index] for index in finite_positions],
    ],
    capsize=5
)

# Per-image points
for index, fmt in enumerate(FORMATS):
    label = LABELS[fmt]
    values = [number(row["psnr_db"]) for row in QUALITY if row["format"] == label]
    values = [value for value in values if value is not None]
    jitter = rng.uniform(-0.13, 0.13, size=len(values))
    ax.scatter(index + jitter, values, s=18, color="black", alpha=0.55, zorder=3, linewidths=0)

png_index = FORMATS.index("png")
ax.text(
    png_index, 40,
    "PNG is lossless\n(no finite PSNR)",
    ha="center", va="center", fontsize=8, style="italic",
    bbox={"boxstyle": "round,pad=0.3", "facecolor": "#FFF6E5", "edgecolor": "#D17A22"}
)

ax.set_xticks(x)
ax.set_xticklabels([LABELS[fmt] for fmt in FORMATS])
ax.set_ylabel("PSNR (dB)")
ax.set_title("PSNR by format (higher is better)")
if finite_values:
    ax.set_ylim(0, max(finite_values) * 1.25)
ax.text(
    0.02, 0.96,
    "Bars: mean of 10 images; whiskers: min–max; dots: individual images.",
    transform=ax.transAxes, ha="left", va="top", fontsize=8,
    bbox={"boxstyle": "round,pad=0.3", "facecolor": "#F4F4F4", "edgecolor": "#CCCCCC"}
)
save(fig, "psnr_comparison.png")

# --------------------------------------------------
# 12. SSIM
# --------------------------------------------------

fig, ax = plt.subplots(figsize=(7.4, 4.6))
ssim_means = []
ssim_min = []
ssim_max = []

for fmt in FORMATS:
    label = LABELS[fmt]
    values = [number(row["ssim"]) for row in QUALITY if row["format"] == label]
    values = [value for value in values if value is not None]
    ssim_means.append(float(np.mean(values)))
    ssim_min.append(float(np.min(values)))
    ssim_max.append(float(np.max(values)))

ax.bar(
    x, ssim_means, width=0.62,
    color=[COLORS[fmt] for fmt in FORMATS],
    edgecolor="black", linewidth=0.6,
    yerr=[
        [ssim_means[index] - ssim_min[index] for index in range(len(FORMATS))],
        [ssim_max[index] - ssim_means[index] for index in range(len(FORMATS))],
    ],
    capsize=5
)

for index, fmt in enumerate(FORMATS):
    label = LABELS[fmt]
    values = [number(row["ssim"]) for row in QUALITY if row["format"] == label]
    values = [value for value in values if value is not None]
    jitter = rng.uniform(-0.13, 0.13, size=len(values))
    ax.scatter(index + jitter, values, s=18, color="black", alpha=0.55, zorder=3, linewidths=0)

for position, value in enumerate(ssim_means):
    ax.text(position, value, f"{value:.4f}", ha="center", va="bottom", fontsize=8)

ax.set_xticks(x)
ax.set_xticklabels([LABELS[fmt] for fmt in FORMATS])
ax.set_ylabel("SSIM (higher is better)")
ax.set_title("SSIM by format")
ax.set_ylim(0, 1.12)
ax.text(
    0.02, 0.96,
    "Bars: mean of 10 images; whiskers: min–max; dots: individual images.",
    transform=ax.transAxes, ha="left", va="top", fontsize=8,
    bbox={"boxstyle": "round,pad=0.3", "facecolor": "#F4F4F4", "edgecolor": "#CCCCCC"}
)
save(fig, "ssim_comparison.png")

# --------------------------------------------------
# Extra: LCP validity
# --------------------------------------------------

fig, ax = plt.subplots(figsize=(7.2, 4.2))
valid_counts = []
invalid_counts = []

for fmt in FORMATS:
    rows = [row for row in VALIDITY if row["format"] == LABELS[fmt]]
    valid_counts.append(sum(int(float(row["validImageLcp"])) for row in rows))
    invalid_counts.append(sum(
        int(float(row["totalSuccessRecords"])) - int(float(row["validImageLcp"]))
        for row in rows
    ))

ax.bar(x, valid_counts, width=0.62, color="#2E8B57", edgecolor="black", linewidth=0.6, label="Valid image LCP")
ax.bar(x, invalid_counts, width=0.62, bottom=valid_counts, color="#B23A48", edgecolor="black", linewidth=0.6, label="Anomaly")

for position, (valid, invalid) in enumerate(zip(valid_counts, invalid_counts)):
    ax.text(position, valid + invalid / 2 if invalid else valid, f"{valid} valid\n{invalid} anomaly",
            ha="center", va="center", fontsize=8, color="white" if invalid else "black")

ax.set_xticks(x)
ax.set_xticklabels([LABELS[fmt] for fmt in FORMATS])
ax.set_ylabel("Measurements")
ax.set_title("LCP candidate validity by format (cold + warm)")
ax.set_ylim(0, 230)
ax.legend(frameon=False, loc="upper right", fontsize=8)
save(fig, "lcp_validity_by_format.png")

print("\nAll figures generated in", FIGURES)

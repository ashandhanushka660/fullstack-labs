#!/usr/bin/env python3
"""
Image quality and compression analysis for ImageBench.

Reference: the original PNG in dataset/original/.
Test:     the corrected variants in dataset/converted_v2/.

PSNR and SSIM are computed on RGB pixels after compositing both reference and
test image onto a white background. This is necessary because JPEG and AVIF in
this pipeline do not carry alpha, while PNG and WebP do for the one source
image that contains transparency. Alpha preservation is reported separately.

Outputs (website/results/):
    image_quality_results.csv
    compression_summary.csv
    image_quality_analysis.md
"""

import csv
import math
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

ROOT = Path(__file__).resolve().parent
ORIGINAL = ROOT.parent / "dataset" / "original"
CONVERTED = ROOT.parent / "dataset" / "converted_v2"
RESULTS = ROOT / "results"

FORMATS = ["jpeg", "png", "webp", "avif"]
EXTENSION = {"jpeg": "jpg", "png": "png", "webp": "webp", "avif": "avif"}
FORMAT_LABEL = {"jpeg": "JPEG", "png": "PNG", "webp": "WebP", "avif": "AVIF"}

WHITE = (255, 255, 255)


def flatten_on_white(image: Image.Image) -> np.ndarray:
    """Return an H x W x 3 float64 RGB array composited on white."""
    rgba = image.convert("RGBA")
    background = Image.new("RGBA", rgba.size, WHITE + (255,))
    composited = Image.alpha_composite(background, rgba).convert("RGB")
    return np.asarray(composited, dtype=np.float64)


def mse_psnr(reference: np.ndarray, test: np.ndarray) -> tuple[float, float]:
    difference = reference - test
    mse = float(np.mean(difference * difference))

    if mse == 0:
        return 0.0, math.inf

    return mse, 10.0 * math.log10((255.0 * 255.0) / mse)


def ssim(reference: np.ndarray, test: np.ndarray) -> float:
    """
    Mean SSIM over the three RGB channels using an 11 x 11 Gaussian window
    (sigma = 1.5), the standard Wang et al. constants for 8-bit images.
    """
    window_sigma = 1.5
    c1 = (0.01 * 255.0) ** 2
    c2 = (0.03 * 255.0) ** 2

    channel_scores = []

    for channel in range(3):
        a = reference[:, :, channel]
        b = test[:, :, channel]

        mu_a = gaussian_filter(a, sigma=window_sigma, mode="reflect")
        mu_b = gaussian_filter(b, sigma=window_sigma, mode="reflect")

        mu_a_sq = mu_a * mu_a
        mu_b_sq = mu_b * mu_b
        mu_ab = mu_a * mu_b

        sigma_a_sq = gaussian_filter(a * a, sigma=window_sigma, mode="reflect") - mu_a_sq
        sigma_b_sq = gaussian_filter(b * b, sigma=window_sigma, mode="reflect") - mu_b_sq
        sigma_ab = gaussian_filter(a * b, sigma=window_sigma, mode="reflect") - mu_ab

        numerator = (2.0 * mu_ab + c1) * (2.0 * sigma_ab + c2)
        denominator = (mu_a_sq + mu_b_sq + c1) * (sigma_a_sq + sigma_b_sq + c2)

        channel_scores.append(float(np.mean(numerator / denominator)))

    return float(np.mean(channel_scores))


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)

    originals = sorted(ORIGINAL.glob("*.png"))
    if len(originals) != 10:
        raise SystemExit(f"Expected 10 originals, found {len(originals)}")

    rows = []

    for original_path in originals:
        with Image.open(original_path) as opened:
            opened.load()
            reference_image = opened.copy()
            reference_mode = reference_image.mode
            reference_alpha = "A" in reference_image.getbands() or "transparency" in reference_image.info
            reference_pixels = flatten_on_white(reference_image)
            width, height = reference_image.size

        for fmt in FORMATS:
            test_path = CONVERTED / fmt / f"{original_path.stem}.{EXTENSION[fmt]}"

            with Image.open(test_path) as opened:
                opened.load()
                test_image = opened.copy()
                test_mode = test_image.mode
                test_alpha = "A" in test_image.getbands()
                test_pixels = flatten_on_white(test_image)
                test_size = test_image.size

            if test_size != (width, height):
                raise SystemExit(f"Dimension mismatch: {test_path} {test_size}")

            mse, psnr_value = mse_psnr(reference_pixels, test_pixels)
            ssim_value = ssim(reference_pixels, test_pixels)

            original_bytes = original_path.stat().st_size
            compressed_bytes = test_path.stat().st_size

            rows.append({
                "image": original_path.name,
                "format": FORMAT_LABEL[fmt],
                "width": width,
                "height": height,
                "colour_mode": test_mode,
                "decoded_has_alpha": test_alpha,
                "source_colour_mode": reference_mode,
                "source_has_alpha": reference_alpha,
                "original_size_bytes": original_bytes,
                "compressed_size_bytes": compressed_bytes,
                "compression_ratio": round(original_bytes / compressed_bytes, 4),
                "size_reduction_percent": round((1 - compressed_bytes / original_bytes) * 100, 3),
                "mse": round(mse, 6),
                "psnr_db": None if math.isinf(psnr_value) else round(psnr_value, 4),
                "ssim": round(ssim_value, 6),
                "pixels_identical": bool(mse == 0.0),
                "quality_note": (
                    "Lossless pixels identical to the original"
                    if mse == 0.0
                    else "Lossy; RGB compared after white compositing"
                ),
            })

    quality_csv = RESULTS / "image_quality_results.csv"
    with quality_csv.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    # ------------------------------------------------
    # Compression summary by format
    # ------------------------------------------------

    summary_rows = []

    for fmt in FORMATS:
        label = FORMAT_LABEL[fmt]
        group = [row for row in rows if row["format"] == label]

        total_original = sum(row["original_size_bytes"] for row in group)
        total_compressed = sum(row["compressed_size_bytes"] for row in group)
        psnr_values = [row["psnr_db"] for row in group if row["psnr_db"] is not None]
        ssim_values = [row["ssim"] for row in group]

        summary_rows.append({
            "format": label,
            "images": len(group),
            "total_original_bytes": total_original,
            "total_compressed_bytes": total_compressed,
            "total_compression_ratio": round(total_original / total_compressed, 4),
            "total_size_reduction_percent": round((1 - total_compressed / total_original) * 100, 3),
            "mean_size_reduction_percent": round(
                float(np.mean([row["size_reduction_percent"] for row in group])), 3
            ),
            "mean_psnr_db": round(float(np.mean(psnr_values)), 4) if psnr_values else None,
            "min_psnr_db": round(float(np.min(psnr_values)), 4) if psnr_values else None,
            "max_psnr_db": round(float(np.max(psnr_values)), 4) if psnr_values else None,
            "mean_ssim": round(float(np.mean(ssim_values)), 6),
            "min_ssim": round(float(np.min(ssim_values)), 6),
            "max_ssim": round(float(np.max(ssim_values)), 6),
            "mean_bits_per_pixel": round(
                float(np.mean([
                    (row["compressed_size_bytes"] * 8) / (row["width"] * row["height"])
                    for row in group
                ])), 6
            ),
            "lossless_images": sum(1 for row in group if row["pixels_identical"]),
            "alpha_preserved_images": sum(1 for row in group if row["decoded_has_alpha"]),
            "quality_setting": {
                "jpeg": "Quality 85, optimize, progressive",
                "png": "Lossless, optimize=True",
                "webp": "Quality 80, method 6",
                "avif": "libaom-av1 CRF 30, yuv420p",
            }[fmt],
        })

    compression_csv = RESULTS / "compression_summary.csv"
    with compression_csv.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary_rows[0].keys()))
        writer.writeheader()
        writer.writerows(summary_rows)

    # ------------------------------------------------
    # Markdown report
    # ------------------------------------------------

    def fmt_int(value: int) -> str:
        return f"{value:,}"

    lines = []
    lines.append("# Image Quality and Compression Analysis")
    lines.append("")
    lines.append("## Scope and method")
    lines.append("")
    lines.append(
        "This analysis measures each corrected variant in `dataset/converted_v2/` against "
        "the original PNG in `dataset/original/`. The original images are 1200 x 800 pixels. "
        "PSNR and SSIM were computed on RGB samples after compositing both the reference and "
        "the test image onto an opaque white background. Compositing is required for a like-for-like "
        "comparison because JPEG and AVIF in this pipeline do not carry alpha, while PNG and WebP "
        "do for the single source image that contains transparency. Alpha preservation is reported "
        "separately and is not captured by the RGB quality metrics."
    )
    lines.append("")
    lines.append(
        "The nominal encoder settings are format-specific and are **not** quality-equivalent: "
        "JPEG quality 85, WebP quality 80, AVIF CRF 30, and PNG lossless. The measured PSNR/SSIM "
        "values show the actual quality obtained at those settings; they should not be read as a "
        "comparison of formats at equal perceptual quality."
    )
    lines.append("")
    lines.append("## Compression summary")
    lines.append("")
    lines.append(
        "| Format | Total original (bytes) | Total compressed (bytes) | Compression ratio | "
        "Total size reduction | Mean PSNR (dB) | Mean SSIM | Mean bits/pixel | Encoder setting |"
    )
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---|")

    for row in summary_rows:
        psnr_text = f"{row['mean_psnr_db']:.2f}" if row["mean_psnr_db"] is not None else "infinite (lossless)"
        lines.append(
            f"| {row['format']} | {fmt_int(row['total_original_bytes'])} | "
            f"{fmt_int(row['total_compressed_bytes'])} | {row['total_compression_ratio']:.3f} | "
            f"{row['total_size_reduction_percent']:.2f}% | {psnr_text} | "
            f"{row['mean_ssim']:.4f} | {row['mean_bits_per_pixel']:.4f} | {row['quality_setting']} |"
        )

    lines.append("")
    lines.append("## Per-image results")
    lines.append("")
    lines.append("| Image | Format | Bytes | Reduction vs original | PSNR (dB) | SSIM | Pixels identical |")
    lines.append("|---|---|---:|---:|---:|---:|---|")

    for row in sorted(rows, key=lambda item: (item["image"], FORMATS.index(next(
        key for key, value in FORMAT_LABEL.items() if value == item["format"]
    )))):
        psnr_text = f"{row['psnr_db']:.2f}" if row["psnr_db"] is not None else "infinite"
        lines.append(
            f"| {row['image']} | {row['format']} | {fmt_int(row['compressed_size_bytes'])} | "
            f"{row['size_reduction_percent']:.2f}% | {psnr_text} | {row['ssim']:.4f} | "
            f"{'yes' if row['pixels_identical'] else 'no'} |"
        )

    lines.append("")
    lines.append("## Interpretation")
    lines.append("")

    by_format = {row["format"]: row for row in summary_rows}
    smallest = min(summary_rows, key=lambda row: row["total_compressed_bytes"])
    largest_saving = max(summary_rows, key=lambda row: row["total_size_reduction_percent"])
    best_quality = max(
        [row for row in summary_rows if row["mean_psnr_db"] is not None],
        key=lambda row: row["mean_psnr_db"]
    )

    lines.append(
        f"- **Smallest total encoded size:** {smallest['format']} "
        f"({fmt_int(smallest['total_compressed_bytes'])} bytes across 10 images)."
    )
    lines.append(
        f"- **Largest reduction relative to the original PNGs:** {largest_saving['format']} "
        f"({largest_saving['total_size_reduction_percent']:.2f}%)."
    )
    lines.append(
        f"- **Highest mean PSNR among the lossy formats:** {best_quality['format']} "
        f"({best_quality['mean_psnr_db']:.2f} dB). PNG is lossless and therefore has no finite PSNR."
    )
    lines.append(
        f"- JPEG produced {fmt_int(by_format['JPEG']['total_compressed_bytes'])} bytes, which is "
        f"{by_format['JPEG']['total_compressed_bytes'] / by_format['PNG']['total_compressed_bytes']:.2f}x "
        "the size of the lossless PNG set. This is expected for these synthetic, flat-colour "
        "illustrations and is not representative of photographic content."
    )
    lines.append(
        f"- AVIF produced the smallest encoded set, but its mean SSIM "
        f"({by_format['AVIF']['mean_ssim']:.4f}) and mean PSNR "
        f"({by_format['AVIF']['mean_psnr_db']:.2f} dB) are not identical to PNG's lossless result. "
        "Its lower PSNR partly reflects genuine lossy compression at CRF 30 and partly the "
        "different sharpness/smoothing behaviour of AV1 on synthetic flat graphics."
    )
    lines.append("")
    lines.append("## Limitations")
    lines.append("")
    lines.append(
        "- The dataset is synthetic/procedural, not photographic. Flat regions and sharp geometric "
        "edges favour lossless PNG and penalise JPEG, and they also change how AVIF and WebP behave. "
        "The absolute compression ratios therefore do not transfer directly to real photographs."
    )
    lines.append(
        "- PSNR and SSIM are full-reference pixel metrics. They do not measure perceived quality, "
        "and they are sensitive to the white compositing used for transparency."
    )
    lines.append(
        "- The encoder settings differ by format and are not quality-matched. A quality-matched "
        "comparison (for example, equal SSIM or equal bits-per-pixel) would require a separate "
        "rate-distortion experiment and was not performed here."
    )
    lines.append(
        "- Only one transparent source image exists. Alpha handling conclusions are therefore "
        "anecdotal rather than statistical."
    )
    lines.append("")

    report = RESULTS / "image_quality_analysis.md"
    report.write_text("\n".join(lines), encoding="utf-8")

    print("Wrote:", quality_csv)
    print("Wrote:", compression_csv)
    print("Wrote:", report)
    for row in summary_rows:
        print(row["format"], row["total_compressed_bytes"], row["mean_psnr_db"], row["mean_ssim"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

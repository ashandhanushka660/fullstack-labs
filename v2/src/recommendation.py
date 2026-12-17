#!/usr/bin/env python3
"""
ImageBench V2 - format recommendation analysis.

Builds a transparent, evidence-labelled recommendation from the measured
outputs. It deliberately does not select the format with the smallest file:
encoded size is one criterion among several, and several criteria are
assumptions rather than measurements.

Inputs (../reports/)
    compression_summary.csv        encoded size and PSNR/SSIM
    statistical_summary.csv        transfer size, FCP, LCP (cold and warm)
    paired_image_means.csv         per-image cold LCP for category analysis
    conversion_audit.json          alpha preservation in this pipeline

Outputs
    recommendation_matrix.csv      per-format measured criteria and scores
    recommendation_scenarios.csv   recommendation per scenario
    RECOMMENDATION_ANALYSIS.md

Usage
    /home/ashan/research paper assingment/research/.venv/bin/python src/recommendation.py
"""

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"

FORMATS = ["jpeg", "png", "webp", "avif"]
LABEL = {"jpeg": "JPEG", "png": "PNG", "webp": "WebP", "avif": "AVIF"}

# Criteria weights for the measured score. Equal weights are a stated design
# choice, not a measurement; the sensitivity note reports how the ranking
# behaves if size dominates.
WEIGHTS = {
    "encodedSize": 0.20,
    "transferSize": 0.20,
    "coldFcp": 0.20,
    "coldLcp": 0.20,
    "quality": 0.20,
}


def read(name):
    with (REPORTS / name).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def number(text):
    text = (text or "").strip()
    return None if text in {"", "None", "nan"} else float(text)


def metric(rows, fmt, cache, name):
    for row in rows:
        if row["formatKey"] == fmt and row["cacheMode"] == cache and row["metric"] == name:
            return number(row["mean"])
    return None


def normalise(values, higher_is_better=False):
    """Min-max normalise to 0..1; 1 is always best."""
    present = [v for v in values.values() if v is not None]
    if not present:
        return {k: None for k in values}
    low, high = min(present), max(present)
    if high == low:
        return {k: 1.0 for k in values}
    result = {}
    for key, val in values.items():
        if val is None:
            result[key] = None
        elif higher_is_better:
            result[key] = (val - low) / (high - low)
        else:
            result[key] = (high - val) / (high - low)
    return result


def main() -> int:
    compression = read("compression_summary.csv")
    summary = read("statistical_summary.csv")
    paired = read("paired_image_means.csv")
    audit = json.loads((REPORTS / "conversion_audit.json").read_text(encoding="utf-8"))

    measured = {}

    for fmt in FORMATS:
        row = next(r for r in compression if r["format"].lower() == fmt)
        info = audit["transparency"]["formats"][fmt]
        measured[fmt] = {
            "totalBytes": int(row["total_compressed_bytes"]),
            "averageBytes": int(row["total_compressed_bytes"]) / 10,
            "totalReductionVsPngPercent": number(row["total_size_reduction_percent"]),
            "meanPsnr": number(row["mean_psnr_db"]),
            "meanSsim": number(row["mean_ssim"]),
            "transferCold": metric(summary, fmt, "cold", "transferSize"),
            "fcpCold": metric(summary, fmt, "cold", "fcp"),
            "lcpCold": metric(summary, fmt, "cold", "lcp"),
            "fcpWarm": metric(summary, fmt, "warm", "fcp"),
            "lcpWarm": metric(summary, fmt, "warm", "lcp"),
            "preservesAlpha": bool(info["carriesAlpha"]),
            "lossless": fmt == "png",
        }

    # Quality score: SSIM is defined for every format except PNG, which is
    # lossless (SSIM 1.0 by construction).
    scores = {
        "encodedSize": normalise({f: measured[f]["totalBytes"] for f in FORMATS}),
        "transferSize": normalise({f: measured[f]["transferCold"] for f in FORMATS}),
        "coldFcp": normalise({f: measured[f]["fcpCold"] for f in FORMATS}),
        "coldLcp": normalise({f: measured[f]["lcpCold"] for f in FORMATS}),
        "quality": normalise({f: measured[f]["meanSsim"] for f in FORMATS},
                             higher_is_better=True),
    }

    composite = {}
    for fmt in FORMATS:
        total = 0.0
        for key, weight in WEIGHTS.items():
            value = scores[key].get(fmt)
            total += weight * (value if value is not None else 0.0)
        composite[fmt] = round(total, 4)

    def composite_for(weights):
        result = {}
        for fmt in FORMATS:
            total = 0.0
            for key, weight in weights.items():
                value = scores[key].get(fmt)
                total += weight * (value if value is not None else 0.0)
            result[fmt] = round(total, 4)
        return result

    variants = {
        "Equal weights (0.20 each, used above)": WEIGHTS,
        "Bytes-heavy (size 0.60, other criteria 0.10 each)": {
            "encodedSize": 0.60, "transferSize": 0.10, "coldFcp": 0.10,
            "coldLcp": 0.10, "quality": 0.10,
        },
        "Paint-heavy (FCP 0.30, LCP 0.30, size 0.20, quality 0.20)": {
            "encodedSize": 0.20, "transferSize": 0.0, "coldFcp": 0.30,
            "coldLcp": 0.30, "quality": 0.20,
        },
        "Encoded size only": {
            "encodedSize": 1.0, "transferSize": 0.0, "coldFcp": 0.0,
            "coldLcp": 0.0, "quality": 0.0,
        },
    }
    sensitivity = []
    for name, weights in variants.items():
        variant_scores = composite_for(weights)
        order = sorted(FORMATS, key=lambda f: variant_scores[f], reverse=True)
        sensitivity.append((name, [LABEL[f] for f in order], variant_scores))

    ranking = sorted(FORMATS, key=lambda f: composite[f], reverse=True)

    # Size-only ranking for contrast.
    size_ranking = sorted(FORMATS, key=lambda f: measured[f]["totalBytes"])

    # Per-category cold LCP.
    categories = {
        "Photographic": ["01_sunset_landscape", "02_mountain_lake", "03_city_night",
                         "07_food_still_life"],
        "People & product": ["04_stylized_portrait", "05_product_bottle",
                             "06_product_shoe"],
        "Illustration & graphic": ["08_floral_illustration", "09_geometric_graphic"],
        "Transparency": ["10_transparent_abstract"],
    }

    category_rows = []
    for category, images in categories.items():
        for fmt in FORMATS:
            values = [
                float(row["mean"]) for row in paired
                if row["metric"] == "lcp" and row["cacheMode"] == "cold"
                and row["format"] == LABEL[fmt] and row["image"] in images
            ]
            category_rows.append({
                "category": category,
                "format": LABEL[fmt],
                "images": len(values),
                "coldLcpMeanMs": round(sum(values) / len(values), 3) if values else None,
            })

    # Scenario decisions. `evidence` records whether the decisive criterion is
    # measured in this experiment or an engineering assumption.
    scenarios = [
        {
            "scenario": "Bytes/served data dominate (bandwidth-constrained users)",
            "recommended": "AVIF",
            "decisiveEvidence": f"smallest cold transfer "
                                f"({measured['avif']['transferCold']:.0f} B vs "
                                f"{measured['jpeg']['transferCold']:.0f} B for JPEG)",
            "evidenceType": "measured",
            "caveat": "Decode cost was higher on this CPU; validate on the target device class.",
        },
        {
            "scenario": "Low-power client or decode-sensitive page (slow CPU)",
            "recommended": "PNG",
            "decisiveEvidence": "earliest cold FCP/LCP means among the four formats "
                                "on the 2-core Celeron test machine",
            "evidenceType": "measured (this hardware only)",
            "caveat": "PNG is lossless but its bytes are larger than AVIF; the result "
                      "is specific to this CPU and dataset.",
        },
        {
            "scenario": "Lossless fidelity is mandatory",
            "recommended": "PNG",
            "decisiveEvidence": "only lossless format; PSNR/SSIM 1.0 by construction",
            "evidenceType": "measured / definitional",
            "caveat": "Larger than AVIF and WebP on every image.",
        },
        {
            "scenario": "Transparency must be preserved in this pipeline",
            "recommended": "PNG or WebP",
            "decisiveEvidence": "JPEG and AVIF variants in this dataset discard alpha "
                                "(white composite); PNG and WebP preserve it",
            "evidenceType": "measured (conversion audit)",
            "caveat": "One transparent source image only; AVIF can carry alpha in other "
                      "encoders, so this is a pipeline result, not a codec limit.",
        },
        {
            "scenario": "Broad compatibility with modern encoders available",
            "recommended": "WebP",
            "decisiveEvidence": "intermediate bytes, alpha preserved, no significant "
                                "cold LCP penalty versus PNG",
            "evidenceType": "measured",
            "caveat": "Compatibility level itself is a design assumption, not measured here.",
        },
        {
            "scenario": "Maximum compatibility / legacy clients",
            "recommended": "JPEG",
            "decisiveEvidence": "not measured; compatibility is an assumption",
            "evidenceType": "assumption",
            "caveat": "JPEG produced the largest files and lowest lossy SSIM in this dataset.",
        },
        {
            "scenario": "Flat-colour illustration or UI artwork",
            "recommended": "PNG",
            "decisiveEvidence": "PNG was smaller than JPEG on all ten images and smaller "
                                "than WebP on nine of ten, and it had the earliest cold "
                                "FCP and LCP means",
            "evidenceType": "measured (this dataset)",
            "caveat": "Does not generalise to photographs, where PNG is usually far larger.",
        },
        {
            "scenario": "Photographic content on a fast connection",
            "recommended": "Insufficient evidence",
            "decisiveEvidence": "the dataset contains no real photographs; all ten images "
                                "are procedurally generated",
            "evidenceType": "not measured",
            "caveat": "The 'Photographic' category in section 3 describes subject matter, "
                      "not image provenance. A real photographic dataset is required before "
                      "recommending a format.",
        },
    ]

    # Write matrix.
    fields = [
        "format", "totalBytes", "averageBytes", "totalReductionVsPngPercent",
        "meanPsnr", "meanSsim", "transferCold", "fcpCold", "lcpCold",
        "fcpWarm", "lcpWarm", "preservesAlpha", "lossless",
        "scoreEncodedSize", "scoreTransferSize", "scoreColdFcp", "scoreColdLcp",
        "scoreQuality", "compositeScore", "rank",
    ]
    with (REPORTS / "recommendation_matrix.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for rank, fmt in enumerate(ranking, 1):
            writer.writerow({
                "format": LABEL[fmt],
                "totalBytes": measured[fmt]["totalBytes"],
                "averageBytes": round(measured[fmt]["averageBytes"], 1),
                "totalReductionVsPngPercent": (
                    None if measured[fmt]["totalReductionVsPngPercent"] is None
                    else round(measured[fmt]["totalReductionVsPngPercent"], 3)
                ),
                "meanPsnr": measured[fmt]["meanPsnr"],
                "meanSsim": measured[fmt]["meanSsim"],
                "transferCold": measured[fmt]["transferCold"],
                "fcpCold": measured[fmt]["fcpCold"],
                "lcpCold": measured[fmt]["lcpCold"],
                "fcpWarm": measured[fmt]["fcpWarm"],
                "lcpWarm": measured[fmt]["lcpWarm"],
                "preservesAlpha": measured[fmt]["preservesAlpha"],
                "lossless": measured[fmt]["lossless"],
                "scoreEncodedSize": round(scores["encodedSize"][fmt], 4),
                "scoreTransferSize": round(scores["transferSize"][fmt], 4),
                "scoreColdFcp": round(scores["coldFcp"][fmt], 4),
                "scoreColdLcp": round(scores["coldLcp"][fmt], 4),
                "scoreQuality": round(scores["quality"][fmt], 4),
                "compositeScore": composite[fmt],
                "rank": rank,
            })

    with (REPORTS / "recommendation_scenarios.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(scenarios[0].keys()))
        writer.writeheader()
        writer.writerows(scenarios)

    # Markdown.
    lines = []
    add = lines.append
    add("# Recommendation analysis")
    add("")
    add("This analysis translates the measured results into a conditional format "
        "recommendation. It does **not** select the smallest file automatically, and "
        "it separates measured evidence from engineering assumptions.")
    add("")
    add("## 1. Measured criteria")
    add("")
    add("| Criterion | JPEG | PNG | WebP | AVIF | Source |")
    add("|---|---:|---:|---:|---:|---|")
    add(f"| Total encoded bytes (10 images) | {measured['jpeg']['totalBytes']:,} | "
        f"{measured['png']['totalBytes']:,} | {measured['webp']['totalBytes']:,} | "
        f"{measured['avif']['totalBytes']:,} | file system |")
    add(f"| Cold mean transfer size (bytes) | {measured['jpeg']['transferCold']:.0f} | "
        f"{measured['png']['transferCold']:.0f} | {measured['webp']['transferCold']:.0f} | "
        f"{measured['avif']['transferCold']:.0f} | Resource Timing |")
    add(f"| Cold mean FCP (ms) | {measured['jpeg']['fcpCold']:.2f} | "
        f"{measured['png']['fcpCold']:.2f} | {measured['webp']['fcpCold']:.2f} | "
        f"{measured['avif']['fcpCold']:.2f} | paint timing |")
    add(f"| Cold mean valid LCP (ms) | {measured['jpeg']['lcpCold']:.2f} | "
        f"{measured['png']['lcpCold']:.2f} | {measured['webp']['lcpCold']:.2f} | "
        f"{measured['avif']['lcpCold']:.2f} | LCP observer |")
    add(f"| Mean SSIM | {measured['jpeg']['meanSsim']:.4f} | 1.0000 (lossless) | "
        f"{measured['webp']['meanSsim']:.4f} | {measured['avif']['meanSsim']:.4f} | "
        f"quality analysis |")
    add(f"| Mean PSNR (dB) | {measured['jpeg']['meanPsnr']:.2f} | lossless | "
        f"{measured['webp']['meanPsnr']:.2f} | {measured['avif']['meanPsnr']:.2f} | "
        f"quality analysis |")
    add(f"| Preserves alpha in this pipeline | no | yes | yes | no | conversion audit |")
    add("")
    add("## 2. Composite ranking (equal-weight, measured criteria only)")
    add("")
    add("Each criterion is min-max normalised across the four formats (1 = best) and "
        "combined with equal weights of 0.20. Equal weighting is a stated design "
        "choice, not a measured fact.")
    add("")
    add("| Rank | Format | Encoded size | Transfer | Cold FCP | Cold LCP | Quality | Composite |")
    add("|---:|---|---:|---:|---:|---:|---:|---:|")
    for rank, fmt in enumerate(ranking, 1):
        add(f"| {rank} | {LABEL[fmt]} | {scores['encodedSize'][fmt]:.2f} | "
            f"{scores['transferSize'][fmt]:.2f} | {scores['coldFcp'][fmt]:.2f} | "
            f"{scores['coldLcp'][fmt]:.2f} | {scores['quality'][fmt]:.2f} | "
            f"{composite[fmt]:.2f} |")
    add("")
    add(f"Size-only ranking would be: {', '.join(LABEL[f] for f in size_ranking)}. "
        f"The composite ranking is {', '.join(LABEL[f] for f in ranking)}. The "
        "difference shows why size alone is not an adequate decision rule: on this "
        "machine the smallest format was not the fastest to paint.")
    add("")
    add("### Sensitivity")
    add("")
    add("The ranking is recomputed under alternative weightings. Equal weighting is not "
        "a neutral default; it is one choice among many.")
    add("")
    add("| Weighting | Ranking (best first) | Leader score |")
    add("|---|---|---:|")
    for name, order, variant_scores in sensitivity:
        add(f"| {name} | {' > '.join(order)} | {max(variant_scores.values()):.2f} |")
    add("")
    add("A byte-heavy weighting raises AVIF from third to second place, but PNG still "
        "leads because it is both the second-smallest and the fastest to paint; only a "
        "size-only rule puts AVIF first. A paint-heavy weighting keeps PNG first. The recommendation "
        "therefore depends explicitly on which criterion the publisher values, and no "
        "single weighting is objectively correct. The equal-weight result is reported "
        "as the primary summary precisely because it avoids choosing a winner by "
        "weight manipulation.")
    add("")
    add("## 3. Cold LCP by image category")
    add("")
    add("| Category | Images | JPEG | PNG | WebP | AVIF |")
    add("|---|---:|---:|---:|---:|---:|")
    for category in categories:
        cells = []
        count = 0
        for fmt in FORMATS:
            row = next(r for r in category_rows
                       if r["category"] == category and r["format"] == LABEL[fmt])
            count = row["images"]
            cells.append("n/a" if row["coldLcpMeanMs"] is None else f"{row['coldLcpMeanMs']:.2f}")
        add(f"| {category} | {count} | {cells[0]} | {cells[1]} | {cells[2]} | {cells[3]} |")
    add("")
    add("Values are mean cold valid-image LCP in milliseconds. The Transparency "
        "category contains a single image, so it is an observation, not an estimate.")
    add("")
    add("## 4. Scenario recommendations")
    add("")
    add("| Scenario | Recommended | Evidence type | Decisive evidence | Caveat |")
    add("|---|---|---|---|---|")
    for row in scenarios:
        add(f"| {row['scenario']} | **{row['recommended']}** | {row['evidenceType']} | "
            f"{row['decisiveEvidence']} | {row['caveat']} |")
    add("")
    add("## 5. Where the evidence is insufficient")
    add("")
    add("- **Photographic content.** The dataset is synthetic flat-colour illustration. "
        "JPEG is heavily penalised here and would perform very differently on "
        "photographs. No format can be recommended for photographs from this experiment.")
    add("- **Real network conditions.** Localhost removes latency, loss and bandwidth "
        "limits, so transfer-size savings cannot translate into measured load-time "
        "savings. A bandwidth-limited test is required before recommending AVIF for "
        "slow connections.")
    add("- **Mobile and GPU-accelerated devices.** Decode cost was measured on one "
        "2-core Celeron CPU with software decoding. Hardware AV1 decoders are common "
        "on recent phones and may remove the AVIF penalty entirely.")
    add("- **Alpha.** Only one source image has transparency, and it was tested on a "
        "white background; a non-white background would expose compositing errors.")
    add("- **Cache behaviour at scale.** Warm-cache results show zero transfer for all "
        "formats, which is a browser-cache observation, not a CDN or service-worker "
        "measurement.")
    add("")
    add("## 6. Recommendation")
    add("")
    add(f"The equal-weight measured ranking is "
        f"{' > '.join(LABEL[f] for f in ranking)}. A defensible reading of the evidence is:")
    add("")
    add("- **AVIF** is the best choice when bytes dominate and the target devices decode "
        "AV1 efficiently. It had the smallest transfer size and the highest lossy "
        "fidelity, but it was the slowest to first paint on this CPU.")
    add("- **PNG** is the best choice for lossless/flat-colour graphics and for "
        "decode-sensitive low-power clients in this dataset. It was not the smallest "
        "file, but it painted earliest.")
    add("- **WebP** is the safest general-purpose compromise: intermediate bytes, alpha "
        "preserved, and no significant cold LCP penalty versus PNG.")
    add("- **JPEG** is a compatibility fallback, not a performance choice on this "
        "dataset: largest files and lowest lossy SSIM.")
    add("")
    add("These are conditional recommendations backed by the measured tables above, not "
        "a claim that one format is universally best.")
    add("")

    (REPORTS / "RECOMMENDATION_ANALYSIS.md").write_text("\n".join(lines) + "\n",
                                                        encoding="utf-8")

    print("Composite ranking:", " > ".join(LABEL[f] for f in ranking))
    print("Composite scores:", {LABEL[f]: composite[f] for f in FORMATS})
    print(f"Wrote {REPORTS / 'recommendation_matrix.csv'}")
    print(f"Wrote {REPORTS / 'RECOMMENDATION_ANALYSIS.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

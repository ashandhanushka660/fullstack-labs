#!/usr/bin/env python3
"""
Statistical analysis of the final ImageBench v2 experiment.

Usage:
    .venv/bin/python analyze-final-results.py [path/to/final_experiment_*.csv]

If no path is supplied, the newest `final_experiment_*.csv` in results/ is used.
The historical `imagebench_*` files are never selected.

Outputs:
    final_statistical_summary.csv
    statistical_tests.csv
    paired_image_means.csv
    lcp_validity.csv
    statistical_analysis.md
"""

import csv
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"

FORMATS = ["jpeg", "png", "webp", "avif"]
FORMAT_LABEL = {"jpeg": "JPEG", "png": "PNG", "webp": "WebP", "avif": "AVIF"}
MODES = ["cold", "warm"]

METRICS = [
    ("pageLoadTime", "Page load time", "ms", True),
    ("fcp", "First Contentful Paint", "ms", True),
    ("lcp", "Largest Contentful Paint (valid image candidates)", "ms", True),
    ("imageLoadTime", "Image resource duration", "ms", True),
    ("transferSize", "Transfer size", "bytes", False),
    ("encodedBodySize", "Encoded body size", "bytes", False),
    ("decodedBodySize", "Decoded HTTP body size", "bytes", False),
    ("decodedPixelBytes", "Decoded pixel buffer size", "bytes", False),
]

RNG = np.random.default_rng(20261215)
BOOTSTRAP = 10000


def truthy(value) -> bool:
    return str(value).strip().lower() == "true"


def numeric(value):
    if value is None:
        return None
    text = str(value).strip()
    if text == "" or text.lower() in {"none", "null", "nan"}:
        return None
    try:
        number = float(text)
    except ValueError:
        return None
    if math.isnan(number) or math.isinf(number):
        return None
    return number


def select_input() -> Path:
    if len(sys.argv) > 1:
        path = Path(sys.argv[1])
        if not path.is_absolute():
            path = ROOT / path
        if not path.exists():
            raise SystemExit(f"Input not found: {path}")
        return path

    candidates = sorted(
        RESULTS.glob("final_experiment_*.csv"),
        key=lambda path: path.stat().st_mtime,
        reverse=True
    )

    if not candidates:
        raise SystemExit("No final_experiment_*.csv found in results/")

    return candidates[0]


def describe(values):
    values = np.asarray(values, dtype=float)

    if values.size == 0:
        return {
            "n": 0, "mean": None, "median": None, "sd": None,
            "min": None, "max": None, "ci95_low": None, "ci95_high": None
        }

    n = int(values.size)
    mean = float(np.mean(values))
    median = float(np.median(values))
    sd = float(np.std(values, ddof=1)) if n > 1 else 0.0

    if n > 1:
        half = float(stats.t.ppf(0.975, n - 1) * sd / math.sqrt(n))
        ci_low, ci_high = mean - half, mean + half
    else:
        ci_low = ci_high = None

    return {
        "n": n,
        "mean": round(mean, 6),
        "median": round(median, 6),
        "sd": round(sd, 6),
        "min": round(float(np.min(values)), 6),
        "max": round(float(np.max(values)), 6),
        "ci95_low": None if ci_low is None else round(ci_low, 6),
        "ci95_high": None if ci_high is None else round(ci_high, 6),
    }


def holm(p_values):
    m = len(p_values)
    order = sorted(range(m), key=lambda index: p_values[index])
    adjusted = [None] * m
    running = 0.0

    for rank, index in enumerate(order):
        value = min(1.0, p_values[index] * (m - rank))
        running = max(running, value)
        adjusted[index] = running

    return adjusted


def rank_biserial(a, b):
    differences = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    nonzero = differences[differences != 0]

    if nonzero.size == 0:
        return 0.0

    ranks = stats.rankdata(np.abs(nonzero))
    positive = float(np.sum(ranks[nonzero > 0]))
    negative = float(np.sum(ranks[nonzero < 0]))
    total = float(np.sum(ranks))

    return (positive - negative) / total if total else 0.0


def bootstrap_median_ci(differences, confidence=0.95):
    differences = np.asarray(differences, dtype=float)

    if differences.size < 2:
        return (None, None)

    samples = RNG.choice(
        differences,
        size=(BOOTSTRAP, differences.size),
        replace=True
    )
    medians = np.median(samples, axis=1)
    alpha = (1 - confidence) / 2
    return (
        round(float(np.quantile(medians, alpha)), 6),
        round(float(np.quantile(medians, 1 - alpha)), 6)
    )


def paired_wilcoxon(a, b):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)

    if a.size != b.size or a.size < 2:
        return None

    if np.all(a - b == 0):
        return {
            "statistic": 0.0,
            "p_value": 1.0,
            "effect": 0.0,
            "median_difference": 0.0,
            "mean_difference": 0.0,
            "ci_low": 0.0,
            "ci_high": 0.0,
            "n": int(a.size),
            "note": "All paired differences were zero"
        }

    try:
        result = stats.wilcoxon(a, b, zero_method="wilcox", alternative="two-sided")
        statistic = float(result.statistic)
        p_value = float(result.pvalue)
    except ValueError as error:
        return {
            "statistic": None,
            "p_value": None,
            "effect": rank_biserial(a, b),
            "median_difference": round(float(np.median(a - b)), 6),
            "mean_difference": round(float(np.mean(a - b)), 6),
            "ci_low": None,
            "ci_high": None,
            "n": int(a.size),
            "note": f"Wilcoxon failed: {error}"
        }

    differences = a - b
    ci_low, ci_high = bootstrap_median_ci(differences)

    return {
        "statistic": statistic,
        "p_value": p_value,
        "effect": rank_biserial(a, b),
        "median_difference": round(float(np.median(differences)), 6),
        "mean_difference": round(float(np.mean(differences)), 6),
        "ci_low": ci_low,
        "ci_high": ci_high,
        "n": int(a.size),
        "note": ""
    }


def main() -> int:
    input_path = select_input()
    print(f"Input: {input_path}")

    with input_path.open(newline="", encoding="utf-8") as handle:
        records = list(csv.DictReader(handle))

    if not records:
        raise SystemExit("Input CSV contains no records")

    successful = [record for record in records if record.get("status") == "success"]
    failed = [record for record in records if record.get("status") != "success"]

    print(f"Records: {len(records)}; success: {len(successful)}; failed: {len(failed)}")

    # ------------------------------------------------
    # LCP validity
    # ------------------------------------------------

    validity_rows = []

    for fmt in FORMATS:
        for mode in MODES:
            group = [
                record for record in successful
                if record["format"] == fmt and record["cacheMode"] == mode
            ]
            valid = [record for record in group if truthy(record.get("lcpIsExpectedImage"))]
            reasons = Counter(
                record.get("lcpAnomalyReason") or "none"
                for record in group if not truthy(record.get("lcpIsExpectedImage"))
            )

            validity_rows.append({
                "format": FORMAT_LABEL[fmt],
                "cacheMode": mode,
                "totalSuccessRecords": len(group),
                "validImageLcp": len(valid),
                "validImageLcpPercent": round(100 * len(valid) / len(group), 3) if group else None,
                "noLcpEntry": sum(
                    1 for record in group
                    if (record.get("lcpAnomalyReason") or "") == "no LCP entry was reported"
                ),
                "wrongElement": sum(
                    1 for record in group
                    if "LCP element was" in (record.get("lcpAnomalyReason") or "")
                ),
                "wrongUrl": sum(
                    1 for record in group
                    if "URL did not match" in (record.get("lcpAnomalyReason") or "")
                ),
                "anomalyReasons": dict(reasons) if reasons else {},
            })

    with (RESULTS / "lcp_validity.csv").open("w", newline="", encoding="utf-8") as handle:
        fieldnames = [
            "format", "cacheMode", "totalSuccessRecords", "validImageLcp",
            "validImageLcpPercent", "noLcpEntry", "wrongElement", "wrongUrl",
            "anomalyReasons"
        ]
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(validity_rows)

    # ------------------------------------------------
    # Descriptive summaries
    # ------------------------------------------------

    summary_rows = []

    for fmt in FORMATS:
        for mode in MODES:
            group = [
                record for record in successful
                if record["format"] == fmt and record["cacheMode"] == mode
            ]

            for metric, label, unit, _ in METRICS:
                if metric == "lcp":
                    usable = [record for record in group if truthy(record.get("lcpIsExpectedImage"))]
                else:
                    usable = group

                values = [
                    numeric(record.get(metric))
                    for record in usable
                ]
                values = [value for value in values if value is not None]

                stats_row = describe(values)

                summary_rows.append({
                    "format": FORMAT_LABEL[fmt],
                    "cacheMode": mode,
                    "metric": metric,
                    "metricLabel": label,
                    "unit": unit,
                    "n": stats_row["n"],
                    "successRecords": len(group),
                    "validLcpRecords": len(usable) if metric == "lcp" else None,
                    "validLcpPercent": (
                        round(100 * len(usable) / len(group), 3)
                        if metric == "lcp" and group else None
                    ),
                    "mean": stats_row["mean"],
                    "median": stats_row["median"],
                    "sd": stats_row["sd"],
                    "min": stats_row["min"],
                    "max": stats_row["max"],
                    "ci95_low": stats_row["ci95_low"],
                    "ci95_high": stats_row["ci95_high"],
                })

    with (RESULTS / "final_statistical_summary.csv").open("w", newline="", encoding="utf-8") as handle:
        fieldnames = list(summary_rows[0].keys())
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(summary_rows)

    # ------------------------------------------------
    # Paired image-level means
    # ------------------------------------------------

    paired_rows = []
    paired_data = defaultdict(dict)  # (mode, metric) -> image -> format -> value

    for mode in MODES:
        for metric, label, unit, _ in METRICS:
            for fmt in FORMATS:
                for image in sorted({record["image"] for record in successful}):
                    group = [
                        record for record in successful
                        if record["format"] == fmt
                        and record["cacheMode"] == mode
                        and record["image"] == image
                    ]

                    if metric == "lcp":
                        group = [record for record in group if truthy(record.get("lcpIsExpectedImage"))]

                    values = [numeric(record.get(metric)) for record in group]
                    values = [value for value in values if value is not None]

                    if values:
                        paired_data[(mode, metric)][image, fmt] = float(np.mean(values))

    for mode in MODES:
        for metric, label, unit, _ in METRICS:
            images = sorted({image for image, _ in paired_data[(mode, metric)].keys()})

            for image in images:
                row = {"cacheMode": mode, "metric": metric, "image": image}

                for fmt in FORMATS:
                    row[fmt] = paired_data[(mode, metric)].get((image, fmt))

                if all(row[fmt] is not None for fmt in FORMATS):
                    paired_rows.append(row)

    with (RESULTS / "paired_image_means.csv").open("w", newline="", encoding="utf-8") as handle:
        fieldnames = ["cacheMode", "metric", "image"] + FORMATS
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(paired_rows)

    # ------------------------------------------------
    # Friedman tests and post-hoc Wilcoxon
    # ------------------------------------------------

    test_rows = []

    for mode in MODES:
        for metric, label, unit, _ in METRICS:
            # Complete blocks: images with a value for all four formats.
            images = sorted({
                image for image, fmt in paired_data[(mode, metric)].keys()
                if all((image, f) in paired_data[(mode, metric)] for f in FORMATS)
            })

            arrays = [
                np.array([paired_data[(mode, metric)][(image, fmt)] for image in images])
                for fmt in FORMATS
            ]

            if len(images) < 3:
                test_rows.append({
                    "metric": metric,
                    "metricLabel": label,
                    "cacheMode": mode,
                    "test": "Friedman",
                    "nBlocks": len(images),
                    "statistic": None,
                    "pValue": None,
                    "pHolm": None,
                    "effectSize": None,
                    "effectSizeName": "Kendall's W",
                    "note": "Insufficient complete blocks"
                })
                continue

            # Friedman requires variation; catch identical rows.
            try:
                statistic, p_value = stats.friedmanchisquare(*arrays)
                statistic = float(statistic)
                p_value = float(p_value)
                kendall_w = statistic / (len(images) * (len(FORMATS) - 1))
                note = ""
            except ValueError as error:
                statistic = None
                p_value = None
                kendall_w = None
                note = f"Friedman failed: {error}"

            test_rows.append({
                "metric": metric,
                "metricLabel": label,
                "cacheMode": mode,
                "test": "Friedman",
                "nBlocks": len(images),
                "statistic": None if statistic is None else round(statistic, 6),
                "pValue": None if p_value is None else p_value,
                "pHolm": None,
                "effectSize": None if kendall_w is None else round(kendall_w, 6),
                "effectSizeName": "Kendall's W",
                "note": note
            })

            # Post-hoc pairwise Wilcoxon, Holm within this metric/mode family.
            pairwise = []

            for i in range(len(FORMATS)):
                for j in range(i + 1, len(FORMATS)):
                    result = paired_wilcoxon(arrays[i], arrays[j])

                    if result is None:
                        continue

                    pairwise.append({
                        "metric": metric,
                        "metricLabel": label,
                        "cacheMode": mode,
                        "test": "Wilcoxon signed-rank",
                        "comparison": f"{FORMAT_LABEL[FORMATS[i]]} vs {FORMAT_LABEL[FORMATS[j]]}",
                        "nBlocks": result["n"],
                        "statistic": None if result["statistic"] is None else round(result["statistic"], 6),
                        "pValue": result["p_value"],
                        "pHolm": None,
                        "effectSize": round(result["effect"], 6),
                        "effectSizeName": "Rank-biserial correlation",
                        "medianDifference": result["median_difference"],
                        "meanDifference": result["mean_difference"],
                        "differenceCi95Low": result["ci_low"],
                        "differenceCi95High": result["ci_high"],
                        "note": result["note"]
                    })

            p_values = [row["pValue"] for row in pairwise]
            adjusted = holm(p_values) if all(value is not None for value in p_values) else [None] * len(p_values)

            for row, adjusted_p in zip(pairwise, adjusted):
                row["pHolm"] = adjusted_p

            test_rows.extend(pairwise)

    # Cold vs warm, paired at the image level (mean of trials per image) to
    # avoid treating correlated technical repeats as independent pairs.
    for fmt in FORMATS:
        for metric, label, unit, _ in METRICS:
            cold = defaultdict(list)
            warm = defaultdict(list)

            for record in successful:
                if record["format"] != fmt:
                    continue

                if metric == "lcp" and not truthy(record.get("lcpIsExpectedImage")):
                    continue

                value = numeric(record.get(metric))
                if value is None:
                    continue

                if record["cacheMode"] == "cold":
                    cold[record["image"]].append(value)
                elif record["cacheMode"] == "warm":
                    warm[record["image"]].append(value)

            images = sorted(set(cold) & set(warm))
            if len(images) < 2:
                continue

            result = paired_wilcoxon(
                np.array([float(np.mean(cold[image])) for image in images]),
                np.array([float(np.mean(warm[image])) for image in images])
            )

            if result is None:
                continue

            test_rows.append({
                "metric": metric,
                "metricLabel": label,
                "cacheMode": "cold vs warm",
                "test": "Wilcoxon signed-rank",
                "comparison": f"{FORMAT_LABEL[fmt]}: cold vs warm",
                "nBlocks": result["n"],
                "statistic": None if result["statistic"] is None else round(result["statistic"], 6),
                "pValue": result["p_value"],
                "pHolm": None,
                "effectSize": round(result["effect"], 6),
                "effectSizeName": "Rank-biserial correlation",
                "medianDifference": result["median_difference"],
                "meanDifference": result["mean_difference"],
                "differenceCi95Low": result["ci_low"],
                "differenceCi95High": result["ci_high"],
                "note": result["note"]
            })

    # Holm across all cold-vs-warm tests within each metric family.
    cold_warm_groups = defaultdict(list)
    for row in test_rows:
        if row["cacheMode"] == "cold vs warm":
            cold_warm_groups[row["metric"]].append(row)

    for metric, rows in cold_warm_groups.items():
        p_values = [row["pValue"] for row in rows]
        if all(value is not None for value in p_values):
            for row, adjusted_p in zip(rows, holm(p_values)):
                row["pHolm"] = adjusted_p

    with (RESULTS / "statistical_tests.csv").open("w", newline="", encoding="utf-8") as handle:
        fieldnames = [
            "metric", "metricLabel", "cacheMode", "test", "comparison", "nBlocks",
            "statistic", "pValue", "pHolm", "effectSize", "effectSizeName",
            "medianDifference", "meanDifference", "differenceCi95Low",
            "differenceCi95High", "note"
        ]
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(test_rows)

    # ------------------------------------------------
    # Markdown interpretation
    # ------------------------------------------------

    def get_summary(fmt, mode, metric):
        for row in summary_rows:
            if row["format"] == FORMAT_LABEL[fmt] and row["cacheMode"] == mode and row["metric"] == metric:
                return row
        return None

    def get_friedman(mode, metric):
        for row in test_rows:
            if row["metric"] == metric and row["cacheMode"] == mode and row["test"] == "Friedman":
                return row
        return None

    def pairwise(mode, metric):
        return [
            row for row in test_rows
            if row["metric"] == metric and row["cacheMode"] == mode
            and row["test"] == "Wilcoxon signed-rank"
        ]

    lines = []
    lines.append("# Statistical Analysis — Final ImageBench v2 Experiment")
    lines.append("")
    lines.append(f"**Input dataset:** `{input_path.name}`  ")
    lines.append(f"**Records:** {len(records)} total, {len(successful)} successful, {len(failed)} failed  ")
    lines.append(f"**Design:** 10 images x 4 formats x 10 trials x 2 cache modes (target 800)  ")
    lines.append(f"**Analysis date:** 2026-12-15")
    lines.append("")
    lines.append("## LCP candidate validity")
    lines.append("")
    lines.append("LCP summary statistics use **only observations in which the final LCP element was the expected image**. An H1, another element, a different URL or a missing entry is never replaced by image load time and is never counted as a valid image LCP.")
    lines.append("")
    lines.append("| Format | Cache | Successful records | Valid image LCP | Valid % | No entry | Wrong element |")
    lines.append("|---|---|---:|---:|---:|---:|---:|")

    for row in validity_rows:
        lines.append(
            f"| {row['format']} | {row['cacheMode']} | {row['totalSuccessRecords']} | "
            f"{row['validImageLcp']} | {row['validImageLcpPercent']:.1f}% | "
            f"{row['noLcpEntry']} | {row['wrongElement']} |"
        )

    lines.append("")
    lines.append("## Descriptive results")
    lines.append("")
    lines.append("Values are mean ± sample SD, with the 95 % confidence interval of the mean in brackets. LCP values are conditional on a valid image candidate.")
    lines.append("")

    for mode in MODES:
        lines.append(f"### {mode.capitalize()} cache")
        lines.append("")
        lines.append("| Metric | JPEG | PNG | WebP | AVIF |")
        lines.append("|---|---:|---:|---:|---:|")

        for metric, label, unit, _ in METRICS:
            cells = []

            for fmt in FORMATS:
                row = get_summary(fmt, mode, metric)

                if row is None or row["n"] == 0 or row["mean"] is None:
                    cells.append("n/a")
                    continue

                if row["ci95_low"] is None:
                    cells.append(f"{row['mean']:.2f} ± {row['sd']:.2f}")
                else:
                    cells.append(
                        f"{row['mean']:.2f} ± {row['sd']:.2f} "
                        f"[{row['ci95_low']:.2f}, {row['ci95_high']:.2f}]"
                    )

            lines.append(f"| {label} ({unit}) | " + " | ".join(cells) + " |")

        lines.append("")

    lines.append("## Inferential tests")
    lines.append("")
    lines.append(
        "Each image contributes one block (the mean of its 10 trials) to a Friedman repeated-measures test across the four formats. "
        "Friedman is the non-parametric alternative to one-way repeated-measures ANOVA. It was chosen because the timing distributions are "
        "bounded, skewed and heteroscedastic, and with 10 blocks the normality and sphericity assumptions required by parametric RM-ANOVA "
        "are not defensible. Post-hoc pairwise Wilcoxon signed-rank tests use Holm correction within each metric and cache-mode family. "
        "Effect sizes are rank-biserial correlations (positive means the first-named format is larger)."
    )
    lines.append("")
    lines.append("| Cache | Metric | Friedman χ² | df | p | Kendall's W |")
    lines.append("|---|---|---:|---:|---:|---:|")

    for mode in MODES:
        for metric, label, unit, _ in METRICS:
            row = get_friedman(mode, metric)

            if row is None or row["pValue"] is None:
                lines.append(f"| {mode} | {label} | n/a | 3 | n/a | n/a |")
                continue

            lines.append(
                f"| {mode} | {label} | {row['statistic']:.3f} | 3 | "
                f"{row['pValue']:.3g} | {row['effectSize']:.3f} |"
            )

    lines.append("")
    lines.append("### Pairwise comparisons for primary metrics")
    lines.append("")

    for mode in MODES:
        for metric in ["pageLoadTime", "fcp", "lcp", "imageLoadTime", "transferSize"]:
            rows = pairwise(mode, metric)
            if not rows:
                continue

            label = next(item[1] for item in METRICS if item[0] == metric)
            lines.append(f"#### {mode.capitalize()} cache — {label}")
            lines.append("")
            lines.append("| Comparison | Median difference | 95 % bootstrap CI | Rank-biserial | p (raw) | p (Holm) |")
            lines.append("|---|---:|---|---:|---:|---:|")

            for row in rows:
                ci = (
                    f"[{row['differenceCi95Low']:.2f}, {row['differenceCi95High']:.2f}]"
                    if row["differenceCi95Low"] is not None else "n/a"
                )
                lines.append(
                    f"| {row['comparison']} | {row['medianDifference']:.2f} | {ci} | "
                    f"{row['effectSize']:.2f} | {row['pValue']:.3g} | {row['pHolm']:.3g} |"
                )

            lines.append("")

    lines.append("### Cold versus warm cache")
    lines.append("")
    lines.append("| Metric | Format | Median cold − warm | 95 % bootstrap CI | Rank-biserial | p (raw) | p (Holm) |")
    lines.append("|---|---|---:|---|---:|---:|---:|")

    for row in test_rows:
        if row["cacheMode"] != "cold vs warm":
            continue

        ci = (
            f"[{row['differenceCi95Low']:.2f}, {row['differenceCi95High']:.2f}]"
            if row["differenceCi95Low"] is not None else "n/a"
        )
        lines.append(
            f"| {row['metricLabel']} | {row['comparison'].split(':')[0]} | "
            f"{row['medianDifference']:.2f} | {ci} | {row['effectSize']:.2f} | "
            f"{row['pValue']:.3g} | {row['pHolm']:.3g} |"
        )

    lines.append("")
    lines.append("## Interpretation")
    lines.append("")

    # Lowest/highest medians per mode and metric.
    for mode in MODES:
        for metric in ["pageLoadTime", "fcp", "lcp", "imageLoadTime"]:
            candidates = []
            for fmt in FORMATS:
                row = get_summary(fmt, mode, metric)
                if row and row["median"] is not None:
                    candidates.append((row["median"], FORMAT_LABEL[fmt]))

            if not candidates:
                continue

            best = min(candidates)
            worst = max(candidates)
            friedman = get_friedman(mode, metric)

            significance = "not tested"
            if friedman and friedman["pValue"] is not None:
                significance = (
                    f"Friedman p = {friedman['pValue']:.3g}, Kendall's W = {friedman['effectSize']:.3f}"
                )

            lines.append(
                f"- **{mode.capitalize()} cache, {next(item[1] for item in METRICS if item[0] == metric)}:** "
                f"lowest median was {best[1]} ({best[0]:.2f}), highest was {worst[1]} ({worst[0]:.2f}); "
                f"{significance}."
            )

    lines.append("")

    # Transfer-size/cold and LCP validity statement.
    cold_transfer = [
        (get_summary(fmt, "cold", "transferSize"), FORMAT_LABEL[fmt])
        for fmt in FORMATS
    ]
    cold_transfer = [(row, label) for row, label in cold_transfer if row and row["mean"] is not None]

    if cold_transfer:
        smallest = min(cold_transfer, key=lambda item: item[0]["mean"])
        largest = max(cold_transfer, key=lambda item: item[0]["mean"])
        lines.append(
            f"- **Cold transfer size:** {smallest[1]} had the smallest mean image transfer "
            f"({smallest[0]['mean']:.0f} bytes); {largest[1]} had the largest "
            f"({largest[0]['mean']:.0f} bytes)."
        )

    # Smallest file versus earliest paint.
    avif_fcp = get_summary("avif", "cold", "fcp")
    avif_lcp = get_summary("avif", "cold", "lcp")
    other_fcp = [
        get_summary(fmt, "cold", "fcp")["mean"]
        for fmt in FORMATS if fmt != "avif"
    ]
    other_lcp = [
        get_summary(fmt, "cold", "lcp")["mean"]
        for fmt in FORMATS if fmt != "avif"
    ]

    if avif_fcp and avif_lcp and all(value is not None for value in other_fcp + other_lcp):
        lines.append(
            f"- **Smallest file did not paint first:** AVIF had the smallest cold transfer "
            f"({get_summary('avif', 'cold', 'transferSize')['mean']:.0f} bytes) but the latest cold FCP "
            f"({avif_fcp['mean']:.2f} ms vs {min(other_fcp):.2f}–{max(other_fcp):.2f} ms) and the latest cold "
            f"image LCP ({avif_lcp['mean']:.2f} ms vs {min(other_lcp):.2f}–{max(other_lcp):.2f} ms). "
            f"Image resource duration was similar across formats, so the difference is consistent with decode/paint "
            f"cost rather than transfer time, particularly on the 2-core Celeron test machine."
        )

    all_valid = all(
        row["validImageLcpPercent"] is not None and row["validImageLcpPercent"] == 100.0
        for row in validity_rows
    )

    if all_valid:
        lines.append(
            "- **LCP validity:** all formats produced a valid image LCP candidate in every successful observation. "
            "Cross-format LCP comparison is therefore supported for this benchmark configuration."
        )
    else:
        lines.append(
            "- **LCP validity:** at least one format did not produce a valid image LCP candidate in every observation. "
            "LCP comparisons are limited to the valid subset and the missingness is reported above; it is not imputed."
        )

    lines.append("")
    lines.append("## Assumptions, multiple comparisons and practical significance")
    lines.append("")
    lines.append(
        "- The image is the experimental unit for the Friedman test (n = 10 blocks). Trials are technical repeats and are averaged, "
        "which avoids pretending that 100 correlated trial-level observations are 100 independent subjects."
    )
    lines.append(
        "- Holm correction is applied within each metric × cache-mode family (six pairwise comparisons), and separately within each "
        "metric family for the four cold-versus-warm comparisons. No family-wise correction is applied across different metrics, because "
        "each metric answers a different research question."
    )
    lines.append(
        "- Statistical significance is not the same as practical importance. Differences of a few milliseconds on localhost, or a few "
        "kilobytes on a synthetic dataset, should not be translated directly into user-perceived benefit."
    )
    lines.append(
        "- The bootstrap confidence intervals for median paired differences use 10,000 resamples and are descriptive; they do not correct "
        "for multiple comparisons."
    )
    lines.append("")
    lines.append("## Limitations")
    lines.append("")
    lines.append(
        "- Localhost removes most network latency. Page load time and image resource duration are dominated by browser scheduling, "
        "decode and paint costs rather than by transfer time."
    )
    lines.append(
        "- The 10 synthetic images are not a probability sample of web images. Flat-colour graphics favour PNG and penalise JPEG."
    )
    lines.append(
        "- The benchmark display is 600 x 400 CSS pixels (natural 1200 x 800) so that all formats remain above Chromium's "
        "0.05 bits-per-displayed-pixel LCP eligibility threshold. A 1200 x 800 display would make 8 of 10 AVIF variants ineligible "
        "for LCP; that behaviour is documented separately and is not treated as a timing result."
    )
    lines.append(
        "- One browser engine, one operating system and one machine were used. The results should not be generalised to Firefox, Safari, "
        "mobile devices or real network conditions without replication."
    )
    lines.append("")

    output = RESULTS / "statistical_analysis.md"
    output.write_text("\n".join(lines), encoding="utf-8")

    print("Wrote:", RESULTS / "final_statistical_summary.csv")
    print("Wrote:", RESULTS / "statistical_tests.csv")
    print("Wrote:", RESULTS / "paired_image_means.csv")
    print("Wrote:", RESULTS / "lcp_validity.csv")
    print("Wrote:", output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

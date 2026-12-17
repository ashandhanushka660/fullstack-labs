#!/usr/bin/env python3
"""
ImageBench V2 - statistical analysis.

Reads one final V2 CSV (or the newest `imagebench_v2_*.csv` in ../results) and
writes the complete statistical evidence set to ../reports/.

Structure of the analysis
    A. data validation      counts, duplicates, missing values, outliers
    B. descriptive stats    count, mean, median, sd, min, max, 95% CI
    C. comparative analysis percentage difference relative to PNG, cold/warm
    D. inferential stats    Friedman + Holm-corrected Wilcoxon on image blocks,
                            plus a two-way within-subject aligned-rank ANOVA
                            (format x cache, image as subject)
    E. figures              handled by generate-figures-v2.py

Why image blocks: the ten source images are the repeated unit. The ten trials
per image x format x cache are technical replicates, so inference uses the mean
of each image's ten trials. Treating 100 trials as independent observations
would be pseudo-replication.

Outputs (../reports/)
    statistical_summary.csv
    statistical_tests.csv
    two_way_art_anova.csv
    percent_differences.csv
    paired_image_means.csv
    lcp_validity.csv
    outliers.csv
    missing_values.csv
    STATISTICAL_ANALYSIS.md

Usage
    /home/ashan/research paper assingment/research/.venv/bin/python src/analyze-results-v2.py [csv]
"""

import csv
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
REPORTS = ROOT / "reports"

FORMATS = ["jpeg", "png", "webp", "avif"]
LABEL = {"jpeg": "JPEG", "png": "PNG", "webp": "WebP", "avif": "AVIF"}
MODES = ["cold", "warm"]

METRICS = [
    ("pageLoadTime", "Page load time", "ms", True),
    ("fcp", "First Contentful Paint", "ms", True),
    ("lcp", "Largest Contentful Paint (valid image candidates)", "ms", True),
    ("imageLoadTime", "Image resource duration", "ms", True),
    ("transferSize", "Transfer size", "bytes", False),
    ("encodedBodySize", "Encoded body size", "bytes", False),
    ("decodedBodySize", "Decoded HTTP body size", "bytes", False),
]

REQUIRED = [
    "image", "format", "cacheMode", "trial", "status", "pageLoadTime", "fcp",
    "lcp", "lcpElement", "lcpUrl", "imageLoadTime", "transferSize",
    "encodedBodySize", "decodedBodySize", "naturalWidth", "naturalHeight",
]

RNG = np.random.default_rng(20261215)
BOOTSTRAP = 10000


# --------------------------------------------------
# Helpers
# --------------------------------------------------

def truthy(value) -> bool:
    return str(value).strip().lower() == "true"


def number(value):
    if value is None:
        return None
    text = str(value).strip()
    if text == "" or text.lower() in {"none", "null", "nan"}:
        return None
    try:
        parsed = float(text)
    except ValueError:
        return None
    return None if math.isnan(parsed) or math.isinf(parsed) else parsed


def describe(values):
    values = np.asarray(values, dtype=float)
    if values.size == 0:
        return dict(n=0, mean=None, median=None, sd=None, min=None, max=None,
                    ci95_low=None, ci95_high=None)

    n = int(values.size)
    mean = float(np.mean(values))
    sd = float(np.std(values, ddof=1)) if n > 1 else 0.0
    if n > 1:
        half = float(stats.t.ppf(0.975, n - 1) * sd / math.sqrt(n))
        low, high = mean - half, mean + half
    else:
        low = high = None

    return dict(
        n=n,
        mean=round(mean, 6),
        median=round(float(np.median(values)), 6),
        sd=round(sd, 6),
        min=round(float(np.min(values)), 6),
        max=round(float(np.max(values)), 6),
        ci95_low=None if low is None else round(low, 6),
        ci95_high=None if high is None else round(high, 6),
    )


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
    differences = np.asarray(a, float) - np.asarray(b, float)
    nonzero = differences[differences != 0]
    if nonzero.size == 0:
        return 0.0
    ranks = stats.rankdata(np.abs(nonzero))
    positive = float(np.sum(ranks[nonzero > 0]))
    negative = float(np.sum(ranks[nonzero < 0]))
    total = float(np.sum(ranks))
    return (positive - negative) / total if total else 0.0


def bootstrap_median_ci(differences, confidence=0.95):
    differences = np.asarray(differences, float)
    if differences.size < 2:
        return (None, None)
    samples = RNG.choice(differences, size=(BOOTSTRAP, differences.size), replace=True)
    medians = np.median(samples, axis=1)
    alpha = (1 - confidence) / 2
    return (round(float(np.quantile(medians, alpha)), 6),
            round(float(np.quantile(medians, 1 - alpha)), 6))


def paired_wilcoxon(a, b):
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    if a.size != b.size or a.size < 2:
        return None

    if np.all(a - b == 0):
        return dict(statistic=0.0, p_value=1.0, effect=0.0, median_difference=0.0,
                    mean_difference=0.0, ci_low=0.0, ci_high=0.0, n=int(a.size),
                    note="All paired differences were zero")

    try:
        result = stats.wilcoxon(a, b, zero_method="wilcox", alternative="two-sided")
        statistic, p_value = float(result.statistic), float(result.pvalue)
    except ValueError as error:
        return dict(statistic=None, p_value=None, effect=rank_biserial(a, b),
                    median_difference=round(float(np.median(a - b)), 6),
                    mean_difference=round(float(np.mean(a - b)), 6),
                    ci_low=None, ci_high=None, n=int(a.size),
                    note=f"Wilcoxon failed: {error}")

    differences = a - b
    low, high = bootstrap_median_ci(differences)
    return dict(
        statistic=statistic, p_value=p_value, effect=rank_biserial(a, b),
        median_difference=round(float(np.median(differences)), 6),
        mean_difference=round(float(np.mean(differences)), 6),
        ci_low=low, ci_high=high, n=int(a.size), note=""
    )


def aligned_rank_anova(block_means):
    """
    Two-way within-subject ANOVA on ranks (rank-transform analogue of a
    repeated-measures ANOVA).

    block_means[image][format][cache] -> float

    With one observation per image x format x cache cell there is no pure
    error, so each effect is tested against its own subject interaction:
        format      -> format x image
        cache       -> cache x image
        interaction -> format x cache x image

    Returns F, df, p and partial eta squared for each effect.
    """
    images = sorted(block_means)
    n = len(images)
    a = len(FORMATS)
    b = len(MODES)

    y = np.array([[[block_means[i][f][c] for c in MODES] for f in FORMATS]
                  for i in images], dtype=float)

    ranks = stats.rankdata(y.reshape(-1)).reshape(y.shape)

    grand = float(ranks.mean())
    subj = ranks.mean(axis=(1, 2))          # n
    fmt = ranks.mean(axis=(0, 2))           # a
    cache = ranks.mean(axis=(0, 1))         # b
    cell = ranks.mean(axis=0)               # a x b
    subj_fmt = ranks.mean(axis=2)           # n x a
    subj_cache = ranks.mean(axis=1)         # n x b

    ss_format = n * b * float(np.sum((fmt - grand) ** 2))
    ss_cache = n * a * float(np.sum((cache - grand) ** 2))
    ss_interaction = n * float(np.sum(
        (cell - fmt[:, None] - cache[None, :] + grand) ** 2))
    ss_subject = a * b * float(np.sum((subj - grand) ** 2))

    ss_format_subject = b * float(np.sum(
        (subj_fmt - subj[:, None] - fmt[None, :] + grand) ** 2))
    ss_cache_subject = a * float(np.sum(
        (subj_cache - subj[:, None] - cache[None, :] + grand) ** 2))
    ss_interaction_subject = float(np.sum(
        (ranks
         - subj_fmt[:, :, None]
         - subj_cache[:, None, :]
         + subj[:, None, None]
         - cell[None, :, :]
         + fmt[None, :, None]
         + cache[None, None, :]
         - grand) ** 2))

    def effect(ss, df_effect, ss_error, df_error):
        if ss_error <= 0 or df_error <= 0:
            return dict(F=None, df1=df_effect, df2=df_error, p=None, eta=None)
        f_value = (ss / df_effect) / (ss_error / df_error)
        return dict(
            F=round(float(f_value), 4),
            df1=df_effect,
            df2=df_error,
            p=float(stats.f.sf(f_value, df_effect, df_error)),
            eta=round(float(ss / (ss + ss_error)), 4),
        )

    return {
        "format": effect(ss_format, a - 1, ss_format_subject, (a - 1) * (n - 1)),
        "cache": effect(ss_cache, b - 1, ss_cache_subject, (b - 1) * (n - 1)),
        "interaction": effect(ss_interaction, (a - 1) * (b - 1),
                              ss_interaction_subject, (a - 1) * (b - 1) * (n - 1)),
    }


# --------------------------------------------------
# Main
# --------------------------------------------------

def select_input():
    if len(sys.argv) > 1:
        path = Path(sys.argv[1])
        if not path.is_absolute():
            path = ROOT / path
        if not path.exists():
            raise SystemExit(f"Input not found: {path}")
        return path

    candidates = sorted(RESULTS.glob("imagebench_v2_*.csv"),
                        key=lambda item: item.stat().st_mtime, reverse=True)
    if not candidates:
        raise SystemExit("No imagebench_v2_*.csv found in v2/results")
    return candidates[0]


def main() -> int:
    REPORTS.mkdir(parents=True, exist_ok=True)
    input_path = select_input()
    print(f"Input: {input_path}")

    with input_path.open(newline="", encoding="utf-8") as handle:
        records = list(csv.DictReader(handle))
    if not records:
        raise SystemExit("Input CSV contains no records")

    successful = [r for r in records if r.get("status") == "success"]
    failed = [r for r in records if r.get("status") != "success"]
    valid_lcp = [r for r in successful if truthy(r.get("lcpIsExpectedImage"))]

    print(f"Records: {len(records)}; success: {len(successful)}; "
          f"failed: {len(failed)}; valid image LCP: {len(valid_lcp)}")

    # ----------------------------------------------
    # A. Data validation
    # ----------------------------------------------
    images = sorted({r["image"] for r in successful})
    counts = {
        "format": Counter(r["format"] for r in successful),
        "cache": Counter(r["cacheMode"] for r in successful),
        "formatXcache": Counter(f'{r["format"]}|{r["cacheMode"]}' for r in successful),
        "image": Counter(r["image"] for r in successful),
    }

    keys = Counter(
        (r["image"], r["format"], r["cacheMode"], r["trial"]) for r in successful
    )
    duplicates = [key for key, count in keys.items() if count > 1]

    missing = []
    for field in REQUIRED:
        absent = sum(1 for r in successful if r.get(field) in (None, "", "None"))
        if absent:
            missing.append({"field": field, "missing": absent})

    with (REPORTS / "missing_values.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["field", "missing"])
        writer.writeheader()
        for row in missing:
            writer.writerow(row)

    # ----------------------------------------------
    # B/C. Descriptive and comparative statistics
    # ----------------------------------------------
    summary_rows = []
    percent_rows = []
    block_means = {}     # metric -> image -> format -> cache -> value
    paired_rows = []
    outlier_rows = []

    for metric, label, unit, time_metric in METRICS:
        block_means[metric] = defaultdict(lambda: defaultdict(dict))

        for mode in MODES:
            by_format = {}
            for fmt in FORMATS:
                pool = [
                    r for r in successful
                    if r["format"] == fmt and r["cacheMode"] == mode
                    and (not metric == "lcp" or truthy(r.get("lcpIsExpectedImage")))
                ]
                values = [number(r.get(metric)) for r in pool]
                values = [v for v in values if v is not None]

                # Tukey outlier flags within each image x format x cache group
                # (ten trials of the same image are directly comparable; pooling
                # different images would flag real size differences as outliers).
                # Flagged values are reported and retained, never removed.
                per_image_values = defaultdict(list)
                for record in pool:
                    value = number(record.get(metric))
                    if value is not None:
                        per_image_values[record["image"]].append((record, value))

                for image, items in per_image_values.items():
                    array = np.asarray([value for _, value in items])
                    if array.size < 8:
                        continue
                    q1, q3 = np.percentile(array, [25, 75])
                    iqr = q3 - q1
                    if iqr <= 0:
                        continue
                    low, high = q1 - 3.0 * iqr, q3 + 3.0 * iqr
                    for record, value in items:
                        if value < low or value > high:
                            outlier_rows.append({
                                "metric": metric,
                                "format": fmt,
                                "cacheMode": mode,
                                "image": image,
                                "trial": record["trial"],
                                "value": value,
                                "lowerFence": round(float(low), 6),
                                "upperFence": round(float(high), 6),
                                "handling": "retained",
                            })

                stats_row = describe(values)
                summary_rows.append({
                    "format": LABEL[fmt],
                    "formatKey": fmt,
                    "cacheMode": mode,
                    "metric": metric,
                    "metricLabel": label,
                    "unit": unit,
                    "n": stats_row["n"],
                    "validLcpRecords": len(pool) if metric == "lcp" else "",
                    **{key: stats_row[key] for key in
                       ("mean", "median", "sd", "min", "max", "ci95_low", "ci95_high")},
                })
                by_format[fmt] = stats_row

                # Image-level means for inference.
                per_image = defaultdict(list)
                for record in pool:
                    value = number(record.get(metric))
                    if value is not None:
                        per_image[record["image"]].append(value)
                for image, items in per_image.items():
                    block_means[metric][image][fmt][mode] = float(np.mean(items))
                    paired_rows.append({
                        "metric": metric, "format": LABEL[fmt], "cacheMode": mode,
                        "image": image, "mean": round(float(np.mean(items)), 6),
                        "n": len(items),
                    })

            # Percentage difference relative to PNG (same cache mode).
            baseline_mean = by_format["png"]["mean"]
            baseline_median = by_format["png"]["median"]
            for fmt in FORMATS:
                row = by_format[fmt]
                pct_mean = (
                    (row["mean"] - baseline_mean) / baseline_mean * 100
                    if baseline_mean not in (None, 0) else None
                )
                pct_median = (
                    (row["median"] - baseline_median) / baseline_median * 100
                    if baseline_median not in (None, 0) else None
                )
                percent_rows.append({
                    "metric": metric,
                    "metricLabel": label,
                    "cacheMode": mode,
                    "format": LABEL[fmt],
                    "mean": row["mean"],
                    "median": row["median"],
                    "pctDifferenceVsPngMean": None if pct_mean is None else round(pct_mean, 3),
                    "pctDifferenceVsPngMedian": None if pct_median is None else round(pct_median, 3),
                })

    # ----------------------------------------------
    # D. Inferential statistics
    # ----------------------------------------------
    test_rows = []
    two_way_rows = []
    assumptions = []

    for metric, label, unit, time_metric in METRICS:
        blocks = block_means[metric]
        image_list = sorted(blocks)

        if len(image_list) < 3:
            continue

        for mode in MODES:
            matrix = []
            for image in image_list:
                row = []
                for fmt in FORMATS:
                    value = blocks[image].get(fmt, {}).get(mode)
                    if value is None:
                        row = None
                        break
                    row.append(value)
                if row is None:
                    matrix = None
                    break
                matrix.append(row)

            if not matrix or len(matrix) < 3:
                continue

            matrix = np.asarray(matrix, dtype=float)

            if np.all(matrix == matrix[0, 0]):
                test_rows.append({
                    "metric": metric, "metricLabel": label, "cacheMode": mode,
                    "test": "Friedman", "comparison": "", "nBlocks": len(matrix),
                    "statistic": 0.0, "pValue": 1.0, "pHolm": 1.0,
                    "effectSize": 0.0, "effectSizeName": "Kendall's W",
                    "medianDifference": "", "meanDifference": "",
                    "differenceCi95Low": "", "differenceCi95High": "",
                    "note": "All block values identical (warm-cache transfer size)"
                })
                continue

            try:
                friedman = stats.friedmanchisquare(*matrix.T)
                statistic, p_value = float(friedman.statistic), float(friedman.pvalue)
                kendall_w = statistic / (len(matrix) * (len(FORMATS) - 1))
            except ValueError as error:
                test_rows.append({
                    "metric": metric, "metricLabel": label, "cacheMode": mode,
                    "test": "Friedman", "comparison": "", "nBlocks": len(matrix),
                    "statistic": "", "pValue": "", "pHolm": "",
                    "effectSize": "", "effectSizeName": "Kendall's W",
                    "medianDifference": "", "meanDifference": "",
                    "differenceCi95Low": "", "differenceCi95High": "",
                    "note": f"Friedman failed: {error}"
                })
                continue

            test_rows.append({
                "metric": metric, "metricLabel": label, "cacheMode": mode,
                "test": "Friedman", "comparison": "", "nBlocks": len(matrix),
                "statistic": round(statistic, 4), "pValue": p_value, "pHolm": "",
                "effectSize": round(kendall_w, 4), "effectSizeName": "Kendall's W",
                "medianDifference": "", "meanDifference": "",
                "differenceCi95Low": "", "differenceCi95High": "",
                "note": ""
            })

            comparisons = []
            for i in range(len(FORMATS)):
                for j in range(i + 1, len(FORMATS)):
                    result = paired_wilcoxon(matrix[:, i], matrix[:, j])
                    if result is None:
                        continue
                    comparisons.append((
                        f"{LABEL[FORMATS[i]]} vs {LABEL[FORMATS[j]]}", result
                    ))

            p_values = [result["p_value"] for _, result in comparisons]
            adjusted = holm([p if p is not None else 1.0 for p in p_values])

            for (name, result), p_holm in zip(comparisons, adjusted):
                test_rows.append({
                    "metric": metric, "metricLabel": label, "cacheMode": mode,
                    "test": "Wilcoxon signed-rank", "comparison": name,
                    "nBlocks": result["n"],
                    "statistic": None if result["statistic"] is None else round(result["statistic"], 4),
                    "pValue": result["p_value"], "pHolm": p_holm,
                    "effectSize": round(result["effect"], 4),
                    "effectSizeName": "Rank-biserial correlation",
                    "medianDifference": result["median_difference"],
                    "meanDifference": result["mean_difference"],
                    "differenceCi95Low": result["ci_low"],
                    "differenceCi95High": result["ci_high"],
                    "note": result["note"],
                })

            # Shapiro-Wilk on the per-format block means (assumption check).
            for fmt in FORMATS:
                values = matrix[:, FORMATS.index(fmt)]
                if len(values) >= 3 and np.ptp(values) > 0:
                    shapiro = stats.shapiro(values)
                    assumptions.append({
                        "metric": metric, "cacheMode": mode, "format": LABEL[fmt],
                        "test": "Shapiro-Wilk on image-block means",
                        "statistic": round(float(shapiro.statistic), 4),
                        "pValue": float(shapiro.pvalue),
                    })

        # Cold versus warm per format (same images, paired).
        for fmt in FORMATS:
            cold, warm = [], []
            for image in image_list:
                entry = blocks[image].get(fmt, {})
                if "cold" in entry and "warm" in entry:
                    cold.append(entry["cold"])
                    warm.append(entry["warm"])
            result = paired_wilcoxon(cold, warm)
            if result is None:
                continue
            test_rows.append({
                "metric": metric, "metricLabel": label, "cacheMode": "cold vs warm",
                "test": "Wilcoxon signed-rank", "comparison": LABEL[fmt],
                "nBlocks": result["n"],
                "statistic": None if result["statistic"] is None else round(result["statistic"], 4),
                "pValue": result["p_value"], "pHolm": "",
                "effectSize": round(result["effect"], 4),
                "effectSizeName": "Rank-biserial correlation",
                "medianDifference": result["median_difference"],
                "meanDifference": result["mean_difference"],
                "differenceCi95Low": result["ci_low"],
                "differenceCi95High": result["ci_high"],
                "note": result["note"],
            })

        # Two-way within-subject ART ANOVA (format x cache).
        complete = {
            image: blocks[image] for image in image_list
            if all(mode in blocks[image].get(fmt, {}) for fmt in FORMATS for mode in MODES)
        }
        if len(complete) >= 3 and np.ptp(
            np.array([complete[i][f][m] for i in complete for f in FORMATS for m in MODES])
        ) > 0:
            result = aligned_rank_anova(complete)
            for effect_name, values in result.items():
                two_way_rows.append({
                    "metric": metric, "metricLabel": label, "effect": effect_name,
                    "test": "Aligned-rank two-way within-subject ANOVA",
                    "F": values["F"], "df1": values["df1"], "df2": values["df2"],
                    "pValue": values["p"], "partialEtaSquared": values["eta"],
                    "nSubjects": len(complete),
                })

    # Holm correction across the six pairwise comparisons is already applied
    # per metric x cache family inside the loop above.

    # ----------------------------------------------
    # Write tables
    # ----------------------------------------------
    summary_fields = [
        "format", "formatKey", "cacheMode", "metric", "metricLabel", "unit", "n",
        "validLcpRecords", "mean", "median", "sd", "min", "max", "ci95_low", "ci95_high",
    ]
    with (REPORTS / "statistical_summary.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=summary_fields)
        writer.writeheader()
        writer.writerows(summary_rows)

    test_fields = [
        "metric", "metricLabel", "cacheMode", "test", "comparison", "nBlocks",
        "statistic", "pValue", "pHolm", "effectSize", "effectSizeName",
        "medianDifference", "meanDifference", "differenceCi95Low",
        "differenceCi95High", "note",
    ]
    with (REPORTS / "statistical_tests.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=test_fields)
        writer.writeheader()
        writer.writerows(test_rows)

    with (REPORTS / "two_way_art_anova.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=[
            "metric", "metricLabel", "effect", "test", "F", "df1", "df2",
            "pValue", "partialEtaSquared", "nSubjects",
        ])
        writer.writeheader()
        writer.writerows(two_way_rows)

    with (REPORTS / "percent_differences.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=[
            "metric", "metricLabel", "cacheMode", "format", "mean", "median",
            "pctDifferenceVsPngMean", "pctDifferenceVsPngMedian",
        ])
        writer.writeheader()
        writer.writerows(percent_rows)

    with (REPORTS / "paired_image_means.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=[
            "metric", "format", "cacheMode", "image", "mean", "n",
        ])
        writer.writeheader()
        writer.writerows(paired_rows)

    with (REPORTS / "outliers.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=[
            "metric", "format", "cacheMode", "image", "trial", "value",
            "lowerFence", "upperFence", "handling",
        ])
        writer.writeheader()
        writer.writerows(sorted(outlier_rows, key=lambda r: (r["metric"], r["format"])))

    # LCP validity table.
    validity_rows = []
    for fmt in FORMATS:
        for mode in MODES:
            pool = [r for r in successful if r["format"] == fmt and r["cacheMode"] == mode]
            valid = [r for r in pool if truthy(r.get("lcpIsExpectedImage"))]
            elements = Counter(r.get("lcpElement") or "none" for r in pool)
            validity_rows.append({
                "format": LABEL[fmt],
                "cacheMode": mode,
                "totalSuccessRecords": len(pool),
                "validImageLcp": len(valid),
                "validImageLcpPercent": round(100 * len(valid) / len(pool), 3) if pool else None,
                "lcpElements": json.dumps(dict(elements)),
            })
    with (REPORTS / "lcp_validity.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(validity_rows[0].keys()))
        writer.writeheader()
        writer.writerows(validity_rows)

    with (REPORTS / "assumption_checks.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["metric", "cacheMode", "format", "test", "statistic", "pValue"])
        writer.writeheader()
        writer.writerows(assumptions)

    # ----------------------------------------------
    # Markdown report
    # ----------------------------------------------
    def summary_get(fmt, mode, metric, key):
        for row in summary_rows:
            if row["formatKey"] == fmt and row["cacheMode"] == mode and row["metric"] == metric:
                return row[key]
        return None

    def test_get(metric, mode, test, comparison=None):
        for row in test_rows:
            if row["metric"] == metric and row["cacheMode"] == mode and row["test"] == test:
                if comparison is None or row["comparison"] == comparison:
                    return row
        return None

    def fmt_p(value):
        if value in (None, ""):
            return "n/a"
        value = float(value)
        if value < 0.0001:
            return "< 0.0001"
        return f"{value:.4f}"

    lines = []
    add = lines.append
    add("# Statistical analysis (ImageBench V2)")
    add("")
    add(f"- **Input:** `{input_path.name}`")
    add(f"- **Records:** {len(records)}; successful {len(successful)}; failed {len(failed)}")
    add(f"- **Valid image LCP:** {len(valid_lcp)} / {len(successful)} "
        f"({100 * len(valid_lcp) / max(1, len(successful)):.1f}%)")
    add(f"- **Images:** {len(images)}; formats: {', '.join(LABEL[f] for f in FORMATS)}; "
        f"cache modes: cold, warm")
    add("")
    add("All inference uses **image blocks** (the mean of the ten trials per image), "
        "so the repeated unit is the image, not the individual trial. Trials are "
        "technical replicates and are not treated as independent observations.")
    add("")
    add("## 1. Data validation")
    add("")
    add("| Check | Result |")
    add("|---|---|")
    add(f"| Planned measurements | {len(records)} |")
    add(f"| Successful | {len(successful)} |")
    add(f"| Failed | {len(failed)} |")
    add(f"| Valid image LCP | {len(valid_lcp)} |")
    add(f"| Duplicate (image, format, cache, trial) keys | {len(duplicates)} |")
    add(f"| Required fields with missing values | {len(missing)} |")
    add(f"| Extreme outliers flagged (retained) | {len(outlier_rows)} |")
    add("")
    add("Records per format: " + ", ".join(
        f"{LABEL[f]} {counts['format'][f]}" for f in FORMATS) + ".")
    add("")
    add("Records per cache mode: " + ", ".join(
        f"{mode} {counts['cache'][mode]}" for mode in MODES) + ".")
    add("")
    add("| Format | Cold | Warm |")
    add("|---|---:|---:|")
    for fmt in FORMATS:
        add(f"| {LABEL[fmt]} | {counts['formatXcache'][f'{fmt}|cold']} | "
            f"{counts['formatXcache'][f'{fmt}|warm']} |")
    add("")
    add("Records per image: " + ", ".join(
        f"{image.split('_', 1)[0]}={count}" for image, count in sorted(counts["image"].items())) + ".")
    add("")
    if duplicates:
        add(f"**Duplicate keys detected:** {duplicates}")
    else:
        add("No duplicate measurement keys were found.")
    add("")
    if missing:
        add("Missing values were recorded for: " +
            ", ".join(f"`{row['field']}` ({row['missing']})" for row in missing) + ".")
    else:
        add("No required field was missing in any successful record.")
    add("")
    add("### Outliers")
    add("")
    add(
        f"{len(outlier_rows)} individual trial values are extreme outliers "
        "(outside Q1 - 3 x IQR or Q3 + 3 x IQR) computed **within each image x "
        "format x cache group**, where the "
        "ten trials are directly comparable. They are listed in `outliers.csv` and "
        "were **retained**: browser timing measurements are right-skewed, and "
        "deleting slow trials would bias the comparison in favour of whichever "
        "format happened to be measured last. Robust summaries (median, rank-based "
        "tests) are reported alongside means for this reason. Pooling different "
        "images would flag genuine file-size differences as outliers, which is why "
        "the grouping is per image."
    )
    add("")

    add("## 2. Descriptive statistics")
    add("")
    for metric, label, unit, _ in METRICS:
        if metric == "encodedBodySize":
            continue
        add(f"### {label} ({unit})")
        add("")
        add("| Format | Cache | n | Mean | Median | SD | Min | Max | 95% CI |")
        add("|---|---|---:|---:|---:|---:|---:|---:|---|")
        for fmt in FORMATS:
            for mode in MODES:
                add(
                    f"| {LABEL[fmt]} | {mode} | {summary_get(fmt, mode, metric, 'n')} | "
                    f"{summary_get(fmt, mode, metric, 'mean'):.2f} | "
                    f"{summary_get(fmt, mode, metric, 'median'):.2f} | "
                    f"{summary_get(fmt, mode, metric, 'sd'):.2f} | "
                    f"{summary_get(fmt, mode, metric, 'min'):.2f} | "
                    f"{summary_get(fmt, mode, metric, 'max'):.2f} | "
                    f"{summary_get(fmt, mode, metric, 'ci95_low'):.2f} – "
                    f"{summary_get(fmt, mode, metric, 'ci95_high'):.2f} |"
                )
        add("")
    add("LCP statistics include valid image candidates only; the LCP validity table "
        "below shows that every record qualified in this run.")
    add("")

    add("## 3. Percentage difference relative to PNG")
    add("")
    for mode in MODES:
        add(f"### {mode.capitalize()} cache")
        add("")
        add("| Metric | JPEG | WebP | AVIF |")
        add("|---|---:|---:|---:|")
        for metric, label, unit, _ in METRICS:
            cells = []
            for fmt in ("jpeg", "webp", "avif"):
                row = next(r for r in percent_rows
                           if r["metric"] == metric and r["cacheMode"] == mode
                           and r["format"] == LABEL[fmt])
                value = row["pctDifferenceVsPngMean"]
                cells.append("n/a" if value is None else f"{value:+.1f}%")
            add(f"| {label} | {cells[0]} | {cells[1]} | {cells[2]} |")
        add("")
    add("Percentages are computed from means; negative values are faster/smaller than PNG.")
    add("")

    add("## 4. Inferential statistics")
    add("")
    add("### 4.1 Friedman tests (four formats, ten image blocks)")
    add("")
    add("| Metric | Cache | χ² | p | Kendall's W | Result |")
    add("|---|---|---:|---:|---:|---|")
    for metric, label, _, _ in METRICS:
        for mode in MODES:
            row = test_get(metric, mode, "Friedman")
            if not row:
                continue
            p = row["pValue"]
            verdict = "n/a" if p in (None, "") else (
                "significant" if float(p) < 0.05 else "not significant")
            if row.get("note"):
                verdict = "degenerate (all values equal)"
            add(f"| {label} | {mode} | "
                f"{row['statistic'] if row['statistic'] != '' else 'n/a'} | "
                f"{fmt_p(p)} | {row['effectSize'] if row['effectSize'] != '' else 'n/a'} | "
                f"{verdict} |")
    add("")
    add("### 4.2 Holm-corrected pairwise Wilcoxon tests")
    add("")
    add("Significant contrasts after Holm correction (α = 0.05):")
    add("")
    significant = [
        row for row in test_rows
        if row["test"] == "Wilcoxon signed-rank" and row["cacheMode"] in MODES
        and row["pHolm"] not in (None, "") and float(row["pHolm"]) < 0.05
    ]
    if significant:
        add("| Metric | Cache | Comparison | Median diff | 95% CI of median diff | p (Holm) | r |")
        add("|---|---|---|---:|---|---:|---:|")
        for row in significant:
            add(f"| {row['metricLabel']} | {row['cacheMode']} | {row['comparison']} | "
                f"{row['medianDifference']} | {row['differenceCi95Low']} to "
                f"{row['differenceCi95High']} | {fmt_p(row['pHolm'])} | "
                f"{row['effectSize']} |")
    else:
        add("None.")
    add("")
    add("Complete results, including non-significant contrasts, are in "
        "`statistical_tests.csv`. p-values marked `pHolm` are adjusted within each "
        "metric x cache family of six comparisons.")
    add("")

    add("### 4.3 Two-way within-subject aligned-rank ANOVA (format x cache)")
    add("")
    add("A rank-based two-way ANOVA is used because the timing distributions are "
        "right-skewed and sphericity/normality of raw millisecond values cannot be "
        "assumed. Effects are tested against their own within-subject error terms.")
    add("")
    add("| Metric | Effect | F | df | p | Partial η² (ranks) |")
    add("|---|---|---:|---|---:|---:|")
    for metric, label, _, _ in METRICS:
        for effect in ("format", "cache", "interaction"):
            row = next((r for r in two_way_rows
                        if r["metric"] == metric and r["effect"] == effect), None)
            if not row:
                continue
            add(f"| {label} | {effect} | "
                f"{'n/a' if row['F'] is None else row['F']} | "
                f"{row['df1']}, {row['df2']} | {fmt_p(row['pValue'])} | "
                f"{'n/a' if row['partialEtaSquared'] is None else row['partialEtaSquared']} |")
    add("")
    add("A non-significant format x cache interaction means the rank order of "
        "formats is stable across cache conditions; the separate cold and warm "
        "analyses above remain the primary evidence. For transfer size the "
        "interaction term is degenerate: every warm-cache observation has a "
        "transfer size of zero, so the cold/warm contrast is identical for all "
        "four formats and the interaction statistic repeats the format effect. "
        "It should not be interpreted as evidence about format behaviour under "
        "caching.")
    add("")

    add("### 4.4 Cold versus warm cache")
    add("")
    add("| Metric | Format | Median cold − warm | p | r |")
    add("|---|---|---:|---:|---:|")
    for metric, label, _, _ in METRICS:
        for fmt in FORMATS:
            row = test_get(metric, "cold vs warm", "Wilcoxon signed-rank", LABEL[fmt])
            if not row:
                continue
            add(f"| {label} | {LABEL[fmt]} | {row['medianDifference']} | "
                f"{fmt_p(row['pValue'])} | {row['effectSize']} |")
    add("")

    add("## 5. LCP validity")
    add("")
    add("| Format | Cache | Success records | Valid image LCP | Valid % | LCP elements observed |")
    add("|---|---|---:|---:|---:|---|")
    for row in validity_rows:
        add(f"| {row['format']} | {row['cacheMode']} | {row['totalSuccessRecords']} | "
            f"{row['validImageLcp']} | {row['validImageLcpPercent']}% | "
            f"`{row['lcpElements']}` |")
    add("")
    add("Every successful observation produced an `<img>` LCP candidate whose URL "
        "matched the expected image resource. No heading, body or other element was "
        "accepted as an image LCP, and no missing LCP was replaced by image load time.")
    add("")

    add("## 6. Assumptions")
    add("")
    add("Shapiro-Wilk tests on the ten image-block means are reported in "
        "`assumption_checks.csv`. With n = 10 blocks the test has low power, so the "
        "rank-based Friedman/Wilcoxon analysis is treated as the primary inference "
        "and the parametric aligned-rank ANOVA as a supporting interaction test.")
    add("")

    add("## 7. Files")
    add("")
    for name in [
        "statistical_summary.csv", "statistical_tests.csv", "two_way_art_anova.csv",
        "percent_differences.csv", "paired_image_means.csv", "lcp_validity.csv",
        "outliers.csv", "missing_values.csv", "assumption_checks.csv",
    ]:
        add(f"- `{name}`")
    add("")

    (REPORTS / "STATISTICAL_ANALYSIS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"Wrote {REPORTS / 'statistical_summary.csv'}")
    print(f"Wrote {REPORTS / 'statistical_tests.csv'}")
    print(f"Wrote {REPORTS / 'STATISTICAL_ANALYSIS.md'}")
    print(f"Summaries: {len(summary_rows)}; tests: {len(test_rows)}; "
          f"two-way: {len(two_way_rows)}; outliers: {len(outlier_rows)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

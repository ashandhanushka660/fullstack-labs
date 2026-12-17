#!/usr/bin/env python3
"""
ImageBench V2 - image quality wrapper.

Re-runs the project's validated PSNR/SSIM analysis against
`dataset/converted_v2` and writes the results into `website/v2/reports/`
instead of the shared `website/results/` directory.

The computation itself is unchanged: RGB pixels are compared after compositing
both reference and test image on white, so the one transparent source image is
handled consistently for JPEG/AVIF (which discard alpha) and PNG/WebP (which
preserve it). Alpha preservation is reported separately in the source script.

Usage
    /home/ashan/research paper assingment/research/.venv/bin/python src/analyze-quality-v2.py

Inputs   dataset/original/*.png, dataset/converted_v2/{jpeg,png,webp,avif}/*
Outputs  reports/image_quality_results.csv
         reports/compression_summary.csv
         reports/image_quality_analysis.md
"""

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEBSITE = ROOT.parent
REPORTS = ROOT / "reports"

REPORTS.mkdir(parents=True, exist_ok=True)

spec = importlib.util.spec_from_file_location(
    "image_quality_engine", WEBSITE / "analyze-image-quality.py"
)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

# Redirect every output to the V2 reports directory. The input paths
# (dataset/original, dataset/converted_v2) are already correct for V2.
module.RESULTS = REPORTS

raise SystemExit(module.main())

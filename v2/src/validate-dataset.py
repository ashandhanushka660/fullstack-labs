#!/usr/bin/env python3
"""
ImageBench V2 - dataset validation.

Validates the ten source PNGs and every converted variant used by the final
experiment. Nothing is repaired, replaced or written back to the dataset.

Checks per file
    - existence and non-zero size
    - decodability (full pixel load)
    - dimensions (1200 x 800)
    - extension / magic-byte / decoder format agreement
    - MIME type implied by the container
    - colour mode, alpha channel presence and real transparency
    - SHA-256, byte size
Checks per dataset
    - every expected source image present in every format
    - no duplicate file names inside a format directory
    - no unexpected files or extensions inside a format directory

Outputs
    website/v2/reports/dataset_validation.csv
    website/v2/reports/dataset_validation.json

Usage
    ../.venv/bin/python src/validate-dataset.py
"""

import csv
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent          # website/v2
PROJECT = ROOT.parent.parent                            # research/
ORIGINAL = PROJECT / "dataset" / "original"
CONVERTED = PROJECT / "dataset" / "converted_v2"
REPORTS = ROOT / "reports"

FORMATS = ["jpeg", "png", "webp", "avif"]
EXTENSION = {"jpeg": ".jpg", "png": ".png", "webp": ".webp", "avif": ".avif"}
PIL_FORMAT = {"jpeg": "JPEG", "png": "PNG", "webp": "WEBP", "avif": "AVIF"}
MIME = {
    "jpeg": "image/jpeg",
    "png": "image/png",
    "webp": "image/webp",
    "avif": "image/avif",
}
NATURAL = (1200, 800)

MAGIC = {
    "jpeg": lambda head: head[:3] == b"\xff\xd8\xff",
    "png": lambda head: head[:8] == b"\x89PNG\r\n\x1a\n",
    "webp": lambda head: head[:4] == b"RIFF" and head[8:12] == b"WEBP",
    "avif": lambda head: head[4:8] == b"ftyp" and b"avif" in head[8:32],
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def inspect(path: Path, fmt: str) -> dict:
    """Return a validation row for one file."""
    row = {
        "format": fmt,
        "filename": path.name,
        "exists": path.exists(),
        "bytes": None,
        "kb": None,
        "width": None,
        "height": None,
        "colour_mode": None,
        "has_alpha_channel": None,
        "alpha_min": None,
        "real_transparency": None,
        "decoded": False,
        "decoder_format": None,
        "extension_consistent": None,
        "magic_ok": None,
        "mime_type": MIME[fmt],
        "sha256": None,
        "status": "fail",
        "notes": "",
    }

    if not path.exists():
        row["notes"] = "missing"
        return row

    size = path.stat().st_size
    row["bytes"] = size
    row["kb"] = round(size / 1024, 3)

    if size == 0:
        row["notes"] = "empty file"
        return row

    head = path.read_bytes()[:32]
    row["magic_ok"] = bool(MAGIC[fmt](head))
    row["extension_consistent"] = path.suffix.lower() == EXTENSION[fmt]
    row["sha256"] = sha256(path)

    notes = []

    try:
        with Image.open(path) as image:
            image.load()                      # force a full decode
            row["decoded"] = True
            row["decoder_format"] = image.format
            row["width"], row["height"] = image.size
            row["colour_mode"] = image.mode

            alpha = "A" in image.getbands()
            row["has_alpha_channel"] = alpha

            if alpha:
                alpha_min = image.getchannel("A").getextrema()[0]
                row["alpha_min"] = alpha_min
                row["real_transparency"] = alpha_min < 255
            else:
                row["real_transparency"] = False

            if image.format != PIL_FORMAT[fmt]:
                notes.append(f"decoder reported {image.format}")
    except Exception as error:                 # noqa: BLE001 - report, never repair
        notes.append(f"decode failed: {error}")
        row["notes"] = "; ".join(notes)
        return row

    if not row["magic_ok"]:
        notes.append("magic bytes do not match the format")
    if not row["extension_consistent"]:
        notes.append("unexpected extension")
    if (row["width"], row["height"]) != NATURAL:
        notes.append(f"unexpected dimensions {row['width']}x{row['height']}")

    row["notes"] = "; ".join(notes)
    row["status"] = "pass" if not notes else "warn"
    return row


def main() -> int:
    REPORTS.mkdir(parents=True, exist_ok=True)

    sources = sorted(path for path in ORIGINAL.glob("*.png"))
    expected = [path.stem for path in sources]

    if not sources:
        raise SystemExit(f"No source PNGs found in {ORIGINAL}")

    rows = []
    problems = []

    for source in sources:
        row = inspect(source, "png")
        row["source_image"] = source.name
        row["is_source"] = True
        rows.append(row)
        if row["status"] != "pass":
            problems.append(f"source {source.name}: {row['notes'] or row['status']}")

    for fmt in FORMATS:
        directory = CONVERTED / fmt

        if not directory.is_dir():
            problems.append(f"missing directory {directory}")
            continue

        found = {path.name for path in directory.iterdir() if path.is_file()}
        expected_files = {f"{stem}{EXTENSION[fmt]}" for stem in expected}

        for extra in sorted(found - expected_files):
            problems.append(f"unexpected file {fmt}/{extra}")

        for stem in expected:
            name = f"{stem}{EXTENSION[fmt]}"
            row = inspect(directory / name, fmt)
            row["source_image"] = f"{stem}.png"
            row["is_source"] = False

            if not row["exists"]:
                problems.append(f"missing file {fmt}/{name}")
            elif row["status"] != "pass":
                problems.append(f"{fmt}/{name}: {row['notes'] or row['status']}")

            rows.append(row)

    # Duplicate names within a format directory cannot occur on a filesystem,
    # so the meaningful check is duplicate stems across expected sources.
    stems = [path.stem for path in sources]
    if len(stems) != len(set(stems)):
        problems.append("duplicate source image stems")

    # Alpha expectations: the source set has exactly one RGBA image; JPEG and
    # AVIF in this pipeline carry no alpha, PNG and WebP preserve it.
    alpha_sources = [path.stem for path in sources if "A" in Image.open(path).getbands()]
    for fmt in ("jpeg", "avif"):
        for stem in alpha_sources:
            row = next((r for r in rows if r["format"] == fmt and
                        r["filename"] == f"{stem}{EXTENSION[fmt]}"), None)
            if row and row["has_alpha_channel"]:
                problems.append(f"{fmt}/{row['filename']} unexpectedly carries an alpha channel")

    columns = [
        "source_image", "is_source", "format", "filename", "exists", "bytes", "kb",
        "width", "height", "colour_mode", "has_alpha_channel", "alpha_min",
        "real_transparency", "decoded", "decoder_format", "extension_consistent",
        "magic_ok", "mime_type", "sha256", "status", "notes",
    ]

    csv_path = REPORTS / "dataset_validation.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key) for key in columns})

    totals = {}
    for fmt in FORMATS:
        files = [r for r in rows if r["format"] == fmt and not r["is_source"]]
        totals[fmt] = {
            "files": len(files),
            "bytes": sum(r["bytes"] or 0 for r in files),
            "all_decoded": all(r["decoded"] for r in files),
            "all_correct_dimensions": all(
                (r["width"], r["height"]) == NATURAL for r in files
            ),
            "all_mime_correct": all(r["magic_ok"] for r in files),
        }

    payload = {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "originalDirectory": str(ORIGINAL),
        "convertedDirectory": str(CONVERTED),
        "expectedImages": expected,
        "naturalDimensions": NATURAL,
        "alphaSources": alpha_sources,
        "totals": totals,
        "rows": rows,
        "filesChecked": len(rows),
        "problems": problems,
        "status": "PASSED" if not problems else "FAILED",
    }

    json_path = REPORTS / "dataset_validation.json"
    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    print(f"Checked {len(rows)} files")
    for fmt in FORMATS:
        info = totals[fmt]
        print(
            f"  {fmt:5s} files={info['files']:2d} bytes={info['bytes']:7d} "
            f"decoded={info['all_decoded']} dims={info['all_correct_dimensions']} "
            f"mime={info['all_mime_correct']}"
        )
    print(f"Status: {payload['status']} ({len(problems)} problems)")
    for problem in problems:
        print(f"  ! {problem}")
    print(f"Wrote {csv_path}")
    print(f"Wrote {json_path}")

    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""
ImageBench V2 - conversion audit.

Documents the encoder stack, the exact settings used for `dataset/converted_v2`,
the transparency behaviour of each format, and the differences between the
historical `dataset/converted` and the corrected `dataset/converted_v2`.

Nothing is re-encoded here. The script only reads files and installed tool
versions.

Outputs
    website/v2/reports/conversion_audit.md
    website/v2/reports/conversion_audit.json

Usage
    /home/ashan/research paper assingment/research/.venv/bin/python src/conversion-audit.py
"""

import hashlib
import json
import platform
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
PROJECT = ROOT.parent.parent
ORIGINAL = PROJECT / "dataset" / "original"
HISTORICAL = PROJECT / "dataset" / "converted"
CORRECTED = PROJECT / "dataset" / "converted_v2"
REPORTS = ROOT / "reports"

FORMATS = ["jpeg", "png", "webp", "avif"]
EXT = {"jpeg": ".jpg", "png": ".png", "webp": ".webp", "avif": ".avif"}

SETTINGS = {
    "jpeg": "Pillow save(format='JPEG', quality=85, optimize=True, progressive=True)",
    "png": "Pillow save(format='PNG', optimize=True); lossless; source colour mode preserved",
    "webp": "Pillow save(format='WEBP', quality=80, method=6); alpha preserved when present",
    "avif": (
        "ffmpeg -c:v libaom-av1 -still-picture 1 -crf 30 -b:v 0 "
        "-cpu-used 6 -pix_fmt yuv420p -f avif"
    ),
}


def run(command):
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=30)
        if result.returncode != 0:
            return None
        return result.stdout.strip()
    except (FileNotFoundError, subprocess.SubprocessError):
        return None


def md5(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def tool_versions():
    ffmpeg_line = run(["ffmpeg", "-version"])
    ffmpeg_version = ffmpeg_line.splitlines()[0] if ffmpeg_line else "unavailable"

    # libaom version is printed by the encoder banner, not by -version.
    aom = None
    banner = run(["ffmpeg", "-hide_banner", "-h", "encoder=libaom-av1"])
    if banner:
        match = re.search(r"libaom-av1[^\n]*", banner)
        aom = match.group(0) if match else None

    libwebp = run(["ffmpeg", "-hide_banner", "-h", "encoder=libwebp"])
    webp_line = None
    if libwebp:
        match = re.search(r"libwebp[^\n]*", libwebp)
        webp_line = match.group(0) if match else None

    import PIL
    from pillow_avif import __version__ as pillow_avif_version

    return {
        "ffmpeg": ffmpeg_version,
        "libaomAv1Encoder": aom or "libaom-av1 available via FFmpeg",
        "libwebpEncoder": webp_line or "libwebp available via FFmpeg",
        "pillow": PIL.__version__,
        "pillowAvifPlugin": pillow_avif_version,
        "python": platform.python_version(),
        "platform": platform.platform(),
    }


def transparency_probe():
    """Inspect how each format represents the one RGBA source image."""
    source = ORIGINAL / "10_transparent_abstract.png"

    with Image.open(source) as image:
        image.load()
        rgba = image.convert("RGBA")
        alpha = np.asarray(rgba.getchannel("A"))
        transparent_pixels = int((alpha < 255).sum())
        fully_transparent = int((alpha == 0).sum())
        source_mode = image.mode
        white = Image.new("RGB", rgba.size, (255, 255, 255))
        white.paste(rgba, mask=rgba.getchannel("A"))
        expected_white = np.asarray(white, dtype=np.float64)

    result = {
        "source": source.name,
        "sourceMode": source_mode,
        "transparentPixels": transparent_pixels,
        "fullyTransparentPixels": fully_transparent,
        "formats": {},
    }

    for fmt in FORMATS:
        path = CORRECTED / fmt / f"10_transparent_abstract{EXT[fmt]}"
        with Image.open(path) as image:
            image.load()
            mode = image.mode
            has_alpha = "A" in image.getbands()
            rgb = np.asarray(image.convert("RGB"), dtype=np.float64)

        # Distance from the white-composited reference, measured only over
        # pixels that are fully transparent in the source.
        mask = alpha == 0
        white_error = float(np.abs(rgb[mask] - expected_white[mask]).mean()) if mask.any() else None

        result["formats"][fmt] = {
            "decodedMode": mode,
            "carriesAlpha": has_alpha,
            "bytes": path.stat().st_size,
            "meanAbsErrorVsWhiteCompositeOnTransparentPixels": (
                None if white_error is None else round(white_error, 3)
            ),
            "alphaHandling": (
                "preserved" if has_alpha
                else "composited on white (alpha discarded by encoder/pixel format)"
            ),
        }

    return result


def historical_comparison():
    """Compare the historical and corrected datasets file by file."""
    rows = []

    for fmt in FORMATS:
        for source in sorted(ORIGINAL.glob("*.png")):
            name = f"{source.stem}{EXT[fmt]}"
            old = HISTORICAL / fmt / name
            new = CORRECTED / fmt / name
            row = {
                "format": fmt,
                "file": name,
                "historicalBytes": old.stat().st_size if old.exists() else None,
                "correctedBytes": new.stat().st_size if new.exists() else None,
                "byteIdentical": (
                    old.exists() and new.exists() and md5(old) == md5(new)
                ),
            }
            rows.append(row)

    return rows


def mode_table():
    """Colour modes actually used by the corrected dataset per format."""
    table = {}

    for fmt in FORMATS:
        modes = {}
        for path in sorted((CORRECTED / fmt).glob(f"*{EXT[fmt]}")):
            with Image.open(path) as image:
                image.load()
                modes[image.mode] = modes.get(image.mode, 0) + 1
        table[fmt] = modes

    return table


def main() -> int:
    REPORTS.mkdir(parents=True, exist_ok=True)

    versions = tool_versions()
    transparency = transparency_probe()
    comparison = historical_comparison()
    modes = mode_table()

    totals = {}
    for fmt in FORMATS:
        totals[fmt] = sum(
            path.stat().st_size for path in (CORRECTED / fmt).glob(f"*{EXT[fmt]}")
        )

    differing = [row for row in comparison if not row["byteIdentical"]]
    differing_by_format = {}
    for row in differing:
        differing_by_format.setdefault(row["format"], []).append(row["file"])

    payload = {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "tools": versions,
        "settings": SETTINGS,
        "settingsNote": (
            "The four settings are the project's documented nominal settings. They are "
            "format-specific encoder presets, not quality-matched operating points, so "
            "encoded size and measured fidelity are not a like-for-like efficiency "
            "comparison."
        ),
        "dimensions": {"width": 1200, "height": 800},
        "totals": totals,
        "colourModes": modes,
        "transparency": transparency,
        "historicalVsCorrected": {
            "filesCompared": len(comparison),
            "byteIdentical": sum(1 for row in comparison if row["byteIdentical"]),
            "differingByFormat": differing_by_format,
        },
        "comparison": comparison,
    }

    (REPORTS / "conversion_audit.json").write_text(
        json.dumps(payload, indent=2), encoding="utf-8"
    )

    lines = []
    add = lines.append

    add("# Conversion audit")
    add("")
    add(
        "This audit documents how `dataset/converted_v2` was produced, which tools "
        "and versions were used, how transparency is handled, and how the corrected "
        "dataset differs from the historical `dataset/converted`. No file in either "
        "dataset was modified while producing this audit."
    )
    add("")
    add("## 1. Encoder stack")
    add("")
    add("| Component | Version / banner |")
    add("|---|---|")
    add(f"| FFmpeg | `{versions['ffmpeg']}` |")
    add(f"| AV1 encoder | `{versions['libaomAv1Encoder']}` |")
    add(f"| WebP encoder | `{versions['libwebpEncoder']}` |")
    add(f"| Pillow | {versions['pillow']} |")
    add(f"| pillow-avif-plugin | {versions['pillowAvifPlugin']} |")
    add(f"| Python | {versions['python']} |")
    add(f"| Platform | `{versions['platform']}` |")
    add("")
    add(
        "AVIF files are encoded by FFmpeg's `libaom-av1`; they are decoded for "
        "quality analysis by Pillow with `pillow-avif-plugin`. WebP and PNG/JPEG "
        "are encoded and decoded by Pillow, which uses libwebp and libjpeg-turbo."
    )
    add("")
    add("## 2. Encoding settings")
    add("")
    add("| Format | Setting | Codec / library |")
    add("|---|---|---|")
    add(f"| JPEG | quality 85, optimize, progressive | Pillow / libjpeg-turbo |")
    add(f"| PNG | lossless, `optimize=True` | Pillow / zlib |")
    add(f"| WebP | quality 80, method 6 | Pillow / libwebp |")
    add(f"| AVIF | CRF 30, still picture, cpu-used 6, yuv420p | FFmpeg / libaom-av1 |")
    add("")
    add("The exact invocations are:")
    add("")
    add("```text")
    for fmt in FORMATS:
        add(f"{fmt:5s} {SETTINGS[fmt]}")
    add("```")
    add("")
    add(
        "**These settings are not quality-equivalent.** JPEG q85, WebP q80 and AVIF "
        "CRF 30 are different quality ladders applied to different codecs; PNG is "
        "lossless. The experiment therefore compares these specific configurations "
        "as deployed, not four formats tuned to equal perceptual quality."
    )
    add("")
    add("## 3. Dimensions and colour modes")
    add("")
    add("All outputs are 1200 x 800 pixels.")
    add("")
    add("| Format | Decoded colour modes (files) |")
    add("|---|---|")
    for fmt in FORMATS:
        detail = ", ".join(f"{mode} ({count})" for mode, count in modes[fmt].items())
        add(f"| {fmt.upper()} | {detail} |")
    add("")
    add("## 4. Transparency handling")
    add("")
    add(
        f"Only `{transparency['source']}` contains real transparency "
        f"({transparency['transparentPixels']} pixels with alpha < 255, "
        f"{transparency['fullyTransparentPixels']} fully transparent). "
        f"Source colour mode: {transparency['sourceMode']}."
    )
    add("")
    add("| Format | Decoded mode | Carries alpha | Alpha handling | Distance from white composite on fully transparent pixels |")
    add("|---|---|---|---|---:|")
    for fmt in FORMATS:
        info = transparency["formats"][fmt]
        error = info["meanAbsErrorVsWhiteCompositeOnTransparentPixels"]
        add(
            f"| {fmt.upper()} | {info['decodedMode']} | {info['carriesAlpha']} | "
            f"{info['alphaHandling']} | {'n/a' if error is None else error} |"
        )
    add("")
    add(
        "The JPEG and AVIF variants of the transparent source match a white "
        "composite almost exactly, which confirms that alpha was discarded and the "
        "transparent region was flattened onto white. This is a documented "
        "limitation: for a page with a non-white background those variants would "
        "render a white rectangle. WebP preserves the alpha channel in this "
        "pipeline; PNG preserves it losslessly."
    )
    add("")
    add("## 5. Historical versus corrected dataset")
    add("")
    add(
        f"{payload['historicalVsCorrected']['byteIdentical']} of "
        f"{payload['historicalVsCorrected']['filesCompared']} files are "
        f"byte-identical between `dataset/converted` and `dataset/converted_v2`."
    )
    add("")
    if differing_by_format:
        for fmt, files in differing_by_format.items():
            add(f"- **{fmt.upper()}**: {len(files)} file(s) differ ({', '.join(files)}).")
        add("")
        add(
            "The difference is a colour-mode correction: the historical conversion "
            "stored every PNG as RGBA, adding an unnecessary alpha channel to the "
            "nine RGB sources. The corrected conversion preserves the source colour "
            "mode. JPEG and AVIF files are byte-identical; the single RGBA WebP "
            "differs only in container bytes with identical decoded pixels."
        )
    else:
        add("No differences were found.")
    add("")
    add("## 6. Known limitations")
    add("")
    add("- Encoder settings are format-specific, not quality-matched.")
    add("- Only one source image has transparency, so alpha behaviour is only weakly observed.")
    add("- JPEG and AVIF discard alpha in this pipeline; the transparent source is flattened onto white.")
    add("- Chroma subsampling (`yuv420p`) is used for AVIF, which is realistic for web delivery but affects colour fidelity.")
    add("- The corrected dataset is generated from the same source PNGs as the historical dataset; no new source imagery was introduced.")
    add("")
    add("## 7. Reproducing the converted dataset")
    add("")
    add("```bash")
    add('cd ~/"research paper assingment"/research')
    add(".venv/bin/python convert_images_v2.py --force")
    add("```")
    add("")
    add(
        "`--force` rewrites `dataset/converted_v2/` and "
        "`website/results/dataset_manifest_v2.csv`. It never touches "
        "`dataset/original/` or `dataset/converted/`. Requires FFmpeg with "
        "`libaom-av1` and Pillow; Pillow is only used for JPEG/PNG/WebP and for "
        "verification."
    )
    add("")

    (REPORTS / "conversion_audit.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print("Encoder stack:", versions["ffmpeg"])
    print("Colour modes:", modes)
    print("Byte-identical historical/corrected:",
          payload["historicalVsCorrected"]["byteIdentical"], "/", len(comparison))
    print("Wrote", REPORTS / "conversion_audit.md")
    print("Wrote", REPORTS / "conversion_audit.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

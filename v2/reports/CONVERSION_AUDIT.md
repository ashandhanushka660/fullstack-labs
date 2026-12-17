# Conversion audit

This is the required audit report. It is generated from the measured encoding metadata and the decoded pixel evidence, and is reproduced in full below. The machine-readable form is `conversion_audit.json`; the raw per-file comparison table is `dataset_validation.csv`.

This audit documents how `dataset/converted_v2` was produced, which tools and versions were used, how transparency is handled, and how the corrected dataset differs from the historical `dataset/converted`. No file in either dataset was modified while producing this audit.

## 1. Encoder stack

| Component | Version / banner |
|---|---|
| FFmpeg | `ffmpeg version 8.0.1-3ubuntu2 Copyright (c) 2000-2025 the FFmpeg developers` |
| AV1 encoder | `libaom-av1 [libaom AV1]:` |
| WebP encoder | `libwebp [libwebp WebP image]:` |
| Pillow | 13.0.0 |
| pillow-avif-plugin | 1.6.0 |
| Python | 3.14.4 |
| Platform | `Linux-7.0.0-44-generic-x86_64-with-glibc2.43` |

AVIF files are encoded by FFmpeg's `libaom-av1`; they are decoded for quality analysis by Pillow with `pillow-avif-plugin`. WebP and PNG/JPEG are encoded and decoded by Pillow, which uses libwebp and libjpeg-turbo.

## 2. Encoding settings

| Format | Setting | Codec / library |
|---|---|---|
| JPEG | quality 85, optimize, progressive | Pillow / libjpeg-turbo |
| PNG | lossless, `optimize=True` | Pillow / zlib |
| WebP | quality 80, method 6 | Pillow / libwebp |
| AVIF | CRF 30, still picture, cpu-used 6, yuv420p | FFmpeg / libaom-av1 |

The exact invocations are:

```text
jpeg  Pillow save(format='JPEG', quality=85, optimize=True, progressive=True)
png   Pillow save(format='PNG', optimize=True); lossless; source colour mode preserved
webp  Pillow save(format='WEBP', quality=80, method=6); alpha preserved when present
avif  ffmpeg -c:v libaom-av1 -still-picture 1 -crf 30 -b:v 0 -cpu-used 6 -pix_fmt yuv420p -f avif
```

**These settings are not quality-equivalent.** JPEG q85, WebP q80 and AVIF CRF 30 are different quality ladders applied to different codecs; PNG is lossless. The experiment therefore compares these specific configurations as deployed, not four formats tuned to equal perceptual quality.

## 3. Dimensions and colour modes

All outputs are 1200 x 800 pixels.

| Format | Decoded colour modes (files) |
|---|---|
| JPEG | RGB (10) |
| PNG | RGB (9), RGBA (1) |
| WEBP | RGB (9), RGBA (1) |
| AVIF | RGB (10) |

## 4. Transparency handling

Only `10_transparent_abstract.png` contains real transparency (896106 pixels with alpha < 255, 577508 fully transparent). Source colour mode: RGBA.

| Format | Decoded mode | Carries alpha | Alpha handling | Distance from white composite on fully transparent pixels |
|---|---|---|---|---:|
| JPEG | RGB | False | composited on white (alpha discarded by encoder/pixel format) | 0.0 |
| PNG | RGBA | True | preserved | 255.0 |
| WEBP | RGBA | True | preserved | 251.281 |
| AVIF | RGB | False | composited on white (alpha discarded by encoder/pixel format) | 0.002 |

The JPEG and AVIF variants of the transparent source match a white composite almost exactly, which confirms that alpha was discarded and the transparent region was flattened onto white. This is a documented limitation: for a page with a non-white background those variants would render a white rectangle. WebP preserves the alpha channel in this pipeline; PNG preserves it losslessly.

## 5. Historical versus corrected dataset

30 of 40 files are byte-identical between `dataset/converted` and `dataset/converted_v2`.

- **PNG**: 9 file(s) differ (01_sunset_landscape.png, 02_mountain_lake.png, 03_city_night.png, 04_stylized_portrait.png, 05_product_bottle.png, 06_product_shoe.png, 07_food_still_life.png, 08_floral_illustration.png, 09_geometric_graphic.png).
- **WEBP**: 1 file(s) differ (10_transparent_abstract.webp).

The difference is a colour-mode correction: the historical conversion stored every PNG as RGBA, adding an unnecessary alpha channel to the nine RGB sources. The corrected conversion preserves the source colour mode. JPEG and AVIF files are byte-identical; the single RGBA WebP differs only in container bytes with identical decoded pixels.

## 6. Known limitations

- Encoder settings are format-specific, not quality-matched.
- Only one source image has transparency, so alpha behaviour is only weakly observed.
- JPEG and AVIF discard alpha in this pipeline; the transparent source is flattened onto white.
- Chroma subsampling (`yuv420p`) is used for AVIF, which is realistic for web delivery but affects colour fidelity.
- The corrected dataset is generated from the same source PNGs as the historical dataset; no new source imagery was introduced.

## 7. Reproducing the converted dataset

```bash
cd ~/"research paper assingment"/research
.venv/bin/python convert_images_v2.py --force
```

`--force` rewrites `dataset/converted_v2/` and `website/results/dataset_manifest_v2.csv`. It never touches `dataset/original/` or `dataset/converted/`. Requires FFmpeg with `libaom-av1` and Pillow; Pillow is only used for JPEG/PNG/WebP and for verification.



# Software and hardware environment report

Collected on this machine for run `run_2026-12-15T18-10-01-878Z`. Values are read from the run metadata and the installed toolchain; nothing is inferred.

## 1. Hardware

| Component | Value |
|---|---|
| CPU | Intel(R) Celeron(R) CPU 3865U @ 1.80GHz |
| Logical CPUs | 2 |
| Total memory | 11.09 GiB |
| Architecture | x64 |

## 2. Operating system

| Component | Value |
|---|---|
| OS | Linux 7.0.0-44-generic |
| Platform | linux |

## 3. Browser and automation

| Component | Value |
|---|---|
| Browser | Playwright Chromium (headless) |
| Browser version | 160.0.8195.19 |
| Node.js | v24.22.1 |
| Viewport | 1365 x 900 CSS px, DPR 1 |
| Natural image size | 1200 x 800 |
| CSS display size | 600 x 400 |
| Observation window | 1000 ms |

## 4. Encoders and analysis toolchain

| Component | Version / banner |
|---|---|
| FFmpeg | `ffmpeg version 8.0.1-3ubuntu2` |
| AV1 encoder | `libaom-av1 [libaom AV1]:` |
| WebP encoder | `libwebp [libwebp WebP image]:` |
| Python | 3.14.4 |
| Pillow | 13.0.0 |
| pillow-avif-plugin | 1.6.0 |

Analysis libraries: NumPy and SciPy (statistics), Matplotlib (figures). pandas and statsmodels were not used; the repeated-measures tests are implemented directly on NumPy arrays with SciPy distribution functions, which keeps the statistical method explicit and auditable.

## 5. Server

| Component | Value |
|---|---|
| Framework | Express (see `../package.json`) |
| Bind address | `http://127.0.0.1:3002` (loopback only) |
| Dataset | `/home/ashan/research paper assingment/research/dataset/converted_v2` |
| Benchmark page cache policy | `no-store` |
| Image cache policy | `public, max-age=31536000, immutable` |


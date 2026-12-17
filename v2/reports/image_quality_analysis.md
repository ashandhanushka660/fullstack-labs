# Image Quality and Compression Analysis

## Scope and method

This analysis measures each corrected variant in `dataset/converted_v2/` against the original PNG in `dataset/original/`. The original images are 1200 x 800 pixels. PSNR and SSIM were computed on RGB samples after compositing both the reference and the test image onto an opaque white background. Compositing is required for a like-for-like comparison because JPEG and AVIF in this pipeline do not carry alpha, while PNG and WebP do for the single source image that contains transparency. Alpha preservation is reported separately and is not captured by the RGB quality metrics.

The nominal encoder settings are format-specific and are **not** quality-equivalent: JPEG quality 85, WebP quality 80, AVIF CRF 30, and PNG lossless. The measured PSNR/SSIM values show the actual quality obtained at those settings; they should not be read as a comparison of formats at equal perceptual quality.

## Compression summary

| Format | Total original (bytes) | Total compressed (bytes) | Compression ratio | Total size reduction | Mean PSNR (dB) | Mean SSIM | Mean bits/pixel | Encoder setting |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| JPEG | 132,115 | 401,600 | 0.329 | -203.98% | 40.05 | 0.9835 | 0.3347 | Quality 85, optimize, progressive |
| PNG | 132,115 | 112,269 | 1.177 | 15.02% | infinite (lossless) | 1.0000 | 0.0936 | Lossless, optimize=True |
| WebP | 132,115 | 172,122 | 0.768 | -30.28% | 40.85 | 0.9901 | 0.1434 | Quality 80, method 6 |
| AVIF | 132,115 | 40,741 | 3.243 | 69.16% | 41.74 | 0.9926 | 0.0340 | libaom-av1 CRF 30, yuv420p |

## Per-image results

| Image | Format | Bytes | Reduction vs original | PSNR (dB) | SSIM | Pixels identical |
|---|---|---:|---:|---:|---:|---|
| 01_sunset_landscape.png | JPEG | 33,645 | -136.50% | 42.57 | 0.9879 | no |
| 01_sunset_landscape.png | PNG | 11,541 | 18.87% | infinite | 1.0000 | yes |
| 01_sunset_landscape.png | WebP | 12,038 | 15.38% | 43.32 | 0.9912 | no |
| 01_sunset_landscape.png | AVIF | 3,305 | 76.77% | 44.79 | 0.9942 | no |
| 02_mountain_lake.png | JPEG | 40,417 | -199.38% | 41.35 | 0.9869 | no |
| 02_mountain_lake.png | PNG | 11,076 | 17.96% | infinite | 1.0000 | yes |
| 02_mountain_lake.png | WebP | 13,818 | -2.36% | 41.67 | 0.9909 | no |
| 02_mountain_lake.png | AVIF | 3,408 | 74.76% | 44.31 | 0.9953 | no |
| 03_city_night.png | JPEG | 58,243 | -613.94% | 34.26 | 0.9674 | no |
| 03_city_night.png | PNG | 7,355 | 9.84% | infinite | 1.0000 | yes |
| 03_city_night.png | WebP | 22,422 | -174.85% | 35.18 | 0.9817 | no |
| 03_city_night.png | AVIF | 3,996 | 51.02% | 35.44 | 0.9848 | no |
| 04_stylized_portrait.png | JPEG | 28,557 | -155.45% | 42.68 | 0.9914 | no |
| 04_stylized_portrait.png | PNG | 9,617 | 13.97% | infinite | 1.0000 | yes |
| 04_stylized_portrait.png | WebP | 10,588 | 5.29% | 44.07 | 0.9951 | no |
| 04_stylized_portrait.png | AVIF | 2,434 | 78.23% | 45.04 | 0.9965 | no |
| 05_product_bottle.png | JPEG | 20,420 | -128.36% | 45.51 | 0.9953 | no |
| 05_product_bottle.png | PNG | 7,753 | 13.30% | infinite | 1.0000 | yes |
| 05_product_bottle.png | WebP | 6,440 | 27.98% | 45.70 | 0.9967 | no |
| 05_product_bottle.png | AVIF | 1,794 | 79.94% | 46.43 | 0.9976 | no |
| 06_product_shoe.png | JPEG | 25,596 | -181.37% | 41.13 | 0.9885 | no |
| 06_product_shoe.png | PNG | 7,540 | 17.12% | infinite | 1.0000 | yes |
| 06_product_shoe.png | WebP | 9,970 | -9.60% | 41.75 | 0.9920 | no |
| 06_product_shoe.png | AVIF | 2,304 | 74.67% | 42.34 | 0.9936 | no |
| 07_food_still_life.png | JPEG | 40,862 | -132.09% | 40.82 | 0.9859 | no |
| 07_food_still_life.png | PNG | 14,833 | 15.75% | infinite | 1.0000 | yes |
| 07_food_still_life.png | WebP | 17,064 | 3.08% | 41.79 | 0.9918 | no |
| 07_food_still_life.png | AVIF | 4,723 | 73.17% | 42.89 | 0.9945 | no |
| 08_floral_illustration.png | JPEG | 30,784 | -133.67% | 39.96 | 0.9853 | no |
| 08_floral_illustration.png | PNG | 11,029 | 16.28% | infinite | 1.0000 | yes |
| 08_floral_illustration.png | WebP | 13,316 | -1.08% | 40.91 | 0.9915 | no |
| 08_floral_illustration.png | AVIF | 3,450 | 73.81% | 41.63 | 0.9934 | no |
| 09_geometric_graphic.png | JPEG | 93,983 | -292.95% | 34.47 | 0.9606 | no |
| 09_geometric_graphic.png | PNG | 19,327 | 19.19% | infinite | 1.0000 | yes |
| 09_geometric_graphic.png | WebP | 48,510 | -102.83% | 35.68 | 0.9784 | no |
| 09_geometric_graphic.png | AVIF | 8,935 | 62.64% | 36.16 | 0.9828 | no |
| 10_transparent_abstract.png | JPEG | 29,093 | -136.22% | 37.70 | 0.9856 | no |
| 10_transparent_abstract.png | PNG | 12,198 | 0.96% | infinite | 1.0000 | yes |
| 10_transparent_abstract.png | WebP | 17,956 | -45.79% | 38.40 | 0.9922 | no |
| 10_transparent_abstract.png | AVIF | 6,392 | 48.10% | 38.37 | 0.9931 | no |

## Interpretation

- **Smallest total encoded size:** AVIF (40,741 bytes across 10 images).
- **Largest reduction relative to the original PNGs:** AVIF (69.16%).
- **Highest mean PSNR among the lossy formats:** AVIF (41.74 dB). PNG is lossless and therefore has no finite PSNR.
- JPEG produced 401,600 bytes, which is 3.58x the size of the lossless PNG set. This is expected for these synthetic, flat-colour illustrations and is not representative of photographic content.
- AVIF produced the smallest encoded set, but its mean SSIM (0.9926) and mean PSNR (41.74 dB) are not identical to PNG's lossless result. Its lower PSNR partly reflects genuine lossy compression at CRF 30 and partly the different sharpness/smoothing behaviour of AV1 on synthetic flat graphics.

## Limitations

- The dataset is synthetic/procedural, not photographic. Flat regions and sharp geometric edges favour lossless PNG and penalise JPEG, and they also change how AVIF and WebP behave. The absolute compression ratios therefore do not transfer directly to real photographs.
- PSNR and SSIM are full-reference pixel metrics. They do not measure perceived quality, and they are sensitive to the white compositing used for transparency.
- The encoder settings differ by format and are not quality-matched. A quality-matched comparison (for example, equal SSIM or equal bits-per-pixel) would require a separate rate-distortion experiment and was not performed here.
- Only one transparent source image exists. Alpha handling conclusions are therefore anecdotal rather than statistical.

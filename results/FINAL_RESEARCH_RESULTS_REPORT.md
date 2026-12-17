# Comparative Evaluation of JPEG, PNG, WebP and AVIF on Web Page Load Time

**Final research results report**  
**Date:** 2026-12-15  
**Final dataset:** `final_experiment_2026-12-15_165543.csv`  
**Browser:** Playwright Chromium 160.0.8195.19  
**Measurements:** 800 records, 800 successful, 0 failed  

## 1. Executive summary

The corrected experiment completed 800 of 800 planned measurements. All four formats produced a valid image LCP candidate in 800/800 successful observations, so the historical AVIF LCP problem did not recur under the corrected design.

AVIF produced the smallest total encoded size (40,741 bytes for the ten images) and the largest reduction relative to the original PNG set (69.2%). PNG produced 112,269 bytes, WebP 172,122 bytes and JPEG 401,600 bytes.

At page level, differences were small and mostly not statistically significant. The lowest median cold-cache page load was AVIF (41.55 ms), but its mean was the highest (46.52 ms) and the Friedman test was not significant (p = 0.54). AVIF was slower to paint: cold FCP mean 95.16 ms versus 79.72–82.96 ms for the other formats, with Holm-corrected FCP differences against PNG (p = 0.029) and WebP (p = 0.012). Cold valid LCP mean was 96.64 ms for AVIF versus 80.88–85.00 ms for the others; the WebP vs AVIF contrast survived Holm correction (p = 0.012) and PNG vs AVIF was borderline (p = 0.059). The smallest file did not produce the fastest paint on this machine.

The evidence supports a conditional recommendation, not an unconditional AVIF win. AVIF is the strongest choice for encoded size and measured pixel fidelity on this dataset, but it showed no page-level timing advantage here: on a low-power CPU its decode cost delayed first paint relative to PNG and WebP. It also requires fallbacks for older clients, and its very high compression can make an image ineligible for Chromium's LCP selection when displayed very large. PNG remains the appropriate choice for lossless graphics, WebP is a strong broadly supported middle ground, and JPEG remains useful for compatibility and photographic workflows.

## 2. Research aim

To evaluate how JPEG, PNG, WebP and AVIF affect browser-based web page loading performance, image transfer size and rendering performance under controlled conditions, and to derive an evidence-based recommendation for web image delivery.

## 3. Research objectives

1. Measure image file size and compression relative to the original PNG source.
2. Measure page load time, First Contentful Paint and Largest Contentful Paint.
3. Measure image resource loading duration and transferred bytes.
4. Distinguish encoded size from decoded HTTP body size and decoded pixel buffer size.
5. Compare cold-cache and warm-cache behaviour.
6. Measure visual fidelity with PSNR and SSIM against the original PNG.
7. Quantify uncertainty and test whether observed format differences are statistically detectable.
8. Translate the measurements into a practical recommendation without overstating localhost results.

## 4. Experimental design

A controlled single-image benchmark page was used. The page contains no rendered text, so the experimental image is the only plausible LCP candidate. The image is inserted dynamically using the identical procedure for every format. The only intended difference between matched observations is the encoded image format.

| Variable | Value |
|---|---|
| Formats | JPEG, PNG, WebP, AVIF |
| Images | 10 |
| Trials per image x format x cache mode | 10 |
| Cache modes | Cold and warm |
| Planned measurements | 800 |
| Browser | Playwright Chromium (headless) |
| Viewport | 1365 x 900 CSS px, device scale factor 1 |
| Natural image size | 1200 x 800 |
| CSS display size | 600 x 400 |
| Observation period after image load | 1000 ms |
| Ordering | Seeded Fisher–Yates shuffle over all conditions |
| Random seed | 20261215 |

The 600 x 400 display size is a deliberate control. At a 1200 x 800 display, eight of the ten AVIF variants fall below Chromium's 0.05 bits-per-displayed-pixel LCP eligibility threshold and are ignored as LCP candidates. The display size was reduced so that all forty variants are eligible, while the encoded files remain 1200 x 800. This is documented as a design choice and a limitation.

## 5. Hardware and software environment

| Item | Value |
|---|---|
| Operating system | Linux 7.0.0-44-generic |
| Platform / architecture | linux / x64 |
| CPU | Intel(R) Celeron(R) CPU 3865U @ 1.80GHz (2 logical CPUs) |
| Total memory | 11.09 GiB |
| Node.js | v24.22.1 |
| Playwright Chromium | 160.0.8195.19 |
| Browser user agent | Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) HeadlessChrome/160.0.8195.19 Safari/537.36 |
| Server | Local Express server on `http://127.0.0.1:3001` |
| Dataset directory | `/home/ashan/research paper assingment/research/dataset/converted_v2` |

The hardware model was not recorded by the runner. The CPU model and memory reported above are the values observed through the operating system at run time; no other hardware specification is claimed.

## 6. Dataset description

The dataset contains ten procedurally generated PNG illustrations at 1200 x 800 pixels: nine RGB images and one RGBA image with real transparency (`10_transparent_abstract.png`). The images represent a sunset, mountain lake, city night scene, stylised portrait, product bottle, product shoe, food still life, floral illustration, geometric graphic and transparent abstract artwork.

The dataset is **synthetic and illustrative, not a photographic sample of the web**. Flat colour regions and hard geometric edges are easy for PNG and expensive for JPEG, so the absolute size ratios in this report must not be generalised to photographs. The original PNGs were never modified.

## 7. Image conversion settings

| Format | Encoder setting | Alpha handling |
|---|---|---|
| JPEG | quality 85, optimize, progressive | Composited on white when the source has alpha |
| PNG | lossless, `optimize=True` | Preserved |
| WebP | quality 80, method 6 | Preserved |
| AVIF | libaom-av1, CRF 30, still picture, cpu-used 6, yuv420p | Composited on white when the source has alpha |

These settings are format-specific and are not quality-equivalent. The PSNR and SSIM results describe the quality actually obtained at these settings; they are not a comparison at equal perceptual quality. The corrected dataset fixes a defect in the historical conversion in which all PNGs were stored as RGBA even when the source was RGB. JPEG, WebP and AVIF settings are unchanged; JPEG and AVIF files are byte-identical to the historical set.

## 8. Benchmark implementation

`public/benchmark-v2.html` is a blank white page with no rendered text. A `PerformanceObserver` for `largest-contentful-paint` is registered in `<head>` before the image element exists, with `buffered: true`. A script at the end of the body creates an `<img>` element, sets its natural `width`/`height` attributes to 1200 x 800 and its CSS size to 600 x 400, appends it to the document, and only then assigns `src`. The same procedure, loading priority (`eager`, `fetchpriority=high`), decoding policy (`async`) and observation period are used for every format.

The LCP observer stores every candidate, including its start time, candidate size, element tag, element id and URL. The final candidate at the end of the observation period is recorded. A measurement is marked as a valid image LCP only when the final candidate is an `IMG` element whose URL is exactly the expected image URL. Missing or wrong candidates are retained as anomalies and are never replaced by image load time.

## 9. Measurement methodology

The following browser APIs were used:

- `PerformanceNavigationTiming` for page load time, DOMContentLoaded, response start/end and load event end.
- `PerformancePaintTiming` for First Contentful Paint.
- `PerformanceObserver('largest-contentful-paint')` for LCP time, element, URL and candidate size.
- `PerformanceResourceTiming` for image resource duration, transfer size, encoded body size, decoded HTTP body size, delivery type and HTTP response status.
- The image element itself for natural dimensions and `complete` status.

Page load time is `loadEventEnd − startTime`. Image resource duration is the Resource Timing duration; it is not pure network download time. Transfer size is the Resource Timing transfer size. Encoded body size is the encoded resource payload size. Decoded HTTP body size is the resource body size after HTTP-level decoding; for these images it equals the encoded body size because no content encoding was applied. It is **not** the decoded pixel buffer size. The decoded pixel buffer size is reported separately as 1200 x 800 x channels.

## 10. Cold-cache procedure

Every cold observation used a newly created browser context, so the image URL had never been requested in that context. The page was navigated to a unique benchmark URL (the HTML response is `no-store`), the image was loaded, and the LCP observation period was completed. The record was accepted as cold only when the image `transferSize` was greater than zero. If it was not, the setup was retried in a fresh context, up to three attempts, and the attempt count was recorded.

## 11. Warm-cache procedure

Warm observations reused one browser context per format. Before each warm measurement, the same image and format were loaded once to prime the cache. The priming page was closed, a fresh benchmark page with a unique query string was opened in the same context, and the second image load was measured. A warm record was accepted only when the image `transferSize` was zero; `deliveryType` was also recorded. Zero transfer size is treated as a browser-cache indicator, not as definitive proof of every cache layer. Up to three setup attempts were allowed, and the attempt count was recorded.

## 12. Performance metrics

| Metric | Definition | Unit |
|---|---|---|
| Page load time | `loadEventEnd − navigationStart` | ms |
| FCP | First Contentful Paint start time | ms |
| LCP | Final Largest Contentful Paint candidate start time | ms |
| Image resource duration | Resource Timing `duration` for the image | ms |
| Transfer size | Resource Timing `transferSize` | bytes |
| Encoded body size | Resource Timing `encodedBodySize` | bytes |
| Decoded HTTP body size | Resource Timing `decodedBodySize` | bytes |
| Decoded pixel buffer | Natural width x natural height x channels | bytes |
| LCP validity | Final candidate is the expected `IMG` and URL | boolean |
| Cache indicator | `transferSize` zero (warm) or positive (cold) | categorical |

## 13. Image quality methodology

PSNR and SSIM were computed on RGB samples at 1200 x 800 against the original PNG. Both reference and test images were composited onto an opaque white background before comparison. This is necessary because JPEG and AVIF in this pipeline do not carry alpha, while PNG and WebP do for the one transparent source. Alpha preservation is reported separately and is not measured by RGB PSNR/SSIM.

SSIM used the standard 11 x 11 Gaussian window (sigma 1.5) and the standard 8-bit constants C1 = (0.01 × 255)² and C2 = (0.03 × 255)², averaged over the three RGB channels. PNG is lossless, so its pixels are identical to the reference and its PSNR is infinite; it is reported as lossless rather than assigned a numeric PSNR.

## 14. Statistical methodology

Each image contributes one block: the mean of its ten trials for a given format and cache mode. This gives ten paired blocks for a repeated-measures comparison and avoids treating correlated trial-level observations as independent subjects. A Friedman test was used across the four formats for each metric and cache mode. Friedman is the non-parametric alternative to one-way repeated-measures ANOVA; it was chosen because the timing distributions are bounded, skewed and heteroscedastic, and the normality/sphericity assumptions of parametric RM-ANOVA are not defensible with ten blocks.

Post-hoc pairwise Wilcoxon signed-rank tests were Holm-corrected within each metric and cache-mode family (six comparisons). Rank-biserial correlations are reported as effect sizes, and 95 % bootstrap confidence intervals for median paired differences use 10,000 resamples. Cold-versus-warm comparisons were paired at the image level (mean of the ten trials per image) within each format and Holm-corrected within each metric family. Statistical significance is not treated as practical importance.

## 15. Results

### 15.1 LCP candidate validity

| Format | Cache | Successful records | Valid image LCP | Valid % | No entry | Wrong element | Wrong URL |
|---|---|---:|---:|---:|---:|---:|---:|
| JPEG | cold | 100 | 100 | 100.0% | 0 | 0 | 0 |
| JPEG | warm | 100 | 100 | 100.0% | 0 | 0 | 0 |
| PNG | cold | 100 | 100 | 100.0% | 0 | 0 | 0 |
| PNG | warm | 100 | 100 | 100.0% | 0 | 0 | 0 |
| WebP | cold | 100 | 100 | 100.0% | 0 | 0 | 0 |
| WebP | warm | 100 | 100 | 100.0% | 0 | 0 | 0 |
| AVIF | cold | 100 | 100 | 100.0% | 0 | 0 | 0 |
| AVIF | warm | 100 | 100 | 100.0% | 0 | 0 | 0 |

### 15.2 Cold-cache descriptive results

| Metric | JPEG | PNG | WebP | AVIF |
|---|---:|---:|---:|---:|
| Page load time (ms) | 44.20 ± 9.52 [42.32, 46.09] | 44.33 ± 10.36 [42.28, 46.39] | 44.69 ± 11.63 [42.38, 47.00] | 46.52 ± 16.68 [43.21, 49.83] |
| First Contentful Paint (ms) | 82.96 ± 23.08 [78.38, 87.54] | 79.72 ± 21.28 [75.50, 83.94] | 80.52 ± 23.56 [75.84, 85.20] | 95.16 ± 49.51 [85.34, 104.98] |
| Largest Contentful Paint (ms) | 85.00 ± 23.55 [80.33, 89.67] | 80.88 ± 22.68 [76.38, 85.38] | 82.12 ± 24.67 [77.23, 87.01] | 96.64 ± 51.28 [86.46, 106.82] |
| Image resource duration (ms) | 6.75 ± 2.39 [6.28, 7.22] | 6.30 ± 2.02 [5.91, 6.70] | 6.09 ± 2.08 [5.68, 6.50] | 6.50 ± 2.93 [5.92, 7.09] |
| Transfer size (bytes) | 40460.00 ± 20630.73 [36366.41, 44553.59] | 11526.90 ± 3524.29 [10827.61, 12226.19] | 17512.20 ± 11340.07 [15262.08, 19762.32] | 4374.10 ± 2056.65 [3966.02, 4782.18] |
| Encoded body size (bytes) | 40160.00 ± 20630.73 [36066.41, 44253.59] | 11226.90 ± 3524.29 [10527.61, 11926.19] | 17212.20 ± 11340.07 [14962.08, 19462.32] | 4074.10 ± 2056.65 [3666.02, 4482.18] |
| Decoded HTTP body size (bytes) | 40160.00 ± 20630.73 [36066.41, 44253.59] | 11226.90 ± 3524.29 [10527.61, 11926.19] | 17212.20 ± 11340.07 [14962.08, 19462.32] | 4074.10 ± 2056.65 [3666.02, 4482.18] |
| Decoded pixel buffer size (bytes) | 2880000.00 ± 0.00 [2880000.00, 2880000.00] | 2976000.00 ± 289450.89 [2918566.66, 3033433.34] | 2976000.00 ± 289450.89 [2918566.66, 3033433.34] | 2880000.00 ± 0.00 [2880000.00, 2880000.00] |

### 15.3 Warm-cache descriptive results

| Metric | JPEG | PNG | WebP | AVIF |
|---|---:|---:|---:|---:|
| Page load time (ms) | 40.83 ± 13.25 [38.20, 43.46] | 40.00 ± 10.50 [37.92, 42.08] | 38.30 ± 9.30 [36.46, 40.15] | 38.12 ± 8.84 [36.37, 39.87] |
| First Contentful Paint (ms) | 70.96 ± 21.88 [66.62, 75.30] | 65.36 ± 18.90 [61.61, 69.11] | 65.08 ± 19.10 [61.29, 68.87] | 72.00 ± 26.17 [66.81, 77.19] |
| Largest Contentful Paint (ms) | 75.68 ± 28.48 [70.03, 81.33] | 67.12 ± 21.56 [62.84, 71.40] | 67.16 ± 22.67 [62.66, 71.66] | 75.24 ± 32.09 [68.87, 81.61] |
| Image resource duration (ms) | 2.90 ± 1.48 [2.61, 3.19] | 2.77 ± 1.63 [2.44, 3.09] | 2.56 ± 1.40 [2.29, 2.84] | 2.54 ± 1.05 [2.34, 2.75] |
| Transfer size (bytes) | 0.00 ± 0.00 [0.00, 0.00] | 0.00 ± 0.00 [0.00, 0.00] | 0.00 ± 0.00 [0.00, 0.00] | 0.00 ± 0.00 [0.00, 0.00] |
| Encoded body size (bytes) | 40160.00 ± 20630.73 [36066.41, 44253.59] | 11226.90 ± 3524.29 [10527.61, 11926.19] | 17212.20 ± 11340.07 [14962.08, 19462.32] | 4074.10 ± 2056.65 [3666.02, 4482.18] |
| Decoded HTTP body size (bytes) | 40160.00 ± 20630.73 [36066.41, 44253.59] | 11226.90 ± 3524.29 [10527.61, 11926.19] | 17212.20 ± 11340.07 [14962.08, 19462.32] | 4074.10 ± 2056.65 [3666.02, 4482.18] |
| Decoded pixel buffer size (bytes) | 2880000.00 ± 0.00 [2880000.00, 2880000.00] | 2976000.00 ± 289450.89 [2918566.66, 3033433.34] | 2976000.00 ± 289450.89 [2918566.66, 3033433.34] | 2880000.00 ± 0.00 [2880000.00, 2880000.00] |

Note on decoded pixel buffer size: the JPEG and AVIF encoders in this pipeline do not carry alpha, so their decoded surfaces are RGB (2,880,000 bytes for 1200 x 800). PNG and WebP preserve alpha for `10_transparent_abstract.png`, which gives an RGBA surface of 3,840,000 bytes for that one image and a per-image mean of 2,976,000 bytes for the set. This is a real capability difference, not a measurement error.

### 15.4 Encoded size and compression

| Format | Total encoded bytes | Total reduction vs original PNG | Mean PSNR (dB) | Mean SSIM | Mean bits/pixel |
|---|---:|---:|---:|---:|---:|
| JPEG | 401,600 | -203.98% | 40.05 | 0.9835 | 0.3347 |
| PNG | 112,269 | +15.02% | lossless (no finite PSNR) | 1.0000 | 0.0936 |
| WebP | 172,122 | -30.28% | 40.85 | 0.9901 | 0.1434 |
| AVIF | 40,741 | +69.16% | 41.74 | 0.9926 | 0.0340 |

### 15.5 Statistical tests

| Cache | Metric | Friedman χ² | p | Kendall's W | Significant Holm-corrected pairs (p < 0.05) |
|---|---|---:|---:|---:|---|
| cold | Page load time | 2.160 | 0.54 | 0.072 | none after Holm correction |
| cold | First Contentful Paint | 13.800 | 0.00319 | 0.460 | PNG vs AVIF (p=0.0293, r=-0.93); WebP vs AVIF (p=0.0117, r=-1.00) |
| cold | Largest Contentful Paint | 10.560 | 0.0144 | 0.352 | WebP vs AVIF (p=0.0117, r=-1.00) |
| cold | Image resource duration | 5.400 | 0.145 | 0.180 | none after Holm correction |
| cold | Transfer size | 28.920 | 2.33e-06 | 0.964 | JPEG vs PNG (p=0.0117, r=1.00); JPEG vs WebP (p=0.0117, r=1.00); JPEG vs AVIF (p=0.0117, r=1.00); PNG vs WebP (p=0.0117, r=-0.89); PNG vs AVIF (p=0.0117, r=1.00); WebP vs AVIF (p=0.0117, r=1.00) |
| cold | Encoded body size | 28.920 | 2.33e-06 | 0.964 | JPEG vs PNG (p=0.0117, r=1.00); JPEG vs WebP (p=0.0117, r=1.00); JPEG vs AVIF (p=0.0117, r=1.00); PNG vs WebP (p=0.0117, r=-0.89); PNG vs AVIF (p=0.0117, r=1.00); WebP vs AVIF (p=0.0117, r=1.00) |
| cold | Decoded HTTP body size | 28.920 | 2.33e-06 | 0.964 | JPEG vs PNG (p=0.0117, r=1.00); JPEG vs WebP (p=0.0117, r=1.00); JPEG vs AVIF (p=0.0117, r=1.00); PNG vs WebP (p=0.0117, r=-0.89); PNG vs AVIF (p=0.0117, r=1.00); WebP vs AVIF (p=0.0117, r=1.00) |
| cold | Decoded pixel buffer size | 3.000 | 0.392 | 0.100 | none after Holm correction |
| warm | Page load time | 6.600 | 0.0858 | 0.220 | none after Holm correction |
| warm | First Contentful Paint | 10.030 | 0.0183 | 0.334 | none after Holm correction |
| warm | Largest Contentful Paint | 9.545 | 0.0229 | 0.318 | none after Holm correction |
| warm | Image resource duration | 2.520 | 0.472 | 0.084 | none after Holm correction |
| warm | Transfer size | n/a | n/a | n/a | n/a |
| warm | Encoded body size | 28.920 | 2.33e-06 | 0.964 | JPEG vs PNG (p=0.0117, r=1.00); JPEG vs WebP (p=0.0117, r=1.00); JPEG vs AVIF (p=0.0117, r=1.00); PNG vs WebP (p=0.0117, r=-0.89); PNG vs AVIF (p=0.0117, r=1.00); WebP vs AVIF (p=0.0117, r=1.00) |
| warm | Decoded HTTP body size | 28.920 | 2.33e-06 | 0.964 | JPEG vs PNG (p=0.0117, r=1.00); JPEG vs WebP (p=0.0117, r=1.00); JPEG vs AVIF (p=0.0117, r=1.00); PNG vs WebP (p=0.0117, r=-0.89); PNG vs AVIF (p=0.0117, r=1.00); WebP vs AVIF (p=0.0117, r=1.00) |
| warm | Decoded pixel buffer size | 3.000 | 0.392 | 0.100 | none after Holm correction |

Full pairwise estimates, confidence intervals and effect sizes are in `statistical_tests.csv`.

## 16. Charts and figure references

- `figures/file_size_comparison.png` — Total encoded size by format with individual-image points.
- `figures/compression_savings.png` — Percentage change relative to the original PNG total.
- `figures/cold_page_load_time.png` — Cold-cache page load time, mean with 95% CI.
- `figures/warm_page_load_time.png` — Warm-cache page load time, mean with 95% CI.
- `figures/cold_fcp.png` — Cold-cache First Contentful Paint, mean with 95% CI.
- `figures/warm_fcp.png` — Warm-cache First Contentful Paint, mean with 95% CI.
- `figures/valid_lcp_comparison.png` — Valid image LCP by format and cache mode.
- `figures/cold_image_resource_duration.png` — Cold-cache image resource duration.
- `figures/warm_image_resource_duration.png` — Warm-cache image resource duration.
- `figures/transfer_size_comparison.png` — Image transfer size by format and cache mode.
- `figures/psnr_comparison.png` — PSNR by format; PNG is lossless and has no finite PSNR.
- `figures/ssim_comparison.png` — SSIM by format.
- `figures/lcp_validity_by_format.png` — LCP candidate validity across cold and warm observations.

## 17. Statistical interpretation

The Friedman test detected at least one statistically detectable difference for the following metric and cache-mode combinations:

- **cold cache, First Contentful Paint:** χ² = 13.800, p = 0.00319, Kendall's W = 0.460.
- **cold cache, Largest Contentful Paint:** χ² = 10.560, p = 0.0144, Kendall's W = 0.352.
- **cold cache, Transfer size:** χ² = 28.920, p = 2.33e-06, Kendall's W = 0.964.
- **cold cache, Encoded body size:** χ² = 28.920, p = 2.33e-06, Kendall's W = 0.964.
- **cold cache, Decoded HTTP body size:** χ² = 28.920, p = 2.33e-06, Kendall's W = 0.964.
- **warm cache, First Contentful Paint:** χ² = 10.030, p = 0.0183, Kendall's W = 0.334.
- **warm cache, Largest Contentful Paint:** χ² = 9.545, p = 0.0229, Kendall's W = 0.318.
- **warm cache, Encoded body size:** χ² = 28.920, p = 2.33e-06, Kendall's W = 0.964.
- **warm cache, Decoded HTTP body size:** χ² = 28.920, p = 2.33e-06, Kendall's W = 0.964.

Where the Friedman result is significant, the post-hoc table shows which specific pairs survive Holm correction. Differences that do not survive correction are reported as inconclusive rather than as evidence of no effect. Effect sizes are more informative than p-values here: a rank-biserial correlation near zero indicates that the direction of the difference is inconsistent across images.

Transfer size is the clearest expected effect because the encoded files differ by large factors. Page-level timing differences are expected to be much smaller on localhost, where there is almost no network latency and the browser can decode and paint within tens of milliseconds. That pattern is exactly what the results show: large, consistent size differences and much smaller, less consistent timing differences.

One result runs against the naive expectation that the smallest file paints first. AVIF had the smallest transfer and encoded size, yet it produced the latest cold FCP and LCP means, and significant FCP contrasts against PNG and WebP survived Holm correction. Image resource duration was essentially equal across formats (cold means 6.09–6.75 ms), so the extra time is not transfer. The mean interval from image response end to FCP was 54.2 ms for AVIF versus 39.8–43.5 ms for the other formats (AVIF variance is also the highest). This is consistent with decode and paint cost: the benchmark ran on a 2-core Intel Celeron 3865U, where AV1 decoding is considerably more expensive than JPEG or WebP decoding. On this hardware the bandwidth saving had no chance to pay off because there was almost no bandwidth constraint to relieve. This is a property of the environment as much as of the codec, and it is precisely the kind of result that a byte-count-only comparison would miss.

## 18. Comparison of the four formats

| Dimension | JPEG | PNG | WebP | AVIF |
|---|---|---|---|---|
| Total encoded size (bytes) | 401,600 | 112,269 | 172,122 | 40,741 |
| Cold page load mean (ms) | 44.20 | 44.33 | 44.69 | 46.52 |
| Cold FCP mean (ms) | 82.96 | 79.72 | 80.52 | 95.16 |
| Warm page load mean (ms) | 40.83 | 40.00 | 38.30 | 38.12 |
| Cold valid LCP mean (ms) | 85.00 | 80.88 | 82.12 | 96.64 |
| Cold image duration mean (ms) | 6.75 | 6.30 | 6.09 | 6.50 |
| Cold transfer mean (bytes) | 40,460 | 11,527 | 17,512 | 4,374 |
| Mean PSNR (dB) | 40.05 | lossless | 40.85 | 41.74 |
| Mean SSIM | 0.9835 | 1.0000 | 0.9901 | 0.9926 |

Ranking by encoded size alone would declare AVIF the winner. Ranking by page-level timing alone is unstable and, on this localhost experiment, the differences are small. Ranking by quality alone favours PNG because it is lossless, but that ignores encoded size. The formats therefore trade different resources, and the correct choice depends on whether the application values bytes, lossless fidelity, compatibility or decode behaviour most strongly.

## 19. Research findings

1. **Smallest total file size:** AVIF (40,741 bytes).
2. **Greatest compression saving:** AVIF (69.2% relative to the original PNGs).
3. **Best cold-cache page load time:** AVIF by median (41.55 ms), but AVIF's mean (46.52 ms) was the highest of the four formats and the Friedman test was not significant (p = 0.54). The median spread across formats was only 2.32 ms, so no format can be called a page-load winner here.
4. **Best warm-cache page load time:** AVIF by median (36.20 ms), again with a non-significant Friedman test (p = 0.0858) and a median spread of 2.71 ms.
5. **Best FCP:** by median, cold WebP (78.00 ms) and warm WebP (56.00 ms). AVIF was the slowest format in both cache modes.
6. **Best valid image LCP:** by median, cold PNG (80.00 ms) and warm WebP (56.00 ms). All formats produced valid image candidates, so these values are comparable within this benchmark configuration. AVIF was the slowest to produce a valid image LCP (cold mean 96.64 ms), with WebP vs AVIF surviving Holm correction (p = 0.012) and PNG vs AVIF borderline (p = 0.059).
7. **Fewest bytes transferred:** AVIF (mean cold transfer 4,374 bytes).
8. **Best visual quality:** PNG is lossless (SSIM 1.000, no finite PSNR). Among the lossy formats, AVIF had the highest mean PSNR (41.74 dB) and mean SSIM (0.9926).
9. **Best overall balance:** no single metric decides this. AVIF combines the smallest encoded size with the highest measured fidelity among the lossy formats, but it showed no consistent page-level timing advantage and was slower to first paint on this machine. WebP is a strong compromise; PNG is preferable when lossless output is required; JPEG is mainly a compatibility choice for photographs.
10. **Does the answer change between cold and warm cache?** The absolute times decrease, and warm-cache transfer size is zero for every format. Cold vs warm differences were significant for almost every format and metric after Holm correction (see `statistical_tests.csv`). Page load medians were lowest for AVIF cold and AVIF warm, but these page-load differences were not significant. The ranking is not stable across metrics: cold FCP and LCP favoured PNG/WebP while AVIF produced the smallest files. The size ranking does not change with cache mode.
11. **Are the differences statistically significant?** See Section 17 and `statistical_tests.csv`. Transfer size differences are large and consistent; page-level timing differences are mostly small and are only partially detectable with ten image blocks.
12. **Are the differences practically meaningful?** The cold page load spread is 2.32 ms and the warm spread is 2.71 ms. On a local server these differences are small relative to real-world network variability. The encoded-size differences (tens to hundreds of kilobytes per page) are practically meaningful for real networks even when the localhost timing difference is not.
13. **Localhost limitations:** the loopback interface has negligible latency, no packet loss and no bandwidth constraint. The experiment therefore measures browser scheduling, decode and paint costs more than network transfer. It cannot estimate real 3G/4G/5G or broadband page load times.
14. **Synthetic-image limitations:** the ten images are flat-colour illustrations with hard edges. They are not a probability sample of photographs, and flat regions make JPEG much larger than PNG. The absolute compression ratios should not be generalised to photographic content.
15. **What should a web developer consider?** Encoded size, actual visual quality at the chosen setting, browser support and fallbacks, decode cost and LCP eligibility, the need for alpha, caching/CDN behaviour, and the cost of maintaining multiple encodes. Format choice should be driven by the content type and the delivery pipeline, not by a single benchmark number.

## 20. Practical recommendation

**Use AVIF as the primary modern encode when the delivery pipeline can produce it and the client supports it, with WebP and JPEG fallbacks.** On this dataset AVIF delivered the smallest total encoded size and the highest measured PSNR/SSIM among the lossy formats. However, it showed no page-level timing advantage on this machine and was significantly slower to first paint than PNG and WebP, consistent with AVIF decode cost on a low-power CPU. The recommendation therefore rests mainly on bytes and fidelity, with a requirement to verify decode performance on the target device class before adopting AVIF at scale.

**Use PNG when lossless fidelity or sharp flat-colour graphics are required.** PNG was the only format with pixel-identical output and it was substantially smaller than JPEG and WebP on these synthetic illustrations. Its page-level timing was competitive. PNG is not the right default for photographic content, where its size disadvantage is much larger.

**Use WebP as a broadly supported middle ground.** It preserved alpha, produced intermediate sizes and intermediate quality, and avoids some of the compatibility and LCP-eligibility concerns associated with AVIF.

**Use JPEG for compatibility and photographic workflows, not because it was efficient here.** JPEG was the largest format on this flat-colour dataset. Its quality was the lowest of the lossy formats at the tested setting. It remains universally supported and is a sensible fallback.

**Practical caveat:** Chromium ignores images below 0.05 bits per displayed CSS pixel when choosing an LCP candidate. A very small AVIF displayed very large can therefore cease to be the LCP element. Developers should verify LCP in the real page layout, not only compare file sizes. Responsive `srcset`/`sizes`, correct `width`/`height`, and an appropriate display size matter as much as the codec.

## 21. Threats to validity

- **Internal validity:** the display size was changed from 1200 x 800 to 600 x 400 to avoid Chromium's low-entropy LCP exclusion. This changes the LCP candidate area and means the final LCP values are not directly comparable to the historical 1200 x 800 run.
- **Construct validity:** page load time, FCP and LCP measure different things. A format can transfer fewer bytes without producing a proportionally faster page.
- **External validity:** one browser engine, one operating system, one machine, one viewport and ten synthetic images. Results may not transfer to Firefox, Safari, mobile devices, real networks or photographic content.
- **Statistical conclusion validity:** ten image blocks provide limited power for small timing effects. Non-significant results are inconclusive, not proof of equality.
- **Encoder confounding:** JPEG q85, WebP q80 and AVIF CRF 30 are not quality-matched. Quality differences reflect both codec and setting.
- **Cache validity:** `transferSize = 0` is a browser-cache indicator. It does not prove that every operating-system, DNS or intermediary cache behaved identically.

## 22. Research limitations

- Localhost timing is not representative of wide-area network performance.
- The dataset is synthetic and small (n = 10 images).
- Only one source image contains alpha.
- No mobile device, throttled network or real-user measurement was performed.
- Browser support and deployment behaviour were not experimentally tested; they are discussed only as general technical considerations.
- The hardware model was not recorded; CPU model and memory were captured from the operating system.
- The historical AVIF LCP values are not used for the final cross-format LCP conclusion because 160 of 200 referred to the H1 rather than the image.

## 23. Conclusion

Under a controlled single-image benchmark, the four formats produced valid image LCP candidates throughout, and the historical AVIF LCP anomaly was traced to Chromium's low-entropy image heuristic rather than to a decode failure. AVIF achieved by far the smallest encoded size and the strongest measured fidelity among the lossy formats. PNG was lossless and competitive in page-level timing but larger than AVIF. WebP occupied an intermediate position, and JPEG was the largest format on this flat-colour dataset. On this low-power machine, however, AVIF's decode cost made it the slowest format to first paint, so the smallest file did not yield the earliest FCP or LCP.

The page-level timing differences were small and only partially statistically detectable. That is an important result in itself: reducing bytes does not automatically produce a proportional page-speed gain on a low-latency local server, and on constrained CPUs a heavier codec can paint later despite transferring less. The practical case for AVIF is strongest when transfer volume, storage and fidelity matter and decoding headroom is adequate; the practical case for PNG is strongest when lossless output is required; WebP and JPEG remain valuable for compatibility and fallback. The appropriate conclusion is therefore conditional and evidence-based, not an unconditional declaration that AVIF is best.

## 24. Comparison with the original 800-measurement experiment

The historical experiment also produced 800 successful records. Its non-LCP measurements remain useful, but its AVIF LCP data are not valid for cross-format comparison. The original page contained an H1 heading and used a 1200 x 800 image display. AVIF images 01–08 fell below Chromium's 0.05 bits-per-displayed-pixel threshold, so the H1 became the final LCP candidate in 160 of 200 AVIF observations; images 09 and 10, which were above the threshold, produced IMG candidates in all 20 observations each.

| Format | Historical valid image LCP | Final valid image LCP |
|---|---:|---:|
| JPEG cold | 100/100 (100%) | 100/100 (100.0%) |
| JPEG warm | 100/100 (100%) | 100/100 (100.0%) |
| PNG cold | 100/100 (100%) | 100/100 (100.0%) |
| PNG warm | 100/100 (100%) | 100/100 (100.0%) |
| WebP cold | 100/100 (100%) | 100/100 (100.0%) |
| WebP warm | 100/100 (100%) | 100/100 (100.0%) |
| AVIF cold | 20/100 (20%) | 100/100 (100.0%) |
| AVIF warm | 20/100 (20%) | 100/100 (100.0%) |

The corrected run records the LCP candidate element and URL for every observation and does not treat a non-image candidate as an image LCP. The final conclusions in this report use the corrected dataset `final_experiment_2026-12-15_165543.csv` only. The historical files are preserved in `results/original_experiment/` and are not mixed with the final data. A descriptive comparison table is in `original_vs_final_comparison.csv`.

## 25. Reproducibility instructions

Full instructions are in `REPRODUCIBILITY.md`. The short sequence is:

```bash
cd ~/"research paper assingment"/research/website
PORT=3001 IMAGEBENCH_DATASET="$PWD/../dataset/converted_v2" node server.js

# separate terminal
node src/run-experiment-v2.js --trials 1 --pilot \
  --base-url http://127.0.0.1:3001 --dataset ../dataset/converted_v2

node src/run-experiment-v2.js --trials 10 \
  --base-url http://127.0.0.1:3001 --dataset ../dataset/converted_v2

../.venv/bin/python analyze-image-quality.py
../.venv/bin/python analyze-final-results.py results/final_experiment_2026-12-15_165543.csv
../.venv/bin/python generate-figures.py
../.venv/bin/python validate-final-results.py results/final_experiment_2026-12-15_165543.csv
```

The experiment is reproducible from the recorded seed, the saved CSV/JSON, the conversion scripts and the analysis scripts. The validation report must say PASSED before the results are used.

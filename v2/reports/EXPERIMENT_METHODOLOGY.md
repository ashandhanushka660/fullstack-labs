# Experiment methodology (ImageBench V2)

## 1. Research question

Does the encoded image format change the browser's page load, First Contentful Paint or Largest Contentful Paint for the same visual content, under identical page structure and delivery conditions?

## 2. Design

Fully crossed within-subject design: every source image is tested in every format, in both cache states, with repeated trials. The image is the experimental subject; format and cache mode are within-subject factors.

| Factor | Levels | Type |
|---|---|---|
| Image | 10 source images | within-subject (block) |
| Format | JPEG, PNG, WebP, AVIF | within-subject |
| Cache | cold, warm | within-subject |
| Trial | technical replicate | replication |

The seeded Fisher-Yates shuffle randomises the execution order over the whole condition list (seed 20261215). Randomisation prevents a format from being systematically measured at a particular point in the run, when thermal state or background load may differ.

## 3. Benchmark page and LCP methodology

The historical experiment recorded the page `<h1>` as the LCP element in 160 of 200 AVIF observations. The cause is Chromium 112+'s low-entropy image heuristic: an image whose encoded size is below 0.05 bits per displayed CSS pixel is not eligible as an LCP candidate.

The V2 page therefore:

1. contains no rendered text, so the image is the only plausible candidate;
2. installs the `PerformanceObserver('largest-contentful-paint')` in `<head>`, before the image element exists, with `buffered: true`;
3. creates the image element, sets width/height, `loading=eager`, `fetchPriority=high` and `decoding=async`, appends it to an empty body, and only then assigns `src`;
4. uses the identical insertion procedure for all four formats;
5. displays the image at 600 x 400 CSS px while keeping natural size at 1200 x 800, which raises every variant above the 0.05 bpp threshold;
6. records every LCP entry (timestamp, element, URL, size, rect) and marks the observation invalid when the final candidate is not the expected `<img>`.

A missing or mismatched LCP is recorded as missing/invalid. It is never replaced by image load time and never coerced to zero.

## 4. Cold-cache procedure

A fresh browser context is created for every cold measurement, so no image resource is present in the HTTP cache. The measurement is accepted only when the image `transferSize` is greater than zero (`deliveryType` is not `cache`). Failed cache-state checks are retried up to three times and the attempt count is recorded.

## 5. Warm-cache procedure

One persistent context per format is kept for the whole run. Before each measured navigation the exact image URL is loaded once to prime the cache. The measurement is accepted only when `transferSize` is zero. The browser also reports `deliveryType = 'cache'`; both fields are stored, and the raw fields are retained because `transferSize == 0` alone is not treated as absolute proof of every cache layer.

The benchmark page itself is served with `Cache-Control: no-store`; only the image is cacheable.

## 6. Metrics

| Metric | Definition | Unit |
|---|---|---|
| Page load time | `loadEventEnd - startTime` of the navigation entry | ms |
| DOMContentLoaded | `domContentLoadedEventEnd - startTime` | ms |
| FCP | `first-contentful-paint` paint entry | ms |
| LCP | final `largest-contentful-paint` entry, valid only if it is the expected image | ms |
| Image resource duration | Resource Timing `duration` for the image | ms |
| Transfer size | Resource Timing `transferSize` (headers + body) | bytes |
| Encoded body size | Resource Timing `encodedBodySize` (body on the wire) | bytes |
| Decoded body size | Resource Timing `decodedBodySize` (after content decoding) | bytes |

Resource duration is not pure network download time, and encoded body size is not transfer size. The report keeps the three byte measures separate.

## 7. Data integrity

- CSV and JSON are rewritten atomically after every record.
- `--resume` reloads the previous JSON and skips already-completed keys.
- Failed attempts are written as records with `status = failed` and the error message; they are never silently dropped.
- Output filenames are timestamped; existing files are never overwritten.

## 8. Statistical model

Trials within an image x format x cache cell are technical replicates. The ten trials are averaged into one block mean per image, giving 10 blocks per format x cache condition. Inference uses:

- Friedman repeated-measures test across the four formats (rank-based, no normality assumption);
- pairwise Wilcoxon signed-rank tests with Holm correction within each metric x cache family;
- rank-biserial correlation as effect size and bootstrap 95% confidence intervals for median differences;
- a rank-transform two-way within-subject ANOVA for the format x cache interaction, with each effect tested against its own subject interaction.

Treating 100 trials as independent would be pseudo-replication and would understate uncertainty by roughly a factor of sqrt(10).

## 9. Threats to validity

- **Construct:** localhost removes network transfer cost, so byte savings cannot show up as time savings. This is why the smallest file did not paint first.
- **External:** synthetic illustrations, one CPU, one browser. Absolute times do not transfer to other devices.
- **Internal:** display size is a controlled constant rather than a typical 1200 x 800 layout, chosen to keep all variants LCP-eligible.
- **Conclusion:** ten blocks give limited power for small effects; non-significance is not equivalence.


# Recommendation analysis

This analysis translates the measured results into a conditional format recommendation. It does **not** select the smallest file automatically, and it separates measured evidence from engineering assumptions.

## 1. Measured criteria

| Criterion | JPEG | PNG | WebP | AVIF | Source |
|---|---:|---:|---:|---:|---|
| Total encoded bytes (10 images) | 401,600 | 112,269 | 172,122 | 40,741 | file system |
| Cold mean transfer size (bytes) | 40460 | 11527 | 17512 | 4374 | Resource Timing |
| Cold mean FCP (ms) | 77.00 | 71.36 | 74.04 | 82.08 | paint timing |
| Cold mean valid LCP (ms) | 81.24 | 72.72 | 74.96 | 83.52 | LCP observer |
| Mean SSIM | 0.9835 | 1.0000 (lossless) | 0.9901 | 0.9926 | quality analysis |
| Mean PSNR (dB) | 40.05 | lossless | 40.85 | 41.74 | quality analysis |
| Preserves alpha in this pipeline | no | yes | yes | no | conversion audit |

## 2. Composite ranking (equal-weight, measured criteria only)

Each criterion is min-max normalised across the four formats (1 = best) and combined with equal weights of 0.20. Equal weighting is a stated design choice, not a measured fact.

| Rank | Format | Encoded size | Transfer | Cold FCP | Cold LCP | Quality | Composite |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | PNG | 0.80 | 0.80 | 1.00 | 1.00 | 1.00 | 0.92 |
| 2 | WebP | 0.64 | 0.64 | 0.75 | 0.79 | 0.40 | 0.64 |
| 3 | AVIF | 1.00 | 1.00 | 0.00 | 0.00 | 0.55 | 0.51 |
| 4 | JPEG | 0.00 | 0.00 | 0.47 | 0.21 | 0.00 | 0.14 |

Size-only ranking would be: AVIF, PNG, WebP, JPEG. The composite ranking is PNG, WebP, AVIF, JPEG. The difference shows why size alone is not an adequate decision rule: on this machine the smallest format was not the fastest to paint.

### Sensitivity

The ranking is recomputed under alternative weightings. Equal weighting is not a neutral default; it is one choice among many.

| Weighting | Ranking (best first) | Leader score |
|---|---|---:|
| Equal weights (0.20 each, used above) | PNG > WebP > AVIF > JPEG | 0.92 |
| Bytes-heavy (size 0.60, other criteria 0.10 each) | PNG > AVIF > WebP > JPEG | 0.86 |
| Paint-heavy (FCP 0.30, LCP 0.30, size 0.20, quality 0.20) | PNG > WebP > AVIF > JPEG | 0.96 |
| Encoded size only | AVIF > PNG > WebP > JPEG | 1.00 |

A byte-heavy weighting raises AVIF from third to second place, but PNG still leads because it is both the second-smallest and the fastest to paint; only a size-only rule puts AVIF first. A paint-heavy weighting keeps PNG first. The recommendation therefore depends explicitly on which criterion the publisher values, and no single weighting is objectively correct. The equal-weight result is reported as the primary summary precisely because it avoids choosing a winner by weight manipulation.

## 3. Cold LCP by image category

| Category | Images | JPEG | PNG | WebP | AVIF |
|---|---:|---:|---:|---:|---:|
| Photographic | 4 | 83.30 | 72.10 | 75.60 | 83.90 |
| People & product | 3 | 79.07 | 73.20 | 68.00 | 81.87 |
| Illustration & graphic | 2 | 79.60 | 75.00 | 83.60 | 83.80 |
| Transparency | 1 | 82.80 | 69.20 | 76.00 | 86.40 |

Values are mean cold valid-image LCP in milliseconds. The Transparency category contains a single image, so it is an observation, not an estimate.

## 4. Scenario recommendations

| Scenario | Recommended | Evidence type | Decisive evidence | Caveat |
|---|---|---|---|---|
| Bytes/served data dominate (bandwidth-constrained users) | **AVIF** | measured | smallest cold transfer (4374 B vs 40460 B for JPEG) | Decode cost was higher on this CPU; validate on the target device class. |
| Low-power client or decode-sensitive page (slow CPU) | **PNG** | measured (this hardware only) | earliest cold FCP/LCP means among the four formats on the 2-core Celeron test machine | PNG is lossless but its bytes are larger than AVIF; the result is specific to this CPU and dataset. |
| Lossless fidelity is mandatory | **PNG** | measured / definitional | only lossless format; PSNR/SSIM 1.0 by construction | Larger than AVIF and WebP on every image. |
| Transparency must be preserved in this pipeline | **PNG or WebP** | measured (conversion audit) | JPEG and AVIF variants in this dataset discard alpha (white composite); PNG and WebP preserve it | One transparent source image only; AVIF can carry alpha in other encoders, so this is a pipeline result, not a codec limit. |
| Broad compatibility with modern encoders available | **WebP** | measured | intermediate bytes, alpha preserved, no significant cold LCP penalty versus PNG | Compatibility level itself is a design assumption, not measured here. |
| Maximum compatibility / legacy clients | **JPEG** | assumption | not measured; compatibility is an assumption | JPEG produced the largest files and lowest lossy SSIM in this dataset. |
| Flat-colour illustration or UI artwork | **PNG** | measured (this dataset) | PNG was smaller than JPEG on all ten images and smaller than WebP on nine of ten, and it had the earliest cold FCP and LCP means | Does not generalise to photographs, where PNG is usually far larger. |
| Photographic content on a fast connection | **Insufficient evidence** | not measured | the dataset contains no real photographs; all ten images are procedurally generated | The 'Photographic' category in section 3 describes subject matter, not image provenance. A real photographic dataset is required before recommending a format. |

## 5. Where the evidence is insufficient

- **Photographic content.** The dataset is synthetic flat-colour illustration. JPEG is heavily penalised here and would perform very differently on photographs. No format can be recommended for photographs from this experiment.
- **Real network conditions.** Localhost removes latency, loss and bandwidth limits, so transfer-size savings cannot translate into measured load-time savings. A bandwidth-limited test is required before recommending AVIF for slow connections.
- **Mobile and GPU-accelerated devices.** Decode cost was measured on one 2-core Celeron CPU with software decoding. Hardware AV1 decoders are common on recent phones and may remove the AVIF penalty entirely.
- **Alpha.** Only one source image has transparency, and it was tested on a white background; a non-white background would expose compositing errors.
- **Cache behaviour at scale.** Warm-cache results show zero transfer for all formats, which is a browser-cache observation, not a CDN or service-worker measurement.

## 6. Recommendation

The equal-weight measured ranking is PNG > WebP > AVIF > JPEG. A defensible reading of the evidence is:

- **AVIF** is the best choice when bytes dominate and the target devices decode AV1 efficiently. It had the smallest transfer size and the highest lossy fidelity, but it was the slowest to first paint on this CPU.
- **PNG** is the best choice for lossless/flat-colour graphics and for decode-sensitive low-power clients in this dataset. It was not the smallest file, but it painted earliest.
- **WebP** is the safest general-purpose compromise: intermediate bytes, alpha preserved, and no significant cold LCP penalty versus PNG.
- **JPEG** is a compatibility fallback, not a performance choice on this dataset: largest files and lowest lossy SSIM.

These are conditional recommendations backed by the measured tables above, not a claim that one format is universally best.


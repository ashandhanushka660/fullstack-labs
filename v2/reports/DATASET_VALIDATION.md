# Dataset validation

- **Generated:** 2026-12-15T18:02:28.088449+00:00
- **Status:** **PASSED**
- **Files checked:** 50
- **Problems:** 0
- **Original directory:** `/home/ashan/research paper assingment/research/dataset/original`
- **Converted directory:** `/home/ashan/research paper assingment/research/dataset/converted_v2`

## Per-format totals

| Format | Files | Total bytes | All decode | Correct dimensions | Correct MIME/magic |
|---|---:|---:|---|---|---|
| JPEG | 10 | 401,600 | True | True | True |
| PNG | 10 | 112,269 | True | True | True |
| WebP | 10 | 172,122 | True | True | True |
| AVIF | 10 | 40,741 | True | True | True |

## Transparency

Source images with an alpha channel: ['10_transparent_abstract'].

| Format | Colour mode | Alpha channel | Real transparency |
|---|---|---|---|
| JPEG | RGB | [False] | 0 file(s): none |
| PNG | RGB, RGBA | [False, True] | 1 file(s): 10_transparent_abstract.png |
| WebP | RGB, RGBA | [False, True] | 1 file(s): 10_transparent_abstract.webp |
| AVIF | RGB | [False] | 0 file(s): none |

## Checks performed per file

- existence and non-zero size;
- full decode (pixel load), not just header parse;
- dimensions equal 1200 x 800;
- extension agrees with the decoder-reported format;
- container magic bytes agree with the declared format;
- MIME type matches the transport type served by the server;
- colour mode, alpha presence and real transparency recorded;
- SHA-256 and byte size recorded.

No dataset inconsistencies were found. Nothing was repaired or replaced; validation is read-only.

## File-level evidence

The complete per-file table (including SHA-256) is in `dataset_validation.csv`; the same data in structured form is in `dataset_validation.json`.


# Preservation check

- **Archive reference:** `final_research_results.zip` (created before the V2 implementation)
- **Checked:** 2026-12-15T18:28:13.048581+00:00
- **Result:** **PASSED**

| Group | Files compared | Byte-identical | Missing from archive |
|---|---:|---|---|
| `dataset/original` | 11 | 11 | 0 |
| `dataset/converted_v2` | 40 | 40 | 0 |
| `website/results` | 49 | 49 | 0 |

## Historical converted dataset

`dataset/converted/` is not part of the archive. No V2 script writes to it; the modification times below are all from the original conversion session, before the V2 implementation existed.

| File | Last modified (UTC) |
|---|---|
| `avif/01_sunset_landscape.avif` | 2026-12-15 14:50:09 |
| `avif/02_mountain_lake.avif` | 2026-12-15 14:50:11 |
| `avif/03_city_night.avif` | 2026-12-15 14:50:13 |
| `avif/04_stylized_portrait.avif` | 2026-12-15 14:50:14 |
| `avif/05_product_bottle.avif` | 2026-12-15 14:50:15 |
| `avif/06_product_shoe.avif` | 2026-12-15 14:50:16 |
| `avif/07_food_still_life.avif` | 2026-12-15 14:50:18 |
| `avif/08_floral_illustration.avif` | 2026-12-15 14:50:19 |
| `avif/09_geometric_graphic.avif` | 2026-12-15 14:50:21 |
| `avif/10_transparent_abstract.avif` | 2026-12-15 14:50:25 |
| `jpeg/01_sunset_landscape.jpg` | 2026-12-15 14:50:08 |
| `jpeg/02_mountain_lake.jpg` | 2026-12-15 14:50:09 |
| `jpeg/03_city_night.jpg` | 2026-12-15 14:50:11 |
| `jpeg/04_stylized_portrait.jpg` | 2026-12-15 14:50:13 |
| `jpeg/05_product_bottle.jpg` | 2026-12-15 14:50:14 |
| `jpeg/06_product_shoe.jpg` | 2026-12-15 14:50:15 |
| `jpeg/07_food_still_life.jpg` | 2026-12-15 14:50:16 |
| `jpeg/08_floral_illustration.jpg` | 2026-12-15 14:50:18 |
| `jpeg/09_geometric_graphic.jpg` | 2026-12-15 14:50:19 |
| `jpeg/10_transparent_abstract.jpg` | 2026-12-15 14:50:21 |
| `png/01_sunset_landscape.png` | 2026-12-15 14:50:08 |
| `png/02_mountain_lake.png` | 2026-12-15 14:50:09 |
| `png/03_city_night.png` | 2026-12-15 14:50:11 |
| `png/04_stylized_portrait.png` | 2026-12-15 14:50:13 |
| `png/05_product_bottle.png` | 2026-12-15 14:50:14 |
| `png/06_product_shoe.png` | 2026-12-15 14:50:15 |
| `png/07_food_still_life.png` | 2026-12-15 14:50:16 |
| `png/08_floral_illustration.png` | 2026-12-15 14:50:18 |
| `png/09_geometric_graphic.png` | 2026-12-15 14:50:19 |
| `png/10_transparent_abstract.png` | 2026-12-15 14:50:21 |
| `webp/01_sunset_landscape.webp` | 2026-12-15 14:50:08 |
| `webp/02_mountain_lake.webp` | 2026-12-15 14:50:10 |
| `webp/03_city_night.webp` | 2026-12-15 14:50:11 |
| `webp/04_stylized_portrait.webp` | 2026-12-15 14:50:14 |
| `webp/05_product_bottle.webp` | 2026-12-15 14:50:14 |
| `webp/06_product_shoe.webp` | 2026-12-15 14:50:15 |
| `webp/07_food_still_life.webp` | 2026-12-15 14:50:16 |
| `webp/08_floral_illustration.webp` | 2026-12-15 14:50:18 |
| `webp/09_geometric_graphic.webp` | 2026-12-15 14:50:19 |
| `webp/10_transparent_abstract.webp` | 2026-12-15 14:50:24 |

## Interpretation

Every original dataset file, every corrected dataset file and every file in `website/results/` is byte-identical to the archive that was created before the V2 work. The V2 pipeline wrote only to `website/v2/results/` and `website/v2/reports/`.


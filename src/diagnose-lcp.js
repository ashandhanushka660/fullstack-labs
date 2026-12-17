/*
 * Diagnostic tool for the LCP candidate problem observed in the original
 * experiment. This script is NOT the final experiment. It is used to choose a
 * benchmark page configuration that yields a valid image LCP candidate for
 * every format, after which the same configuration is applied to all formats.
 */

const { chromium } = require("playwright");

const BASE_URL = process.env.BENCH_URL || "http://127.0.0.1:3001";
const FORMATS = ["jpeg", "png", "webp", "avif"];

function arg(name, fallback) {
    const index = process.argv.indexOf(`--${name}`);
    return index >= 0 ? process.argv[index + 1] : fallback;
}

async function main() {
    const decoding = arg("decoding", "async");
    const repeats = Number(arg("repeats", "1"));
    const imageArg = arg("images", "all");
    const formatArg = arg("formats", "all");
    const formats = formatArg === "all"
        ? FORMATS
        : formatArg.split(",");

    const response = await fetch(`${BASE_URL}/api/images`);
    if (!response.ok) throw new Error(`Server unavailable: ${response.status}`);
    const data = await response.json();
    const allImages = [...new Set(data.images.map(item => item.name))].sort();
    const images = imageArg === "all"
        ? allImages
        : imageArg.split(",");

    const launchArgs = (process.env.CHROME_ARGS || "")
        .split(" ")
        .map(value => value.trim())
        .filter(Boolean);

    const browser = await chromium.launch({
        headless: true,
        args: launchArgs
    });
    const results = [];

    console.log(`Base URL: ${BASE_URL}`);
    console.log(`Decoding: ${decoding}`);
    console.log(`Images: ${images.length}, formats: ${formats.length}, repeats: ${repeats}`);

    for (const image of images) {
        for (const format of formats) {
            for (let repeat = 1; repeat <= repeats; repeat++) {
                const context = await browser.newContext({
                    viewport: { width: 1365, height: 900 }
                });
                const page = await context.newPage();

                const url = `${BASE_URL}/benchmark-v2.html?image=${encodeURIComponent(image)}` +
                    `&format=${format}&decoding=${decoding}&diag=${Date.now()}-${repeat}`;

                try {
                    await page.goto(url, { waitUntil: "load", timeout: 30000 });
                    await page.waitForFunction(
                        () => window.__bench && window.__bench.imageStatus !== "pending",
                        null,
                        { timeout: 30000 }
                    );
                    await page.waitForTimeout(1000);

                    const result = await page.evaluate(() => {
                        const nav = performance.getEntriesByType("navigation")[0];
                        const paint = performance.getEntriesByType("paint")
                            .find(entry => entry.name === "first-contentful-paint");
                        const expected = window.__bench.expectedUrl;
                        const resources = performance.getEntriesByType("resource");
                        const imageEntry = resources.find(entry => entry.name === expected);

                        return {
                            status: window.__bench.imageStatus,
                            lcp: window.__bench.finalLcp,
                            lcpCount: window.__bench.lcpEntries.length,
                            fcp: paint ? paint.startTime : null,
                            pageLoad: nav ? nav.loadEventEnd - nav.startTime : null,
                            imageDuration: imageEntry ? imageEntry.duration : null,
                            transferSize: imageEntry ? imageEntry.transferSize : null,
                            expected,
                            naturalWidth: document.getElementById("target-image")?.naturalWidth,
                            naturalHeight: document.getElementById("target-image")?.naturalHeight
                        };
                    });

                    const isImage = result.lcp &&
                        result.lcp.element === "IMG" &&
                        result.lcp.url === result.expected;

                    const row = {
                        image,
                        format,
                        repeat,
                        decoding,
                        ...result,
                        lcpElement: result.lcp ? result.lcp.element : null,
                        lcpUrl: result.lcp ? result.lcp.url : null,
                        lcpTime: result.lcp ? result.lcp.startTime : null,
                        isImage
                    };

                    results.push(row);

                    console.log(
                        `${image.slice(0, 2)} | ${format.padEnd(4)} | ${decoding.padEnd(5)} | ` +
                        `status ${result.status} | LCP ${result.lcp ? result.lcp.startTime.toFixed(1) : "N/A"} | ` +
                        `elem ${row.lcpElement || "-"} | imageLCP ${isImage} | ` +
                        `FCP ${result.fcp ? result.fcp.toFixed(1) : "N/A"} | ` +
                        `img ${result.imageDuration ? result.imageDuration.toFixed(1) : "N/A"}`
                    );
                } catch (error) {
                    console.log(`${image} | ${format} | ERROR ${error.message}`);
                    results.push({ image, format, repeat, decoding, status: "error", error: error.message });
                } finally {
                    await context.close();
                }
            }
        }
    }

    await browser.close();

    console.log("\n=== SUMMARY ===");
    for (const format of formats) {
        const group = results.filter(row => row.format === format);
        const valid = group.filter(row => row.isImage).length;
        console.log(`${format}: ${valid}/${group.length} image LCP candidates`);
    }
    console.log("\nInvalid observations:");
    for (const row of results.filter(row => !row.isImage)) {
        console.log(`  ${row.image} ${row.format} repeat ${row.repeat}: ` +
            `elem=${row.lcpElement || "none"} url=${row.lcpUrl || "none"} ` +
            `lcp=${row.lcpTime ?? "none"} error=${row.error || "-"}`);
    }
}

main().catch(error => {
    console.error("Diagnostic failed:", error);
    process.exitCode = 1;
});

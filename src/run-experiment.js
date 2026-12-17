const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");
const os = require("os");

const BASE_URL = "http://127.0.0.1:3000";
const FORMATS = ["jpeg", "png", "webp", "avif"];
const CACHE_MODES = ["cold", "warm"];
const VIEWPORT = { width: 1365, height: 900 };

const OUTPUT_DIR = path.join(__dirname, "../results");

function shuffle(items) {
    const result = [...items];

    for (let i = result.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1));
        [result[i], result[j]] = [result[j], result[i]];
    }

    return result;
}

function csvEscape(value) {
    if (value === null || value === undefined) return '""';

    const text = typeof value === "object"
        ? JSON.stringify(value)
        : String(value);

    return `"${text.replaceAll('"', '""')}"`;
}

function writeResults(records, metadata, baseName) {
    fs.mkdirSync(OUTPUT_DIR, { recursive: true });

    const jsonPath = path.join(OUTPUT_DIR, `${baseName}.json`);
    const csvPath = path.join(OUTPUT_DIR, `${baseName}.csv`);

    const jsonTemp = `${jsonPath}.tmp`;
    const csvTemp = `${csvPath}.tmp`;

    const jsonData = {
        metadata,
        totalRecords: records.length,
        records
    };

    const headers = [
        "timestamp",
        "image",
        "format",
        "cacheMode",
        "trial",
        "status",
        "pageLoadTime",
        "fcp",
        "lcp",
        "lcpElement",
        "lcpUrl",
        "imageLoadTime",
        "transferSize",
        "encodedBodySize",
        "decodedBodySize",
        "cacheHit",
        "imageHttpStatus",
        "naturalWidth",
        "naturalHeight",
        "error"
    ];

    const csvData = [
        headers.map(csvEscape).join(","),
        ...records.map(record =>
            headers.map(header => csvEscape(record[header])).join(",")
        )
    ].join("\n");

    // Atomic replacement prevents partially written output files.
    fs.writeFileSync(jsonTemp, JSON.stringify(jsonData, null, 2));
    fs.renameSync(jsonTemp, jsonPath);

    fs.writeFileSync(csvTemp, csvData);
    fs.renameSync(csvTemp, csvPath);

    return { jsonPath, csvPath };
}

async function checkServer() {
    try {
        const response = await fetch(`${BASE_URL}/api/status`, {
            signal: AbortSignal.timeout(5000)
        });

        if (!response.ok) {
            throw new Error(`Server returned HTTP ${response.status}`);
        }

        return await response.json();
    } catch (error) {
        throw new Error(
            `ImageBench server is unavailable: ${error.message}`
        );
    }
}

async function getImageNames() {
    const response = await fetch(`${BASE_URL}/api/images`, {
        signal: AbortSignal.timeout(10000)
    });

    if (!response.ok) {
        throw new Error("Could not retrieve image dataset.");
    }

    const data = await response.json();

    return [...new Set(data.images.map(item => item.name))].sort();
}

async function collectMetrics(context, imageName, format) {
    const page = await context.newPage();

    const extension = format === "jpeg" ? "jpg" : format;

    const imageUrl =
        `${BASE_URL}/images/${format}/${imageName}.${extension}`;

    const benchmarkUrl =
        `${BASE_URL}/benchmark.html?image=${encodeURIComponent(imageName)}` +
        `&format=${format}`;

    let imageHttpStatus = null;

    page.on("response", response => {
        if (response.url() === imageUrl) {
            imageHttpStatus = response.status();
        }
    });

    try {
        // Install the LCP observer before the benchmark document loads.
        await page.addInitScript(() => {
            window.__imageBenchLcpData = null;

            if (!("PerformanceObserver" in window)) return;

            try {
                const observer = new PerformanceObserver(list => {
                    for (const entry of list.getEntries()) {
                        window.__imageBenchLcpData = {
                            time: entry.startTime,
                            element: entry.element?.tagName || null,
                            url: entry.url || null
                        };
                    }
                });

                observer.observe({
                    type: "largest-contentful-paint",
                    buffered: true
                });
            } catch (error) {
                window.__imageBenchLcpData = null;
            }
        });

        const response = await page.goto(benchmarkUrl, {
            waitUntil: "load",
            timeout: 30000
        });

        if (!response || !response.ok()) {
            throw new Error(
                `Benchmark page HTTP error: ${response?.status() ?? "no response"}`
            );
        }

        await page.waitForFunction(() => {
            return window.__imageBenchImageStatus === "loaded";
        }, null, { timeout: 30000 });

        // Allow the browser to report additional LCP candidates.
        await page.waitForTimeout(1000);

        const metrics = await page.evaluate(expectedUrl => {
            const navigation =
                performance.getEntriesByType("navigation")[0];

            const paints = performance.getEntriesByType("paint");

            const fcp = paints.find(
                entry => entry.name === "first-contentful-paint"
            );

            const imageEntry = performance
                .getEntriesByType("resource")
                .find(entry => entry.name === expectedUrl);

            const image = document.getElementById("target-image");
            const lcp = window.__imageBenchLcpData;

            return {
                pageLoadTime: navigation?.loadEventEnd > 0
                    ? navigation.loadEventEnd - navigation.startTime
                    : null,

                fcp: fcp?.startTime ?? null,

                lcp: lcp?.time ?? null,
                lcpElement: lcp?.element ?? null,
                lcpUrl: lcp?.url ?? null,

                imageLoadTime: imageEntry?.duration ?? null,

                transferSize: imageEntry?.transferSize ?? null,
                encodedBodySize: imageEntry?.encodedBodySize ?? null,
                decodedBodySize: imageEntry?.decodedBodySize ?? null,

                naturalWidth: image.naturalWidth,
                naturalHeight: image.naturalHeight,

                imageStatus: window.__imageBenchImageStatus
            };
        }, imageUrl);

        if (
            metrics.imageStatus !== "loaded" ||
            metrics.naturalWidth === 0 ||
            metrics.naturalHeight === 0
        ) {
            throw new Error("Image did not load correctly.");
        }

        if (imageHttpStatus !== 200) {
            throw new Error(
                `Expected image HTTP 200, received ${imageHttpStatus}`
            );
        }

        return {
            ...metrics,
            imageHttpStatus,
            cacheHit: metrics.transferSize === 0
                ? true
                : metrics.transferSize > 0
                    ? false
                    : null
        };

    } finally {
        await page.close();
    }
}

async function main() {
    const selectedImage = process.argv[2] || "01_sunset_landscape";
    const trials = Number(process.argv[3] || 10);

    if (!/^[a-zA-Z0-9_-]+$/.test(selectedImage)) {
        throw new Error("Invalid image name.");
    }

    if (!Number.isInteger(trials) || trials < 1 || trials > 30) {
        throw new Error("Trials must be between 1 and 30.");
    }

    const serverStatus = await checkServer();

    console.log("ImageBench server:", serverStatus.status);

    const availableImages = await getImageNames();

    const images = selectedImage === "all"
        ? availableImages
        : availableImages.filter(name => name === selectedImage);

    if (images.length === 0) {
        throw new Error(`Image not found: ${selectedImage}`);
    }

    const browser = await chromium.launch({
        headless: true
    });

    const browserVersion = browser.version();

    const metadata = {
        project: "ImageBench",
        researchTopic: "Image Compression Formats on Page Load Time",
        startedAt: new Date().toISOString(),
        baseUrl: BASE_URL,
        browser: "Playwright Chromium",
        browserVersion,
        operatingSystem: `${os.type()} ${os.release()}`,
        platform: os.platform(),
        architecture: os.arch(),
        nodeVersion: process.version,
        viewport: VIEWPORT,
        images,
        formats: FORMATS,
        trialsPerFormatAndCache: trials,
        cacheModes: CACHE_MODES,
        cacheMethod: "Fresh browser context for cold; persistent context per format for warm",
        notes: [
            "Fresh browser contexts isolate browser HTTP cache, not operating-system or network caches.",
            "Warm cache is primed before measurement and checked using Resource Timing transferSize.",
            "transferSize equal to zero is treated as a browser-cache indicator, not definitive proof of every cache mechanism.",
            "Image resource duration includes resource timing overhead and is not pure download time.",
            "Tests use localhost and do not represent real internet network performance."
        ]
    };

    const timestamp = new Date().toISOString().replaceAll(":", "-");
    const baseName = `imagebench_${timestamp}`;

    const records = [];
    const warmContexts = {};

    let completed = false;

    try {
        console.log(`Browser: Chromium ${browserVersion}`);
        console.log(`Images: ${images.length}`);
        console.log(`Trials: ${trials}`);
        console.log(`Expected measurements: ${images.length * FORMATS.length * trials * CACHE_MODES.length}`);

        // Prepare persistent warm-cache contexts.
        for (const format of FORMATS) {
            const context = await browser.newContext({
                viewport: VIEWPORT
            });

            warmContexts[format] = context;
        }

        for (const cacheMode of CACHE_MODES) {
            console.log(`\n========== ${cacheMode.toUpperCase()} CACHE ==========`);

            for (const image of images) {
                for (let trial = 1; trial <= trials; trial++) {
                    for (const format of shuffle(FORMATS)) {
                        let context;
                        let ownsContext = false;

                        try {
                            await checkServer();

                            if (cacheMode === "cold") {
                                context = await browser.newContext({
                                    viewport: VIEWPORT
                                });

                                ownsContext = true;
                            } else {
                                context = warmContexts[format];
                            }

                            // Warm-cache trials need a separate priming request.
                            if (cacheMode === "warm" && trial === 1) {
                                await collectMetrics(
                                    context,
                                    image,
                                    format
                                );
                            }

                            const metrics = await collectMetrics(
                                context,
                                image,
                                format
                            );

                            const record = {
                                timestamp: new Date().toISOString(),
                                image,
                                format,
                                cacheMode,
                                trial,
                                status: "success",
                                ...metrics,
                                error: null
                            };

                            records.push(record);

                            const paths = writeResults(
                                records,
                                metadata,
                                baseName
                            );

                            console.log(
                                `${cacheMode} | ${image} | trial ${trial} | ${format} | ` +
                                `load ${metrics.pageLoadTime?.toFixed(2) ?? "N/A"} ms | ` +
                                `FCP ${metrics.fcp?.toFixed(2) ?? "N/A"} ms | ` +
                                `LCP ${metrics.lcp?.toFixed(2) ?? "N/A"} ms | ` +
                                `cache ${metrics.cacheHit === null ? "unknown" : metrics.cacheHit}`
                            );

                        } catch (error) {
                            const record = {
                                timestamp: new Date().toISOString(),
                                image,
                                format,
                                cacheMode,
                                trial,
                                status: "failed",
                                pageLoadTime: null,
                                fcp: null,
                                lcp: null,
                                lcpElement: null,
                                lcpUrl: null,
                                imageLoadTime: null,
                                transferSize: null,
                                encodedBodySize: null,
                                decodedBodySize: null,
                                cacheHit: null,
                                imageHttpStatus: null,
                                naturalWidth: null,
                                naturalHeight: null,
                                error: error.message
                            };

                            records.push(record);

                            writeResults(records, metadata, baseName);

                            console.error(
                                `FAILED | ${image} | ${cacheMode} | ${format}: ${error.message}`
                            );

                            // Stop if the local server has disappeared.
                            try {
                                await checkServer();
                            } catch (serverError) {
                                throw serverError;
                            }

                        } finally {
                            if (ownsContext && context) {
                                await context.close();
                            }
                        }
                    }
                }
            }
        }

        completed = true;

    } finally {
        for (const context of Object.values(warmContexts)) {
            await context.close();
        }

        await browser.close();

        const paths = writeResults(records, metadata, baseName);

        const successful = records.filter(
            record => record.status === "success"
        ).length;

        const failed = records.filter(
            record => record.status === "failed"
        ).length;

        console.log("\n==================================");
        console.log(completed ? "EXPERIMENT COMPLETED" : "EXPERIMENT INTERRUPTED");
        console.log("==================================");
        console.log(`Successful measurements: ${successful}`);
        console.log(`Failed measurements: ${failed}`);
        console.log(`JSON: ${paths.jsonPath}`);
        console.log(`CSV: ${paths.csvPath}`);
    }
}

main().catch(error => {
    console.error("\nExperiment error:", error.message);
    process.exitCode = 1;
});

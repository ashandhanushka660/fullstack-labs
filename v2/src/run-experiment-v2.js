/*
 * ImageBench V2 - independent controlled experiment runner.
 *
 * Design:
 *   10 images x 4 formats x N trials x 2 cache modes.
 *
 * The benchmark page is `../public/benchmark-v2.html`. It contains no rendered
 * text, installs the LCP PerformanceObserver before the image element exists,
 * and inserts the image dynamically with the identical procedure for all four
 * formats. The image is displayed at 600 x 400 CSS pixels (natural size is
 * 1200 x 800) so that every encoded variant remains above Chrome's
 * 0.05 bits-per-displayed-pixel LCP eligibility threshold. See
 * `../reports/EXPERIMENT_METHODOLOGY.md` for the evidence behind this decision.
 *
 * This V2 runner is self-contained: it writes to `website/v2/results/` and
 * never touches the historical results in `website/results/`.
 *
 * Usage:
 *   node src/run-experiment-v2.js --mode pilot      # 10x4x2x3 = 240
 *   node src/run-experiment-v2.js --mode full       # 10x4x2x10 = 800
 *   node src/run-experiment-v2.js --trials 10 --pilot
 *   node src/run-experiment-v2.js --resume results/imagebench_v2_....json
 */

const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");
const os = require("os");

const RESULTS_DIR = path.join(__dirname, "../results");
const BENCHMARK_PAGE = "benchmark-v2.html";
const VIEWPORT = { width: 1365, height: 900 };
const NATURAL = { width: 1200, height: 800 };
const DEFAULT_DISPLAY = { width: 600, height: 400 };
const LCP_THRESHOLD_BPP = 0.05;
const OBSERVATION_MS = 1000;

const ALL_FORMATS = ["jpeg", "png", "webp", "avif"];
const ALL_MODES = ["cold", "warm"];

// --------------------------------------------------
// CLI
// --------------------------------------------------

function parseArgs(argv) {
    const args = {};

    for (let i = 0; i < argv.length; i++) {
        const token = argv[i];

        if (!token.startsWith("--")) continue;

        const key = token.slice(2);
        const next = argv[i + 1];

        if (next && !next.startsWith("--")) {
            args[key] = next;
            i++;
        } else {
            args[key] = true;
        }
    }

    return args;
}

const ARGS = parseArgs(process.argv.slice(2));

// `--mode pilot` / `--mode full` are convenience aliases for the existing
// `--pilot` and `--trials` switches.
const MODE = ARGS.mode ? String(ARGS.mode).toLowerCase() : null;

if (MODE !== null && !["pilot", "full"].includes(MODE)) {
    throw new Error(`--mode must be "pilot" or "full", received "${ARGS.mode}"`);
}

const PILOT = Boolean(ARGS.pilot) || MODE === "pilot";
const TRIALS = Number(ARGS.trials ?? (MODE === "pilot" ? 3 : 10));

const BASE_URL = String(ARGS["base-url"] || process.env.BENCH_URL || "http://127.0.0.1:3002");
const SEED = Number(ARGS.seed ?? 20261215);
const DISPLAY = {
    width: Number(ARGS["display-width"] ?? DEFAULT_DISPLAY.width),
    height: Number(ARGS["display-height"] ?? DEFAULT_DISPLAY.height)
};
const DATASET_DIR = path.resolve(
    ARGS.dataset || process.env.IMAGEBENCH_DATASET || path.join(__dirname, "../../../dataset/converted_v2")
);

const FORMATS = ARGS.formats && ARGS.formats !== "all"
    ? String(ARGS.formats).split(",")
    : ALL_FORMATS;

const MODES = ARGS.modes && ARGS.modes !== "all"
    ? String(ARGS.modes).split(",")
    : ALL_MODES;

const IMAGE_ARG = ARGS.images && ARGS.images !== "all"
    ? String(ARGS.images).split(",")
    : "all";

// --------------------------------------------------
// Utilities
// --------------------------------------------------

function mulberry32(seed) {
    let a = seed >>> 0;

    return function random() {
        a |= 0;
        a = (a + 0x6D2B79F5) | 0;
        let t = Math.imul(a ^ (a >>> 15), 1 | a);
        t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
        return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
}

function shuffle(items, random) {
    const result = [...items];

    for (let i = result.length - 1; i > 0; i--) {
        const j = Math.floor(random() * (i + 1));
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

function atomicWrite(filePath, content) {
    const temp = `${filePath}.tmp`;
    fs.writeFileSync(temp, content);
    fs.renameSync(temp, filePath);
}

function writeOutputs(records, metadata, baseName) {
    fs.mkdirSync(RESULTS_DIR, { recursive: true });

    const jsonPath = path.join(RESULTS_DIR, `${baseName}.json`);
    const csvPath = path.join(RESULTS_DIR, `${baseName}.csv`);

    const payload = {
        metadata,
        totalRecords: records.length,
        successfulRecords: records.filter(record => record.status === "success").length,
        failedRecords: records.filter(record => record.status !== "success").length,
        records
    };

    const headers = [
        "runId", "executionOrder", "timestamp", "image", "format", "cacheMode",
        "trial", "attempt", "status", "error",
        "pageLoadTime", "domContentLoadedTime", "loadEventEnd", "responseStart", "responseEnd",
        "navigationType",
        "fcp", "lcp", "lcpElement", "lcpUrl", "lcpSize", "lcpEntryCount",
        "lcpImageEntryCount", "lcpExists", "lcpIsExpectedImage", "lcpAnomaly",
        "lcpAnomalyReason",
        "imageLoadTime", "imageStartTime", "imageResponseEnd", "transferSize",
        "encodedBodySize", "decodedBodySize", "deliveryType", "imageHttpStatus",
        "cacheHitIndicator", "cacheValid", "setupRetries",
        "naturalWidth", "naturalHeight", "imageComplete", "currentSrc", "decodeResolvedAt",
        "fileSizeBytes", "encodedMatchesFile", "encodedBitsPerDisplayedPixel",
        "decodedColourMode", "decodedChannels", "decodedPixelBytes",
        "browserVersion", "viewportWidth", "viewportHeight", "deviceScaleFactor",
        "displayWidth", "displayHeight"
    ];

    const csv = [
        headers.map(csvEscape).join(","),
        ...records.map(record => headers.map(header => csvEscape(record[header])).join(","))
    ].join("\n");

    atomicWrite(jsonPath, JSON.stringify(payload, null, 2));
    atomicWrite(csvPath, csv);

    return { jsonPath, csvPath };
}

async function fetchJson(url, timeout = 10000) {
    const response = await fetch(url, { signal: AbortSignal.timeout(timeout) });

    if (!response.ok) {
        throw new Error(`${url} returned HTTP ${response.status}`);
    }

    return response.json();
}

async function checkServer() {
    try {
        return await fetchJson(`${BASE_URL}/api/status`, 5000);
    } catch (error) {
        throw new Error(`ImageBench server is unavailable at ${BASE_URL}: ${error.message}`);
    }
}

function extensionFor(format) {
    return format === "jpeg" ? "jpg" : format;
}

function fileSizeMap(images) {
    const map = {};

    for (const image of images) {
        for (const format of ALL_FORMATS) {
            const file = path.join(DATASET_DIR, format, `${image}.${extensionFor(format)}`);

            if (fs.existsSync(file)) {
                map[`${image}|${format}`] = fs.statSync(file).size;
            }
        }
    }

    return map;
}

function datasetInfoMap(images) {
    const map = {};
    const manifestPath = path.join(RESULTS_DIR, "dataset_manifest_v2.csv");

    if (fs.existsSync(manifestPath)) {
        const lines = fs.readFileSync(manifestPath, "utf8").trim().split(/\r?\n/);
        const header = lines[0].split(",");
        const index = Object.fromEntries(header.map((name, position) => [name, position]));

        for (const line of lines.slice(1)) {
            const cells = line.split(",");
            const source = cells[index.source_image];
            const format = String(cells[index.format]).toLowerCase();

            if (!source) continue;

            const image = source.replace(/\.png$/i, "");
            const mode = cells[index.colour_mode];
            const channels = mode === "RGBA" ? 4 : mode === "RGB" ? 3 : null;

            map[`${image}|${format}`] = {
                mode,
                channels,
                decodedPixelBytes: channels ? NATURAL.width * NATURAL.height * channels : null
            };
        }
    }

    return map;
}

// --------------------------------------------------
// Measurement
// --------------------------------------------------

function buildBenchmarkUrl(image, format, token, extra = {}) {
    const params = new URLSearchParams({
        image,
        format,
        displayWidth: String(DISPLAY.width),
        displayHeight: String(DISPLAY.height),
        obs: String(OBSERVATION_MS),
        token
    });

    for (const [key, value] of Object.entries(extra)) {
        params.set(key, String(value));
    }

    return `${BASE_URL}/${BENCHMARK_PAGE}?${params.toString()}`;
}

async function collectMetrics(page, imageUrl) {
    const result = await page.evaluate((expectedUrl) => {
        const bench = window.__bench;
        const nav = performance.getEntriesByType("navigation")[0];
        const paints = performance.getEntriesByType("paint");
        const fcpEntry = paints.find(entry => entry.name === "first-contentful-paint");
        const resources = performance.getEntriesByType("resource");
        const imageEntry = resources.find(entry => entry.name === expectedUrl);
        const image = document.getElementById("target-image");

        const finalLcp = bench.finalLcp;
        const imageLcpEntries = bench.lcpEntries.filter(
            entry => entry.element === "IMG" && entry.url === expectedUrl
        );

        let anomalyReason = null;

        if (!finalLcp) {
            anomalyReason = "no LCP entry was reported";
        } else if (finalLcp.element !== "IMG") {
            anomalyReason = `LCP element was ${finalLcp.element}, not IMG`;
        } else if (finalLcp.url !== expectedUrl) {
            anomalyReason = "LCP IMG URL did not match the expected image";
        }

        return {
            pageLoadTime: nav && nav.loadEventEnd > 0
                ? nav.loadEventEnd - nav.startTime
                : null,
            domContentLoadedTime: nav && nav.domContentLoadedEventEnd > 0
                ? nav.domContentLoadedEventEnd - nav.startTime
                : null,
            loadEventEnd: nav ? nav.loadEventEnd : null,
            responseStart: nav ? nav.responseStart : null,
            responseEnd: nav ? nav.responseEnd : null,
            navigationType: nav ? nav.type : null,

            fcp: fcpEntry ? fcpEntry.startTime : null,

            lcp: finalLcp ? finalLcp.startTime : null,
            lcpElement: finalLcp ? finalLcp.element : null,
            lcpUrl: finalLcp ? finalLcp.url : null,
            lcpSize: finalLcp ? finalLcp.size : null,
            lcpEntryCount: bench.lcpEntries.length,
            lcpImageEntryCount: imageLcpEntries.length,
            lcpExists: Boolean(finalLcp),
            lcpIsExpectedImage: Boolean(
                finalLcp &&
                finalLcp.element === "IMG" &&
                finalLcp.url === expectedUrl
            ),
            lcpAnomaly: anomalyReason !== null,
            lcpAnomalyReason: anomalyReason,

            imageLoadTime: imageEntry ? imageEntry.duration : null,
            imageStartTime: imageEntry ? imageEntry.startTime : null,
            imageResponseEnd: imageEntry ? imageEntry.responseEnd : null,
            transferSize: imageEntry ? imageEntry.transferSize : null,
            encodedBodySize: imageEntry ? imageEntry.encodedBodySize : null,
            decodedBodySize: imageEntry ? imageEntry.decodedBodySize : null,
            deliveryType: imageEntry && imageEntry.deliveryType
                ? imageEntry.deliveryType
                : null,
            imageHttpStatus: imageEntry && imageEntry.responseStatus
                ? imageEntry.responseStatus
                : null,

            naturalWidth: image ? image.naturalWidth : null,
            naturalHeight: image ? image.naturalHeight : null,
            imageComplete: image ? image.complete : null,
            currentSrc: image ? image.currentSrc : null,
            decodeResolvedAt: bench.decodeResolvedAt,
            imageStatus: bench.imageStatus,

            displayWidth: bench.displayWidth,
            displayHeight: bench.displayHeight,
            expectedUrl: bench.expectedUrl
        };
    }, imageUrl);

    return result;
}

async function runSingleMeasurement(context, image, format, cacheMode, trial, token, fileSize, info) {
    const imageUrl = `${BASE_URL}/images/${format}/${encodeURIComponent(image)}.${extensionFor(format)}`;
    const benchmarkUrl = buildBenchmarkUrl(image, format, token, { cacheMode, trial });

    let imageHttpStatus = null;
    let responseCount = 0;

    const page = await context.newPage();

    page.on("response", response => {
        if (response.url() === imageUrl) {
            imageHttpStatus = response.status();
            responseCount++;
        }
    });

    try {
        const response = await page.goto(benchmarkUrl, {
            waitUntil: "load",
            timeout: 30000
        });

        if (!response || !response.ok()) {
            throw new Error(`Benchmark page HTTP error: ${response ? response.status() : "no response"}`);
        }

        await page.waitForFunction(
            () => window.__bench && window.__bench.imageStatus !== "pending",
            null,
            { timeout: 30000 }
        );

        const imageStatus = await page.evaluate(() => window.__bench.imageStatus);

        if (imageStatus !== "loaded") {
            const detail = await page.evaluate(() => window.__bench.imageError);
            throw new Error(`Image did not load: ${imageStatus} (${detail || "no detail"})`);
        }

        await page.waitForTimeout(OBSERVATION_MS);

        const metrics = await collectMetrics(page, imageUrl);

        if (metrics.naturalWidth !== NATURAL.width || metrics.naturalHeight !== NATURAL.height) {
            throw new Error(
                `Unexpected natural dimensions ${metrics.naturalWidth}x${metrics.naturalHeight}`
            );
        }

        if (metrics.imageComplete !== true) {
            throw new Error("Image element did not report complete=true");
        }

        const httpStatus = imageHttpStatus ?? metrics.imageHttpStatus ?? null;

        const cacheOnly = metrics.transferSize === 0 &&
            metrics.deliveryType === "cache";

        if (httpStatus !== 200 && !(httpStatus === null && cacheOnly)) {
            throw new Error(`Expected image HTTP 200, observed ${httpStatus}`);
        }

        const fileSizeBytes = fileSize[`${image}|${format}`] ?? null;
        const encodedBodySize = metrics.encodedBodySize;
        const displayedArea = DISPLAY.width * DISPLAY.height;
        const encodedBitsPerDisplayedPixel = encodedBodySize
            ? (encodedBodySize * 8) / displayedArea
            : null;

        return {
            ...metrics,
            imageHttpStatus: httpStatus,
            imageResponseEvents: responseCount,
            fileSizeBytes,
            encodedMatchesFile: fileSizeBytes !== null && encodedBodySize !== null
                ? Math.abs(encodedBodySize - fileSizeBytes) <= 2
                : null,
            encodedBitsPerDisplayedPixel,
            decodedColourMode: info?.mode ?? null,
            decodedChannels: info?.channels ?? null,
            decodedPixelBytes: info?.decodedPixelBytes ?? null,
            cacheHitIndicator: metrics.transferSize === 0
                ? "zero-transfer"
                : metrics.transferSize > 0
                    ? "nonzero-transfer"
                    : null
        };
    } finally {
        await page.close();
    }
}

async function primeWarmCache(context, image, format, token) {
    const imageUrl = `${BASE_URL}/images/${format}/${encodeURIComponent(image)}.${extensionFor(format)}`;

    const page = await context.newPage();
    let status = null;

    page.on("response", response => {
        if (response.url() === imageUrl) status = response.status();
    });

    try {
        const url = buildBenchmarkUrl(image, format, `${token}-prime`, { prime: "1" });
        const response = await page.goto(url, { waitUntil: "load", timeout: 30000 });

        if (!response || !response.ok()) {
            throw new Error(`Priming page HTTP ${response ? response.status() : "none"}`);
        }

        await page.waitForFunction(
            () => window.__bench && window.__bench.imageStatus !== "pending",
            null,
            { timeout: 30000 }
        );

        await page.waitForTimeout(100);

        const info = await page.evaluate((expectedUrl) => {
            const entry = performance.getEntriesByType("resource")
                .find(item => item.name === expectedUrl);

            return {
                status: window.__bench.imageStatus,
                transferSize: entry ? entry.transferSize : null,
                encodedBodySize: entry ? entry.encodedBodySize : null,
                deliveryType: entry && entry.deliveryType ? entry.deliveryType : null
            };
        }, imageUrl);

        if (info.status !== "loaded") {
            throw new Error(`Priming image status ${info.status}`);
        }

        if (status !== 200) {
            throw new Error(`Priming image HTTP ${status}`);
        }

        return info;
    } finally {
        await page.close();
    }
}

// --------------------------------------------------
// Pilot validation
// --------------------------------------------------

function validatePilot(records, expected) {
    const issues = [];
    const successful = records.filter(record => record.status === "success");

    if (records.length !== expected) {
        issues.push(`Expected ${expected} records, found ${records.length}`);
    }

    if (successful.length !== expected) {
        issues.push(`Expected ${expected} successful records, found ${successful.length}`);
    }

    for (const record of successful) {
        if (!record.lcpIsExpectedImage) {
            issues.push(
                `${record.image} ${record.format} ${record.cacheMode} trial ${record.trial}: ` +
                `LCP anomaly (${record.lcpAnomalyReason})`
            );
        }

        if (record.naturalWidth !== NATURAL.width || record.naturalHeight !== NATURAL.height) {
            issues.push(`${record.image} ${record.format}: wrong dimensions`);
        }

        if (record.imageHttpStatus !== 200) {
            issues.push(`${record.image} ${record.format}: HTTP ${record.imageHttpStatus}`);
        }

        if (record.encodedMatchesFile !== true) {
            issues.push(`${record.image} ${record.format}: encodedBodySize does not match file size`);
        }

        if (!record.decodedPixelBytes) {
            issues.push(`${record.image} ${record.format}: missing decodedPixelBytes`);
        }

        if (record.cacheMode === "cold" && !(record.transferSize > 0)) {
            issues.push(`${record.image} ${record.format}: cold trial had transferSize ${record.transferSize}`);
        }

        if (record.cacheMode === "warm" && record.transferSize !== 0) {
            issues.push(`${record.image} ${record.format}: warm trial had transferSize ${record.transferSize}`);
        }

        for (const field of [
            "pageLoadTime", "fcp", "lcp", "imageLoadTime", "transferSize",
            "encodedBodySize", "decodedBodySize", "lcpElement", "lcpUrl", "lcpSize"
        ]) {
            if (record[field] === null || record[field] === undefined) {
                issues.push(`${record.image} ${record.format} ${record.cacheMode}: missing ${field}`);
            }
        }

        if (record.encodedBitsPerDisplayedPixel !== null &&
            record.encodedBitsPerDisplayedPixel < LCP_THRESHOLD_BPP) {
            issues.push(
                `${record.image} ${record.format}: BPP ${record.encodedBitsPerDisplayedPixel.toFixed(4)} below LCP threshold`
            );
        }
    }

    return issues;
}

// --------------------------------------------------
// Main
// --------------------------------------------------

async function main() {
    if (!Number.isInteger(TRIALS) || TRIALS < 1 || TRIALS > 50) {
        throw new Error("--trials must be an integer between 1 and 50");
    }

    if (!Number.isInteger(DISPLAY.width) || !Number.isInteger(DISPLAY.height)) {
        throw new Error("Display dimensions must be integers");
    }

    for (const format of FORMATS) {
        if (!ALL_FORMATS.includes(format)) throw new Error(`Unknown format: ${format}`);
    }

    for (const mode of MODES) {
        if (!ALL_MODES.includes(mode)) throw new Error(`Unknown cache mode: ${mode}`);
    }

    const serverStatus = await checkServer();
    console.log(`Server: ${BASE_URL} (${serverStatus.status})`);

    const imageData = await fetchJson(`${BASE_URL}/api/images`);
    const available = [...new Set(imageData.images.map(item => item.name))].sort();
    const images = IMAGE_ARG === "all"
        ? available
        : IMAGE_ARG.filter(name => available.includes(name));

    if (images.length === 0) throw new Error("No matching images");

    const fileSize = fileSizeMap(images);
    const datasetInfo = datasetInfoMap(images);

    for (const image of images) {
        for (const format of FORMATS) {
            if (!((`${image}|${format}`) in fileSize)) {
                throw new Error(`Missing dataset file for ${image} ${format} under ${DATASET_DIR}`);
            }
        }
    }

    const browser = await chromium.launch({ headless: true });
    const browserVersion = browser.version();

    let runId = `run_${new Date().toISOString().replaceAll(":", "-").replace(".", "-")}`;
    let baseName = ARGS.output
        ? String(ARGS.output).replace(/\.(json|csv)$/, "")
        : `${PILOT ? "pilot_v2" : "imagebench_v2"}_${new Date().toISOString().replaceAll(":", "").replace(/\..+/, "").replace("T", "_")}`;

    // Deterministic global execution order.
    const conditions = [];

    for (const image of images) {
        for (const format of FORMATS) {
            for (const cacheMode of MODES) {
                for (let trial = 1; trial <= TRIALS; trial++) {
                    conditions.push({ image, format, cacheMode, trial });
                }
            }
        }
    }

    const random = mulberry32(SEED);
    const orderedConditions = shuffle(conditions, random);

    let records = [];
    let metadata;

    if (ARGS.resume) {
        const resumePath = path.resolve(String(ARGS.resume));
        const previous = JSON.parse(fs.readFileSync(resumePath, "utf8"));
        records = previous.records || [];
        metadata = previous.metadata || {};
        runId = metadata.runId || runId;
        baseName = path.basename(resumePath).replace(/\.(json|csv)$/, "");
        metadata.resumedAt = new Date().toISOString();
        metadata.resumeSource = resumePath;
        console.log(`Resuming from ${resumePath} with ${records.length} existing records`);
    } else {
        metadata = {
            project: "ImageBench v2 - final controlled experiment",
            researchTitle: "Comparative Evaluation of JPEG, PNG, WebP and AVIF on Web Page Load Time",
            runId,
            startedAt: new Date().toISOString(),
            baseUrl: BASE_URL,
            benchmarkPage: BENCHMARK_PAGE,
            browser: "Playwright Chromium (headless)",
            browserVersion,
            userAgent: await (async () => {
                const context = await browser.newContext();
                const page = await context.newPage();
                const ua = await page.evaluate(() => navigator.userAgent);
                await context.close();
                return ua;
            })(),
            operatingSystem: `${os.type()} ${os.release()}`,
            platform: os.platform(),
            architecture: os.arch(),
            cpuModel: os.cpus()[0]?.model || null,
            cpuCount: os.cpus().length,
            totalMemoryBytes: os.totalmem(),
            nodeVersion: process.version,
            viewport: VIEWPORT,
            displayDimensions: DISPLAY,
            naturalDimensions: NATURAL,
            datasetDirectory: DATASET_DIR,
            images,
            formats: FORMATS,
            cacheModes: MODES,
            trialsPerCondition: TRIALS,
            expectedMeasurements: images.length * FORMATS.length * MODES.length * TRIALS,
            seed: SEED,
            orderMethod: "Seeded Fisher-Yates shuffle over the full condition list",
            cacheMethod: {
                cold: "Fresh browser context for every measurement; image URL never loaded in that context before.",
                warm: "One reusable browser context per format; the image is primed once before each measurement, then a fresh benchmark page is navigated to and measured.",
                note: "transferSize == 0 is recorded as a browser-cache indicator, not as definitive proof of every cache layer."
            },
            lcpMethod: {
                observer: "PerformanceObserver('largest-contentful-paint') installed in <head> before image insertion",
                observationPeriodMs: OBSERVATION_MS,
                imageInsertion: "Dynamic img element creation, appended to an empty body, then src assignment; identical for all formats",
                displaySizeRationale: "600x400 CSS display keeps all encoded variants above Chrome's 0.05 bits-per-displayed-pixel LCP eligibility threshold; natural size remains 1200x800."
            },
            notes: [
                "Localhost timings are not representative of real internet transfer times.",
                "Resource duration is the browser Resource Timing duration, not pure network download time.",
                "All formats use the same page, viewport, display size, loading priority, decoding policy and observation period.",
                "LCP candidate validity is recorded per observation; anomalies are never replaced by image load time."
            ]
        };
    }

    const completedKeys = new Set(
        records
            .filter(record => record.status === "success")
            .map(record => `${record.image}|${record.format}|${record.cacheMode}|${record.trial}`)
    );

    const warmContexts = {};

    try {
        for (const format of FORMATS) {
            if (MODES.includes("warm")) {
                warmContexts[format] = await browser.newContext({
                    viewport: VIEWPORT,
                    deviceScaleFactor: 1
                });
            }
        }

        console.log(`Browser: Chromium ${browserVersion}`);
        console.log(`Images: ${images.length}; formats: ${FORMATS.join(", ")}; trials: ${TRIALS}; modes: ${MODES.join(", ")}`);
        console.log(`Expected measurements: ${orderedConditions.length}`);
        console.log(`Output base: ${baseName}`);

        let executionOrder = 0;

        for (const condition of orderedConditions) {
            executionOrder++;

            const { image, format, cacheMode, trial } = condition;
            const key = `${image}|${format}|${cacheMode}|${trial}`;

            if (completedKeys.has(key)) continue;

            let attempt = 0;
            let setupRetries = 0;
            let metrics = null;
            let lastError = null;
            let context = null;
            let ownsContext = false;

            while (attempt < 3 && !metrics) {
                attempt++;

                try {
                    if (cacheMode === "cold") {
                        context = await browser.newContext({
                            viewport: VIEWPORT,
                            deviceScaleFactor: 1
                        });
                        ownsContext = true;
                    } else {
                        context = warmContexts[format];
                        ownsContext = false;
                        await primeWarmCache(context, image, format, `${runId}-${executionOrder}-${attempt}`);
                    }

                    const token = `${runId}-${executionOrder}-${attempt}-${Math.random().toString(36).slice(2, 8)}`;
                    const measured = await runSingleMeasurement(
                        context, image, format, cacheMode, trial, token, fileSize,
                        datasetInfo[`${image}|${format}`]
                    );

                    const cacheValid = cacheMode === "cold"
                        ? measured.transferSize > 0
                        : measured.transferSize === 0;

                    if (!cacheValid) {
                        lastError = new Error(
                            `Rejected cache state: ${cacheMode} transferSize=${measured.transferSize}, ` +
                            `deliveryType=${measured.deliveryType}`
                        );
                        setupRetries++;
                        metrics = null;
                    } else {
                        measured.cacheValid = cacheValid;
                        metrics = measured;
                    }
                } catch (error) {
                    lastError = error;
                } finally {
                    if (ownsContext && context) {
                        await context.close();
                    }
                }
            }

            const timestamp = new Date().toISOString();

            if (metrics) {
                const record = {
                    runId,
                    executionOrder,
                    timestamp,
                    image,
                    format,
                    cacheMode,
                    trial,
                    attempt,
                    status: "success",
                    error: null,
                    ...metrics,
                    setupRetries,
                    browserVersion,
                    viewportWidth: VIEWPORT.width,
                    viewportHeight: VIEWPORT.height,
                    deviceScaleFactor: 1,
                    displayWidth: DISPLAY.width,
                    displayHeight: DISPLAY.height
                };

                records.push(record);

                console.log(
                    `${String(executionOrder).padStart(4, " ")} | ${cacheMode.padStart(4)} | ` +
                    `${format.padEnd(4)} | ${image.slice(0, 2)} | t${String(trial).padStart(2, " ")} | ` +
                    `load ${record.pageLoadTime?.toFixed(1) ?? "N/A"} | ` +
                    `FCP ${record.fcp?.toFixed(1) ?? "N/A"} | ` +
                    `LCP ${record.lcp?.toFixed(1) ?? "N/A"} | ` +
                    `img ${record.imageLoadTime?.toFixed(1) ?? "N/A"} | ` +
                    `tx ${record.transferSize} | LCPok ${record.lcpIsExpectedImage}`
                );
            } else {
                const record = {
                    runId,
                    executionOrder,
                    timestamp,
                    image,
                    format,
                    cacheMode,
                    trial,
                    attempt,
                    status: "failed",
                    error: lastError ? lastError.message : "Unknown failure",
                    pageLoadTime: null,
                    domContentLoadedTime: null,
                    loadEventEnd: null,
                    responseStart: null,
                    responseEnd: null,
                    navigationType: null,
                    fcp: null,
                    lcp: null,
                    lcpElement: null,
                    lcpUrl: null,
                    lcpSize: null,
                    lcpEntryCount: null,
                    lcpImageEntryCount: null,
                    lcpExists: null,
                    lcpIsExpectedImage: null,
                    lcpAnomaly: null,
                    lcpAnomalyReason: null,
                    imageLoadTime: null,
                    imageStartTime: null,
                    imageResponseEnd: null,
                    transferSize: null,
                    encodedBodySize: null,
                    decodedBodySize: null,
                    deliveryType: null,
                    imageHttpStatus: null,
                    cacheHitIndicator: null,
                    cacheValid: false,
                    setupRetries,
                    naturalWidth: null,
                    naturalHeight: null,
                    imageComplete: null,
                    currentSrc: null,
                    decodeResolvedAt: null,
                    fileSizeBytes: fileSize[`${image}|${format}`] ?? null,
                    encodedMatchesFile: null,
                    encodedBitsPerDisplayedPixel: null,
                    decodedColourMode: datasetInfo[`${image}|${format}`]?.mode ?? null,
                    decodedChannels: datasetInfo[`${image}|${format}`]?.channels ?? null,
                    decodedPixelBytes: datasetInfo[`${image}|${format}`]?.decodedPixelBytes ?? null,
                    browserVersion,
                    viewportWidth: VIEWPORT.width,
                    viewportHeight: VIEWPORT.height,
                    deviceScaleFactor: 1,
                    displayWidth: DISPLAY.width,
                    displayHeight: DISPLAY.height
                };

                records.push(record);

                console.error(
                    `FAILED | ${cacheMode} | ${format} | ${image} | trial ${trial}: ` +
                    `${record.error}`
                );
            }

            writeOutputs(records, metadata, baseName);

            // Stop only if the local server has disappeared.
            try {
                await checkServer();
            } catch (error) {
                throw new Error(`Server disappeared during the run: ${error.message}`);
            }
        }

        metadata.completedAt = new Date().toISOString();
        metadata.totalRecords = records.length;
        metadata.successfulRecords = records.filter(record => record.status === "success").length;
        metadata.failedRecords = records.filter(record => record.status !== "success").length;
        metadata.lcpValidRecords = records.filter(record => record.lcpIsExpectedImage === true).length;

        const paths = writeOutputs(records, metadata, baseName);

        const expected = orderedConditions.length;
        const successful = metadata.successfulRecords;
        const failed = metadata.failedRecords;

        console.log("\n==================================");
        console.log(PILOT ? "PILOT COMPLETED" : "EXPERIMENT COMPLETED");
        console.log("==================================");
        console.log(`Expected measurements: ${expected}`);
        console.log(`Successful measurements: ${successful}`);
        console.log(`Failed measurements: ${failed}`);
        console.log(`LCP image candidates: ${metadata.lcpValidRecords}`);
        console.log(`JSON: ${paths.jsonPath}`);
        console.log(`CSV: ${paths.csvPath}`);

        if (PILOT) {
            const issues = validatePilot(records, expected);

            if (issues.length > 0) {
                console.error(`\nPILOT VALIDATION FAILED (${issues.length} issues):`);
                for (const issue of issues.slice(0, 40)) console.error(`  - ${issue}`);
                if (issues.length > 40) console.error(`  ... ${issues.length - 40} more`);
                process.exitCode = 2;
            } else {
                console.log("\nPILOT VALIDATION PASSED");
            }
        }
    } finally {
        for (const context of Object.values(warmContexts)) {
            await context.close();
        }

        await browser.close();
    }
}

main().catch(error => {
    console.error("\nExperiment error:", error.stack || error.message);
    process.exitCode = 1;
});

/*
 * ImageBench V2 - independent experiment server.
 *
 * This server is deliberately separate from `website/server.js` so that the
 * historical application, benchmark pages, runner and results remain
 * untouched. It serves:
 *
 *   /benchmark-v2.html   the controlled image-only benchmark page (no-store)
 *   /images/:format/...  the corrected dataset (dataset/converted_v2)
 *   /api/status          readiness probe used by the runner
 *   /api/images          discovered image/format combinations
 *   /api/dataset         dataset inventory with byte sizes and SHA-256
 *
 * Defaults: port 3002, dataset ../dataset/converted_v2.
 */

const express = require("express");
const path = require("path");
const fs = require("fs");
const crypto = require("crypto");

const app = express();
const PORT = Number(process.env.PORT || 3002);

const DATASET = process.env.IMAGEBENCH_DATASET
    ? path.resolve(process.env.IMAGEBENCH_DATASET)
    : path.resolve(__dirname, "../../dataset/converted_v2");
const PUBLIC = path.join(__dirname, "public");

const FORMATS = ["jpeg", "png", "webp", "avif"];

const MIME_TYPES = {
    jpeg: "image/jpeg",
    png: "image/png",
    webp: "image/webp",
    avif: "image/avif"
};

const EXTENSIONS = {
    jpeg: ".jpg",
    png: ".png",
    webp: ".webp",
    avif: ".avif"
};

app.use(express.json({ limit: "1mb" }));

// --------------------------------------------------
// BENCHMARK PAGE - NEVER CACHE
// Must be registered before express.static().
// --------------------------------------------------

app.get("/benchmark-v2.html", (req, res) => {
    res.setHeader("Cache-Control", "no-store");
    res.sendFile(path.join(PUBLIC, "benchmark-v2.html"));
});

// --------------------------------------------------
// API: STATUS
// --------------------------------------------------

app.get("/api/status", (req, res) => {
    res.json({
        application: "ImageBench V2",
        status: "running",
        dataset: DATASET,
        formats: FORMATS,
        benchmarkPage: "benchmark-v2.html"
    });
});

// --------------------------------------------------
// API: IMAGE INVENTORY
// --------------------------------------------------

app.get("/api/images", (req, res) => {
    const images = [];

    for (const format of FORMATS) {
        const directory = path.join(DATASET, format);
        if (!fs.existsSync(directory)) continue;

        for (const file of fs.readdirSync(directory).sort()) {
            const filePath = path.join(directory, file);
            if (!fs.statSync(filePath).isFile()) continue;

            images.push({
                name: path.parse(file).name,
                filename: file,
                format,
                bytes: fs.statSync(filePath).size,
                url: `/images/${format}/${encodeURIComponent(file)}`
            });
        }
    }

    res.json({ total: images.length, images });
});

// --------------------------------------------------
// API: DATASET INVENTORY WITH HASHES
// --------------------------------------------------

app.get("/api/dataset", (req, res) => {
    const inventory = [];

    for (const format of FORMATS) {
        const directory = path.join(DATASET, format);
        if (!fs.existsSync(directory)) continue;

        for (const file of fs.readdirSync(directory).sort()) {
            const filePath = path.join(directory, file);
            if (!fs.statSync(filePath).isFile()) continue;

            inventory.push({
                format,
                filename: file,
                bytes: fs.statSync(filePath).size,
                sha256: crypto.createHash("sha256")
                    .update(fs.readFileSync(filePath))
                    .digest("hex")
            });
        }
    }

    res.json({ dataset: DATASET, files: inventory });
});

// --------------------------------------------------
// IMAGE DELIVERY
// --------------------------------------------------

app.get("/images/:format/:filename", (req, res) => {
    const { format, filename } = req.params;

    if (!FORMATS.includes(format)) {
        return res.status(400).send("Unsupported image format");
    }

    if (!filename || path.basename(filename) !== filename || filename.includes("\\")) {
        return res.status(400).send("Invalid filename");
    }

    const filePath = path.join(DATASET, format, filename);

    if (!fs.existsSync(filePath) || !fs.statSync(filePath).isFile()) {
        return res.status(404).send("Image not found");
    }

    res.setHeader("Content-Type", MIME_TYPES[format]);
    res.setHeader("Cache-Control", "public, max-age=31536000, immutable");
    res.setHeader("Content-Length", fs.statSync(filePath).size);

    res.sendFile(filePath);
});

// --------------------------------------------------
// STATIC FILES
// --------------------------------------------------

app.use(express.static(PUBLIC));

app.use((req, res) => {
    res.status(404).json({ error: "Route not found" });
});

app.listen(PORT, "127.0.0.1", () => {
    console.log("----------------------------------");
    console.log("      IMAGEBENCH V2 SERVER");
    console.log("----------------------------------");
    console.log(`Running: http://127.0.0.1:${PORT}`);
    console.log(`Dataset: ${DATASET}`);
    console.log("----------------------------------");
});

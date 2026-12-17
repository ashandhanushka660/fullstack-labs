const express = require("express");
const path = require("path");
const fs = require("fs");

const app = express();
const PORT = Number(process.env.PORT || 3000);

// The dataset directory can be overridden for the corrected final benchmark
// without disturbing the historical dataset used by the original experiment.
const DATASET = process.env.IMAGEBENCH_DATASET
    ? path.resolve(process.env.IMAGEBENCH_DATASET)
    : path.resolve(__dirname, "../dataset/converted");
const PUBLIC = path.join(__dirname, "public");

const FORMATS = ["jpeg", "png", "webp", "avif"];

const MIME_TYPES = {
    jpeg: "image/jpeg",
    png: "image/png",
    webp: "image/webp",
    avif: "image/avif"
};

app.use(express.json({ limit: "1mb" }));

// --------------------------------------------------
// BENCHMARK PAGE - DO NOT CACHE
// This route must appear before express.static()
// --------------------------------------------------

app.get(["/benchmark.html", "/benchmark-v2.html", "/benchmark-image-only.html"], (req, res) => {
    res.setHeader("Cache-Control", "no-store");
    res.sendFile(path.join(PUBLIC, path.basename(req.path)));
});

// --------------------------------------------------
// API: SERVER STATUS
// --------------------------------------------------

app.get("/api/status", (req, res) => {
    res.json({
        application: "ImageBench",
        status: "running",
        formats: FORMATS
    });
});

// --------------------------------------------------
// API: LIST AVAILABLE IMAGES
// --------------------------------------------------

app.get("/api/images", (req, res) => {
    const images = [];

    for (const format of FORMATS) {
        const directory = path.join(DATASET, format);

        if (!fs.existsSync(directory)) {
            continue;
        }

        const files = fs.readdirSync(directory)
            .filter(file => {
                const filePath = path.join(directory, file);

                return fs.statSync(filePath).isFile();
            });

        for (const file of files) {
            images.push({
                name: path.parse(file).name,
                filename: file,
                format,
                url: `/images/${format}/${encodeURIComponent(file)}`
            });
        }
    }

    res.json({
        total: images.length,
        images
    });
});

// --------------------------------------------------
// IMAGE DELIVERY
// --------------------------------------------------

app.get("/images/:format/:filename", (req, res) => {
    const { format, filename } = req.params;

    if (!FORMATS.includes(format)) {
        return res.status(400).send("Unsupported image format");
    }

    // Prevent directory traversal
    if (
        !filename ||
        path.basename(filename) !== filename ||
        filename.includes("\\")
    ) {
        return res.status(400).send("Invalid filename");
    }

    const filePath = path.join(DATASET, format, filename);

    if (!fs.existsSync(filePath) || !fs.statSync(filePath).isFile()) {
        return res.status(404).send("Image not found");
    }

    res.setHeader("Content-Type", MIME_TYPES[format]);
    res.setHeader(
        "Cache-Control",
        "public, max-age=31536000, immutable"
    );

    res.sendFile(filePath);
});

// --------------------------------------------------
// API: EXPERIMENT CONFIGURATION
// --------------------------------------------------

app.get("/api/config", (req, res) => {
    try {
        const configPath = path.join(__dirname, "config.json");
        const config = require(configPath);

        res.json(config);
    } catch (error) {
        console.error("Configuration loading error:", error);

        res.status(500).json({
            error: "Unable to load experiment configuration"
        });
    }
});

// --------------------------------------------------
// STATIC WEBSITE FILES
// Keep this after custom routes.
// --------------------------------------------------

app.use(express.static(PUBLIC));

// --------------------------------------------------
// 404 HANDLER
// --------------------------------------------------

app.use((req, res) => {
    res.status(404).json({
        error: "Route not found"
    });
});

// --------------------------------------------------
// START SERVER
// --------------------------------------------------

app.listen(PORT, "127.0.0.1", () => {
    console.log("----------------------------------");
    console.log("       IMAGEBENCH SERVER");
    console.log("----------------------------------");
    console.log(`Running: http://127.0.0.1:${PORT}`);
    console.log(`Dataset: ${DATASET}`);
    console.log("----------------------------------");
});

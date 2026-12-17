const formats = ["jpeg", "png", "webp", "avif"];
let allImages = [];
let results = [];

const $ = id => document.getElementById(id);

async function loadImages() {
  const response = await fetch("/api/images");
  if (!response.ok) throw new Error("Unable to load dataset");

  const data = await response.json();
  allImages = data.images;

  $("converted-count").textContent = data.total;
  $("original-count").textContent = new Set(allImages.map(x => x.name)).size;

  renderSummary();
  renderExplorer();
  populateSelectors();
  renderComparison();
}

function renderSummary() {
  $("format-summary").innerHTML = formats.map(format => {
    const count = allImages.filter(x => x.format === format).length;
    return `<div class="format-box">
      <strong>${format}</strong>
      <span>${count} available images</span>
    </div>`;
  }).join("");
}

function renderExplorer() {
  const format = $("explorer-format").value;
  const query = $("image-search").value.toLowerCase();

  const images = allImages.filter(item =>
    (format === "all" || item.format === format) &&
    item.name.toLowerCase().includes(query)
  );

  $("image-grid").innerHTML = images.map(item => `
    <article class="image-card">
      <img src="${item.url}" alt="${item.name}" loading="lazy">
      <div>
        <strong>${item.name.replaceAll("_", " ")}</strong>
        <small>${item.format.toUpperCase()} · 1200 × 800</small>
      </div>
    </article>
  `).join("") || "<p>No matching images found.</p>";
}

function populateSelectors() {
  const originals = [...new Set(allImages.map(x => x.name))];

  const options = originals.map(name => {
    const label = name.replaceAll("_", " ");
    return `<option value="${name}">${label}</option>`;
  }).join("");

  $("comparison-image").innerHTML = options;
  $("test-image").innerHTML = options;
}

async function renderComparison() {
  const selected = $("comparison-image").value || allImages[0]?.name;
  if (!selected) return;

  const imageSet = formats.map(format =>
    allImages.find(item => item.name === selected && item.format === format)
  ).filter(Boolean);

  const cards = await Promise.all(imageSet.map(async item => {
    let bytes = "Unavailable";
    try {
      const response = await fetch(item.url, { method: "HEAD", cache: "no-store" });
      const length = response.headers.get("content-length");
      if (length) bytes = `${(Number(length) / 1024).toFixed(2)} KB`;
    } catch {}

    return `
      <article class="comparison-card">
        <img src="${item.url}" alt="${item.format} preview">
        <div>
          <strong>${item.format.toUpperCase()}</strong>
          <small>${bytes}</small>
        </div>
      </article>
    `;
  }));

  $("comparison-grid").innerHTML = cards.join("");
}

function showSection(name) {
  document.querySelectorAll(".section").forEach(section =>
    section.classList.toggle("active", section.id === name)
  );

  document.querySelectorAll(".nav-link").forEach(button =>
    button.classList.toggle("active", button.dataset.section === name)
  );

  const titles = {
    dashboard: "Dashboard",
    explorer: "Dataset Explorer",
    comparison: "Format Comparison",
    testing: "Performance Testing",
    results: "Research Results"
  };

  $("page-title").textContent = titles[name];
}

function exportCSV() {
  if (!results.length) {
    alert("No experimental results available yet.");
    return;
  }

  const headers = Object.keys(results[0]);
  const rows = results.map(row =>
    headers.map(key => JSON.stringify(row[key] ?? "")).join(",")
  );

  const csv = [headers.join(","), ...rows].join("\n");
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);

  const link = document.createElement("a");
  link.href = url;
  link.download = "imagebench_results.csv";
  link.click();

  URL.revokeObjectURL(url);
}

document.querySelectorAll(".nav-link").forEach(button => {
  button.addEventListener("click", () => showSection(button.dataset.section));
});

$("explorer-format").addEventListener("change", renderExplorer);
$("image-search").addEventListener("input", renderExplorer);
$("comparison-image").addEventListener("change", renderComparison);
$("export-results").addEventListener("click", exportCSV);

loadImages().catch(error => {
  console.error(error);
  alert("Unable to load ImageBench dataset. Check the local server.");
});

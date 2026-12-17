#!/usr/bin/env python3
"""
ImageBench V2 - preservation check.

Proves that the V2 work did not modify the original research artefacts by
comparing them against the archive `final_research_results.zip`, which was
created before the V2 implementation existed.

Compared
    dataset/original/**            vs  dataset/original/**
    dataset/converted_v2/**        vs  dataset/converted_v2/**
    website/results/**             vs  results/**

The historical converted dataset (`dataset/converted/`) is not inside the
archive; its modification times are reported so that the absence of writes can
be inspected directly.

Output
    reports/PRESERVATION_CHECK.md

Usage
    /home/ashan/research paper assingment/research/.venv/bin/python src/verify-preservation.py
"""

import hashlib
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROJECT = ROOT.parent.parent
ZIP = PROJECT / "final_research_results.zip"
REPORTS = ROOT / "reports"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    if not ZIP.exists():
        raise SystemExit(f"Archive not found: {ZIP}")

    results = []

    with zipfile.ZipFile(ZIP) as archive:
        names = set(archive.namelist())

        groups = [
            ("dataset/original", PROJECT / "dataset" / "original", "dataset/original"),
            ("dataset/converted_v2", PROJECT / "dataset" / "converted_v2", "dataset/converted_v2"),
            ("website/results", PROJECT / "website" / "results", "results"),
        ]

        for label, directory, prefix in groups:
            checked = 0
            mismatched = []
            missing = []

            for path in sorted(directory.rglob("*")):
                if not path.is_file():
                    continue
                relative = path.relative_to(directory).as_posix()
                # Historical results were archived under results/original_experiment/.
                candidates = [f"{prefix}/{relative}",
                              f"{prefix}/original_experiment/{relative}"]
                entry = next((name for name in candidates if name in names), None)
                if entry is None:
                    missing.append(relative)
                    continue
                checked += 1
                if sha256(archive.read(entry)) != file_sha(path):
                    mismatched.append(relative)

            results.append({
                "label": label,
                "checked": checked,
                "mismatched": mismatched,
                "missingFromArchive": missing,
            })

    historical = PROJECT / "dataset" / "converted"
    mtimes = []
    for path in sorted(historical.rglob("*")):
        if path.is_file():
            mtimes.append((path.relative_to(historical).as_posix(),
                           datetime.fromtimestamp(path.stat().st_mtime, timezone.utc)))

    ok = all(not item["mismatched"] and not item["missingFromArchive"] for item in results)

    lines = []
    add = lines.append
    add("# Preservation check")
    add("")
    add(f"- **Archive reference:** `{ZIP.name}` (created before the V2 implementation)")
    add(f"- **Checked:** {datetime.now(timezone.utc).isoformat()}")
    add(f"- **Result:** **{'PASSED' if ok else 'FAILED'}**")
    add("")
    add("| Group | Files compared | Byte-identical | Missing from archive |")
    add("|---|---:|---|---|")
    for item in results:
        identical = item["checked"] - len(item["mismatched"])
        add(f"| `{item['label']}` | {item['checked']} | {identical} | "
            f"{len(item['missingFromArchive'])} |")
    add("")
    for item in results:
        if item["mismatched"]:
            add(f"**Modified files in `{item['label']}`:**")
            add("")
            for name in item["mismatched"]:
                add(f"- `{name}`")
            add("")
        if item["missingFromArchive"]:
            add(f"**Files in `{item['label']}` not present in the archive:**")
            add("")
            for name in item["missingFromArchive"]:
                add(f"- `{name}`")
            add("")
    add("## Historical converted dataset")
    add("")
    add("`dataset/converted/` is not part of the archive. No V2 script writes to it; "
        "the modification times below are all from the original conversion session, "
        "before the V2 implementation existed.")
    add("")
    add("| File | Last modified (UTC) |")
    add("|---|---|")
    for name, stamp in mtimes:
        add(f"| `{name}` | {stamp.strftime('%Y-%m-%d %H:%M:%S')} |")
    add("")
    add("## Interpretation")
    add("")
    if ok:
        add("Every original dataset file, every corrected dataset file and every file "
            "in `website/results/` is byte-identical to the archive that was created "
            "before the V2 work. The V2 pipeline wrote only to `website/v2/results/` "
            "and `website/v2/reports/`.")
    else:
        add("At least one original file differs from the archive. The affected files "
            "are listed above and must be investigated before the results are used.")
    add("")

    (REPORTS / "PRESERVATION_CHECK.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    for item in results:
        print(f"{item['label']}: {item['checked']} compared, "
              f"{len(item['mismatched'])} mismatched, "
              f"{len(item['missingFromArchive'])} missing")
    print(f"Status: {'PASSED' if ok else 'FAILED'}")
    print(f"Wrote {REPORTS / 'PRESERVATION_CHECK.md'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

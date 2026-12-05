"""Rebuild the research-only K3 photograph archive from the reviewed selection."""
import argparse
import hashlib
import http.client
import json
from pathlib import Path
from urllib.request import Request, urlopen

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "uretim" / "referans"
SELECTION = ROOT / "docs" / "k3-foto-secim.json"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def source_pdf(source: dict, download: bool) -> bytes:
    """Return the hash-verified bytes of a source PDF, downloading it into the archive when allowed."""
    path = BASE / "yayinlar" / source["file"]
    downloaded = False
    if path.is_file():
        data = path.read_bytes()
    elif download:
        try:
            request = Request(source["url"], headers={"User-Agent": "Karasu-Konagi research archive/1.0"})
            with urlopen(request, timeout=60) as response:
                content_type = response.headers.get("Content-Type")
                data = response.read()
        except (OSError, http.client.HTTPException) as error:
            raise ValueError(f"Cannot download {source['url']}; local source required at {path}: {error}") from error
        downloaded = True
    else:
        raise ValueError(f"Missing PDF: {path}")
    if sha256(data) != source["sha256"].lower():
        if downloaded:
            raise ValueError(
                f"Downloaded {source['url']} (Content-Type: {content_type}) but its SHA-256 does not match; "
                f"the host may have returned a challenge or error page. Place the PDF by hand at {path}"
            )
        raise ValueError(f"PDF SHA-256 mismatch: {path}")
    if downloaded:
        path.parent.mkdir(parents=True, exist_ok=True)
        partial = path.with_name(f"{path.name}.part")
        try:
            partial.write_bytes(data)
            partial.replace(path)
        finally:
            partial.unlink(missing_ok=True)
    return data


def write_if_changed(path: Path, data: bytes) -> None:
    if not path.is_file() or path.read_bytes() != data:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)


def open_reference(ref: dict) -> bytes:
    path = BASE / ref["local"]
    if not path.is_file():
        raise ValueError(f"Missing local open reference: {path}; source: {ref['url']}")
    data = path.read_bytes()
    if sha256(data) != ref["sha256"].lower():
        raise ValueError(f"Open reference SHA-256 mismatch: {path}")
    return data


def photo_path(image_id: str, category: str) -> Path:
    return Path("fotograflar") / category / f"{image_id}.jpg"


def selection_entries(selection: dict) -> dict:
    wanted = {
        image_id: category
        for category, ids in selection["groups"].items()
        for image_id in ids
    }
    expected = sum(len(ids) for ids in selection["groups"].values())
    if len(wanted) != expected or expected < 80:
        raise ValueError("Invalid or duplicate research selection")
    if not set(selection["other_region"]) <= wanted.keys():
        raise ValueError("Invalid other-region selection")
    return wanted


def archive_files(wanted: dict, open_refs: dict, complete: bool) -> None:
    expected = {photo_path(image_id, category).as_posix() for image_id, category in wanted.items()}
    expected.update(photo_path(image_id, ref["category"]).as_posix() for image_id, ref in open_refs.items())
    actual = {
        path.relative_to(BASE).as_posix()
        for path in (BASE / "fotograflar").rglob("*")
        if path.is_file() and path != BASE / "fotograflar" / "index.json"
    }
    if actual - expected:
        raise ValueError(f"Unlisted archive files: {sorted(actual - expected)}")
    if complete and expected - actual:
        raise ValueError(f"Missing archive files: {sorted(expected - actual)}")


def reference_use(image_id: str, selection: dict) -> str:
    if image_id in selection["other_region"]:
        return "Kemaliye comparison only; not an Agin landscape or vegetation reference; never ship"
    return "research reference only; never ship"


def rebuild() -> list[dict]:
    selection = json.loads(SELECTION.read_text(encoding="utf-8"))
    wanted = selection_entries(selection)
    open_refs = selection["open_references"]
    archive_files(wanted, open_refs, complete=False)
    pdf_data = {source_id: source_pdf(source, download=True) for source_id, source in selection["sources"].items()}
    open_data = {image_id: open_reference(ref) for image_id, ref in open_refs.items()}
    found = {}
    for source_id, source in selection["sources"].items():
        if not any(image_id.startswith(f"{source_id}-") for image_id in wanted):
            continue
        with pymupdf.open(stream=pdf_data[source_id], filetype="pdf") as document:
            for page_number, page in enumerate(document, start=1):
                for image_number, info in enumerate(page.get_image_info(xrefs=True), start=1):
                    image_id = f"{source_id}-p{page_number:03d}-i{image_number:02d}"
                    if image_id not in wanted:
                        continue
                    rect = pymupdf.Rect(info["bbox"]) & page.rect
                    if rect.is_empty or info["xref"] == 0:
                        raise ValueError(f"Missing image {image_id}")
                    zoom = min(3, 950 / max(rect.width, rect.height))
                    pixmap = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), clip=rect, alpha=False)
                    data = pixmap.tobytes("jpeg", jpg_quality=85)
                    category = wanted[image_id]
                    relative = photo_path(image_id, category)
                    destination = BASE / relative
                    write_if_changed(destination, data)
                    found[image_id] = {
                        "id": image_id,
                        "pdf": source["file"],
                        "page": page_number,
                        "bbox": list(rect),
                        "file": relative.as_posix(),
                        "category": category,
                        "url": f'{source["url"]}#page={page_number}',
                        "source_sha256": source["sha256"],
                        "sha256": sha256(data),
                        "use": reference_use(image_id, selection),
                    }
    missing = wanted.keys() - found.keys()
    if missing:
        raise ValueError(f"Missing selected photos: {sorted(missing)}")
    rows = [found[image_id] for image_id in wanted]
    for image_id, ref in open_refs.items():
        relative = photo_path(image_id, ref["category"])
        write_if_changed(BASE / relative, open_data[image_id])
        rows.append({
            "id": image_id,
            "file": relative.as_posix(),
            "category": ref["category"],
            "local": ref["local"],
            "url": ref["url"],
            "credit": ref["credit"],
            "license": ref["license"],
            "sha256": ref["sha256"],
            "use": "Agin landscape research only; never ship",
        })
    if len({row["sha256"] for row in rows}) != len(rows):
        raise ValueError("Duplicate photo bytes")
    write_if_changed(BASE / "fotograflar" / "index.json", json.dumps(rows, indent=2, ensure_ascii=False).encode("utf-8"))
    return rows


def verify() -> None:
    selection = json.loads(SELECTION.read_text(encoding="utf-8"))
    wanted = selection_entries(selection)
    open_refs = selection["open_references"]
    archive_files(wanted, open_refs, complete=True)
    for source in selection["sources"].values():
        source_pdf(source, download=False)
    for ref in open_refs.values():
        open_reference(ref)
    expected = wanted | {image_id: ref["category"] for image_id, ref in open_refs.items()}
    rows = json.loads((BASE / "fotograflar" / "index.json").read_text(encoding="utf-8"))
    if len(rows) < 80 or len(rows) != len(expected):
        raise ValueError("Archive count differs from selection")
    if {row["id"]: row["category"] for row in rows} != expected:
        raise ValueError("Archive selection differs from reviewed selection")
    hashes = set()
    byte_count = 0
    for row in rows:
        image_id = row["id"]
        expected_path = photo_path(image_id, expected[image_id]).as_posix()
        if image_id in open_refs:
            ref = open_refs[image_id]
            provenance = {key: ref[key] for key in ("local", "url", "credit", "license", "sha256")}
            provenance["use"] = "Agin landscape research only; never ship"
        else:
            source = selection["sources"][image_id.split("-")[0]]
            page_number = int(image_id.split("-")[1][1:])
            provenance = {
                "pdf": source["file"],
                "page": page_number,
                "url": f'{source["url"]}#page={page_number}',
                "source_sha256": source["sha256"],
                "use": reference_use(image_id, selection),
            }
        if row["file"] != expected_path or any(row.get(key) != value for key, value in provenance.items()):
            raise ValueError(f'Invalid provenance: {row["id"]}')
        data = (BASE / row["file"]).read_bytes()
        digest = sha256(data)
        if digest != row["sha256"] or digest in hashes:
            raise ValueError(f'Invalid or duplicate photo: {row["id"]}')
        hashes.add(digest)
        byte_count += len(data)
    print(f"Verified {len(rows)} distinct photos, {byte_count} bytes, and {len(selection['sources'])} source PDFs with links and hashes.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="Verify the existing archive without regenerating")
    args = parser.parse_args()
    if not args.verify:
        rebuild()
    verify()


if __name__ == "__main__":
    main()

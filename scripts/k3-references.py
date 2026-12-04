"""Rebuild the research-only K3 photograph archive from the reviewed selection."""
import argparse
import hashlib
import json
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "uretim" / "referans"
SELECTION = ROOT / "docs" / "k3-foto-secim.json"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def rebuild() -> list[dict]:
    selection = json.loads(SELECTION.read_text(encoding="utf-8"))
    wanted = {
        image_id: category
        for category, ids in selection["groups"].items()
        for image_id in ids
    }
    expected = sum(len(ids) for ids in selection["groups"].values())
    if len(wanted) != expected or expected < 80:
        raise ValueError("Invalid or duplicate research selection")
    found = {}
    for source_id, source in selection["sources"].items():
        with pymupdf.open(BASE / "yayinlar" / source["file"]) as document:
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
                    relative = Path("fotograflar") / category / f"{image_id}.jpg"
                    destination = BASE / relative
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    destination.write_bytes(data)
                    found[image_id] = {
                        "id": image_id,
                        "pdf": source["file"],
                        "page": page_number,
                        "bbox": list(rect),
                        "file": relative.as_posix(),
                        "category": category,
                        "url": f'{source["url"]}#page={page_number}',
                        "sha256": sha256(data),
                        "use": "research reference only; never ship",
                    }
    missing = wanted.keys() - found.keys()
    if missing:
        raise ValueError(f"Missing selected photos: {sorted(missing)}")
    rows = [found[image_id] for image_id in wanted]
    if len({row["sha256"] for row in rows}) != len(rows):
        raise ValueError("Duplicate photo bytes")
    (BASE / "fotograflar" / "index.json").write_text(
        json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return rows


def verify() -> None:
    selection = json.loads(SELECTION.read_text(encoding="utf-8"))
    expected = {
        image_id: category
        for category, ids in selection["groups"].items()
        for image_id in ids
    }
    rows = json.loads((BASE / "fotograflar" / "index.json").read_text(encoding="utf-8"))
    if len(rows) < 80 or len(rows) != len(expected):
        raise ValueError("Archive count differs from selection")
    if {row["id"]: row["category"] for row in rows} != expected:
        raise ValueError("Archive selection differs from reviewed selection")
    hashes = set()
    byte_count = 0
    for row in rows:
        source = selection["sources"][row["id"].split("-")[0]]
        page_number = int(row["id"].split("-")[1][1:])
        expected_path = f'fotograflar/{row["category"]}/{row["id"]}.jpg'
        if (
            row["file"] != expected_path
            or row["pdf"] != source["file"]
            or row["page"] != page_number
            or row["url"] != f'{source["url"]}#page={page_number}'
        ):
            raise ValueError(f'Invalid provenance: {row["id"]}')
        data = (BASE / row["file"]).read_bytes()
        digest = sha256(data)
        if digest != row["sha256"] or digest in hashes:
            raise ValueError(f'Invalid or duplicate photo: {row["id"]}')
        hashes.add(digest)
        byte_count += len(data)
    print(f"Verified {len(rows)} distinct photos, {byte_count} bytes, with page links and hashes.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="Verify the existing archive without regenerating")
    args = parser.parse_args()
    if not args.verify:
        rebuild()
    verify()


if __name__ == "__main__":
    main()

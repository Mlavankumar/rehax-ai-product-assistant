"""Extract and optimize hero product images for all 19 ReHAX products from the catalogue PDF."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import fitz  # PyMuPDF

REPO_ROOT = Path(__file__).resolve().parents[2]
PDF_PATH = REPO_ROOT / "knowledge" / "rehax_product_catalogue.pdf"
KB_PATH = REPO_ROOT / "knowledge" / "rehax_knowledge_base.json"
OUT_DIR = REPO_ROOT / "frontend" / "public" / "products"

MAX_WIDTH = 800
JPEG_QUALITY = 82

# Slug filenames requested under frontend/public/products/
ID_TO_SLUG = {
    "reva": "reva",
    "supa": "supa",
    "zevya": "zevya",
    "robowalker": "robowalker",
    "robomill": "robomill",
    "robomill_kids": "robomill-kids",
    "robokid": "robokid",
    "mova": "mova",
    "stand_ez": "stand-ez",
    "ergo": "ergo",
    "mag_rex_p": "mag-rex-p",
    "mag_rex_t": "mag-rex-t",
    "vhcpx": "vhcpx",
    "leva": "leva",
    "athletix_force": "athletix-force",
    "cryopush": "cryopush",
    "mobee_spine": "mobee-spine",
    "kinetrac_davinci": "kinetrac-davinci",
    "icaros_health": "icaros-health",
}


def pick_hero_xref(doc: fitz.Document, page_numbers: list[int]) -> tuple[int, int]:
    """Select the primary hero product image xref from the product's intro page."""
    intro_page_num = page_numbers[0]
    page = doc[intro_page_num - 1]
    candidates = []
    for info in page.get_image_info(xrefs=True):
        xref = info.get("xref", 0)
        w = info.get("width", 0)
        h = info.get("height", 0)
        if not xref or w < 800 or h < 800:
            continue
        smask = doc.xref_get_key(xref, "SMask")
        has_smask = smask[0] == "xref"
        bbox = info.get("bbox", [0, 0, 0, 0])
        bbox_area = max(0.0, (bbox[2] - bbox[0]) * (bbox[3] - bbox[1]))
        candidates.append((not has_smask, bbox_area, xref))

    if not candidates:
        raise RuntimeError(f"No suitable hero image found on page {intro_page_num}")

    # Prefer opaque full-scene studio hero photos; on tie/overlap take the topmost painted image
    candidates.sort(key=lambda item: (item[0], round(item[1], -3)))
    chosen_xref = candidates[-1][2]
    return intro_page_num, chosen_xref


def save_optimized_jpeg(doc: fitz.Document, xref: int, out_path: Path) -> tuple[int, int, int]:
    """Resize to MAX_WIDTH max width and save as compressed RGB JPEG."""
    raw = doc.extract_image(xref)
    img_doc = fitz.open(stream=raw["image"], filetype=raw["ext"])
    try:
        img_page = img_doc[0]
        w = max(img_page.rect.width, 1.0)
        scale = min(1.0, MAX_WIDTH / w)
        pix = img_page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
        if pix.colorspace and pix.colorspace.n > 3:
            pix = fitz.Pixmap(fitz.csRGB, pix)
        pix.save(str(out_path), jpg_quality=JPEG_QUALITY)
        return pix.width, pix.height, out_path.stat().st_size
    finally:
        img_doc.close()


def main() -> int:
    if not PDF_PATH.exists() or not KB_PATH.exists():
        print("PDF or knowledge base JSON not found.", file=sys.stderr)
        return 1

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(PDF_PATH)
    kb = json.loads(KB_PATH.read_text(encoding="utf-8"))

    print(f"Extracting hero images to: {OUT_DIR}")
    print(f"{'Product':<20} | {'Page':<4} | {'File':<22} | {'Dimensions':<11} | {'Size'}")
    print("-" * 76)

    for prod in kb.get("products", []):
        pid = prod["id"]
        slug = ID_TO_SLUG[pid]
        page_num, xref = pick_hero_xref(doc, prod["source_pages"])
        out_file = OUT_DIR / f"{slug}.jpg"
        w, h, size_bytes = save_optimized_jpeg(doc, xref, out_file)
        print(
            f"{prod['name']:<20} | {page_num:<4} | {out_file.name:<22} | "
            f"{f'{w}x{h}':<11} | {size_bytes / 1024:.1f} KB"
        )

    return 0


if __name__ == "__main__":
    sys.exit(main())

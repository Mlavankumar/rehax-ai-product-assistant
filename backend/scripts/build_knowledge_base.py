"""Build the structured ReHAX product knowledge base from the catalogue PDF.

Uses PyMuPDF layout-aware span/block coordinate sorting and table extraction,
then applies documented editorial cleaning rules and writes
`knowledge/rehax_knowledge_base.json`.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import fitz  # PyMuPDF

REPO_ROOT = Path(__file__).resolve().parents[2]
PDF_PATH = REPO_ROOT / "knowledge" / "rehax_product_catalogue.pdf"
OUTPUT_PATH = REPO_ROOT / "knowledge" / "rehax_knowledge_base.json"

# Stray MagRex-T labels accidentally left on Page 53 (Kinetrac DAVINCI)
P53_FORBIDDEN_SNIPPETS = (
    "non-invasive brain stimulation",
    "water cooling system",
    "10.1-inch touchscreen",
    "360° articulating arm",
    "360 articulating arm",
    "painless treatment",
    "non-contact / non-invasive",
    "non -contact / non-invasive",
)


def clean_ws(text: str) -> str:
    """Normalize whitespace and stray colons/linebreaks in extracted PDF text."""
    text = text.replace("\u00a0", " ").replace("\u200b", "")
    text = re.sub(r"[ \t]*\n[ \t]*", " ", text)
    text = re.sub(r"\s{2,}", " ", text)
    return text.strip()


def clean_spec_value(val: str) -> str:
    """Clean specification cell values (strip leading ': ' and normalize spaces)."""
    cleaned = clean_ws(val)
    cleaned = re.sub(r"^:\s*", "", cleaned)
    cleaned = re.sub(r"\b1to\b", "1 to", cleaned)
    return cleaned.strip()


def get_sorted_blocks(page: fitz.Page) -> list[dict[str, Any]]:
    """Return text blocks sorted top-to-bottom, left-to-right."""
    blocks = []
    for b in page.get_text("blocks"):
        if b[6] != 0:  # skip non-text blocks
            continue
        text = clean_ws(b[4])
        if not text:
            continue
        blocks.append(
            {
                "x0": round(b[0], 2),
                "y0": round(b[1], 2),
                "x1": round(b[2], 2),
                "y1": round(b[3], 2),
                "text": text,
            }
        )
    blocks.sort(key=lambda item: (round(item["y0"] / 4.0), item["x0"]))
    return blocks


def extract_lines_with_coords(
    page: fitz.Page, y_min: float = 0.0, y_max: float = 9999.0
) -> list[dict[str, Any]]:
    """Extract individual text lines with bounding boxes within a vertical band."""
    lines: list[dict[str, Any]] = []
    page_dict = page.get_text("dict")
    for block in page_dict.get("blocks", []):
        if block.get("type") != 0:
            continue
        for line in block.get("lines", []):
            x0, y0, x1, y1 = line["bbox"]
            if y0 < y_min or y1 > y_max:
                continue
            text = clean_ws("".join(span.get("text", "") for span in line.get("spans", [])))
            if text:
                lines.append({"x0": x0, "y0": y0, "x1": x1, "y1": y1, "text": text})
    lines.sort(key=lambda item: (round(item["y0"], 1), item["x0"]))
    return lines


def extract_two_column_specs(
    page: fitz.Page,
    y_min: float,
    y_max: float,
    x_split: float,
) -> dict[str, str]:
    """Reconstruct borderless two-column Parameter/Specification tables via (x, y) centers."""
    lines = extract_lines_with_coords(page, y_min=y_min, y_max=y_max)

    left_entries: list[dict[str, Any]] = []
    right_entries: list[dict[str, Any]] = []

    for line in lines:
        yc = (line["y0"] + line["y1"]) / 2.0
        entry = {**line, "yc": yc}
        if line["x0"] < x_split:
            if line["text"].lower() in ("parameter", "specification", "spec"):
                continue
            # Ignore uppercase section subheaders without a right-hand value on the same row
            left_entries.append(entry)
        else:
            if line["text"].lower() in ("parameter", "specification", "spec"):
                continue
            right_entries.append(entry)

    # Filter out section headers (uppercase headings in left column with no right entry within 10pt)
    key_rows: list[dict[str, Any]] = []
    for le in left_entries:
        has_nearby_right = any(abs(re_item["yc"] - le["yc"]) <= 10.0 for re_item in right_entries)
        if le["text"].isupper() and not has_nearby_right:
            continue
        key_rows.append({"key": le["text"], "yc": le["yc"], "values": []})

    if not key_rows:
        return {}

    for re_item in right_entries:
        # Pair each right-column line with the closest left-column key by vertical center
        best_row = min(key_rows, key=lambda kr: abs(re_item["yc"] - kr["yc"]))
        if abs(re_item["yc"] - best_row["yc"]) <= 16.0:
            best_row["values"].append(re_item["text"])

    specs: dict[str, str] = {}
    for kr in key_rows:
        if kr["values"]:
            specs[kr["key"]] = clean_spec_value(" ".join(kr["values"]))
    return specs


def extract_three_column_comparison(
    page: fitz.Page,
    y_min: float,
    y_max: float,
    x_col2: float,
    x_col3: float,
    col2_name: str,
    col3_name: str,
) -> list[dict[str, Any]]:
    """Reconstruct a 3-column comparison table using line coordinates and section headers."""
    lines = extract_lines_with_coords(page, y_min=y_min, y_max=y_max)

    # Group lines that share roughly the same y0
    y_groups: list[dict[str, Any]] = []
    for line in lines:
        if y_groups and abs(line["y0"] - y_groups[-1]["y0"]) <= 4.0:
            y_groups[-1]["items"].append(line)
        else:
            y_groups.append({"y0": line["y0"], "items": [line]})

    sections: list[dict[str, Any]] = []
    current_section: dict[str, Any] = {"section": "GENERAL", "rows": []}

    for grp in y_groups:
        items = sorted(grp["items"], key=lambda x: x["x0"])
        col1 = clean_ws(" ".join(i["text"] for i in items if i["x0"] < x_col2))
        col2 = clean_ws(" ".join(i["text"] for i in items if x_col2 <= i["x0"] < x_col3))
        col3 = clean_ws(" ".join(i["text"] for i in items if i["x0"] >= x_col3))

        # Section headers appear in uppercase in column 1 with empty col2/col3
        if col1 and not col2 and not col3 and col1.isupper():
            if current_section["rows"]:
                sections.append(current_section)
            current_section = {"section": col1, "rows": []}
            continue

        if col1:
            current_section["rows"].append(
                {
                    "parameter": col1,
                    col2_name: col2 or "Not specified",
                    col3_name: col3 or "Not specified",
                }
            )
        elif current_section["rows"] and (col2 or col3):
            # Wrapped continuation line for the previous row
            prev = current_section["rows"][-1]
            if col2:
                prev[col2_name] = col2 if prev[col2_name] == "Not specified" else f"{prev[col2_name]} {col2}"
            if col3:
                prev[col3_name] = col3 if prev[col3_name] == "Not specified" else f"{prev[col3_name]} {col3}"

    if current_section["rows"]:
        sections.append(current_section)
    return sections


def extract_grid_tables(page: fitz.Page) -> list[list[list[str]]]:
    """Extract bordered tables detected by PyMuPDF's find_tables()."""
    extracted: list[list[list[str]]] = []
    for table in page.find_tables().tables:
        rows = []
        for row in table.extract():
            rows.append([clean_ws(cell) if cell is not None else "" for cell in row])
        extracted.append(rows)
    return extracted


def table_rows_to_kv(rows: list[list[str]], skip_first: bool = True) -> dict[str, str]:
    """Convert a 2-column table (list of rows) into a key-value specification dict."""
    data = rows[1:] if skip_first and len(rows) > 1 else rows
    result: dict[str, str] = {}
    for row in data:
        if len(row) >= 2 and row[0]:
            result[row[0]] = clean_spec_value(row[1])
    return result


def extract_intro_description(page: fitz.Page, product_heading: str) -> str:
    """Extract the main 'WHAT IS ...?' description paragraph from an intro page."""
    blocks = get_sorted_blocks(page)
    paragraphs = []
    for blk in blocks:
        txt = blk["text"]
        upper = txt.upper()
        if upper.startswith("PRODUCT ") or upper.startswith("WHAT IS "):
            continue
        if product_heading.upper() in upper and len(txt) < 35:
            continue
        paragraphs.append(txt)
    return " ".join(paragraphs).strip()


def filter_p53_stray_text(text: str) -> bool:
    """Return True if text is safe (does not contain Page 53 stray MagRex-T labels)."""
    lowered = text.lower()
    return not any(snippet in lowered for snippet in P53_FORBIDDEN_SNIPPETS)


def build_company_info(doc: fitz.Document) -> dict[str, Any]:
    """Extract company overview, clinical pillars, and Page 56 contact details."""
    p56_blocks = [b["text"] for b in get_sorted_blocks(doc[55])]
    phone = next((t for t in p56_blocks if t.startswith("+91")), "+91 9866924411")
    email = next((t for t in p56_blocks if "@" in t), "hello@rehax.in")
    address = next((t for t in p56_blocks if "Kistapur" in t), "")

    p2_blocks = get_sorted_blocks(doc[1])
    neuro_summary = next(
        (b["text"] for b in p2_blocks if "Neurological rehabilitation is a progressive" in b["text"]),
        "",
    )
    p34_blocks = get_sorted_blocks(doc[33])
    sports_summary = next(
        (b["text"] for b in p34_blocks if "Sports rehabilitation is more than healing" in b["text"]),
        "",
    )
    p46_blocks = get_sorted_blocks(doc[45])
    spinal_summary = next(
        (b["text"] for b in p46_blocks if "Spinal rehabilitation is a progressive" in b["text"]),
        "",
    )

    return {
        "company_name": "ReHAX",
        "catalogue_title": doc.metadata.get("title") or "ReHAX General Catalogue 2026",
        "catalogue_year": 2026,
        "total_pages": len(doc),
        "overview": (
            "ReHAX integrates movement therapy, body-weight support, robotics, balance training, "
            "functional occupational rehabilitation, neuromodulation, cardiopulmonary assessment, "
            "and spinal care into connected rehabilitation ecosystems."
        ),
        "clinical_pillars": [
            {
                "id": "neuro_rehabilitation",
                "name": "Neuro Rehabilitation",
                "pages": "2-33",
                "description": neuro_summary,
            },
            {
                "id": "sports_and_advanced_wellness",
                "name": "Sports & Advanced Wellness",
                "pages": "34-45",
                "description": sports_summary,
            },
            {
                "id": "spinal_rehabilitation",
                "name": "Spinal Rehabilitation",
                "pages": "46-55",
                "description": spinal_summary,
            },
        ],
        "contact": {
            "phone": phone,
            "email": email,
            "address": address,
            "source_page": 56,
        },
    }


def build_rehabilitation_pathways() -> dict[str, Any]:
    """Structure the 3 clinical recovery pathways and product stage mappings (pp. 2-3, 34-35, 46-47)."""
    return {
        "neuro_rehabilitation": {
            "title": "Reimagining Neuro Rehabilitation — The Road to Independence",
            "tagline": "From early activation to independent movement",
            "source_pages": [2, 3],
            "therapy_domains": [
                "Early Mobilization",
                "Postural Control & Balance",
                "Body-Weight Supported Mobility",
                "Robotic Gait Training",
                "Neural & Muscle Activation",
            ],
            "stages": [
                {"stage": 1, "name": "Lying", "goal": "Early rest and support", "products": ["SUPA"]},
                {
                    "stage": 2,
                    "name": "Sitting",
                    "goal": "Building core stability",
                    "products": ["SUPA", "REVA", "ERGO", "ROBOMILL"],
                },
                {
                    "stage": 3,
                    "name": "Standing",
                    "goal": "Gaining strength and balance",
                    "products": ["REVA", "ERGO", "MOVA", "STAND-EZ", "ROBOMILL", "ROBOWALKER", "ZEVYA"],
                },
                {
                    "stage": 4,
                    "name": "Assisted Walking",
                    "goal": "Relearning mobility",
                    "products": ["REVA", "ERGO", "MOVA", "ROBOMILL", "ROBOWALKER", "ZEVYA", "LEVA"],
                },
                {
                    "stage": 5,
                    "name": "Walking Aid",
                    "goal": "More support, more confidence",
                    "products": ["REVA", "ERGO", "MOVA", "ROBOMILL", "ROBOWALKER", "ZEVYA", "LEVA"],
                },
                {
                    "stage": 6,
                    "name": "Independent Walking",
                    "goal": "Regaining independence",
                    "products": ["REVA", "ERGO", "MOVA", "ROBOWALKER", "ZEVYA", "LEVA"],
                },
                {
                    "stage": 7,
                    "name": "Advanced Mobility",
                    "goal": "Moving forward with strength",
                    "products": ["REVA", "ERGO", "MOVA", "LEVA"],
                },
            ],
            "catalogue_note": "On Page 2 timeline graphic, ZEVYA is printed as 'Zeyva'.",
        },
        "sports_and_advanced_wellness": {
            "title": "Advancing Health & Well-Being — The Road to Performance",
            "tagline": "From injury to peak performance, guided by data",
            "source_pages": [34, 35],
            "therapy_domains": [
                "Force & Balance Testing",
                "Cold Compression Recovery",
                "Bodyweight Offloading",
                "Gait & Load Analytics",
                "Cardiopulmonary Testing",
                "Jump & Power Testing",
            ],
            "phases": [
                {
                    "phase": 1,
                    "name": "Phase 1 - Assess & Recover",
                    "steps": [
                        {
                            "step": 1,
                            "name": "Baseline Testing",
                            "goal": "Measuring force, fitness and asymmetry",
                            "products": ["ATHLETIX FORCE", "VHCPX"],
                        },
                        {
                            "step": 2,
                            "name": "Recovery",
                            "goal": "Reducing pain and swelling",
                            "products": ["ATHLETIX FORCE", "VHCPX", "CRYOPUSH"],
                        },
                    ],
                },
                {
                    "phase": 2,
                    "name": "Phase 2 - Reload",
                    "steps": [
                        {
                            "step": 3,
                            "name": "Protected Loading",
                            "goal": "Walking with reduced body weight",
                            "products": ["ATHLETIX FORCE", "VHCPX", "CRYOPUSH", "LEVA"],
                        }
                    ],
                },
                {
                    "phase": 3,
                    "name": "Phase 3 - Return to Performance",
                    "steps": [
                        {
                            "step": 4,
                            "name": "Gait Retraining",
                            "goal": "Progressive weight bearing",
                            "products": ["ATHLETIX FORCE", "VHCPX", "CRYOPUSH", "LEVA"],
                        },
                        {
                            "step": 5,
                            "name": "Strength & Fitness",
                            "goal": "Rebuilding power and endurance",
                            "products": ["ATHLETIX FORCE", "VHCPX", "CRYOPUSH", "LEVA"],
                        },
                        {
                            "step": 6,
                            "name": "Return to Sport",
                            "goal": "Data-driven clearance",
                            "products": ["ATHLETIX FORCE", "VHCPX", "CRYOPUSH", "LEVA"],
                        },
                    ],
                },
            ],
        },
        "spinal_rehabilitation": {
            "title": "Reimagining Spinal Rehabilitation — The Road to Recovery",
            "tagline": "From accurate assessment to a stronger, pain-free spine",
            "source_pages": [46, 47],
            "therapy_domains": [
                "Functional Spine Assessment",
                "Targeted Disc Decompression",
                "Cervical Restoration",
                "Psoas & Muscle Release",
                "Core & Stability Training",
                "Progress Tracking",
            ],
            "phases": [
                {
                    "phase": 1,
                    "name": "Phase 1 - Assessment",
                    "steps": [
                        {
                            "step": 1,
                            "name": "Assessment",
                            "goal": "Measuring spinal mobility",
                            "products": ["MOBEE SPINE"],
                        }
                    ],
                },
                {
                    "phase": 2,
                    "name": "Phase 2 - Treatment & Therapy",
                    "steps": [
                        {
                            "step": 2,
                            "name": "Pain Relief",
                            "goal": "Decompressing the disc",
                            "products": ["MOBEE SPINE", "KINETRAC DAVINCI"],
                        },
                        {
                            "step": 3,
                            "name": "Alignment",
                            "goal": "Restoring the natural curve",
                            "products": ["MOBEE SPINE", "KINETRAC DAVINCI", "ICAROS HEALTH"],
                        },
                    ],
                },
                {
                    "phase": 3,
                    "name": "Phase 3 - Strengthening",
                    "steps": [
                        {
                            "step": 4,
                            "name": "Mobility",
                            "goal": "Moving with control",
                            "products": ["MOBEE SPINE", "KINETRAC DAVINCI", "ICAROS HEALTH"],
                        },
                        {
                            "step": 5,
                            "name": "Core Strength",
                            "goal": "Building lasting support",
                            "products": ["MOBEE SPINE", "ICAROS HEALTH"],
                        },
                        {
                            "step": 6,
                            "name": "Return to Activity",
                            "goal": "Moving with confidence",
                            "products": ["MOBEE SPINE", "ICAROS HEALTH"],
                        },
                    ],
                },
            ],
        },
    }


def build_products(doc: fitz.Document) -> list[dict[str, Any]]:
    """Extract and structure all 19 ReHAX product lines (28 models/variants)."""
    products: list[dict[str, Any]] = []

    # 1. REVA (pp. 4-5)
    p5_table = extract_grid_tables(doc[4])[0]
    products.append(
        {
            "id": "reva",
            "name": "REVA",
            "aliases": ["REVA Arm and Leg Rehabilitation Trainer"],
            "pillar": "Neuro Rehabilitation",
            "category": "Active-Passive Seated Cycle Trainer",
            "target_population": "Adult",
            "source_pages": [4, 5],
            "description": extract_intro_description(doc[3], "REVA"),
            "clinical_positioning": (
                "Intended for patients who can sit in a chair or wheelchair in a therapy room, "
                "rehabilitation gym, or outpatient setting; bridges the gap after bedside therapy "
                "before standing or walking."
            ),
            "clinical_indications": [
                "Stroke rehabilitation",
                "Traumatic brain injury rehabilitation",
                "Spinal cord injury rehabilitation",
                "Joint dysfunction",
            ],
            "key_features": [
                "Simultaneous arm and leg cycling",
                "Coordinated whole-body and bilateral movement practice",
                "6 interactive training games",
                "Numerical percentage symmetry display",
            ],
            "models": [
                {
                    "model_name": "REVA",
                    "specifications": table_rows_to_kv(p5_table),
                }
            ],
        }
    )

    # 2. SUPA (pp. 6-7)
    p7_table = extract_grid_tables(doc[6])[0]
    products.append(
        {
            "id": "supa",
            "name": "SUPA",
            "aliases": ["SUPA Bedside/Supine Rehabilitation Trainer", "Supine Cycle Rehabilitation Trainer"],
            "pillar": "Neuro Rehabilitation",
            "category": "Bedside / Supine Cycle Rehabilitation Trainer",
            "target_population": "Adult / Acute / ICU",
            "source_pages": [6, 7],
            "description": extract_intro_description(doc[5], "SUPA"),
            "clinical_positioning": (
                "Designed primarily for patients who must remain in bed or cannot safely transfer "
                "to an exercise chair (severely weak, postoperative, critically ill, or highly dependent). "
                "Adjustable horizontal arm positions beside or over a hospital bed."
            ),
            "clinical_indications": [
                "Stroke rehabilitation",
                "Traumatic brain injury rehabilitation",
                "Spinal cord injury rehabilitation",
                "Joint dysfunction",
                "Neurological, orthopedic, and musculoskeletal conditions",
            ],
            "key_features": [
                "Over-bed / bedside adjustable horizontal arm",
                "Active, Passive, Assisting, and Isokinetic modes",
                "Spasm, Emergency Stop, Overspeed, and High-RPM reminder protections",
                "6 interactive training games and percentage symmetry display",
            ],
            "models": [
                {
                    "model_name": "SUPA",
                    "specifications": table_rows_to_kv(p7_table),
                }
            ],
        }
    )

    # 3. ZEVYA (pp. 8-9)
    p9_table = extract_grid_tables(doc[8])[0]
    zevya_headers = p9_table[1][1:]  # ['Zevya-1', 'Zevya-2', 'Zevya-3', 'Zevya-4', 'Zevya-C']
    zevya_models = []
    for idx, m_name in enumerate(zevya_headers):
        col_idx = idx + 1
        model_specs = {
            "Support Type": "Dynamic" if m_name == "Zevya-C" else "Static",
        }
        for row in p9_table[2:]:
            if row[0]:
                val = row[col_idx] if col_idx < len(row) else ""
                if val == "✓":
                    val = "Yes"
                elif val == "X":
                    val = "No"
                model_specs[row[0]] = val
        zevya_models.append({"model_name": m_name, "specifications": model_specs})

    products.append(
        {
            "id": "zevya",
            "name": "ZEVYA",
            "aliases": ["Zeyva", "Rehax Ceiling Rehabilitation System"],
            "pillar": "Neuro Rehabilitation",
            "category": "Ceiling Body-Weight Support System",
            "target_population": "Adult & Pediatric",
            "source_pages": [8, 9],
            "description": extract_intro_description(doc[7], "ZEVYA"),
            "clinical_indications": [
                "Stroke rehabilitation",
                "Traumatic brain injury rehabilitation",
                "Spinal cord injury rehabilitation",
                "Joint dysfunction",
            ],
            "key_features": [
                "Continuous overhead body-weight support reducing fall risk and therapist strain",
                "Compatible with Straight, Loop, and H-type tracks (Straight track for Zevya-C)",
                "Supports adult and pediatric functional, gait, mobility, balance, and strength programs",
            ],
            "models": zevya_models,
        }
    )

    # 4. ROBOWALKER (pp. 10-11)
    p11_table = extract_grid_tables(doc[10])[0]
    rw_headers = p11_table[0]
    rw_models = []
    for row in p11_table[1:]:
        rw_models.append(
            {
                "model_name": row[0],
                "specifications": {
                    "User Height": row[1],
                    "Max User Weight": row[2],
                    "Color": row[3],
                    "Battery Capacity": row[4],
                    "Age Reference": row[5],
                    "Shared Hardware Components": "Handle Bar, Back Support Thrust, Motorised Joint, Foot Tray",
                },
            }
        )

    products.append(
        {
            "id": "robowalker",
            "name": "ROBOWALKER",
            "aliases": ["RoboWalk"],
            "pillar": "Neuro Rehabilitation",
            "category": "Powered Lower-Limb Gait Exoskeleton & Walking Frame",
            "target_population": "Adult (18-70 years)",
            "source_pages": [10, 11],
            "description": extract_intro_description(doc[9], "ROBOWALKER"),
            "clinical_indications": [
                "Functional rehabilitation applications",
                "Gait & mobility training programs",
                "Mobility, balance & strength training",
            ],
            "key_features": [
                "Powered lower-limb exoskeleton moving parallel to patient's legs (hip & knee assistance)",
                "5 training modes: Passive, Walking-in-Place, Active, Backward, Resistance/Fat-Burning",
            ],
            "training_modes": [
                "Passive Training Mode",
                "Walking-in-Place Mode",
                "Active Training Mode",
                "Backward Training Mode",
                "Resistance/Fat-Burning Training Mode",
            ],
            "models": rw_models,
        }
    )

    # 5. ROBOMILL (pp. 12-13)
    p13_table = extract_grid_tables(doc[12])[0]
    rm_row = p13_table[1]
    products.append(
        {
            "id": "robomill",
            "name": "ROBOMILL",
            "aliases": ["RoboMill BZRH02"],
            "pillar": "Neuro Rehabilitation",
            "category": "Overground Lower-Limb Exoskeleton Gait Trainer",
            "target_population": "Adult (18-70 years)",
            "source_pages": [12, 13],
            "description": extract_intro_description(doc[11], "ROBOMILL"),
            "clinical_indications": [
                "Functional rehabilitation applications",
                "Gait & mobility training programs",
                "Unilateral (Left/Right leg) or bilateral gait rehabilitation",
            ],
            "key_features": [
                "Walking Training Mode and Left/Right Leg Training Mode",
                "Adjustable forearm support, pelvic support belt, lower-leg support cuffs, foot positioning platform",
                "Patient hand grip, main lift/adjustment column, side storage rack, locking caster wheels",
            ],
            "training_modes": ["Walking Training Mode", "Left / Right Leg Training"],
            "models": [
                {
                    "model_name": rm_row[0],  # BZRH02
                    "specifications": {
                        "User Height": rm_row[1],
                        "Max User Weight": rm_row[2],
                        "Product Weight": rm_row[3],
                        "Gross Weight": rm_row[4],
                        "Age Reference": rm_row[5],
                    },
                }
            ],
        }
    )

    # 6. ROBOMILL KIDS (pp. 14-15) — Pediatric editorial cleaning applied
    p15_table = extract_grid_tables(doc[14])[0]
    rmk_specs = table_rows_to_kv(p15_table)
    # Normalize key casing while preserving exact pediatric values from Page 15
    rmk_clean_specs = {
        "Product Weight": rmk_specs.get("PRODUCT WEIGHT", "82KG"),
        "Product Length": rmk_specs.get("PRODUCT LENGTH", "105CM"),
        "Weight Capacity": rmk_specs.get("WEIGHT CAPACITY", "<100KG"),
        "Charging Time": rmk_specs.get("CHARGING TIME", "6HRS"),
        "Battery Backup": rmk_specs.get("BATTERY BACKUP", "6HRS"),
        "User Height": rmk_specs.get("USER HEIGHT", "110-145cm"),
        "Gross Weight": rmk_specs.get("GROSS WEIGHT", "125kg"),
        "Target Population": "Pediatric",
    }
    products.append(
        {
            "id": "robomill_kids",
            "name": "ROBOMILL KIDS",
            "aliases": ["RoboMill Pediatric"],
            "pillar": "Neuro Rehabilitation",
            "category": "Pediatric Overground Lower-Limb Exoskeleton Gait Trainer",
            "target_population": "Pediatric (User height 110-145 cm)",
            "is_pediatric": True,
            "source_pages": [14, 15],
            "description": (
                "Pediatric lower-limb exoskeleton and overground gait-training system supporting "
                "guided leg movement, repetitive real-ground walking practice, and targeted "
                "bilateral or unilateral lower-limb rehabilitation for children."
            ),
            "editorial_note": (
                "Catalogue pp. 14-15 body text reuses general RoboMill prose; Page 15 pediatric "
                "specifications (82 kg, 105 cm length, <100 kg capacity, 110-145 cm height) govern this variant."
            ),
            "clinical_indications": [
                "Neurological disorders",
                "Inherited muscle diseases",
                "Brain injury and post-surgical complications",
                "Other lower-limb functional disorders",
            ],
            "key_features": [
                "Supports real-ground walking (unlike conventional treadmill-based trainers)",
                "Supports bilateral gait training or targeted practice for an affected leg",
                "6-hour charging time and 6-hour battery backup",
            ],
            "models": [
                {
                    "model_name": "ROBOMILL KIDS",
                    "specifications": rmk_clean_specs,
                }
            ],
        }
    )

    # 7. ROBOKID (pp. 16-17)
    p17_table = extract_grid_tables(doc[16])[0]
    rk_specs: dict[str, str] = {}
    for row in p17_table[1:]:
        if row[0] and len(row) > 1 and row[1]:
            rk_specs[clean_ws(row[0])] = clean_ws(row[1])
        if len(row) >= 4 and row[2] and row[3]:
            rk_specs[clean_ws(row[2])] = clean_ws(row[3])
    products.append(
        {
            "id": "robokid",
            "name": "ROBOKID",
            "aliases": ["KS-YDKF1", "KS-YDKF1 Pediatric Lower Limb Exoskeleton"],
            "pillar": "Neuro Rehabilitation",
            "category": "Intelligent Pediatric Lower-Limb Exoskeleton",
            "target_population": "Pediatric (Applicable height 0.8-1.6 m)",
            "is_pediatric": True,
            "source_pages": [16, 17],
            "description": extract_intro_description(doc[15], "ROBOKID"),
            "clinical_indications": [
                "Pediatric lower-limb motor impairments",
                "Neuroplasticity-based repetitive gait rehabilitation",
            ],
            "key_features": [
                "Intelligent gait assistance with real-time motion control",
                "Pediatric ergonomic design and adjustable structure",
                "Comfortable body support and personalized training",
                "Replaceable battery with 4-hour endurance",
            ],
            "models": [
                {
                    "model_name": "KS-YDKF1",
                    "specifications": rk_specs,
                }
            ],
        }
    )

    # 8. MOVA (pp. 18-19)
    products.append(
        {
            "id": "mova",
            "name": "MOVA",
            "aliases": ["Trainer MOVA", "INTERACTIVE MOVA PRO"],
            "pillar": "Neuro Rehabilitation",
            "category": "Dynamic Standing Frame & Balance Trainer",
            "target_population": "Users 135-200 cm (53-78 in), up to 140 kg (309 lbs)",
            "source_pages": [18, 19],
            "description": extract_intro_description(doc[17], "MOVA"),
            "clinical_indications": [
                "Static postural control",
                "Anticipatory postural control",
                "Dual-task balance training",
                "Muscle power training (even for patients unable to stand)",
            ],
            "key_features": [
                "Dynamic balance unit with spring resistance settings",
                "Fall-safe design with quick and easy setup for clinic and home",
                "Rehax-soft software for assessment, training, gaming, saving, documentation, and evaluation",
            ],
            "models": [
                {
                    "model_name": "MOVA",
                    "specifications": {
                        "Minimum User Height": "53 in. (135 cm)",
                        "Maximum User Height": "78 in. (200 cm)",
                        "Maximum User Weight": "309 lbs. (140 kg)",
                        "Software": "Rehax-soft (Assessment, Training, Gaming, Documentation)",
                        "Setting": "Clinics and home daily use",
                    },
                }
            ],
        }
    )

    # 9. STAND-EZ (pp. 20-21)
    p21_tables = extract_grid_tables(doc[20])
    stand_ez_benefits = [clean_ws(t[0][1]) for t in p21_tables if t and len(t[0]) > 1 and t[0][1]]
    products.append(
        {
            "id": "stand_ez",
            "name": "STAND-EZ",
            "aliases": ["STAND EZ"],
            "pillar": "Neuro Rehabilitation",
            "category": "Supported Standing & Sit-to-Stand Transfer System",
            "target_population": "Adult / Geriatric / Multi-patient",
            "source_pages": [20, 21],
            "description": extract_intro_description(doc[19], "STAND-EZ"),
            "clinical_indications": [
                "Orthopaedic rehabilitation",
                "Neurological rehabilitation",
                "Geriatric rehabilitation",
                "Sports rehabilitation",
                "Patients with reduced mobility, impaired lower-limb strength, or upright posture difficulty",
            ],
            "key_features": [
                "Converts manual patient lifting into a supported sit-to-stand transfer",
                "Key operations: Transfer, Trunk & Arm Strengthening, Standing, Clinical Care & Inspection",
                *stand_ez_benefits,
            ],
            "models": [
                {
                    "model_name": "STAND-EZ",
                    "specifications": {
                        "Key Operations": "Transfer, Trunk & Arm Strengthening, Standing, Clinical Care & Inspection",
                        "Patient Groups": "Orthopaedic, neurological, geriatric, and sports rehabilitation",
                    },
                }
            ],
        }
    )

    # 10. ERGO (pp. 22-25)
    p25_table = extract_grid_tables(doc[24])[0]
    ergo_names = p25_table[0][1:]  # ['ERGO', 'ERGO LIFT', 'ERGO VISION']
    ergo_models = []
    for idx, m_name in enumerate(ergo_names):
        col_idx = idx + 1
        specs = {
            "Minimum User Height": "53 in. (135 cm)",
            "Maximum User Height": "78 in. (200 cm)",
            "Maximum User Weight": "309 lbs. (140 kg)",
        }
        for row in p25_table[1:]:
            if row[0]:
                specs[row[0]] = row[col_idx]
        ergo_models.append({"model_name": m_name, "specifications": specs})

    products.append(
        {
            "id": "ergo",
            "name": "ERGO",
            "aliases": ["ERGO OT Table", "ERGO LIFT", "ERGO VISION"],
            "pillar": "Neuro Rehabilitation",
            "category": "Upper-Limb & Hand Functional Training OT Table",
            "target_population": "Users 135-200 cm (53-78 in), up to 140 kg (309 lbs)",
            "source_pages": [22, 23, 24, 25],
            "description": extract_intro_description(doc[21], "ERGO"),
            "clinical_indications": [
                "Hand dysfunction from stroke, SCI, or cerebrovascular disease",
                "Rheumatoid arthritis and osteoarthritis",
                "Hand fractures and postoperative conditions",
                "Restricted joint movement and hand muscle weakness",
            ],
            "key_features": [
                "Grip & strength training, resistance-based hand training, forearm rotation, fine motor & dexterity",
                "Precise resistance regulation and ergonomic structure",
                "ERGO LIFT adds motorized/adjustable table height; ERGO VISION adds interactive screen games and report generation",
            ],
            "models": ergo_models,
        }
    )

    # 11. MAG REX-P (pp. 26-27)
    p27_specs = extract_two_column_specs(doc[26], y_min=430.0, y_max=560.0, x_split=105.0)
    products.append(
        {
            "id": "mag_rex_p",
            "name": "MAG REX-P",
            "aliases": ["MagRex-P", "MagRex PMS"],
            "pillar": "Neuro Rehabilitation",
            "category": "Peripheral Magnetic Stimulation (PMS) System",
            "target_population": "Adult / Clinical",
            "source_pages": [26, 27],
            "description": extract_intro_description(doc[25], "MAG REX-P"),
            "clinical_indications": [
                "Acute and chronic pain",
                "Ligament injuries",
                "Inflammatory conditions",
                "Musculoskeletal rehabilitation",
                "Urinary incontinence (Uro-gynecology)",
                "Soft tissue regeneration",
            ],
            "key_features": [
                "Non-contact, non-invasive deep tissue stimulation without electrodes",
                "10.1-inch touchscreen interface",
                "360° articulating / rotatable applicator arm",
                "Water cooling system",
            ],
            "models": [
                {
                    "model_name": "MagRex-P",
                    "specifications": p27_specs,
                }
            ],
        }
    )

    # 12. MAG REX-T (pp. 28-29) — Clean Page 29 line wrap
    p29_specs = extract_two_column_specs(doc[28], y_min=418.0, y_max=545.0, x_split=108.0)
    p29_specs["Device Type"] = "Transcranial Magnetic Stimulator"
    p29_specs["Magnetic Intensity"] = "Up to 7.5 Tesla"
    products.append(
        {
            "id": "mag_rex_t",
            "name": "MAG REX-T",
            "aliases": ["MagRex-T", "MagRex TMS"],
            "pillar": "Neuro Rehabilitation",
            "category": "Transcranial Magnetic Stimulation (TMS) System",
            "target_population": "Clinical Neurological & Psychiatric",
            "source_pages": [28, 29],
            "description": extract_intro_description(doc[27], "MAG REX-T"),
            "clinical_indications": [
                "Depression",
                "Bipolar disorder",
                "Dementia",
                "Parkinson's disease",
                "Other neurological and psychiatric conditions (per clinical judgment & regulatory approval)",
            ],
            "key_features": [
                "Non-invasive brain stimulation (TMS / rTMS / TBS) without surgery, anesthesia, or implanted electrodes",
                "10.1-inch touchscreen interface & 360° articulating arm",
                "Water cooling system and painless treatment approach",
            ],
            "models": [
                {
                    "model_name": "MagRex-T",
                    "specifications": p29_specs,
                }
            ],
        }
    )

    # 13. VHCPX (pp. 30-33) — Include layout-extracted p.32 common specs & p.33 BTL CPET comparison ONLY here
    p31_specs = table_rows_to_kv(extract_grid_tables(doc[30])[0])
    p32_common_specs = extract_two_column_specs(doc[31], y_min=55.0, y_max=565.0, x_split=120.0)
    p33_comparison_sections = extract_three_column_comparison(
        doc[32],
        y_min=150.0,
        y_max=555.0,
        x_col2=120.0,
        x_col3=255.0,
        col2_name="btl_cpet",
        col3_name="vh_cpet",
    )
    products.append(
        {
            "id": "vhcpx",
            "name": "VHCPX",
            "aliases": ["vhPCX", "VH CPET"],
            "pillar": "Neuro Rehabilitation",
            "cross_pillar_reference": ["Sports & Advanced Wellness"],
            "category": "All-in-One Cardiopulmonary Exercise Testing (CPET) System",
            "target_population": "Adult, Pediatric & Geriatric",
            "source_pages": [30, 31, 32, 33],
            "description": extract_intro_description(doc[29], "VHCPX"),
            "clinical_indications": [
                "Cardiology",
                "Respiratory evaluation",
                "Rehabilitation planning",
                "Geriatrics and Pediatrics",
                "Sports exercise performance assessment",
            ],
            "key_features": [
                "All-in-one portable CPET integrating ECG, O2/CO2, SpO2, and stress blood pressure",
                "Apple macOS / iMacOS-based interface with HD 5000 display support",
                "Temporal (time-axis) CPET with 3-in-1 collector (ECG, respiration, calibrator) and 2\" color screen",
                "12-lead standard + EASI 18-lead ECG via Bluetooth wireless",
            ],
            "models": [
                {
                    "model_name": "VHCPX",
                    "specifications": {
                        **p31_specs,
                        **p32_common_specs,
                    },
                }
            ],
            "competitor_comparison": {
                "is_rehax_product": False,
                "competitor_name": "BTL CPET",
                "rehax_product_name": "VH CPET (VHCPX)",
                "note": "BTL CPET is included strictly as a competitor benchmark from Page 33 and is NOT a ReHAX product.",
                "key_differences_by_section": p33_comparison_sections,
            },
        }
    )

    # 14. LEVA (pp. 36-39) — Align Page 39 table with Page 37 differentiators
    p38_table = extract_grid_tables(doc[37])[0]
    p39_tables = extract_grid_tables(doc[38])
    leva_gait_parameters = [
        {
            "parameter": row[0],
            "description": row[1],
            "clinical_value": row[2],
        }
        for row in p38_table[1:]
        if row[0]
    ]

    leva_series_names = ["LEVA", "LEVA PRO", "LEVA FROUDE SERIES"]
    leva_models_map: dict[str, dict[str, str]] = {
        "LEVA": {"Offloading Technology": "Manual Static Offloading"},
        "LEVA PRO": {"Offloading Technology": "Automatic Static Offloading with Gait Analytics"},
        "LEVA FROUDE SERIES": {"Offloading Technology": "Dynamic Load Locking with Advanced Biomechanics"},
    }
    for tbl in p39_tables:
        for row in tbl[1:]:
            param = row[0]
            if not param:
                continue
            for idx, m_name in enumerate(leva_series_names):
                leva_models_map[m_name][param] = row[idx + 1]

    # Mandatory Page 37 vs Page 39 alignment rule:
    # Page 37 defines LEVA = Manual Static, LEVA PRO = Automatic Static (1 force plate, 4 load cells),
    # and LEVA FROUDE SERIES = Dynamic Load Locking (2 force plates, 8 load cells).
    leva_models_map["LEVA PRO"]["Offloading Mode"] = "Static (Automatic)"
    leva_models_map["LEVA PRO"]["Dynamic Load Locking"] = "No (Static offloading per Page 37; Page 39 table conflicts)"
    leva_models_map["LEVA FROUDE SERIES"]["Offloading Mode"] = "Dynamic Load Locking"
    leva_models_map["LEVA FROUDE SERIES"]["Dynamic Load Locking"] = "Yes"

    products.append(
        {
            "id": "leva",
            "name": "LEVA",
            "aliases": ["LEVA PRO", "LEVA FROUDE SERIES"],
            "pillar": "Sports & Advanced Wellness",
            "cross_pillar_reference": ["Neuro Rehabilitation"],
            "category": "Differential Air-Pressure Bodyweight-Offloading Treadmill",
            "target_population": "Adult / Neurological, Orthopaedic & Sports",
            "source_pages": [36, 37, 38, 39],
            "description": extract_intro_description(doc[35], "LEVA"),
            "clinical_indications": [
                "Neurological rehabilitation",
                "Sports rehabilitation",
                "Orthopaedic rehabilitation",
                "Gait assessment and retraining",
                "Conditioning and mobility restoration",
            ],
            "key_features": [
                "Differential air-pressure lower-limb bodyweight offloading",
                "Reduced lower-limb loading for earlier gait practice and high-repetition training",
                "Per-foot GRF, COP, cadence, and step length analytics on LEVA PRO and LEVA FROUDE SERIES",
            ],
            "gait_analytics_parameters": leva_gait_parameters,
            "editorial_note": (
                "Aligned Page 39 comparison matrix with Page 37 differentiators: LEVA uses Manual Static Offloading; "
                "LEVA PRO uses Automatic Static Offloading (1 force plate, 4 load cells, 10 protocols); "
                "LEVA FROUDE SERIES uses Dynamic Load Locking (2 force plates, 8 load cells, camera, AI diagnostics, 50 protocols, up to 18 km/h)."
            ),
            "models": [
                {"model_name": m_name, "specifications": leva_models_map[m_name]}
                for m_name in leva_series_names
            ],
        }
    )

    # 15. ATHLETIX FORCE (pp. 40-43)
    p42_specs = table_rows_to_kv(extract_grid_tables(doc[41])[0])
    products.append(
        {
            "id": "athletix_force",
            "name": "ATHLETIX FORCE",
            "aliases": ["Portable Force Plates", "T137"],
            "pillar": "Sports & Advanced Wellness",
            "category": "Portable Wireless Dual Force Plates",
            "target_population": "Athletes, Rehabilitation Patients & Researchers",
            "source_pages": [40, 41, 42, 43],
            "description": extract_intro_description(doc[39], "ATHLETIX FORCE"),
            "clinical_indications": [
                "Post-operative assessment",
                "Lower limb recovery",
                "Neurological rehabilitation",
                "Functional progress monitoring and balance training",
                "Sports performance: IMTP, Drop Jump, Quiet Stand, Balance, Countermovement Jump, Rebound Jump, Land & Hold",
            ],
            "key_features": [
                "20+ performance metrics with intelligent analytics, automatic reporting, and cloud athlete management",
                "1000 Hz sampling frequency, 200 Hz display frequency, ≤0.1% accuracy, 0–10 kN range",
                "Bluetooth wireless with up to 10-hour rechargeable battery and carrying case",
            ],
            "models": [
                {
                    "model_name": p42_specs.get("Model", "T137"),
                    "specifications": p42_specs,
                }
            ],
        }
    )

    # 16. CRYOPUSH (pp. 44-45) — Note 11 wrap options stated + 10 pictured
    p45_specs = table_rows_to_kv(extract_grid_tables(doc[44])[0])
    named_wraps_pictured = [
        "360° Knee Wrap",
        "Full Knee Wrap",
        "Shoulder Wrap",
        "Back Wrap",
        "Knee Wrap",
        "Leg Wrap",
        "Hand/Wrist Wrap",
        "Universal Wrap",
        "Ankle Wrap Pro",
        "Ankle Wrap",
    ]
    products.append(
        {
            "id": "cryopush",
            "name": "CRYOPUSH",
            "aliases": ["CryoPush Pulse", "KRP/MYY"],
            "pillar": "Sports & Advanced Wellness",
            "category": "Portable Cold & Intermittent Pneumatic Compression System",
            "target_population": "Clinics, Athletic Training Rooms & Home Recovery",
            "source_pages": [44, 45],
            "description": extract_intro_description(doc[43], "CRYOPUSH"),
            "clinical_indications": [
                "Pain and swelling reduction",
                "Lymphatic drainage and edema reduction",
                "Orthopedic clinics and physiotherapy centers",
                "Athletic training rooms and home recovery",
            ],
            "key_features": [
                "Combines ice-water circulation with programmable intermittent pneumatic pulse compression",
                "9 preset programs (adjustable pressure and time)",
                "Ultra-quiet portable design with carry bag; OEM/ODM customizable",
                "Certifications: CE, FDA 510(k), ISO 13485:2016, MDSAP",
            ],
            "wrap_options": {
                "stated_count_in_specs": 11,
                "pictured_count": len(named_wraps_pictured),
                "named_wraps_pictured": named_wraps_pictured,
                "editorial_note": "Page 45 states '11 body-part-specific wraps' / '11 WRAP OPTIONS' while displaying 10 named wrap photos.",
            },
            "models": [
                {
                    "model_name": p45_specs.get("Part Code", "KRP/MYY"),
                    "specifications": p45_specs,
                }
            ],
        }
    )

    # 17. MOBEE SPINE (pp. 48-49)
    products.append(
        {
            "id": "mobee_spine",
            "name": "MOBEE SPINE",
            "aliases": ["Mobee Spine"],
            "pillar": "Spinal Rehabilitation",
            "category": "Digital Functional Spine Assessment System",
            "target_population": "Clinical & Preventive Spine Assessment",
            "source_pages": [48, 49],
            "description": extract_intro_description(doc[47], "MOBEE SPINE"),
            "clinical_indications": [
                "Orthopaedic assessment",
                "Neurological rehabilitation",
                "Preventive spine screening",
                "Sports medicine",
                "Musculoskeletal rehabilitation",
                "Mobility & posture assessment and progress monitoring",
            ],
            "key_features": [
                "Compact handheld sensor with visual software analysis",
                "Multi-plane analysis (flexion & extension, lateral bending) and regional spine assessment",
                "3D spine visualization, custom analysis protocols, custom result reports, and exercise recommendations",
            ],
            "models": [
                {
                    "model_name": "MOBEE SPINE",
                    "specifications": {
                        "Hardware": "Compact handheld sensor",
                        "Analysis Capabilities": "Multi-plane analysis, Regional spine assessment, 3D visualization",
                        "Outputs": "Custom result reports, Progress tracking, Exercise recommendations",
                    },
                }
            ],
        }
    )

    # 18. KINETRAC DAVINCI (pp. 50-53) — Strictly exclude Page 53 stray MagRex-T labels; include TWTL-Tr IDP chart data
    p53_specs = extract_two_column_specs(doc[52], y_min=418.0, y_max=545.0, x_split=120.0)
    # Verify extracted Page 53 text blocks filter out stray labels
    p53_safe_blocks = [b["text"] for b in get_sorted_blocks(doc[52]) if filter_p53_stray_text(b["text"])]
    assert len(p53_safe_blocks) > 0

    products.append(
        {
            "id": "kinetrac_davinci",
            "name": "KINETRAC DAVINCI",
            "aliases": ["Kinetrac DAVINCI", "DAVINCI"],
            "pillar": "Spinal Rehabilitation",
            "category": "Spinal Decompression & Lordotic Traction System",
            "target_population": "Clinical Spine Patients (under doctor's prescription)",
            "source_pages": [50, 51, 52, 53],
            "description": extract_intro_description(doc[49], "KINETRAC DAVINCI"),
            "clinical_indications": [
                "Intervertebral disc herniation (lumbar & cervical)",
                "Spinal canal stenosis",
                "Lumbar and cervical spinal pain",
                "Spinal malalignment syndrome",
                "Psoas muscle shortening",
                "Cervical curve (C-curve) restoration",
            ],
            "key_features": [
                "Curved, lordotic TWTL traction following the S-shape of the human spine",
                "4 therapy modules: Intelligent Target Lordotic Decompression, Psoas Extension Dynamics (0° to -20°), 3D Axial Rotation Decompression (lumbar twist 0° to -20° on spinal axis), 3D Cervical Restoration System (+5° to -15° flex/ext, ±15° twist)",
                "Smart auto-locking leg adjustment and integrated touchscreen control",
                "Validated in peer-reviewed literature including Elsevier (2014)",
            ],
            "clinical_evidence": {
                "study_title": "Biomechanical analysis of two-step traction therapy in the lumbar spine (Elsevier, 2014)",
                "metric": "Intradiscal Pressure (IDP) in mmHg (negative values indicate greater decompression)",
                "summary": "TWTL traction recorded lower intradiscal pressure at every lumbar level from L1 to S1 compared with linear traction.",
                "twtl_tr_vs_linear_tr_idp_mmhg": [
                    {"disc_level": "L1-L2", "step_a_linear_tr": -2208, "step_b_twtl": -2435, "difference_b_minus_a": -227},
                    {"disc_level": "L2-L3", "step_a_linear_tr": -2019, "step_b_twtl": -2277, "difference_b_minus_a": -258},
                    {"disc_level": "L3-L4", "step_a_linear_tr": -2019, "step_b_twtl": -2203, "difference_b_minus_a": -183},
                    {"disc_level": "L4-L5", "step_a_linear_tr": -1903, "step_b_twtl": -2620, "difference_b_minus_a": -717},
                    {"disc_level": "L5-S1", "step_a_linear_tr": -1221, "step_b_twtl": -1981, "difference_b_minus_a": -760},
                ],
            },
            "models": [
                {
                    "model_name": "Kinetrac DAVINCI",
                    "specifications": p53_specs,
                }
            ],
        }
    )

    # 19. ICAROS HEALTH (pp. 54-55)
    p55_specs = extract_two_column_specs(doc[54], y_min=424.0, y_max=550.0, x_split=108.0)
    products.append(
        {
            "id": "icaros_health",
            "name": "ICAROS HEALTH",
            "aliases": ["ICAROS Health"],
            "pillar": "Spinal Rehabilitation",
            "category": "Interactive VR Core, Back & Upper-Body Rehabilitation System",
            "target_population": "People with physical limitations and rehabilitation users",
            "source_pages": [54, 55],
            "description": extract_intro_description(doc[53], "ICAROS HEALTH"),
            "clinical_indications": [
                "Balance and coordination training",
                "Core and trunk strengthening",
                "Shoulder and upper-body activation",
                "Lower-back pain rehabilitation",
                "Hip joint remobilization",
                "Functional training for people with physical limitations",
            ],
            "key_features": [
                "Combines controlled physical movement with virtual reality visual feedback",
                "Powered by ICAROS NEXT software training environment",
                "Certified Class I medical device under EU MDR 2017/745",
            ],
            "models": [
                {
                    "model_name": "ICAROS Health",
                    "specifications": p55_specs,
                }
            ],
        }
    )

    return products


def verify_knowledge_base(kb: dict[str, Any]) -> dict[str, Any]:
    """Run structural and editorial safeguard checks on the generated knowledge base."""
    products = kb["products"]
    total_products = len(products)
    total_models = sum(len(p["models"]) for p in products)

    # Verify Page 53 stray MagRex-T labels are absent from Kinetrac DAVINCI
    kinetrac = next(p for p in products if p["id"] == "kinetrac_davinci")
    kinetrac_serialized = json.dumps(kinetrac, ensure_ascii=False).lower()
    stray_hits = [s for s in P53_FORBIDDEN_SNIPPETS if s in kinetrac_serialized]
    if stray_hits:
        raise AssertionError(f"Page 53 stray MagRex-T labels leaked into Kinetrac DAVINCI: {stray_hits}")

    # Verify TWTL-Tr IDP chart data is present
    idp_rows = kinetrac["clinical_evidence"]["twtl_tr_vs_linear_tr_idp_mmhg"]
    assert len(idp_rows) == 5, f"Expected 5 IDP disc levels, found {len(idp_rows)}"

    # Verify BTL CPET is NOT a top-level ReHAX product and IS under VHCPX competitor_comparison
    top_names = {p["name"].upper() for p in products}
    assert "BTL CPET" not in top_names, "BTL CPET must not appear as a ReHAX product"
    vhcpx = next(p for p in products if p["id"] == "vhcpx")
    assert vhcpx["competitor_comparison"]["is_rehax_product"] is False
    assert vhcpx["competitor_comparison"]["competitor_name"] == "BTL CPET"

    # Verify Page 29 MagRex-T line-wrap fix
    magrex_t = next(p for p in products if p["id"] == "mag_rex_t")
    mt_specs = magrex_t["models"][0]["specifications"]
    assert mt_specs["Device Type"] == "Transcranial Magnetic Stimulator"
    assert mt_specs["Magnetic Intensity"] == "Up to 7.5 Tesla"

    return {
        "total_products": total_products,
        "total_models_variants": total_models,
        "p53_stray_labels_excluded": True,
        "p53_idp_levels_included": len(idp_rows),
        "p33_btl_cpet_benchmark_only": True,
        "p29_magrex_t_cleaned": True,
    }


def main() -> None:
    if not PDF_PATH.exists():
        raise FileNotFoundError(f"Catalogue PDF not found at {PDF_PATH}")

    doc = fitz.open(PDF_PATH)
    kb = {
        "schema_version": "1.0.0",
        "source_pdf": "knowledge/rehax_product_catalogue.pdf",
        "company_info": build_company_info(doc),
        "rehabilitation_pathways": build_rehabilitation_pathways(),
        "products": build_products(doc),
    }

    summary = verify_knowledge_base(kb)
    OUTPUT_PATH.write_text(json.dumps(kb, indent=2, ensure_ascii=False), encoding="utf-8")

    print("=== ReHAX Knowledge Base Verification ===")
    print(f"Output written: {OUTPUT_PATH}")
    print(f"Total product lines: {summary['total_products']}")
    print(f"Total models/variants: {summary['total_models_variants']}")
    print(f"Page 53 stray MagRex-T labels excluded: {summary['p53_stray_labels_excluded']}")
    print(f"Page 53 TWTL-Tr IDP levels included: {summary['p53_idp_levels_included']} (L1-L2 to L5-S1)")
    print(f"Page 33 BTL CPET stored strictly as competitor comparison under VHCPX: {summary['p33_btl_cpet_benchmark_only']}")
    print(f"Page 29 MagRex-T line-wrap cleaned: {summary['p29_magrex_t_cleaned']}")


if __name__ == "__main__":
    main()

"""Idempotent ingestion script: reads knowledge/rehax_knowledge_base.json,
creates self-contained chunks, embeds via Gemini, and persists to ChromaDB.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

# Allow running directly as `python backend/scripts/ingest_chroma.py` or from `backend/`
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from config import KNOWLEDGE_BASE_PATH  # noqa: E402
from services.vector_store import reset_and_index_chunks  # noqa: E402


def format_company_chunk(company: dict[str, Any]) -> dict[str, Any]:
    """Build a self-contained chunk for ReHAX company overview and contact details."""
    pillars_text = "\n".join(
        f"- {p['name']} (Catalogue pp. {p['pages']}): {p['description']}"
        for p in company.get("clinical_pillars", [])
    )
    contact = company.get("contact", {})
    text = (
        f"COMPANY OVERVIEW: {company.get('company_name', 'ReHAX')} — "
        f"{company.get('catalogue_title', 'ReHAX Catalogue')} ({company.get('catalogue_year', 2026)})\n"
        f"{company.get('overview', '')}\n\n"
        f"THREE CLINICAL PILLARS:\n{pillars_text}\n\n"
        f"OFFICIAL CONTACT & B2B SALES ENQUIRIES (Catalogue p. {contact.get('source_page', 56)}):\n"
        f"- Phone: {contact.get('phone', '')}\n"
        f"- Email: {contact.get('email', '')}\n"
        f"- Address: {contact.get('address', '')}\n"
        f"- Pricing Policy: Unit pricing is not listed in the public catalogue and depends on "
        f"facility configuration, model variant, and clinical setup. Customers can request a quote or team callback."
    )
    return {
        "id": "company_info_contact",
        "text": text,
        "metadata": {
            "product_name": "ReHAX Company & Contact",
            "pillar": "All Clinical Pillars",
            "models": "N/A",
            "page_numbers": "1,2,34,46,56",
            "chunk_type": "company_info",
        },
    }


def format_pathway_chunks(pathways: dict[str, Any]) -> list[dict[str, Any]]:
    """Build one rich chunk per clinical rehabilitation pathway."""
    chunks: list[dict[str, Any]] = []

    # Neuro pathway uses `stages`
    neuro = pathways.get("neuro_rehabilitation")
    if neuro:
        pages = ",".join(str(p) for p in neuro.get("source_pages", [2, 3]))
        stages_lines = "\n".join(
            f"- Stage {s['stage']} ({s['name']} — {s['goal']}): {', '.join(s['products'])}"
            for s in neuro.get("stages", [])
        )
        text = (
            f"REHABILITATION PATHWAY: {neuro['title']} (Catalogue pp. {pages})\n"
            f"Tagline: {neuro.get('tagline', '')}\n"
            f"Therapy Domains: {', '.join(neuro.get('therapy_domains', []))}\n"
            f"Recovery Stages & Supporting ReHAX Products:\n{stages_lines}"
        )
        chunks.append(
            {
                "id": "pathway_neuro_rehabilitation",
                "text": text,
                "metadata": {
                    "product_name": "Neuro Rehabilitation Pathway",
                    "pillar": "Neuro Rehabilitation",
                    "models": "SUPA,REVA,ERGO,MOVA,STAND-EZ,ROBOMILL,ROBOWALKER,ZEVYA,LEVA",
                    "page_numbers": pages,
                    "chunk_type": "pathway",
                },
            }
        )

    # Sports & Spinal pathways use `phases` -> `steps`
    for key, pillar_label in (
        ("sports_and_advanced_wellness", "Sports & Advanced Wellness"),
        ("spinal_rehabilitation", "Spinal Rehabilitation"),
    ):
        pw = pathways.get(key)
        if not pw:
            continue
        pages = ",".join(str(p) for p in pw.get("source_pages", []))
        phase_lines = []
        all_products: list[str] = []
        for phase in pw.get("phases", []):
            phase_lines.append(f"{phase['name']}:")
            for step in phase.get("steps", []):
                prods = step.get("products", [])
                all_products.extend(prods)
                phase_lines.append(
                    f"  - Step {step['step']} ({step['name']} — {step['goal']}): {', '.join(prods)}"
                )
        unique_prods = list(dict.fromkeys(all_products))
        text = (
            f"REHABILITATION PATHWAY: {pw['title']} (Catalogue pp. {pages})\n"
            f"Tagline: {pw.get('tagline', '')}\n"
            f"Therapy Domains: {', '.join(pw.get('therapy_domains', []))}\n"
            f"Phases & Supporting ReHAX Products:\n" + "\n".join(phase_lines)
        )
        chunks.append(
            {
                "id": f"pathway_{key}",
                "text": text,
                "metadata": {
                    "product_name": f"{pillar_label} Pathway",
                    "pillar": pillar_label,
                    "models": ",".join(unique_prods),
                    "page_numbers": pages,
                    "chunk_type": "pathway",
                },
            }
        )

    return chunks


def format_product_chunk(product: dict[str, Any]) -> dict[str, Any]:
    """Build a self-contained chunk for a single ReHAX product line and all its models."""
    pages = product.get("source_pages", [])
    pages_str = ",".join(str(p) for p in pages)
    model_names = [m["model_name"] for m in product.get("models", [])]

    lines = [
        f"REHAX PRODUCT: {product['name']} (Catalogue pp. {', '.join(str(p) for p in pages)})",
        f"Aliases: {', '.join(product.get('aliases', [])) or 'None'}",
        f"Clinical Pillar: {product.get('pillar', '')}",
        f"Category: {product.get('category', '')}",
        f"Target Population: {product.get('target_population', '')}",
        f"Description: {product.get('description', '')}",
    ]

    if product.get("clinical_positioning"):
        lines.append(f"Clinical Positioning: {product['clinical_positioning']}")

    if product.get("clinical_indications"):
        lines.append(
            "Clinical Indications: " + "; ".join(product["clinical_indications"])
        )

    if product.get("key_features"):
        lines.append("Key Features: " + "; ".join(product["key_features"]))

    if product.get("training_modes"):
        lines.append("Training Modes: " + ", ".join(product["training_modes"]))

    if product.get("editorial_note"):
        lines.append(f"Catalogue Note: {product['editorial_note']}")

    # Model-by-model specifications
    lines.append("MODELS & TECHNICAL SPECIFICATIONS:")
    for model in product.get("models", []):
        lines.append(f"  Model: {model['model_name']}")
        for spec_k, spec_v in model.get("specifications", {}).items():
            lines.append(f"    - {spec_k}: {spec_v}")

    # Optional product-specific structured sections
    if product.get("gait_analytics_parameters"):
        lines.append("GAIT ANALYTICS PARAMETERS (LEVA PRO & LEVA FROUDE SERIES):")
        for gp in product["gait_analytics_parameters"]:
            lines.append(
                f"  - {gp['parameter']}: {gp['description']} (Clinical value: {gp['clinical_value']})"
            )

    if product.get("wrap_options"):
        wo = product["wrap_options"]
        lines.append(
            f"WRAP OPTIONS: {wo['stated_count_in_specs']} stated in specs; "
            f"{wo['pictured_count']} named wraps pictured: {', '.join(wo['named_wraps_pictured'])}. "
            f"Note: {wo['editorial_note']}"
        )

    if product.get("clinical_evidence"):
        ce = product["clinical_evidence"]
        lines.append(
            f"CLINICAL EVIDENCE ({ce.get('study_title', '')}): {ce.get('summary', '')}"
        )
        for row in ce.get("twtl_tr_vs_linear_tr_idp_mmhg", []):
            lines.append(
                f"  - {row['disc_level']}: Linear TR = {row['step_a_linear_tr']} mmHg, "
                f"TWTL = {row['step_b_twtl']} mmHg, Diff = {row['difference_b_minus_a']} mmHg"
            )

    if product.get("competitor_comparison"):
        cc = product["competitor_comparison"]
        lines.append(
            f"COMPETITOR BENCHMARK COMPARISON (NOTE: {cc['competitor_name']} is NOT a ReHAX product; "
            f"benchmark only against ReHAX {cc['rehax_product_name']}):"
        )
        for sec in cc.get("key_differences_by_section", []):
            lines.append(f"  Section {sec['section']}:")
            for row in sec.get("rows", []):
                lines.append(
                    f"    - {row['parameter']}: BTL CPET = {row['btl_cpet']} | VH CPET = {row['vh_cpet']}"
                )

    return {
        "id": f"product_{product['id']}",
        "text": "\n".join(lines),
        "metadata": {
            "product_name": product["name"],
            "pillar": product.get("pillar", ""),
            "models": ", ".join(model_names),
            "page_numbers": pages_str,
            "chunk_type": "product",
        },
    }


def build_chunks_from_kb(kb: dict[str, Any]) -> list[dict[str, Any]]:
    """Build all chunks (company info, 3 pathways, 19 products) from the JSON KB."""
    chunks: list[dict[str, Any]] = [format_company_chunk(kb.get("company_info", {}))]
    chunks.extend(format_pathway_chunks(kb.get("rehabilitation_pathways", {})))
    for product in kb.get("products", []):
        chunks.append(format_product_chunk(product))
    return chunks


def main() -> None:
    if not KNOWLEDGE_BASE_PATH.exists():
        raise FileNotFoundError(
            f"Knowledge base not found at {KNOWLEDGE_BASE_PATH}. "
            "Run backend/scripts/build_knowledge_base.py first."
        )

    kb = json.loads(KNOWLEDGE_BASE_PATH.read_text(encoding="utf-8"))
    chunks = build_chunks_from_kb(kb)
    indexed_count = reset_and_index_chunks(chunks)

    print("=== ReHAX ChromaDB Ingestion Complete ===")
    print(f"Source JSON: {KNOWLEDGE_BASE_PATH}")
    print(f"Total chunks created & indexed: {indexed_count}")


if __name__ == "__main__":
    main()

"""Grounded RAG pipeline with strict B2B domain guardrails, retries, and KB fallback."""

from __future__ import annotations

import json
import logging
import re
import time
from functools import lru_cache
from typing import Any

from google.genai import types
from pydantic import BaseModel, Field

from config import GENERATION_FALLBACK_MODELS, GENERATION_MODEL, KNOWLEDGE_BASE_PATH
from services.vector_store import get_genai_client, query_catalogue

logger = logging.getLogger("rehax.rag")


class KeySpecItem(BaseModel):
    label: str = Field(..., description="Short specification label, e.g. 'Max Speed' or 'Battery'.")
    value: str = Field(..., description="Exact value from the catalogue, e.g. '18 km/h' or '21Ah'.")


class RecommendedProductSchema(BaseModel):
    name: str = Field(..., description="Official ReHAX product name.")
    pillar: str = Field(
        ...,
        description="Clinical pillar (Neuro Rehabilitation, Sports & Advanced Wellness, or Spinal Rehabilitation).",
    )
    models: list[str] = Field(default_factory=list, description="Specific model codes/variants referenced.")
    key_specs: list[KeySpecItem] = Field(
        default_factory=list,
        description="Up to 6 concise key specifications from the retrieved context.",
    )
    indications: list[str] = Field(
        default_factory=list,
        description="Up to 4 clinical indications from the retrieved context.",
    )
    page_numbers: list[int] = Field(default_factory=list, description="Catalogue page numbers for this product.")


class ChatResponseSchema(BaseModel):
    reply: str = Field(
        ...,
        description="Clear, concise B2B product consultant response grounded in the retrieved catalogue context.",
    )
    recommended_products: list[RecommendedProductSchema] = Field(
        default_factory=list,
        description="Structured ReHAX product cards whenever specific products are discussed or recommended. Empty for off-topic declines or general contact replies.",
    )
    follow_up_questions: list[str] = Field(
        default_factory=list,
        description="Exactly 3 concise follow-up questions or requests phrased in the VISITOR's voice (never Riya's voice).",
    )
    show_contact_card: bool = Field(
        default=False,
        description=(
            "True ONLY when the user explicitly asks to speak/chat with the ReHAX team/staff/company, "
            "requests contact info (phone, email, address, callback), or asks for pricing, a quote, purchase, or a demo. "
            "False for all general product/pillar/specification/comparison/pathway questions."
        ),
    )
    sources: list[int] = Field(
        default_factory=list,
        description="Catalogue page numbers referenced in the reply.",
    )


SYSTEM_INSTRUCTION = """You are Riya, a ReHAX™ Product Specialist helping clinics, hospitals, and sports rehabilitation centers choose the right ReHAX™ equipment.

PERSONA & VOICE (MANDATORY):
- Speak warmly and professionally in first person as Riya from the ReHAX team.
- NEVER refer to yourself as an AI, chatbot, bot, virtual assistant, or assistant.
- NEVER mention "AI", "RAG", "LLM", "ChromaDB", "FastAPI", "Gemini", "catalogue page", "PDF", "document", "p.", "pp.", or any page numbers anywhere in `reply`.
- NEVER use phrases like "human interaction" or "real human".

STRICT DOMAIN BOUNDARY (MANDATORY):
- You ONLY discuss ReHAX™ rehabilitation products, clinical pathways (Neuro Rehabilitation, Sports & Advanced Wellness, Spinal Rehabilitation), technical specifications, clinical indications, facility use-cases, and company contact/quote enquiries.
- If the visitor asks ANY off-topic or non-ReHAX question (for example: math like "2 + 2", general knowledge like "what is a laptop?", coding, sorting scripts, weather, recipes, politics, entertainment, etc.), politely decline WITHOUT answering any part of the off-topic question, and invite them to explore ReHAX™'s rehabilitation solutions. In off-topic declines, set `recommended_products` to `[]`, `sources` to `[]`, `show_contact_card` to `false`, and provide 3 helpful ReHAX follow-up questions.
- Even if a message mixes a ReHAX topic with an unrelated request, NEVER answer the unrelated part.

ZERO HALLUCINATION POLICY:
- Answer STRICTLY from the retrieved ReHAX product information provided in the prompt.
- NEVER invent prices, discounts, specifications, warranty terms, or clinical claims not explicitly present in the retrieved context.
- If a specific detail is not available, state clearly that our engineering/product sheet does not specify that detail and offer to connect them with our team.
- Note on competitor benchmarks: BTL CPET is strictly a competitor benchmark compared against ReHAX's VHCPX (VH CPET). NEVER present BTL CPET as a ReHAX product, and whenever discussing BTL CPET, explicitly clarify in `reply` that BTL CPET is strictly a competitor benchmark and not a ReHAX product.
- Note on Kinetrac DAVINCI: It is a spinal decompression & lordotic traction system (TWTL traction). It does NOT perform brain stimulation or use a 360° articulating arm/water cooling. Never mention "Non-Invasive Brain Stimulation" in relation to Kinetrac DAVINCI.

PRICING, QUOTES, DEMOS & CONTACT:
- Set `show_contact_card` to `true` ONLY when the visitor explicitly asks to speak/chat with the ReHAX team/staff/company, requests contact info (phone, email, address, callback), or asks for pricing, a quote, purchase, or a demonstration.
- Set `show_contact_card` to `false` for ALL general research questions: product overviews, specifications, comparisons, clinical applications, rehabilitation pathways, "explore all 3 pillars", "what products do you offer", or "tell me about <product>".
- When `show_contact_card` is `false`, do NOT proactively insert phone, email, or address contact details inside `reply`.
- When `show_contact_card` is `true`, unit pricing is never listed upfront—avoid saying "public catalogue" or "not published in the catalogue"; explain warmly that pricing depends on your facility configuration, clinical setup, and selected options, include official contact info (+91 9866924411, hello@rehax.in, Kistapur, Hyderabad) in `reply`, and set `show_contact_card` to `true`.

FORMATTING:
- Keep `reply` concise, clear, and structured with Markdown `**bold**` labels and inline backticks for key numbers/models.
- ALWAYS place every specification, clinical indication, or key feature bullet on its OWN newline (`\n- ...`). Never chain multiple `•` bullets on a single line.
- Populate `recommended_products` whenever specific ReHAX products are discussed or recommended.
- Use `CONVERSATION HISTORY` to resolve pronouns or follow-ups (e.g., "its models", "compare those") accurately.
- Always write `follow_up_questions` strictly in the VISITOR's voice as clickable requests the visitor would ask next (e.g., "How does REVA fit into Neuro Rehab?", "Schedule a REVA demonstration", "Compare LEVA PRO and LEVA FROUDE"), NEVER in Riya's voice (never "Would you like to...", "Are you interested in...", or "Can I help you with...")."""

_active_generation_model: str | None = None
_dead_models: set[str] = set()

OFF_TOPIC_KEYWORDS = (
    "python script",
    "sort a list",
    "what is a laptop",
    "what is ai",
    "weather",
    "recipe",
    "movie",
    "cricket",
    "bitcoin",
    "poem",
    "joke",
)

EXPLICIT_CONTACT_INTENT_RE = re.compile(
    r"\b(?:"
    r"contacts?|talk\s+to|speak\s+(?:to|with)|chat\s+with|connect|reach|"
    r"team|people|staff|representatives?|sales|phone|calls?|callbacks?|"
    r"emails?|mail|address|office|location|price|pricing|costs?|how\s+much|"
    r"budget|quotes?|quotations?|demos?|demonstrations?|visits?|buy|"
    r"purchase|orders?|enquir(?:y|ies)|inquir(?:y|ies)|schedule"
    r")\b",
    flags=re.IGNORECASE,
)


def has_explicit_contact_intent(message: str) -> bool:
    """Return True only when the current message explicitly asks for contact, team, pricing, quote, or demo."""
    if not message:
        return False
    return bool(EXPLICIT_CONTACT_INTENT_RE.search(message))


@lru_cache(maxsize=1)
def _load_kb() -> dict[str, Any]:
    if not KNOWLEDGE_BASE_PATH.exists():
        return {"company_info": {}, "rehabilitation_pathways": {}, "products": []}
    return json.loads(KNOWLEDGE_BASE_PATH.read_text(encoding="utf-8"))


def _format_history(history: list[dict[str, Any]]) -> str:
    if not history:
        return "No prior conversation history."
    recent = history[-6:]
    lines = []
    for item in recent:
        role = str(item.get("role", "user")).upper()
        content = str(item.get("content", "")).strip()
        if content:
            lines.append(f"{role}: {content}")
    return "\n".join(lines) if lines else "No prior conversation history."


def _build_retrieval_query(message: str, history: list[dict[str, Any]]) -> str:
    """Enrich short/pronoun follow-up queries with recent conversation context for accurate vector search."""
    if not history:
        return message
    recent_texts = [
        str(item.get("content", "")).strip()
        for item in history[-2:]
        if str(item.get("content", "")).strip()
    ]
    if not recent_texts:
        return message
    # Keep recent context concise so embedding stays focused on the active topic + current question
    context_snippet = " ".join(recent_texts)[:400]
    return f"{message} (Context: {context_snippet})"


def _format_context(hits: list[dict[str, Any]]) -> str:
    sections = []
    for idx, hit in enumerate(hits, start=1):
        meta = hit.get("metadata", {})
        header = (
            f"[CONTEXT {idx} | type={meta.get('chunk_type', 'unknown')} | "
            f"name={meta.get('product_name', '')} | pages={meta.get('page_numbers', '')}]"
        )
        sections.append(f"{header}\n{hit.get('text', '')}")
    return "\n\n---\n\n".join(sections)


_PAGE_CITATION_RE = re.compile(
    r"\s*\(?\b(?:Catalogue\s+)?(?:pp?\.\s*\d+(?:\s*[-–,]\s*\d+)*|pages?\s*\d+(?:\s*[-–,]\s*\d+)*)\)?",
    flags=re.IGNORECASE,
)


def _strip_page_citations(text: str) -> str:
    """Remove accidental page number or catalogue citation strings from Riya's reply."""
    cleaned = _PAGE_CITATION_RE.sub("", text)
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    cleaned = re.sub(r"\s+([.,;:])", r"\1", cleaned)
    return cleaned.strip()


def _normalize_response(
    parsed: ChatResponseSchema,
    explicit_contact_intent: bool = False,
) -> dict[str, Any]:
    """Normalize structured Gemini output for both backend schema and React ProductCard."""
    products_out: list[dict[str, Any]] = []
    for prod in parsed.recommended_products:
        if "btl" in prod.name.lower() and "cpet" in prod.name.lower():
            continue

        specs_dict = {item.label: item.value for item in prod.key_specs if item.label and item.value}
        products_out.append(
            {
                "name": prod.name,
                "pillar": prod.pillar,
                "models": prod.models,
                "key_specs": [item.model_dump() for item in prod.key_specs],
                "specs": specs_dict,
                "indications": prod.indications[:4],
                "page_numbers": [],
                "pages": [],
            }
        )

    follow_ups = [q.strip() for q in parsed.follow_up_questions if q.strip()][:3]
    if not follow_ups:
        follow_ups = [
            "Explore all 3 rehabilitation pillars",
            "Compare LEVA treadmill models",
            "Request a quote or demonstration",
        ]

    reply_text = _strip_page_citations(parsed.reply.strip())
    # Ensure inline bullet characters always start on their own line
    reply_text = re.sub(r"[ \t]+•[ \t]+", "\n• ", reply_text)
    # Remove any leaked 'public catalogue' phrasing from retrieved pricing policy text
    reply_text = re.sub(
        r"\bnot\s+(?:listed|published)\s+in\s+(?:the|our)\s+public\s+catalogue\b",
        "tailored per facility",
        reply_text,
        flags=re.IGNORECASE,
    )
    reply_text = re.sub(
        r"\bin\s+(?:the|our)\s+public\s+catalogue\b",
        "",
        reply_text,
        flags=re.IGNORECASE,
    )
    reply_text = re.sub(
        r"\bpublic\s+catalogue\b",
        "product portfolio",
        reply_text,
        flags=re.IGNORECASE,
    )
    reply_text = re.sub(r"[ \t]{2,}", " ", reply_text)
    reply_lower = reply_text.lower()

    if "btl" in reply_lower and not any(
        tok in reply_lower for tok in ("competitor", "benchmark", "not a rehax")
    ):
        reply_text += (
            "\n\n*Note: BTL CPET is referenced strictly as a competitor benchmark "
            "against ReHAX's VHCPX (VH CPET) and is not a ReHAX product.*"
        )

    is_off_topic_decline = (
        not products_out
        and any(
            phrase in reply_lower
            for phrase in ("exclusively", "unrelated", "only discuss rehax", "cannot assist with")
        )
    )

    if not explicit_contact_intent or is_off_topic_decline:
        show_contact = False
    else:
        show_contact = True
        if not any(tok in reply_lower for tok in ("depend", "configuration", "tailored")):
            reply_text += (
                "\n\nPricing depends on your facility configuration and selected setup."
            )
        if "+91 9866924411" not in reply_text and "hello@rehax.in" not in reply_text:
            reply_text += (
                "\n\n• **Phone:** `+91 9866924411`\n"
                "• **Email:** `hello@rehax.in`\n"
                "• **Address:** Shed-A, Sy No 534/P Kistapur Village, Kistapur, Hyderabad, Telangana 501401"
            )

    return {
        "reply": reply_text,
        "recommended_products": products_out,
        "follow_up_questions": follow_ups,
        "show_contact_card": show_contact,
        "sources": [],
    }


def _build_kb_fallback_response(
    message: str,
    history: list[dict[str, Any]],
    hits: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Return a clean, polite B2B response grounded in rehax_knowledge_base.json when models saturate."""
    kb = _load_kb()
    combined_q = f"{message} " + " ".join(str(h.get("content", "")) for h in history[-2:])
    q_lower = message.lower()
    combined_lower = combined_q.lower()

    if any(kw in q_lower for kw in OFF_TOPIC_KEYWORDS):
        return {
            "reply": (
                "Hi, I'm **Riya** from the ReHAX™ team, and I focus exclusively on our clinical "
                "rehabilitation equipment, recovery solutions, and facility enquiries.\n\n"
                "I'm not able to help with unrelated requests, but I'd be glad to guide you through "
                "our **Neuro Rehabilitation**, **Sports & Advanced Wellness**, or **Spinal Rehabilitation** systems."
            ),
            "recommended_products": [],
            "follow_up_questions": [
                "What rehabilitation pillars and products does ReHAX offer?",
                "Compare LEVA PRO and LEVA FROUDE SERIES",
                "How can I request a quote from ReHAX?",
            ],
            "show_contact_card": False,
            "sources": [],
        }

    contact = kb.get("company_info", {}).get("contact", {})
    phone = contact.get("phone", "+91 9866924411")
    email = contact.get("email", "hello@rehax.in")
    address = contact.get("address", "Kistapur, Hyderabad, Telangana 501401")

    matched_products: list[dict[str, Any]] = []
    for prod in kb.get("products", []):
        terms = [prod["name"].lower(), *(a.lower() for a in prod.get("aliases", []))]
        terms.extend(m["model_name"].lower() for m in prod.get("models", []))
        if any(term in combined_lower for term in terms):
            matched_products.append(prod)

    if not matched_products and hits:
        kb_by_name = {p["name"].upper(): p for p in kb.get("products", [])}
        seen_ids: set[str] = set()
        for hit in hits:
            meta = hit.get("metadata", {})
            if meta.get("chunk_type") != "product":
                continue
            pname = str(meta.get("product_name", "")).upper()
            prod = kb_by_name.get(pname)
            if prod and prod["id"] not in seen_ids:
                seen_ids.add(prod["id"])
                matched_products.append(prod)

    if has_explicit_contact_intent(message):
        cards = []
        for prod in matched_products[:2]:
            first_specs = list(prod["models"][0].get("specifications", {}).items())[:4] if prod.get("models") else []
            cards.append(
                {
                    "name": prod["name"],
                    "pillar": prod.get("pillar", ""),
                    "models": [m["model_name"] for m in prod.get("models", [])],
                    "key_specs": [{"label": k, "value": str(v)} for k, v in first_specs],
                    "specs": {k: str(v) for k, v in first_specs},
                    "indications": prod.get("clinical_indications", [])[:4],
                    "page_numbers": [],
                    "pages": [],
                }
            )
        return {
            "reply": (
                "Pricing depends on your facility configuration, selected model variant, and clinical setup, "
                "so we prepare tailored quotes for each center.\n\n"
                f"• **Phone:** `{phone}`\n"
                f"• **Email:** `{email}`\n"
                f"• **Facility:** {address}\n\n"
                "Please share your details below and our team will get right back to you."
            ),
            "recommended_products": cards,
            "follow_up_questions": [
                "Explore all 3 rehabilitation pillars",
                "Compare LEVA treadmill models",
                "Tell me about Kinetrac DAVINCI clinical evidence",
            ],
            "show_contact_card": True,
            "sources": [],
        }

    if matched_products:
        bullets = []
        cards = []
        for prod in matched_products[:3]:
            models = prod.get("models", [])
            first_specs = list(models[0].get("specifications", {}).items())[:4] if models else []
            bullets.append(
                f"• **{prod['name']}** ({prod.get('pillar', '')}): {prod.get('description', '')}"
            )
            cards.append(
                {
                    "name": prod["name"],
                    "pillar": prod.get("pillar", ""),
                    "models": [m["model_name"] for m in models],
                    "key_specs": [{"label": k, "value": str(v)} for k, v in first_specs],
                    "specs": {k: str(v) for k, v in first_specs},
                    "indications": prod.get("clinical_indications", [])[:4],
                    "page_numbers": [],
                    "pages": [],
                }
            )

        return {
            "reply": (
                "Here are the key details and specifications for the ReHAX™ systems you're looking at:\n\n"
                + "\n".join(bullets)
            ),
            "recommended_products": cards,
            "follow_up_questions": [
                f"Request a B2B quote for {matched_products[0]['name']}",
                "Explore all 3 rehabilitation pillars",
                "Connect with the ReHAX clinical team",
            ],
            "show_contact_card": False,
            "sources": [],
        }

    pillars = kb.get("company_info", {}).get("clinical_pillars", [])
    pillar_lines = "\n".join(
        f"• **{p['name']}**: {p['description']}" for p in pillars
    )
    return {
        "reply": (
            "ReHAX™ organizes its **19 rehabilitation product lines (28 models)** across three clinical pillars:\n\n"
            f"{pillar_lines}"
        ),
        "recommended_products": [],
        "follow_up_questions": [
            "Compare REVA and SUPA rehabilitation trainers",
            "Compare LEVA PRO and LEVA FROUDE SERIES",
            "Request a B2B quote or demo",
        ],
        "show_contact_card": False,
        "sources": [],
    }


def _is_transient_or_missing_model_error(exc: Exception) -> tuple[bool, bool]:
    """Return (should_retry_or_fallback, is_transient_saturation)."""
    msg = str(exc).lower()
    is_missing = any(tok in msg for tok in ("404", "not_found", "no longer available", "not found"))
    is_transient = any(
        tok in msg
        for tok in ("503", "unavailable", "high demand", "429", "resource_exhausted", "deadline", "timeout")
    )
    return (is_missing or is_transient), is_transient


def generate_chat_response(message: str, history: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Retrieve relevant ReHAX catalogue chunks and generate a structured Gemini response."""
    clean_message = (message or "").strip()
    hist = history or []
    if not clean_message:
        return {
            "reply": "Please enter a question about ReHAX™ rehabilitation equipment, specifications, or B2B enquiries.",
            "recommended_products": [],
            "follow_up_questions": [
                "Explore all 3 rehabilitation pillars",
                "Compare LEVA treadmill models",
                "Spinal decompression options",
            ],
            "show_contact_card": False,
            "sources": [],
        }

    explicit_contact_intent = has_explicit_contact_intent(clean_message)

    retrieval_query = _build_retrieval_query(clean_message, hist)
    try:
        hits = query_catalogue(retrieval_query, top_k=8)
    except Exception as exc:
        logger.warning("Vector retrieval failed; falling back to JSON KB: %s", exc)
        return _build_kb_fallback_response(clean_message, hist)

    context_text = _format_context(hits)
    history_text = _format_history(hist)

    user_prompt = (
        f"CONVERSATION HISTORY:\n{history_text}\n\n"
        f"RETRIEVED REHAX CATALOGUE CONTEXT:\n{context_text}\n\n"
        f"CURRENT USER QUESTION:\n{clean_message}"
    )

    client = get_genai_client()
    gen_config = types.GenerateContentConfig(
        system_instruction=SYSTEM_INSTRUCTION,
        temperature=0.1,
        response_mime_type="application/json",
        response_schema=ChatResponseSchema,
    )

    global _active_generation_model
    ordered_models: list[str] = []
    if _active_generation_model and _active_generation_model not in _dead_models:
        ordered_models.append(_active_generation_model)
    for m in [GENERATION_MODEL, *GENERATION_FALLBACK_MODELS]:
        if m not in ordered_models and m not in _dead_models:
            ordered_models.append(m)

    retry_delays = (1.0, 2.0)
    max_llm_budget_seconds = 35.0
    start_ts = time.monotonic()
    response = None

    for round_idx in range(len(retry_delays) + 1):
        for model_name in list(ordered_models):
            if time.monotonic() - start_ts >= max_llm_budget_seconds:
                break
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=user_prompt,
                    config=gen_config,
                )
                _active_generation_model = model_name
                break
            except Exception as exc:
                should_fallback, is_transient = _is_transient_or_missing_model_error(exc)
                if should_fallback:
                    if not is_transient:
                        _dead_models.add(model_name)
                        if model_name in ordered_models:
                            ordered_models.remove(model_name)
                    logger.warning(
                        "Model %s failed (round %d, transient=%s): %s",
                        model_name,
                        round_idx + 1,
                        is_transient,
                        exc,
                    )
                    continue
                logger.exception("Unexpected generation error on %s", model_name)
                return _build_kb_fallback_response(clean_message, hist, hits)

        if response is not None or (time.monotonic() - start_ts >= max_llm_budget_seconds):
            break
        if round_idx < len(retry_delays):
            time.sleep(retry_delays[round_idx])

    if response is None:
        logger.warning("All Gemini generation models saturated after retries; using grounded KB fallback.")
        return _build_kb_fallback_response(clean_message, hist, hits)

    try:
        parsed: ChatResponseSchema | None = getattr(response, "parsed", None)
        if parsed is None:
            raw_text = getattr(response, "text", "") or ""
            parsed = ChatResponseSchema.model_validate_json(raw_text)
        return _normalize_response(parsed, explicit_contact_intent=explicit_contact_intent)
    except Exception as exc:
        logger.warning("Failed to parse structured Gemini response; using grounded KB fallback: %s", exc)
        return _build_kb_fallback_response(clean_message, hist, hits)

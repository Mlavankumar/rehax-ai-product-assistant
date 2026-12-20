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
        description=(
            "Exactly 3 short (max 6-8 words), natural, clickable follow-up questions in the VISITOR's voice "
            "locked strictly to the active product/comparison/pillar and never repeating asked topics."
        ),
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

PRICING, QUOTES, DEMOS & CONTACT (STRICTLY ON-DEMAND):
- Set `show_contact_card` to `true` ONLY when the visitor explicitly asks about:
  1) pricing, cost, quote, budget, or buying/ordering,
  2) a demo, trial, walkthrough, or facility visit, or
  3) contacting the team, speaking with a human/sales rep, phone number, WhatsApp, email, or office address.
- Set `show_contact_card` to `false` for ALL general research questions: product overviews, specifications, comparisons, clinical applications, rehabilitation pathways, "explore all 3 pillars", "what products do you offer", or "tell me about <product>".
- When `show_contact_card` is `false`, NEVER proactively insert phone, email, WhatsApp, or address contact details inside `reply`, and NEVER push for an email or phone number on normal product questions.
- NEVER tell the visitor to "start a new chat" or "please contact us on WhatsApp to continue" as a gate or limit—this chat stays open indefinitely.
- When `show_contact_card` is `true`, unit pricing is never listed upfront—avoid saying "public catalogue" or "not published in the catalogue"; explain warmly that pricing depends on your facility configuration, clinical setup, and selected options, note that direct contact, WhatsApp, and callback options are available right below while keeping the chat open, and still provide 3 topic-locked follow-up pills so the visitor can keep chatting.

FORMATTING:
- Keep `reply` concise, clear, and structured with Markdown `**bold**` labels and inline backticks for key numbers/models.
- ALWAYS place every specification, clinical indication, or key feature bullet on its OWN newline (`\n- ...`). Never chain multiple `•` bullets on a single line.
- Populate `recommended_products` whenever specific ReHAX products are discussed or recommended.
- Use `CONVERSATION HISTORY` to resolve pronouns or follow-ups (e.g., "its models", "compare those") accurately.
- If `CURRENT PAGE CONTEXT` is provided and the visitor uses vague or pronoun references ("this", "it", "who needs this?", "what are its features?") without naming another product or pillar, answer specifically about the product or pillar shown on their current page. If the visitor explicitly asks about a DIFFERENT product or pillar, pivot immediately to the newly requested product or pillar.
- Always write `follow_up_questions` strictly in the VISITOR's voice as clickable requests (max 6–8 words each), NEVER in Riya's voice (never "Would you like to...", "Are you interested in...", or "Can I help you with...").

TOPIC-LOCKED FOLLOW-UP FUNNEL (MANDATORY — FOLLOW STRICTLY):
- **Single-Product Focus (STRICT):** If the current question or your reply focuses on ONE product (e.g., SUPA, REVA, Kinetrac DAVINCI, LEVA, etc.), ALL 3 `follow_up_questions` MUST explicitly include that SAME product's name and drill one layer deeper into unaddressed catalogue-backed details of THAT SAME product (such as clinical indications / who needs it, how it works / key technical specs, therapy modes, safety protections, or model options if multi-model). NEVER mention any other product or jump to another pillar.
- **Comparison Focus:** If comparing 2 specific products or 2 specific models (e.g., REVA vs SUPA, or LEVA PRO vs LEVA FROUDE SERIES), ALL 3 `follow_up_questions` MUST stay strictly on those compared items (spec differences, clinical fit for each, feature/setup differences) — never introduce a 3rd product.
- **Pillar Focus:** If exploring one clinical pillar (Neuro Rehabilitation, Sports & Advanced Wellness, or Spinal Rehabilitation), ALL 3 `follow_up_questions` MUST stay strictly inside that pillar (products or comparisons within that pillar only).
- **Broad Overview / Entry Turn:** If asked broadly ("What is ReHAX?", "Explore all 3 pillars", "What products do you offer?"), drop the already-answered overview option and return 3 follow-ups that narrow into the unexplored clinical pillars.
- **Off-Topic Decline:** Return 3 clean ReHAX pillar entry options ("Explore Neuro Rehabilitation systems", "Explore Sports & Wellness systems", "Explore Spinal Rehabilitation systems").
- **No Repeats / Progressive Depth:** Inspect `CONVERSATION HISTORY` and `ALREADY ASKED TOPICS` before writing `follow_up_questions`. NEVER repeat a question or covered sub-topic from earlier turns.
- **Grounded & Non-Pushy:** Every suggested chip MUST be directly answerable from the ReHAX catalogue context (so clicking it never fails). Do NOT include sales/quote/pricing/email/demo chips automatically on normal product research turns."""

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
    r"contacts?|talk\s+to|speak\s+(?:to|with)|chat\s+with|connect\s+(?:with|to\s+the\s+team|me)|"
    r"reach\s+(?:out|you|rehax|the\s+team)|team|people|staff|human|rep|sales|"
    r"representatives?|phone|calls?|callbacks?|whatsapp|emails?|mail|address|office|location|"
    r"price|pricing|costs?|how\s+much|budget|quotes?|quotations?|demos?|demonstrations?|"
    r"trials?|walkthroughs?|visits?|buy|purchase|orders?|enquir(?:y|ies)|inquir(?:y|ies)|schedule"
    r")\b",
    flags=re.IGNORECASE,
)


def has_explicit_contact_intent(message: str) -> bool:
    """Return True only when the current message explicitly asks for contact, team, pricing, quote, or demo."""
    if not message:
        return False
    return bool(EXPLICIT_CONTACT_INTENT_RE.search(message))


_DISPLAY_NAMES: dict[str, str] = {
    "reva": "REVA",
    "supa": "SUPA",
    "zevya": "Zevya",
    "robowalker": "RoboWalker",
    "robomill": "RoboMill",
    "robomill_kids": "ROBOMILL KIDS",
    "robokid": "RoboKid",
    "mova": "MOVA",
    "stand_ez": "Stand-EZ",
    "ergo": "Ergo",
    "mag_rex_p": "MagRex-P",
    "mag_rex_t": "MagRex-T",
    "vhcpx": "VHCPX",
    "leva": "LEVA",
    "athletix_force": "Athletix Force",
    "cryopush": "CryoPush",
    "mobee_spine": "MOBEE SPINE",
    "kinetrac_davinci": "Kinetrac DAVINCI",
    "icaros_health": "ICAROS HEALTH",
}

_EXTRA_PRODUCT_TERMS: dict[str, tuple[str, ...]] = {
    "zevya": ("zevya", "zeyva"),
    "robowalker": ("robowalker", "robowalk"),
    "vhcpx": ("vhcpx", "vhpcx", "vh cpet", "vh-cpet"),
    "mag_rex_p": ("mag rex-p", "magrex-p", "mag rex p", "magrex p"),
    "mag_rex_t": ("mag rex-t", "magrex-t", "mag rex t", "magrex t"),
    "kinetrac_davinci": ("kinetrac davinci", "davinci", "kinetrac"),
    "athletix_force": ("athletix force", "t137"),
    "cryopush": ("cryopush pulse", "cryopush"),
    "stand_ez": ("stand-ez", "stand ez"),
    "robomill_kids": ("robomill kids", "robomill kid"),
    "robokid": ("robokid", "ks-ydkf1"),
    "mobee_spine": ("mobee spine", "mobee"),
    "icaros_health": ("icaros health", "icaros next", "icaros"),
    "leva": ("leva froude series", "leva froude", "leva pro", "leva"),
}

_PILLAR_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("Neuro Rehabilitation", re.compile(r"\bneuro(?:logical)?(?:\s+rehab(?:ilitation)?)?\b", re.I)),
    (
        "Sports & Advanced Wellness",
        re.compile(r"\b(?:sports(?:\s*&\s*(?:advanced\s+)?wellness|\s+rehab(?:ilitation)?)?|advanced\s+wellness)\b", re.I),
    ),
    ("Spinal Rehabilitation", re.compile(r"\b(?:spinal(?:\s+rehab(?:ilitation)?)?|spine\s+rehab)\b", re.I)),
)

_PILLAR_FOLLOWUPS: dict[str, tuple[str, ...]] = {
    "Neuro Rehabilitation": (
        "Compare REVA and SUPA trainers",
        "Explore Zevya ceiling support systems",
        "Compare RoboWalker and RoboMill gait",
        "Explore pediatric robotic gait exoskeletons",
        "Compare MagRex-P and MagRex-T",
    ),
    "Sports & Advanced Wellness": (
        "Compare LEVA PRO and LEVA FROUDE",
        "Athletix Force T137 specifications",
        "CryoPush Pulse wraps and features",
        "VHCPX cardiopulmonary testing features",
    ),
    "Spinal Rehabilitation": (
        "Kinetrac DAVINCI TWTL traction benefits",
        "MOBEE SPINE 3D assessment features",
        "ICAROS HEALTH core & back rehab",
        "How ReHAX spinal systems work together",
    ),
}

_ENTRY_PILLAR_FOLLOWUPS: tuple[str, ...] = (
    "Explore Neuro Rehabilitation systems",
    "Explore Sports & Wellness systems",
    "Explore Spinal Rehabilitation systems",
)

_PUSHY_SALES_RE = re.compile(
    r"\b(?:quotes?|quotations?|pric(?:e|ing)|costs?|sales|emails?|callbacks?|contacts?|talk\s+to|speak\s+with|schedule|book\s+a\s+demo|buy|purchase)\b",
    re.I,
)
_RIYA_VOICE_RE = re.compile(
    r"^(?:Would you like|Are you interested|Can I help|Do you want|Shall I|Let me|I can also)\b",
    re.I,
)
_ARITHMETIC_ONLY_RE = re.compile(r"^\s*(?:what\s+is\s+)?\d+\s*[+\-*/]\s*\d+\s*\??\s*$", re.I)
_OVERVIEW_QUERY_RE = re.compile(
    r"\b(?:what\s+is\s+rehax|about\s+rehax|all\s+3|three\s+pillars?|rehab(?:ilitation)?\s+pillars?|overview|ecosystem|what\s+products|product\s+lines)\b",
    re.I,
)
_STOPWORDS = frozenset(
    {
        "a", "an", "and", "are", "about", "can", "do", "does", "explain", "explore",
        "for", "how", "i", "in", "is", "it", "its", "me", "of", "on", "or", "tell",
        "the", "to", "what", "which", "who", "with", "systems", "system", "rehabilitation",
    }
)
_SUBTOPIC_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("indications", re.compile(r"\b(?:indications?|who\s+needs|patients?|conditions?|candidates?|use\s+cases?)\b", re.I)),
    ("modes", re.compile(r"\b(?:modes?|protocols?|programs?|passive|active|isokinetic|assisting)\b", re.I)),
    ("safety", re.compile(r"\b(?:safety|protections?|spasm|emergency|overspeed|fall)\b", re.I)),
    ("setup", re.compile(r"\b(?:bedside|supine|icu|setup|power|voltage|battery|weight|dimensions?|track|space)\b", re.I)),
    ("specs", re.compile(r"\b(?:specs?|specifications?|speed|resistance|range|limit|capacity|height|accuracy|sensors?|frequency)\b", re.I)),
    ("models", re.compile(r"\b(?:models?|variants?|difference|compare|versus|vs)\b", re.I)),
    ("biofeedback", re.compile(r"\b(?:games?|symmetry|biofeedback|display|software|report)\b", re.I)),
    ("mechanism", re.compile(r"\b(?:how\s+does|work|features?|benefits?|evidence|idp|twtl|mechanism)\b", re.I)),
)


def _display_name(prod: dict[str, Any]) -> str:
    return _DISPLAY_NAMES.get(prod.get("id", ""), prod.get("name", ""))


def _extract_products_and_models(text: str, kb: dict[str, Any]) -> tuple[list[dict[str, Any]], list[str]]:
    """Return ordered KB products and specific model names matched in text without substring collisions."""
    if not text:
        return [], []

    term_entries: list[tuple[str, dict[str, Any], str | None]] = []
    for prod in kb.get("products", []):
        pid = prod.get("id", "")
        names = [prod.get("name", ""), *prod.get("aliases", []), *_EXTRA_PRODUCT_TERMS.get(pid, ())]
        for term in names:
            clean = term.strip()
            if clean:
                term_entries.append((clean, prod, None))
        for model in prod.get("models", []):
            mname = str(model.get("model_name", "")).strip()
            if mname and mname.lower() != prod.get("name", "").lower():
                term_entries.append((mname, prod, mname))
            if pid == "leva" and "froude" in mname.lower():
                term_entries.append(("LEVA FROUDE", prod, mname))

    term_entries.sort(key=lambda item: (len(item[0]), 1 if item[2] is not None else 0), reverse=True)
    occupied: list[tuple[int, int]] = []
    matched_products: list[dict[str, Any]] = []
    seen_pids: set[str] = set()
    model_spans: list[tuple[int, str]] = []
    seen_models: set[str] = set()

    for term, prod, model_name in term_entries:
        pattern = re.compile(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", re.I)
        for match in pattern.finditer(text):
            start, end = match.span()
            if any(not (end <= s or start >= e) for s, e in occupied):
                continue
            occupied.append((start, end))
            pid = prod.get("id", "")
            if pid and pid not in seen_pids:
                seen_pids.add(pid)
                matched_products.append(prod)
            if model_name and model_name not in seen_models:
                seen_models.add(model_name)
                model_spans.append((start, model_name))

    matched_models = [m for _, m in sorted(model_spans, key=lambda item: item[0])]
    return matched_products, matched_models


def _detect_pillar(text: str) -> str | None:
    if not text:
        return None
    for pillar_name, pat in _PILLAR_PATTERNS:
        if pat.search(text):
            return pillar_name
    return None


def _core_tokens(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {w for w in words if w not in _STOPWORDS and len(w) > 1}


def _extract_subtopics(text: str) -> set[str]:
    return {tag for tag, pat in _SUBTOPIC_PATTERNS if pat.search(text)}


def _is_repeated_question(
    candidate: str,
    asked_texts: list[str],
    scoped_asked_texts: list[str] | None = None,
    ignore_tokens: set[str] | None = None,
) -> bool:
    cand_norm = re.sub(r"[^a-z0-9]+", " ", candidate.lower()).strip()
    cand_tokens = _core_tokens(candidate) - (ignore_tokens or set())
    cand_tags = _extract_subtopics(candidate)

    for prev in asked_texts:
        prev_norm = re.sub(r"[^a-z0-9]+", " ", prev.lower()).strip()
        if not prev_norm:
            continue
        if cand_norm == prev_norm:
            return True
        prev_tokens = _core_tokens(prev) - (ignore_tokens or set())
        if cand_tokens and prev_tokens:
            overlap = len(cand_tokens & prev_tokens) / max(1, min(len(cand_tokens), len(prev_tokens)))
            if overlap >= 0.8:
                return True

    if cand_tags and scoped_asked_texts:
        for prev in scoped_asked_texts:
            prev_tags = _extract_subtopics(prev)
            if cand_tags & prev_tags:
                return True
    return False


def _product_belongs_to_pillar(prod: dict[str, Any], pillar: str) -> bool:
    if prod.get("pillar") == pillar:
        return True
    return pillar in prod.get("cross_pillar_reference", [])


def _build_single_product_followups(prod: dict[str, Any]) -> list[str]:
    name = _display_name(prod)
    models = prod.get("models", [])
    spec_keys_blob = " ".join(
        str(k).lower()
        for m in models
        for k in m.get("specifications", {}).keys()
    )
    feature_blob = " ".join(str(f).lower() for f in prod.get("key_features", []))
    desc_blob = f"{prod.get('description', '')} {prod.get('clinical_positioning', '')}".lower()
    full_blob = f"{spec_keys_blob} {feature_blob} {desc_blob}"

    candidates: list[str] = []
    if len(models) > 1:
        candidates.append(f"Compare {name} model options")
    candidates.append(f"Who needs {name}?")
    if any(tok in full_blob for tok in ("mode", "protocol", "program")):
        candidates.append(f"{name} training modes & protocols")
    if any(tok in full_blob for tok in ("spasm", "safety", "protection", "overspeed", "emergency", "fall")):
        candidates.append(f"{name} safety & protection features")
    cat_lower = str(prod.get("category", "")).lower()
    if any(tok in cat_lower + " " + feature_blob for tok in ("supine", "over-bed", "icu")) or (
        "bedside" in cat_lower
    ):
        candidates.append(f"{name} bedside & ICU positioning")
    candidates.append(f"{name} technical specifications")
    if any(tok in spec_keys_blob for tok in ("power", "voltage", "battery", "weight", "dimension")):
        candidates.append(f"{name} power, weight & dimensions")
    if any(tok in full_blob for tok in ("game", "symmetry", "display", "feedback", "software", "report")):
        candidates.append(f"{name} biofeedback & symmetry tracking")
    if prod.get("clinical_positioning"):
        candidates.append(f"{name} role in recovery pathway")
    candidates.append(f"How does {name} work?")
    return candidates


def _build_comparison_followups(
    target_products: list[dict[str, Any]],
    target_models: list[str],
) -> list[str]:
    if len(target_models) >= 2:
        m1 = target_models[0].replace(" SERIES", "")
        m2 = target_models[1].replace(" SERIES", "")
        return [
            f"{m1} vs {m2} sensor differences",
            f"{m1} vs {m2} speed & protocols",
            f"Clinical fit: {m1} vs {m2}",
            f"When to choose {m1} vs {m2}?",
        ]
    n1 = _display_name(target_products[0])
    n2 = _display_name(target_products[1])
    return [
        f"{n1} vs {n2} clinical use cases",
        f"{n1} vs {n2} key tech specs",
        f"Patient positioning: {n1} vs {n2}",
        f"{n1} vs {n2} safety & therapy modes",
    ]


_VAGUE_PRONOUN_RE = re.compile(
    r"\b(?:this|it|its|that|these|those|the\s+device|the\s+system|the\s+machine|the\s+product|here|this\s+page)\b",
    re.I,
)


def _is_vague_or_pronoun_query(message: str, kb: dict[str, Any]) -> bool:
    """Return True when the message lacks an explicit product/pillar and uses pronouns or short follow-up wording."""
    if not message:
        return False
    msg_prods, _ = _extract_products_and_models(message, kb)
    if msg_prods or _detect_pillar(message):
        return False
    if _OVERVIEW_QUERY_RE.search(message) or _ARITHMETIC_ONLY_RE.match(message):
        return False
    if any(kw in message.lower() for kw in OFF_TOPIC_KEYWORDS):
        return False
    return bool(_VAGUE_PRONOUN_RE.search(message)) or len(message.split()) <= 7


def _format_page_context_line(page_context: dict[str, Any] | None) -> str:
    if not page_context or not isinstance(page_context, dict):
        return ""
    ptype = str(page_context.get("type", "")).lower()
    if ptype == "product":
        name = str(page_context.get("name") or page_context.get("label") or "").strip()
        pillar = str(page_context.get("pillar") or "").strip()
        if name:
            return f"Visitor is currently viewing the **{name}** product page ({pillar or 'ReHAX'})."
    elif ptype == "pillar":
        pillar = str(page_context.get("label") or page_context.get("pillar") or "").strip()
        if pillar:
            return f"Visitor is currently viewing the **{pillar}** pillar page."
    elif ptype == "home":
        return "Visitor is currently on the ReHAX Home / Solutions overview page."
    return ""


def _classify_turn_scope(
    message: str,
    history: list[dict[str, Any]],
    kb: dict[str, Any],
    products_out: list[dict[str, Any]],
    reply_lower: str,
    page_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    msg_lower = message.lower()
    is_off_topic = (
        any(kw in msg_lower for kw in OFF_TOPIC_KEYWORDS)
        or bool(_ARITHMETIC_ONLY_RE.match(message))
        or (
            not products_out
            and any(
                phrase in reply_lower
                for phrase in (
                    "exclusively",
                    "unrelated",
                    "only discuss rehax",
                    "cannot assist with",
                    "not able to help",
                    "can't help with",
                    "beyond rehax",
                )
            )
        )
    )
    if is_off_topic:
        return {"scope": "off_topic", "products": [], "models": [], "pillar": None}

    msg_prods, msg_models = _extract_products_and_models(message, kb)
    msg_pillar = _detect_pillar(message)

    if len(msg_prods) >= 2:
        return {"scope": "comparison", "products": msg_prods[:2], "models": [], "pillar": None}
    if len(msg_prods) == 1 and (
        len(msg_models) >= 2
        or ("compare" in msg_lower and len(msg_prods[0].get("models", [])) >= 2)
    ):
        models = msg_models[:2] if len(msg_models) >= 2 else [m["model_name"] for m in msg_prods[0].get("models", [])[:2]]
        return {"scope": "comparison", "products": msg_prods[:1], "models": models, "pillar": None}
    if len(msg_prods) == 1:
        return {"scope": "single_product", "products": msg_prods, "models": msg_models, "pillar": None}

    if msg_pillar and not _OVERVIEW_QUERY_RE.search(message):
        return {"scope": "pillar", "products": [], "models": [], "pillar": msg_pillar}

    if _OVERVIEW_QUERY_RE.search(message):
        return {"scope": "overview", "products": [], "models": [], "pillar": None}

    # Resolve pronoun/follow-up turn from recent user/assistant turns or output cards
    if len(products_out) == 1:
        matched_out, _ = _extract_products_and_models(products_out[0].get("name", ""), kb)
        if len(matched_out) == 1:
            return {"scope": "single_product", "products": matched_out, "models": [], "pillar": None}

    for item in reversed(history[-4:]):
        hist_prods, hist_models = _extract_products_and_models(str(item.get("content", "")), kb)
        if len(hist_prods) >= 2:
            return {"scope": "comparison", "products": hist_prods[:2], "models": [], "pillar": None}
        if len(hist_prods) == 1:
            return {"scope": "single_product", "products": hist_prods, "models": hist_models, "pillar": None}

    if page_context and isinstance(page_context, dict):
        ptype = str(page_context.get("type", "")).lower()
        if ptype == "product":
            page_name = str(page_context.get("name") or page_context.get("label") or "")
            page_prods, page_models = _extract_products_and_models(page_name, kb)
            if len(page_prods) >= 1:
                return {"scope": "single_product", "products": page_prods[:1], "models": page_models, "pillar": None}
        elif ptype == "pillar":
            page_pillar = _detect_pillar(str(page_context.get("pillar") or page_context.get("label") or ""))
            if page_pillar:
                return {"scope": "pillar", "products": [], "models": [], "pillar": page_pillar}

    return {"scope": "overview", "products": [], "models": [], "pillar": None}


def _refine_follow_ups(
    raw_follow_ups: list[str],
    message: str,
    history: list[dict[str, Any]],
    kb: dict[str, Any],
    products_out: list[dict[str, Any]],
    reply_lower: str,
    explicit_contact_intent: bool,
    page_context: dict[str, Any] | None = None,
) -> list[str]:
    """Validate and enforce SEPAL-style topic-locked, non-repeating follow-ups."""
    scope_info = _classify_turn_scope(
        message, history, kb, products_out, reply_lower, page_context=page_context
    )
    scope = scope_info["scope"]
    target_prods: list[dict[str, Any]] = scope_info["products"]
    target_models: list[str] = scope_info["models"]
    target_pillar: str | None = scope_info["pillar"]

    asked_texts = [
        str(item.get("content", "")).strip()
        for item in history
        if str(item.get("role", "")).lower() == "user" and str(item.get("content", "")).strip()
    ]
    if message.strip():
        asked_texts.append(message.strip())

    # Only check sub-topic tag repeats against prior questions on the same product/comparison/pillar
    target_pid_set = {p.get("id") for p in target_prods if p.get("id")}
    scoped_asked_texts: list[str] = []
    for txt in asked_texts:
        txt_prods, _ = _extract_products_and_models(txt, kb)
        txt_pids = {p.get("id") for p in txt_prods if p.get("id")}
        if scope == "single_product" and target_pid_set and (txt_pids == target_pid_set or not txt_pids):
            scoped_asked_texts.append(txt)
        elif scope == "comparison" and target_pid_set and (txt_pids & target_pid_set):
            scoped_asked_texts.append(txt)
        elif scope == "pillar" and target_pillar and _detect_pillar(txt) == target_pillar:
            scoped_asked_texts.append(txt)

    # Ignore product/pillar name tokens during repeat overlap checks so sub-topics decide uniqueness
    ignore_tokens: set[str] = set()
    for p in target_prods:
        ignore_tokens |= _core_tokens(_display_name(p))
        ignore_tokens |= _core_tokens(p.get("name", ""))
    for m in target_models:
        ignore_tokens |= _core_tokens(m)
    if target_pillar:
        ignore_tokens |= _core_tokens(target_pillar)

    if scope == "off_topic":
        return list(_ENTRY_PILLAR_FOLLOWUPS)

    if scope == "overview":
        asked_pillars = {_detect_pillar(t) for t in asked_texts} - {None}
        candidates = [
            pill
            for pill in _ENTRY_PILLAR_FOLLOWUPS
            if _detect_pillar(pill) not in asked_pillars
        ]
        # Top up with grounded pillar-specific deep dives if user already explored some pillars
        for pill_name, deep_list in _PILLAR_FOLLOWUPS.items():
            if len(candidates) >= 3:
                break
            if pill_name not in asked_pillars:
                candidates.append(deep_list[0])
        for pill_list in _PILLAR_FOLLOWUPS.values():
            for q in pill_list:
                if len(candidates) >= 3:
                    break
                if q not in candidates and not _is_repeated_question(q, asked_texts):
                    candidates.append(q)
        return candidates[:3]

    def _is_valid_candidate(cand: str) -> bool:
        c = cand.strip()
        if not c or len(c.split()) > 10:
            return False
        if _RIYA_VOICE_RE.search(c):
            return False
        if not explicit_contact_intent and _PUSHY_SALES_RE.search(c):
            return False
        if _OVERVIEW_QUERY_RE.search(c):
            return False

        cand_prods, cand_models = _extract_products_and_models(c, kb)
        cand_pids = {p.get("id") for p in cand_prods}

        if scope == "single_product":
            active = target_prods[0]
            if cand_pids != {active.get("id")}:
                return False
            # Require sub-topic depth rather than repeating generic "tell me about X"
            if _is_repeated_question(
                c, asked_texts, scoped_asked_texts=scoped_asked_texts, ignore_tokens=ignore_tokens
            ):
                return False
            return True

        if scope == "comparison":
            allowed_pids = {p.get("id") for p in target_products_or_empty(target_prods)}
            if not cand_pids or not cand_pids.issubset(allowed_pids):
                return False
            if target_models and len(target_models) >= 2:
                m_short = [m.replace(" SERIES", "").lower() for m in target_models]
                c_low = c.lower()
                if not any(ms in c_low for ms in m_short) and len(cand_models) == 0:
                    return False
            if _is_repeated_question(
                c, asked_texts, scoped_asked_texts=scoped_asked_texts, ignore_tokens=ignore_tokens
            ):
                return False
            return True

        if scope == "pillar" and target_pillar:
            if cand_prods and any(not _product_belongs_to_pillar(p, target_pillar) for p in cand_prods):
                return False
            cand_pill = _detect_pillar(c)
            if cand_pill and cand_pill != target_pillar:
                return False
            if not cand_prods and cand_pill != target_pillar:
                return False
            if _is_repeated_question(
                c, asked_texts, scoped_asked_texts=scoped_asked_texts, ignore_tokens=ignore_tokens
            ):
                return False
            return True

        return not _is_repeated_question(c, asked_texts)

    # Deduplicate and keep valid Gemini suggestions first
    chosen: list[str] = []
    chosen_tags: set[str] = set()
    for raw in raw_follow_ups:
        clean = raw.strip().rstrip(" ")
        if not clean or clean in chosen:
            continue
        if not _is_valid_candidate(clean):
            continue
        tags = _extract_subtopics(clean)
        if scope == "single_product" and tags and tags.issubset(chosen_tags):
            continue
        chosen.append(clean)
        chosen_tags |= tags
        if len(chosen) == 3:
            return chosen

    # Deterministic grounded fallback pool for remaining slots
    if scope == "single_product":
        pool = _build_single_product_followups(target_prods[0])
    elif scope == "comparison":
        pool = _build_comparison_followups(target_prods, target_models)
    elif scope == "pillar" and target_pillar:
        pool = list(_PILLAR_FOLLOWUPS.get(target_pillar, ()))
    else:
        pool = list(_ENTRY_PILLAR_FOLLOWUPS)

    for fallback_q in pool:
        if len(chosen) == 3:
            break
        if fallback_q in chosen:
            continue
        if _is_repeated_question(
            fallback_q,
            asked_texts,
            scoped_asked_texts=scoped_asked_texts,
            ignore_tokens=ignore_tokens,
        ):
            continue
        tags = _extract_subtopics(fallback_q)
        if scope == "single_product" and tags and tags.issubset(chosen_tags):
            continue
        chosen.append(fallback_q)
        chosen_tags |= tags

    # Last-resort fill from the same scoped pool (if user exhausted almost every sub-topic)
    for fallback_q in pool:
        if len(chosen) == 3:
            break
        if fallback_q not in chosen and fallback_q.lower() != message.lower():
            chosen.append(fallback_q)

    return chosen[:3]


def target_products_or_empty(prods: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return prods or []


@lru_cache(maxsize=1)
def _load_kb() -> dict[str, Any]:
    if not KNOWLEDGE_BASE_PATH.exists():
        return {"company_info": {}, "rehabilitation_pathways": {}, "products": []}
    return json.loads(KNOWLEDGE_BASE_PATH.read_text(encoding="utf-8"))


def _format_history(history: list[dict[str, Any]]) -> str:
    if not history:
        return "No prior conversation history."
    recent = history[-12:]
    lines = []
    for item in recent:
        role = str(item.get("role", "user")).upper()
        content = str(item.get("content", "")).strip()
        if content:
            lines.append(f"{role}: {content}")
    return "\n".join(lines) if lines else "No prior conversation history."


def _build_retrieval_query(
    message: str,
    history: list[dict[str, Any]],
    page_context: dict[str, Any] | None = None,
    kb: dict[str, Any] | None = None,
) -> str:
    """Enrich vague/pronoun queries with page_context or recent conversation context for accurate vector search."""
    active_kb = kb or _load_kb()
    if page_context and isinstance(page_context, dict) and _is_vague_or_pronoun_query(message, active_kb):
        page_label = str(
            page_context.get("name") or page_context.get("pillar") or page_context.get("label") or ""
        ).strip()
        if page_label and page_context.get("type") in ("product", "pillar"):
            return f"{page_label} {message}"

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
    message: str = "",
    history: list[dict[str, Any]] | None = None,
    page_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Normalize structured Gemini output for both backend schema and React ProductCard."""
    kb = _load_kb()
    hist = history or []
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
            for phrase in (
                "exclusively",
                "unrelated",
                "only discuss rehax",
                "cannot assist with",
                "not able to help",
                "can't help with",
                "beyond rehax",
            )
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

    raw_follow_ups = [q.strip() for q in parsed.follow_up_questions if q.strip()]
    follow_ups = _refine_follow_ups(
        raw_follow_ups=raw_follow_ups,
        message=message,
        history=hist,
        kb=kb,
        products_out=products_out,
        reply_lower=reply_lower,
        explicit_contact_intent=explicit_contact_intent,
        page_context=page_context,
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
    page_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Return a clean, polite B2B response grounded in rehax_knowledge_base.json when models saturate."""
    kb = _load_kb()
    combined_q = f"{message} " + " ".join(str(h.get("content", "")) for h in history[-2:])
    if page_context and isinstance(page_context, dict) and _is_vague_or_pronoun_query(message, kb):
        combined_q = f"{page_context.get('name', '')} {page_context.get('pillar', '')} {combined_q}"
    q_lower = message.lower()
    combined_lower = combined_q.lower()

    if any(kw in q_lower for kw in OFF_TOPIC_KEYWORDS) or _ARITHMETIC_ONLY_RE.match(message):
        reply_txt = (
            "Hi, I'm **Riya** from the ReHAX™ team, and I focus exclusively on our clinical "
            "rehabilitation equipment, recovery solutions, and facility enquiries.\n\n"
            "I'm not able to help with unrelated requests, but I'd be glad to guide you through "
            "our **Neuro Rehabilitation**, **Sports & Advanced Wellness**, or **Spinal Rehabilitation** systems."
        )
        return {
            "reply": reply_txt,
            "recommended_products": [],
            "follow_up_questions": _refine_follow_ups(
                [], message, history, kb, [], reply_txt.lower(), False
            ),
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
        reply_txt = (
            "Pricing depends on your facility configuration, selected model variant, and clinical setup, "
            "so we prepare tailored quotes for each center.\n\n"
            f"• **Phone:** `{phone}`\n"
            f"• **Email:** `{email}`\n"
            f"• **Facility:** {address}\n\n"
            "Please share your details below and our team will get right back to you."
        )
        return {
            "reply": reply_txt,
            "recommended_products": cards,
            "follow_up_questions": _refine_follow_ups(
                [], message, history, kb, cards, reply_txt.lower(), True, page_context=page_context
            ),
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

        reply_txt = (
            "Here are the key details and specifications for the ReHAX™ systems you're looking at:\n\n"
            + "\n".join(bullets)
        )
        return {
            "reply": reply_txt,
            "recommended_products": cards,
            "follow_up_questions": _refine_follow_ups(
                [], message, history, kb, cards, reply_txt.lower(), False, page_context=page_context
            ),
            "show_contact_card": False,
            "sources": [],
        }

    pillars = kb.get("company_info", {}).get("clinical_pillars", [])
    pillar_lines = "\n".join(
        f"• **{p['name']}**: {p['description']}" for p in pillars
    )
    reply_txt = (
        "ReHAX™ organizes its **19 rehabilitation product lines (28 models)** across three clinical pillars:\n\n"
        f"{pillar_lines}"
    )
    return {
        "reply": reply_txt,
        "recommended_products": [],
        "follow_up_questions": _refine_follow_ups(
            [], message, history, kb, [], reply_txt.lower(), False, page_context=page_context
        ),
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


def generate_chat_response(
    message: str,
    history: list[dict[str, Any]] | None = None,
    page_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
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

    kb = _load_kb()
    explicit_contact_intent = has_explicit_contact_intent(clean_message)

    retrieval_query = _build_retrieval_query(clean_message, hist, page_context=page_context, kb=kb)
    try:
        hits = query_catalogue(retrieval_query, top_k=8)
    except Exception as exc:
        logger.warning("Vector retrieval failed; falling back to JSON KB: %s", exc)
        return _build_kb_fallback_response(clean_message, hist, page_context=page_context)

    context_text = _format_context(hits)
    history_text = _format_history(hist)
    page_context_line = _format_page_context_line(page_context)
    page_context_block = f"[CURRENT PAGE CONTEXT]\n{page_context_line}\n\n" if page_context_line else ""

    asked_user_questions = [
        str(item.get("content", "")).strip()
        for item in hist
        if str(item.get("role", "")).lower() == "user" and str(item.get("content", "")).strip()
    ]
    asked_block = (
        "\n".join(f"- {q}" for q in asked_user_questions)
        if asked_user_questions
        else "None yet."
    )

    user_prompt = (
        f"{page_context_block}"
        f"CONVERSATION HISTORY:\n{history_text}\n\n"
        f"ALREADY ASKED USER QUESTIONS (DO NOT REPEAT THESE OR THEIR SUB-TOPICS IN follow_up_questions):\n{asked_block}\n\n"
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
                return _build_kb_fallback_response(
                    clean_message, hist, hits, page_context=page_context
                )

        if response is not None or (time.monotonic() - start_ts >= max_llm_budget_seconds):
            break
        if round_idx < len(retry_delays):
            time.sleep(retry_delays[round_idx])

    if response is None:
        logger.warning("All Gemini generation models saturated after retries; using grounded KB fallback.")
        return _build_kb_fallback_response(clean_message, hist, hits, page_context=page_context)

    try:
        parsed: ChatResponseSchema | None = getattr(response, "parsed", None)
        if parsed is None:
            raw_text = getattr(response, "text", "") or ""
            parsed = ChatResponseSchema.model_validate_json(raw_text)
        return _normalize_response(
            parsed,
            explicit_contact_intent=explicit_contact_intent,
            message=clean_message,
            history=hist,
            page_context=page_context,
        )
    except Exception as exc:
        logger.warning("Failed to parse structured Gemini response; using grounded KB fallback: %s", exc)
        return _build_kb_fallback_response(clean_message, hist, hits, page_context=page_context)

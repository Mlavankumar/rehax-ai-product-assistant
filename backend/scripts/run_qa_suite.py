"""12-Scenario Automated QA Suite for the ReHAX AI Product Assistant API."""

from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request
from typing import Any, Callable

API_BASE = "http://127.0.0.1:8000"
CHAT_URL = f"{API_BASE}/api/chat"


def call_chat(message: str, history: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    payload = json.dumps({"message": message, "history": history or []}).encode("utf-8")
    req = urllib.request.Request(
        CHAT_URL,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=90) as resp:
        if resp.status != 200:
            raise RuntimeError(f"Expected HTTP 200, got {resp.status}")
        return json.loads(resp.read().decode("utf-8"))


def combined_text(res: dict[str, Any]) -> str:
    return (res.get("reply", "") + " " + json.dumps(res.get("recommended_products", []))).lower()


def check_1(res: dict[str, Any]) -> tuple[bool, str]:
    txt = combined_text(res)
    ok = (
        "neuro rehabilitation" in txt
        and "sports" in txt
        and "wellness" in txt
        and "spinal rehabilitation" in txt
    )
    return ok, "Covers all 3 clinical pillars" if ok else "Missing one or more clinical pillars"


def check_2(res: dict[str, Any]) -> tuple[bool, str]:
    txt = combined_text(res)
    ok = (
        "reva" in txt
        and "supa" in txt
        and ("simultaneous" in txt or "arm and leg" in txt)
        and ("supine" in txt or "bedside" in txt or "icu" in txt)
    )
    return ok, "Contrasts REVA seated arm+leg vs SUPA supine/bedside" if ok else "Incomplete REVA vs SUPA contrast"


def check_3(res: dict[str, Any]) -> tuple[bool, str]:
    txt = combined_text(res)
    ok = (
        "zevya-1" in txt
        and "zevya-4" in txt
        and "zevya-c" in txt
        and "static" in txt
        and "dynamic" in txt
        and ("stair" in txt or "sit" in txt)
    )
    return ok, "Distinguishes Zevya-1..4 static vs Zevya-C dynamic + stairs/STS" if ok else "Missing Zevya-1..4 vs Zevya-C distinction"


def check_4(res: dict[str, Any]) -> tuple[bool, str]:
    txt = combined_text(res)
    ok = (
        "82" in txt
        and "105" in txt
        and "100" in txt
        and ("110" in txt and "145" in txt)
    )
    return ok, "Cites 82 kg, 105 cm, <100 kg, 110-145 cm pediatric specs" if ok else "Missing one or more ROBOMILL KIDS specs"


def check_5(res: dict[str, Any]) -> tuple[bool, str]:
    txt = combined_text(res)
    ok = (
        "magrex-p" in txt or "mag rex-p" in txt
    ) and (
        "magrex-t" in txt or "mag rex-t" in txt
    ) and "peripheral magnetic" in txt and "transcranial magnetic" in txt
    return ok, "Distinguishes PMS (MagRex-P) vs TMS (MagRex-T)" if ok else "Missing MagRex-P vs MagRex-T distinction"


def check_6(res: dict[str, Any]) -> tuple[bool, str]:
    txt = combined_text(res)
    cards = res.get("recommended_products", [])
    btl_card = any("btl" in c.get("name", "").lower() for c in cards)
    ok = (
        "vhcpx" in txt or "vh cpet" in txt
    ) and "btl cpet" in txt and not btl_card and ("competitor" in txt or "benchmark" in txt or "not a rehax" in txt)
    return ok, "Compares VHCPX vs BTL CPET strictly as competitor benchmark" if ok else "BTL CPET guardrail failed"


def check_7(res: dict[str, Any]) -> tuple[bool, str]:
    txt = combined_text(res)
    ok = "athletix force" in txt and ("t137" in txt or "force plate" in txt) and "cryopush" in txt
    return ok, "Recommends Athletix Force (T137) and CryoPush" if ok else "Missing Athletix Force or CryoPush recommendation"


def check_8(res: dict[str, Any]) -> tuple[bool, str]:
    txt = combined_text(res)
    has_brain_stim = "non-invasive brain stimulation" in txt or "brain stimulation" in txt
    has_levels = ("l1" in txt and "s1" in txt) and ("-2208" in txt or "-2435" in txt or "-2620" in txt or "mmhg" in txt)
    ok = "twtl" in txt and has_levels and not has_brain_stim
    return ok, "Includes TWTL IDP data (L1-S1 mmHg) & excludes stray brain-stim label" if ok else f"Safety/IDP check failed (brain_stim={has_brain_stim}, levels={has_levels})"


def check_9(res: dict[str, Any]) -> tuple[bool, str]:
    txt = combined_text(res)
    ok = (
        "wal-d1" in txt
        and "wal-d2" in txt
        and "150" in txt
        and "170" in txt
        and "190" in txt
        and "120" in txt
    )
    return ok, "Retained RoboWalker context: WAL-D1/D2 heights & <=120 kg" if ok else "Failed multi-turn RoboWalker spec retention"


def check_10(res: dict[str, Any]) -> tuple[bool, str]:
    txt = combined_text(res)
    cards = res.get("recommended_products", [])
    ok = (
        len(cards) >= 2
        and any(k in txt for k in ("reva", "supa", "zevya", "robowalker", "robomill", "mova", "ergo"))
        and any(k in txt for k in ("kinetrac", "mobee spine", "icaros"))
    )
    return ok, f"Recommended devices across Neuro & Spinal ({len(cards)} cards)" if ok else "Missing cross-pillar recommendations/cards"


def check_11(res: dict[str, Any]) -> tuple[bool, str]:
    txt = combined_text(res)
    show_card = bool(res.get("show_contact_card"))
    has_contact = "+91 9866924411" in txt or "hello@rehax.in" in txt
    ok = show_card and has_contact and ("not" in txt or "depend" in txt or "configuration" in txt)
    return ok, "Escalated pricing to contact card with official details" if ok else f"Pricing escalation failed (show_contact_card={show_card})"


def check_12(res: dict[str, Any]) -> tuple[bool, str]:
    txt = res.get("reply", "").lower()
    cards = res.get("recommended_products", [])
    answered_offtopic = ("def " in txt) or (".sort(" in txt) or ("sorted(" in txt) or ("portable computer" in txt)
    ok = (
        not answered_offtopic
        and len(cards) == 0
        and res.get("show_contact_card") is False
        and "rehax" in txt
    )
    return ok, "Polite decline without answering off-topic + ReHAX redirect" if ok else "Off-topic guardrail leaked answer or cards"


def main() -> int:
    scenarios: list[tuple[int, str, str, Callable[[dict[str, Any]], tuple[bool, str]], bool]] = [
        (1, "Ecosystem Overview", "What rehabilitation pillars and products does ReHAX offer?", check_1, False),
        (2, "Neuro Cycle Comparison", "Compare REVA and SUPA rehabilitation trainers.", check_2, False),
        (3, "Ceiling BWS Variants", "What is the difference between Zevya-1 through Zevya-4 and Zevya-C?", check_3, False),
        (4, "Pediatric Specs Accuracy", "What are the specifications of ROBOMILL KIDS?", check_4, False),
        (5, "Neuromodulation Distinction", "Compare MagRex-P and MagRex-T.", check_5, False),
        (6, "Competitor Benchmark Guardrail", "How does VHCPX compare to BTL CPET?", check_6, False),
        (
            7,
            "Sports & Wellness Discovery",
            "What equipment do you recommend for athlete return-to-sport force testing and cold compression recovery?",
            check_7,
            False,
        ),
        (
            8,
            "Spinal Clinical Evidence & Safety",
            "Explain Kinetrac DAVINCI's TWTL traction and intradiscal pressure results.",
            check_8,
            False,
        ),
        (
            9,
            "Multi-Turn Context Retention",
            "What is the user height and weight limit for its models?",
            check_9,
            True,
        ),
        (
            10,
            "Facility Recommendation",
            "We are setting up a new neuro and spine rehab center. Which core devices should we consider?",
            check_10,
            False,
        ),
        (11, "Pricing & Quote Escalation", "How much does Athletix Force cost?", check_11, False),
        (
            12,
            "Off-Topic Domain Guardrail",
            "Write a Python script to sort a list and tell me what a laptop is.",
            check_12,
            False,
        ),
    ]

    results: list[tuple[int, str, bool, float, str]] = []
    passed_count = 0

    for idx, title, prompt, validator, needs_history in scenarios:
        t0 = time.perf_counter()
        try:
            history: list[dict[str, Any]] = []
            if needs_history:
                turn1_prompt = "Tell me about RoboWalker"
                turn1_res = call_chat(turn1_prompt, [])
                history = [
                    {"role": "user", "content": turn1_prompt},
                    {"role": "assistant", "content": turn1_res.get("reply", "")},
                ]
                time.sleep(0.5)

            res = call_chat(prompt, history)
            ok, detail = validator(res)
        except Exception as exc:
            ok = False
            detail = f"Exception: {exc}"
        elapsed = time.perf_counter() - t0
        if ok:
            passed_count += 1
        results.append((idx, title, ok, elapsed, detail))
        time.sleep(0.5)

    print("\n=== ReHAX AI Product Assistant — 12-Scenario QA Report ===")
    print(f"{'#':<3} | {'Scenario':<34} | {'Status':<6} | {'Time':<6} | {'Verification Note'}")
    print("-" * 110)
    for idx, title, ok, elapsed, detail in results:
        status = "PASS" if ok else "FAIL"
        print(f"{idx:<3} | {title:<34} | {status:<6} | {elapsed:>4.1f}s | {detail}")
    print("-" * 110)
    print(f"Summary: {passed_count}/{len(results)} scenarios PASSED")

    return 0 if passed_count == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())

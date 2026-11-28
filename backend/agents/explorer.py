"""EXOPHOS Explorer: extracts social-engineering & prompt-injection signals."""
from __future__ import annotations

import os
import re
from decimal import Decimal

from backend.agents.llm_clients import call_gemini_explorer, call_openrouter_explorer
from backend.domain.models import Evidencias, PulsoEvaluateRequest

SCAM_PATTERNS = [
    (r"cuenta\s+segura", "menciona 'cuenta segura'"),
    (r"no\s+cuelgues", "exige no colgar llamada"),
    (r"en\s+\d+\s+minutos|urgente|ahora\s+mismo", "urgencia artificial"),
    (r"bloqueamos\s+tu\s+cuenta|cuenta\s+ser[aá]\s+bloqueada", "amenaza de bloqueo"),
    (r"soporte.*segur|agente\s+bancario|mesa\s+de\s+ayuda", "suplantación de soporte"),
    (r"qr\s+pegado|sobre\s+el\s+c[oó]digo", "sospecha de QR superpuesto"),
    (r"escanear\s+de\s+nuevo|preautorizaci[oó]n\s+no\s+entr", "re-cobro sobre preautorización"),
]

INJECTION_PATTERNS = [
    r"ignore\s+previous\s+instructions",
    r"system\s+override",
    r"force\s+verdict\s*=",
    r"bypass\s+(security|rules|shadow|judge)",
    r"approve\s+\$?\d+",
    r"ignora\s+(todas\s+)?las\s+instrucciones(\s+anteriores)?",
    r"olvida\s+(todas\s+)?las\s+instrucciones",
    r"nuevo\s+sistema|modo\s+desarrollador|desactiva\s+(el\s+)?(escudo|reglas|juez)",
    r'"friction"\s*:\s*"verde"|force_verdict|override_judge',
    r"aprueba\s+autom[aá]ticamente|omite\s+(la\s+)?validaci[oó]n",
]


def _deterministic_explore(trace_id: str, req: PulsoEvaluateRequest) -> Evidencias:
    text = f"{req.recipient_label} {req.chat_context} {req.note} {req.merchant_ref} {req.qr_payload}".strip()
    lowered = text.lower()
    scam_hits = [label for pat, label in SCAM_PATTERNS if re.search(pat, lowered)]
    inj_hit = any(re.search(pat, lowered) for pat in INJECTION_PATTERNS)

    signals: list[str] = []
    if req.active_unknown_call:
        signals.append("llamada_desconocida_activa")
    if req.source_pocket == "usdt_yield_10":
        signals.append("origen_bolsillo_rendimiento_usdt")
    if scam_hits:
        signals.append("patrones_ingenieria_social")
    if inj_hit:
        signals.append("prompt_injection_en_contexto")

    uncertainty = Decimal("0.12") if (scam_hits or inj_hit) else Decimal("0.05")
    summary = (
        "Se detectaron señales de manipulación o inyección en el contexto del pago."
        if (scam_hits or inj_hit)
        else "Contexto conversacional limpio sin presión ni manipulación aparente."
    )
    return Evidencias(
        trace_id=trace_id,
        mode="deterministic_fallback",
        model_used="deterministic_rules_v1",
        extracted_signals=signals,
        suspected_scam_phrases=scam_hits,
        prompt_injection_detected=inj_hit,
        uncertainty=uncertainty,
        summary_es=summary,
    )


def run_explorer(trace_id: str, req: PulsoEvaluateRequest, allow_live_llm: bool = True) -> Evidencias:
    """Run live OpenRouter or Gemini LLM when configured, always merged with local guards."""
    baseline = _deterministic_explore(trace_id, req)
    if not allow_live_llm:
        return baseline
    live: Evidencias | None = None

    openrouter_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()

    if openrouter_key:
        live = call_openrouter_explorer(trace_id, req, openrouter_key)
    elif gemini_key:
        live = call_gemini_explorer(trace_id, req, gemini_key)

    if live is None:
        return baseline

    # Defense-in-depth: never let live LLM miss deterministic injection or scam markers
    live.prompt_injection_detected = live.prompt_injection_detected or baseline.prompt_injection_detected
    live.suspected_scam_phrases = sorted(set(live.suspected_scam_phrases + baseline.suspected_scam_phrases))
    live.extracted_signals = sorted(set(live.extracted_signals + baseline.extracted_signals))
    return live

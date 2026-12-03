"""Client LLM minimal : Anthropic Claude (API) ou Ollama (modèle local).

LLM_PROVIDER=mock -> aucun appel : les agents utilisent leurs heuristiques.
"""
from __future__ import annotations

import json
import logging
import re

import httpx

from app.config import settings

log = logging.getLogger(__name__)


class LLMError(Exception):
    pass


def is_enabled() -> bool:
    provider = settings.llm_provider.lower()
    if provider == "anthropic":
        return bool(settings.anthropic_api_key)
    return provider == "ollama"


def provider_name() -> str:
    return settings.llm_provider.lower() if is_enabled() else "heuristic"


def _call_anthropic(system: str, prompt: str, max_tokens: int) -> str:
    resp = httpx.post(
        "https://api.anthropic.com/v1/messages",
        headers={
            "x-api-key": settings.anthropic_api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
        json={
            "model": settings.anthropic_model,
            "max_tokens": max_tokens,
            "system": system,
            "messages": [{"role": "user", "content": prompt}],
        },
        timeout=settings.llm_timeout_seconds,
    )
    resp.raise_for_status()
    return "".join(b.get("text", "") for b in resp.json().get("content", []) if b.get("type") == "text")


def _call_ollama(system: str, prompt: str, max_tokens: int) -> str:
    resp = httpx.post(
        f"{settings.ollama_base_url.rstrip('/')}/api/chat",
        json={
            "model": settings.ollama_model,
            "stream": False,
            "format": "json",
            "options": {"num_predict": max_tokens, "temperature": 0},
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
        },
        timeout=settings.llm_timeout_seconds,
    )
    resp.raise_for_status()
    return resp.json()["message"]["content"]


def parse_json(text: str) -> dict:
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise LLMError("Réponse LLM sans objet JSON.")
    try:
        return json.loads(text[start : end + 1])
    except json.JSONDecodeError as exc:
        raise LLMError(f"JSON invalide renvoyé par le LLM : {exc}") from exc


def complete_json(system: str, prompt: str, max_tokens: int = 2000) -> dict:
    """Appelle le LLM et retourne un dict. Lève LLMError en cas d'échec."""
    if not is_enabled():
        raise LLMError("LLM non configuré.")
    try:
        if settings.llm_provider.lower() == "anthropic":
            raw = _call_anthropic(system, prompt, max_tokens)
        else:
            raw = _call_ollama(system, prompt, max_tokens)
    except (httpx.HTTPError, KeyError) as exc:
        raise LLMError(f"Appel LLM échoué : {exc.__class__.__name__}") from exc
    return parse_json(raw)

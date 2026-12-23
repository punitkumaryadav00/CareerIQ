"""Configurable LLM provider interface with explicit user consent enforcement."""
from __future__ import annotations

import json
import logging
from typing import Any, Dict, Optional

import httpx

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class LLMProviderInterface:
    """Abstraction over Gemini, OpenAI, and transparent local NLP fallback."""

    def status(self) -> Dict[str, Any]:
        settings = get_settings()
        provider = settings.llm_provider.lower()
        has_gemini = bool(settings.gemini_api_key)
        has_openai = bool(settings.openai_api_key)
        effective = "local"
        if provider == "gemini" and has_gemini:
            effective = "gemini"
        elif provider == "openai" and has_openai:
            effective = "openai"
        return {
            "configured_provider": provider,
            "effective_provider": effective,
            "external_llm_available": has_gemini or has_openai,
            "consent_required_for_external": True,
        }

    def generate_text(
        self,
        prompt: str,
        system_prompt: str = "You are CareerIQ, a helpful and transparent career intelligence assistant.",
        allow_external: bool = False,
        user_consented: bool = False,
    ) -> Optional[Dict[str, Any]]:
        """Invoke an external LLM ONLY when configured AND user explicitly consented."""
        if not allow_external or not user_consented:
            return None

        settings = get_settings()
        provider = settings.llm_provider.lower()

        if provider == "gemini" and settings.gemini_api_key:
            return self._call_gemini(prompt, system_prompt, settings.gemini_api_key, settings.gemini_model)
        if provider == "openai" and settings.openai_api_key:
            return self._call_openai(prompt, system_prompt, settings.openai_api_key, settings.openai_model)
        return None

    def _call_gemini(self, prompt: str, system_prompt: str, api_key: str, model: str) -> Optional[Dict[str, Any]]:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            resp = httpx.post(
                url,
                params={"key": api_key},
                json={
                    "system_instruction": {"parts": [{"text": system_prompt}]},
                    "contents": [{"parts": [{"text": prompt}]}],
                },
                timeout=20.0,
            )
            resp.raise_for_status()
            data = resp.json()
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            return {"provider": "gemini", "model": model, "text": text, "is_external_llm": True}
        except Exception as exc:
            logger.warning("Gemini API call failed; falling back to local evaluator: %s", exc)
            return None

    def _call_openai(self, prompt: str, system_prompt: str, api_key: str, model: str) -> Optional[Dict[str, Any]]:
        try:
            resp = httpx.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": 0.4,
                },
                timeout=20.0,
            )
            resp.raise_for_status()
            data = resp.json()
            text = data["choices"][0]["message"]["content"]
            return {"provider": "openai", "model": model, "text": text, "is_external_llm": True}
        except Exception as exc:
            logger.warning("OpenAI API call failed; falling back to local evaluator: %s", exc)
            return None


llm_provider = LLMProviderInterface()

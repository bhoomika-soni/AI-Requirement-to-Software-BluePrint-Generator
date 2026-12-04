from __future__ import annotations
from typing import Optional

from backend.config import get_setting

from .base import LLMClientBase
from .anthropic_client import AnthropicLLMClient


def get_llm_client(provider: Optional[str] = None, **kwargs) -> LLMClientBase:
    """Factory that returns an LLM client based on environment or explicit provider.

    provider: 'anthropic' | 'openai' | 'gemini' or None.
    If None, inspect `MODEL` env var to infer provider.
    """
    # get_setting also reads the project .env file.
    provider = (provider or get_setting("LLM_PROVIDER", "") or get_setting("MODEL", "")).lower()
    if "claude" in provider or provider.startswith("anthropic") or provider == "anthropic":
        return AnthropicLLMClient(**kwargs)

    # Future: add OpenAI and Gemini clients
    raise NotImplementedError(f"No LLM client implemented for provider '{provider}'")

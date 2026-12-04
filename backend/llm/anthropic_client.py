from __future__ import annotations
import json
import logging
import time
from typing import Any, Dict, Optional

from backend.config import get_setting

from .base import LLMClientBase

try:
    import anthropic
except Exception:
    anthropic = None

logger = logging.getLogger(__name__)


class AnthropicLLMClient(LLMClientBase):
    """Adapter for Anthropic's Claude API.

    This implementation wraps the official `anthropic` client when available.
    It adds retry and exponential backoff behavior and attempts simple JSON parsing.
    """

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None, max_retries: int = 1, request_timeout: float = 30.0):
        self.api_key = api_key or get_setting("ANTHROPIC_API_KEY", "")
        self.model = model or get_setting("MODEL", "claude-opus-4-5")
        self.max_retries = int(get_setting("MAX_RETRIES", str(max_retries)))
        self.request_timeout = float(get_setting("REQUEST_TIMEOUT", str(request_timeout)))
        self.max_tokens = int(get_setting("LLM_MAX_TOKENS", "8000"))

        if anthropic is None or not self.api_key:
            logger.warning("LLM disabled: install `anthropic` and set ANTHROPIC_API_KEY. Using templates.")
            self.client = None
        else:
            # Retries are handled below, so the SDK's own retries are turned off.
            self.client = anthropic.Anthropic(api_key=self.api_key, max_retries=0)

    def _call_with_retry(self, func, *args, **kwargs):
        attempt = 0
        base = 0.5
        while True:
            try:
                return func(*args, **kwargs)
            except Exception as e:
                attempt += 1
                if attempt > self.max_retries:
                    logger.exception("LLM call failed after %d attempts", attempt)
                    raise
                # exponential backoff with jitter
                sleep_for = base * (2 ** (attempt - 1))
                sleep_for = sleep_for * (0.8 + 0.4 * (time.time() % 1))
                logger.warning("LLM call failed (attempt %d/%d): %s — retrying in %.2fs", attempt, self.max_retries, e, sleep_for)
                time.sleep(sleep_for)

    def generate_text(self, prompt: str, timeout: Optional[float] = None, **kwargs) -> str:
        if self.client is None:
            raise RuntimeError("Anthropic client unavailable")

        timeout = timeout or self.request_timeout

        def _call():
            response = self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                messages=[{"role": "user", "content": prompt}],
                timeout=timeout,
            )
            return "".join(block.text for block in response.content if block.type == "text")

        return self._call_with_retry(_call)

    def generate_json(self, prompt: str, timeout: Optional[float] = None, **kwargs) -> Dict[str, Any]:
        text = self.generate_text(prompt, timeout=timeout, **kwargs)
        # attempt to find first JSON object in text
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            # try to sanitize: find first { ... }
            start = text.find("{")
            end = text.rfind("}")
            if start != -1 and end != -1 and end > start:
                try:
                    return json.loads(text[start:end+1])
                except Exception:
                    logger.exception("Failed to parse JSON after sanitization")
                    raise ValueError("LLM produced invalid JSON")
            logger.exception("LLM returned non-JSON text and could not sanitize")
            raise ValueError("LLM produced non-JSON response")

    def validate_response(self, response: Any, schema: Optional[Dict[str, Any]] = None) -> bool:
        # basic validation: if schema provided, ensure required keys exist
        if schema and isinstance(response, dict):
            for k in schema.get("required", []):
                if k not in response:
                    return False
        return True

"""Phase 6 tests for the Anthropic adapter. No network calls are made."""

from types import SimpleNamespace

import pytest

from backend import config
from backend.llm.anthropic_client import AnthropicLLMClient
from backend.llm.client import get_llm_client


@pytest.fixture(autouse=True)
def isolated_settings(monkeypatch):
    monkeypatch.setattr(config, "_ENV_FILE_VALUES", {})
    for name in ("ANTHROPIC_API_KEY", "MODEL", "MAX_RETRIES", "REQUEST_TIMEOUT", "LLM_MAX_TOKENS"):
        monkeypatch.delenv(name, raising=False)


class FakeMessages:
    def __init__(self):
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(content=[SimpleNamespace(type="text", text='Here: {"ok": true}')])


def test_uses_the_messages_api_and_parses_json():
    client = AnthropicLLMClient(api_key="test-key")
    fake = FakeMessages()
    client.client = SimpleNamespace(messages=fake)
    assert client.generate_json("hello", timeout=12) == {"ok": True}
    call = fake.calls[0]
    assert call["messages"] == [{"role": "user", "content": "hello"}]
    assert call["timeout"] == 12 and call["max_tokens"] == 8000


def test_missing_key_fails_immediately_so_templates_are_used():
    client = AnthropicLLMClient()
    assert client.client is None
    with pytest.raises(RuntimeError):
        client.generate_json("hello")


def test_provider_can_come_from_the_env_file(monkeypatch):
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    monkeypatch.setattr(config, "_ENV_FILE_VALUES", {"LLM_PROVIDER": "anthropic"})
    assert isinstance(get_llm_client(), AnthropicLLMClient)

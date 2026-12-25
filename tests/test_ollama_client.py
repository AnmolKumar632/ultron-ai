from types import SimpleNamespace

import core.model_clients.ollama_client as ollama_module
from core.model_clients.ollama_client import OllamaClient


class FakeOllamaClient:
    def __init__(self, available=True, text="Local response"):
        self.available = available
        self.text = text

    def list(self):
        if not self.available:
            raise RuntimeError("service stopped")
        return SimpleNamespace(
            models=[SimpleNamespace(model="llama3:latest")]
        )

    def chat(self, **kwargs):
        return SimpleNamespace(
            message=SimpleNamespace(content=self.text),
            prompt_eval_count=10,
            eval_count=5,
        )


class FakeOllamaClientWithoutToolSupport(FakeOllamaClient):
    def chat(self, **kwargs):
        if kwargs["tools"]:
            raise RuntimeError("model does not support tools")
        return super().chat(**kwargs)


def test_ollama_missing_model(monkeypatch):
    fake = SimpleNamespace(Client=lambda **kwargs: FakeOllamaClient(False))
    monkeypatch.setattr(ollama_module, "ollama", fake)
    client = OllamaClient()
    assert client.is_available() is False


def test_ollama_mock_generation(monkeypatch):
    fake_sdk = SimpleNamespace(Client=lambda **kwargs: FakeOllamaClient(True))
    monkeypatch.setattr(ollama_module, "ollama", fake_sdk)
    client = OllamaClient()
    result = client.generate_response(
        [{"role": "user", "content": "Hello"}],
        "System prompt",
    )
    assert result.success is True
    assert result.provider == "ollama"
    assert result.response_text == "Local response"


def test_ollama_retries_without_unsupported_tools(monkeypatch):
    fake_sdk = SimpleNamespace(
        Client=lambda **kwargs: FakeOllamaClientWithoutToolSupport(True)
    )
    monkeypatch.setattr(ollama_module, "ollama", fake_sdk)
    client = OllamaClient()

    result = client.generate_response(
        [{"role": "user", "content": "Hello"}],
        "System prompt",
        tools=[{
            "name": "get_time",
            "description": "Get the current time.",
            "parameters": {"type": "object", "properties": {}},
        }],
    )

    assert result.success is True
    assert result.response_text == "Local response"

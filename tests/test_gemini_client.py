from types import SimpleNamespace

import core.model_clients.gemini_client as gemini_module
from core.model_clients.gemini_client import GeminiClient


def test_gemini_missing_key():
    client = GeminiClient(api_key=None)
    assert client.is_available() is False


def test_gemini_mock_generation(monkeypatch):
    fake_response = SimpleNamespace(
        text="A direct response.",
        candidates=[],
        usage_metadata=None,
    )
    fake_models = SimpleNamespace(
        generate_content=lambda **kwargs: fake_response
    )
    fake_client = SimpleNamespace(models=fake_models)
    monkeypatch.setattr(
        gemini_module,
        "genai",
        SimpleNamespace(Client=lambda **kwargs: fake_client),
    )
    monkeypatch.setattr(gemini_module, "types", SimpleNamespace(
        HttpOptions=lambda **kwargs: SimpleNamespace(**kwargs)
    ))
    client = GeminiClient(api_key="test-key")
    result = client.generate_response(
        [{"role": "user", "content": "Hello"}],
        "System prompt",
    )
    assert result.success is True
    assert result.provider == "gemini"
    assert result.response_text == "A direct response."

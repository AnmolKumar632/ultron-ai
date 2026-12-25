from core.model_clients.base_client import ProviderResponse
from core.provider_manager import ProviderManager


class FakeClient:
    def __init__(self, available, result=None):
        self.available = available
        self.result = result

    def is_available(self):
        return self.available

    def generate_response(self, messages, system_prompt, tools=None):
        return self.result


def test_provider_selection_prefers_gemini():
    gemini = FakeClient(True, ProviderResponse(True, "gemini", "Gemini"))
    ollama = FakeClient(True, ProviderResponse(True, "ollama", "Ollama"))
    manager = ProviderManager(gemini, ollama)
    result, fallback = manager.generate([{"role": "user", "content": "Hi"}], "")
    assert result.provider == "gemini"
    assert fallback is False


def test_gemini_to_ollama_fallback():
    gemini = FakeClient(True, ProviderResponse(False, "gemini", error="failed"))
    ollama = FakeClient(True, ProviderResponse(True, "ollama", "Fallback"))
    manager = ProviderManager(gemini, ollama)
    result, fallback = manager.generate([{"role": "user", "content": "Hi"}], "")
    assert result.provider == "ollama"
    assert fallback is True


def test_offline_only_execution():
    gemini = FakeClient(False)
    ollama = FakeClient(True, ProviderResponse(True, "ollama", "Offline"))
    manager = ProviderManager(gemini, ollama)
    result, fallback = manager.generate([{"role": "user", "content": "Hi"}], "")
    assert result.success is True
    assert result.provider == "ollama"
    assert fallback is False


def test_both_providers_unavailable():
    manager = ProviderManager(FakeClient(False), FakeClient(False))
    result, fallback = manager.generate([{"role": "user", "content": "Hi"}], "")
    assert result.success is False
    assert "both" in result.error.lower()

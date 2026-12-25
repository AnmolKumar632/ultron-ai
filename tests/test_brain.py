from core.brain import Brain
from core.conversation import ConversationManager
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


def test_brain_processes_and_stores_response():
    gemini = FakeClient(
        True,
        ProviderResponse(True, "gemini", "The answer is clear."),
    )
    manager = ProviderManager(gemini, FakeClient(False))
    conversation = ConversationManager(max_history=10)
    brain = Brain(manager, conversation)
    result = brain.process("What is AI?")
    assert result.success is True
    assert result.provider_used == "gemini"
    assert len(conversation.get_messages()) == 2


def test_brain_rejects_empty_input():
    brain = Brain(
        ProviderManager(FakeClient(False), FakeClient(False)),
        ConversationManager(),
    )
    result = brain.process("   ")
    assert result.success is False
    assert "provide" in result.error.lower()

import pytest

from core.conversation import ConversationManager


def test_conversation_roles_and_history():
    conversation = ConversationManager(max_history=4)
    conversation.add_message("user", "Hello")
    conversation.add_message("assistant", "Hello.")
    assert conversation.get_messages() == [
        {"role": "user", "content": "Hello"},
        {"role": "assistant", "content": "Hello."},
    ]


def test_conversation_history_limit():
    conversation = ConversationManager(max_history=3)
    for number in range(5):
        conversation.add_message("user", str(number))
    assert conversation.get_messages() == [
        {"role": "user", "content": "2"},
        {"role": "user", "content": "3"},
        {"role": "user", "content": "4"},
    ]


def test_invalid_conversation_message():
    conversation = ConversationManager()
    with pytest.raises(ValueError):
        conversation.add_message("unknown", "text")
    with pytest.raises(ValueError):
        conversation.add_message("user", " ")

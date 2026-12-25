from core.audio_state import VoiceState, VoiceStateMachine


def test_phase6_voice_state_transitions():
    machine = VoiceStateMachine(initial=VoiceState.IDLE)
    assert machine.transition(VoiceState.LISTENING_FOR_WAKE_WORD)
    assert machine.transition(VoiceState.WAKE_WORD_DETECTED)
    assert machine.transition(VoiceState.RECORDING_COMMAND)
    assert machine.transition(VoiceState.PROCESSING_AUDIO)
    assert machine.transition(VoiceState.TRANSCRIBING)
    assert machine.transition(VoiceState.THINKING)
    assert machine.transition(VoiceState.SPEAKING)
    assert machine.transition(VoiceState.LISTENING_FOR_WAKE_WORD)

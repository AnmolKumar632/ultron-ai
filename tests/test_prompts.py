from core.prompts import normalize_voice_response


def test_normalization_preserves_underscores_in_identifiers():
    assert normalize_voice_response("ULTRON_TEST_OK") == "ULTRON_TEST_OK"


def test_normalization_removes_underscore_emphasis():
    assert normalize_voice_response("_italic_ and __bold__") == "italic and bold"

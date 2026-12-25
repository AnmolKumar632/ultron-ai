from core.tts.speech_formatter import SpeechFormatter


def test_markdown_and_percentage_formatting():
    result = SpeechFormatter().format("CPU Usage: **24%** | RAM: **62%**")
    assert "*" not in result
    assert "24 percent" in result
    assert "62 percent" in result


def test_url_and_empty_formatting():
    formatter = SpeechFormatter()
    assert "link" in formatter.format("Visit https://example.com now")
    assert formatter.format("") == ""

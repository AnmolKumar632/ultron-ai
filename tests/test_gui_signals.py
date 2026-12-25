from core.brain import BrainResult
from gui.workers import AIWorker


class FakeBrain:
    def process(self, text):
        return BrainResult(
            success=True,
            response="Mock response",
            provider_used="gemini",
            error=None,
            fallback_used=False,
        )


def test_ai_worker_signal(qtbot):
    worker = AIWorker(FakeBrain(), "Hello")
    results = []
    worker.finished.connect(results.append)
    worker.run()
    assert len(results) == 1
    assert results[0].response == "Mock response"

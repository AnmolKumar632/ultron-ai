# ULTRON AI Release Checklist

- [ ] Run `python main.py --doctor`.
- [ ] Run `python -m pytest -q`.
- [ ] Verify Gemini with a valid key.
- [ ] Verify Ollama service and configured model.
- [ ] Verify microphone and Windows permissions.
- [ ] Verify Edge TTS and offline pyttsx3.
- [ ] Verify GUI startup and shutdown.
- [ ] Verify memory add, search and deletion.
- [ ] Verify low-risk confirmations.
- [ ] Confirm no `.env` or API key is staged.
- [ ] Build with `scripts/build_windows.ps1`.
- [ ] Test the generated executable on a clean Windows 10/11 environment.

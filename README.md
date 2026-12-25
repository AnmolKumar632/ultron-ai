# ULTRON AI

ULTRON AI is a modular hybrid online/offline desktop voice assistant. It includes configuration, logging, connectivity and mode routing, system monitoring, local wake-word detection, microphone recording, voice activity detection, Google Speech Recognition, and local Faster Whisper transcription.

## Architecture

- `config.py` loads typed settings from environment variables and `.env`.
- `core/logger.py` provides console and rotating file logging.
- `core/connectivity.py` checks DNS and HTTPS connectivity.
- `core/mode_router.py` switches between stable ONLINE and OFFLINE modes.
- `core/system_monitor.py` reads CPU, memory, disk, battery, OS, and Python metrics.
- `main.py` performs startup diagnostics and provides text commands.

```text
ultron-ai/
|-- main.py
|-- config.py
|-- requirements.txt
|-- .env.example
|-- README.md
|-- core/
|-- data/
|-- logs/
|-- models/
`-- tests/
```

## Python installation

Install Python 3.11 and ensure `python` is available on `PATH`.

## Windows setup

```powershell
cd "C:\path\to\Ultron AI"
python -m venv venv
venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Environment configuration

Copy `.env.example` to `.env` and adjust values. The Gemini API key is optional in Phase 1.

```powershell
Copy-Item .env.example .env
```

All defaults allow startup without `.env`. Logging writes to `logs/ultron.log` by default.

## Running ULTRON

```powershell
python main.py
```

Commands:

- `status` - display current CPU, memory, and OS information
- `network` - run a fresh network status check
- `mode` - evaluate and display the operating mode
- `exit` - shut down gracefully

## Running tests

```powershell
pytest -v
```

The tests mock DNS, HTTPS, and system-monitoring dependencies, so they do not require internet access.

## Troubleshooting

- **Configuration error:** Correct the reported environment variable in `.env`.
- **Python cannot import dependencies:** Activate the virtual environment and run `pip install -r requirements.txt`.
- **Internet status is unavailable:** Connectivity may be restricted by DNS, firewall, proxy, or HTTPS access. ULTRON will remain offline and continue to start.
- **Logging file cannot be created:** Confirm that the configured `LOG_FILE` parent directory is writable.
- **Battery information is missing:** The monitor reports unavailable battery hardware without failing startup.

## Voice setup

Use Python 3.11 for the most compatible audio and ML dependency set.

```powershell
python -m venv venv
venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

PyAudio uses the Windows microphone device. If installation fails, install a Python 3.11 build first; Windows wheels are not guaranteed for every Python version.

Required microphone settings:

- Mono input
- 16 kHz sample rate
- Default input device or `MICROPHONE_DEVICE_INDEX`
- Windows Settings > Privacy & security > Microphone access enabled

Run the voice engine:

```powershell
python main.py
```

Say `Hey Jarvis` to activate the built-in wake word. ULTRON will record until 1.5 seconds of silence or 15 seconds maximum, then transcribe the command. Press `Ctrl+C` for graceful shutdown.

Run the text-only Phase 1 interface:

```powershell
python main.py --text
```

## Persistent memory (Phase 5)

ULTRON stores long-term memory in a local SQLite database:

```text
data/memory.db
```

The database contains memories, conversation history, user preferences and an audit trail. API keys, passwords and authentication tokens are never stored.

Example memory commands:

```text
memory
memory list
memory search Python
memory preferences
memory clear-session
memory forget <id>
memory clear-all
memory on
memory off
```

Long-term memory is separate from conversation history. `memory clear-session` removes persisted messages for the current session, while `memory clear-all` deletes all long-term memories and requires explicit yes confirmation.

Explicit statements such as "Remember that I prefer Python" are saved only after MemoryPolicy validation. Temporary conversation statements are not automatically promoted to permanent memories. Sensitive values containing passwords, API keys, tokens or credentials are filtered.

Relevant memories are ranked by a transparent combination of keyword relevance, importance, recency and confidence. Only a configurable number are added to the model prompt.

## Natural voice engine (Phase 6)

ULTRON supports:

- Edge TTS online voice: `en-US-ChristopherNeural`
- pyttsx3 offline voice with configurable Windows voice IDs
- pygame playback for Edge TTS
- Automatic fallback from Edge TTS to the offline engine
- Manual provider selection
- Playback stopping and overlapping-speech prevention

Configure TTS in `.env`:

```text
TTS_ENABLED=true
TTS_PREFERRED_PROVIDER=auto
TTS_AUTO_FALLBACK=true
EDGE_TTS_VOICE=en-US-ChristopherNeural
EDGE_TTS_RATE=-5%
EDGE_TTS_PITCH=-8Hz
OFFLINE_SPEECH_RATE=165
OFFLINE_VOICE_ID=
SPEECH_VOLUME=1.0
TTS_TEMP_DIRECTORY=data/tts
PLAYBACK_TIMEOUT=120
INTERRUPTION_ENABLED=true
```

Test speech without starting the microphone pipeline:

```powershell
python main.py --text
```

```text
speak Hello, I am ULTRON.
tts status
tts online
tts offline
tts stop
tts voice
tts rate 165
tts volume 1.0
```

During voice mode, say `stop`, `silence`, `be quiet`, or `cancel speech` to stop active playback. The wake-word listener resumes after playback or interruption.

### TTS troubleshooting

- **Edge TTS fails:** The offline pyttsx3 engine is used automatically when fallback is enabled.
- **No offline voice:** Inspect `tts voice` output and set `OFFLINE_VOICE_ID` to a valid Windows voice ID.
- **No audio device:** Confirm Windows speaker output and close applications holding exclusive playback.
- **Pygame initialization fails:** Text response output remains available; Edge playback falls back to offline when possible.

Phase 6 does not claim acoustic echo cancellation. Microphone suppression and interruption are controlled in the application pipeline.

## Futuristic desktop GUI (Phase 7)

ULTRON includes a PySide6 desktop interface with a dark red-and-black theme.

Start the GUI:

```powershell
python main.py --gui
```

Running `python main.py` without arguments also opens the GUI.

Start CLI modes:

```powershell
python main.py --cli
python main.py --text
python main.py --version
```

The GUI provides:

- Asynchronous text chat with Gemini or Ollama
- Provider and network status
- TTS controls and voice visualization states
- Wake-word listening controls
- System CPU, RAM, disk and battery monitoring
- SQLite memory viewing, search and clearing
- Tool activity history
- Settings for provider, voice, memory and appearance

GUI and CLI modes reuse the same application services, including the Brain, MemoryManager, ToolRegistry and TTSManager.

### GUI troubleshooting

If GUI initialization fails, ULTRON displays an error dialog with the log location. Source runs log to `logs/ultron.log`; packaged builds log to `%LOCALAPPDATA%\ULTRON\ULTRON AI\logs\ultron.log`.

If the saved Windows window position is outside the current display, GUI startup recenters it on the primary display.

### GUI configuration

```text
GUI_ENABLED=true
WINDOW_WIDTH=1366
WINDOW_HEIGHT=768
THEME=dark
ACCENT_COLOR=#E50914
SIDEBAR_COLLAPSED=false
SYSTEM_REFRESH_INTERVAL=5
ANIMATIONS_ENABLED=true
DEFAULT_ACTIVE_PANEL=dashboard
```

## Wake-word models

The built-in `hey_jarvis` model is used unless `models/ultron.onnx` exists and is compatible with the installed openWakeWord version. Configure another custom model path with `WAKE_WORD_CUSTOM_MODEL`.

No custom `ultron.onnx` model is included. Obtain or train an openWakeWord-compatible ONNX model, place it in `models/`, and verify its format for openWakeWord 0.6.0. Missing or incompatible custom models automatically fall back to `hey_jarvis`.

## Speech recognition

Set `ONLINE_STT_ENABLED=false` to disable Google uploads. Offline mode always uses Faster Whisper. Whisper is loaded lazily by default, and `WHISPER_EAGER=true` enables startup loading. The default CPU settings are `base.en` and `int8`.

Voice activity detection uses WebRTC VAD when the optional package is available. On Windows installations where no compatible native WebRTC wheel is available, ULTRON automatically uses the included amplitude-based VAD fallback.

## Phase 8 diagnostics and Windows packaging

Run the environment and service diagnostic:

```powershell
python main.py --doctor
```

The doctor reports Python, dependencies, database, directories, Gemini, Ollama, microphone, TTS and internet status without displaying secret values.

Run tests and coverage:

```powershell
python -m pytest -q
python -m pytest -q --cov=core --cov=tools --cov=gui --cov-report=term-missing
```

Build the Windows onedir distribution:

```powershell
.\scripts\build_windows.ps1
```

The executable is created under:

```text
dist\ULTRON AI\ULTRON AI.exe
```

Large Whisper and Ollama models are not bundled. Configure Ollama and Whisper separately. Never place a personal `.env` or API key inside the packaged executable.

Google recognition receives audio only when ULTRON is in ONLINE mode and `ONLINE_STT_ENABLED=true`. Network or request failures fall back to Faster Whisper. Recordings remain in memory and are not written to disk.

## Voice troubleshooting

- **PyAudio import or build failure:** Confirm a 64-bit Python 3.11 environment and install Microsoft Visual C++ Build Tools if a wheel is unavailable.
- **Microphone not found:** Set `MICROPHONE_DEVICE_INDEX` to a valid input index or restore the default Windows recording device.
- **PortAudio errors:** Reconnect the microphone, close applications using exclusive input, and verify Windows privacy permissions.
- **Wake word never activates:** Check input volume, microphone distance, and whether `hey_jarvis` is working; custom models require the exact compatible ONNX format.
- **No speech is captured:** Lower room noise or adjust `MIN_SPEECH_DURATION`, `SILENCE_DURATION`, and WebRTC sensitivity.
- **Whisper is slow:** CPU `base.en` int8 uses less memory but still requires model download and startup time. Set `WHISPER_EAGER=false` to keep startup fast.
- **Google recognition unavailable:** ULTRON falls back to Whisper when network or service errors occur.

## Hybrid AI brain (Phase 3)

ULTRON's text intelligence uses two providers:

- Google Gemini through the official `google-genai` SDK for online answers.
- Ollama using the official `ollama` Python SDK for local answers.

The default provider preference is `auto`: Gemini is preferred when configured and available; Ollama is used when Gemini is unavailable or a Gemini generation request fails.

### Gemini setup

Create a Gemini API key in Google AI Studio, then add it to `.env`:

```text
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
```

Gemini availability and free-tier quotas can change. ULTRON never logs the API key and continues starting if the key is missing.

### Ollama setup

Install Ollama and explicitly download the local model:

```powershell
ollama pull llama3:latest
ollama serve
```

After Ollama is running and the model is installed:

```text
OLLAMA_MODEL=llama3:latest
OLLAMA_BASE_URL=http://localhost:11434
```

ULTRON does not download large Ollama models automatically.

### Provider configuration

```text
PROVIDER_PREFERENCE=auto
PROVIDER_HEALTH_CHECK_INTERVAL=30
MODEL_REQUEST_TIMEOUT=30
MAX_CONVERSATION_HISTORY=20
FALLBACK_ENABLED=true
RESPONSE_LENGTH_PREFERENCE=concise
```

### Running Phase 3

```powershell
.\venv311\Scripts\Activate.ps1
python main.py --text
```

Text commands:

- `ask <question>` - generate an answer
- `provider` - show provider health and active provider
- `provider gemini` - manually prefer Gemini
- `provider ollama` - manually prefer Ollama
- `provider auto` - restore automatic selection
- `history` - display in-memory conversation history
- `clear` - clear conversation history
- `exit` - shut down

Without internet or a Gemini key, Ollama can serve answers locally when its service and model are available. If both providers fail, ULTRON reports a clear error.

### Phase 3 troubleshooting

- **Gemini reports credentials rejected:** Verify `GEMINI_API_KEY` in `.env`.
- **Gemini quota exceeded:** Wait for quota availability or use Ollama.
- **Ollama unavailable:** Confirm `ollama serve` is running.
- **Ollama model missing:** Run `ollama pull llama3:latest` explicitly.
- **No active provider:** Configure Gemini or start Ollama and install the model.

## Intelligent tools (Phase 4)

ULTRON includes a controlled desktop tool system. Tool calls are validated and executed only through the registered ToolExecutor.

Available tools include:

- Calculator and local date/time
- CPU, RAM, disk, battery and system status
- Approved application launching
- Approved HTTP/HTTPS websites and web search
- Listing, finding and metadata checks in Desktop, Documents, Downloads and Pictures
- Opening approved folders

### Tool commands

```powershell
python main.py --text
```

Examples:

```text
tools
permissions
ask Open Chrome
ask Check my RAM usage
ask Search for Python tutorials
ask List files in Downloads
ask Calculate 250 * 48
ask What time is it?
ask Open YouTube
```

Low-risk actions such as application and browser launches require confirmation by default. The sensitive-action permission level always requires confirmation.

### Security

- LLM output cannot register or execute arbitrary tools.
- Arbitrary executable paths and shell commands are rejected.
- Calculator expressions use a restricted AST parser.
- Browser URLs allow only HTTP and HTTPS.
- File operations are restricted to configured approved directories and cannot traverse outside them.
- File modification and deletion are not implemented.
- Tool calls are limited, de-duplicated and logged without credentials or sensitive file contents.

### Application allowlist

Application entries are configured in [config/application_allowlist.json](config/application_allowlist.json). Add a custom executable only if it should be permitted; model output cannot add entries dynamically.

### Provider tool calling

Gemini uses the official SDK function-calling mechanism. Ollama uses native tool calling when the selected model supports it. Models that reject tools, such as `llama3:latest`, use a conservative offline fallback for fixed safe requests such as calculator, system status and approved directory listings.

### Phase 4 testing

```powershell
.\venv311\Scripts\Activate.ps1
python -m pytest -v
python main.py --text
```

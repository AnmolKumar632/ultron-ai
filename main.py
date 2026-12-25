"""ULTRON AI Phase 1 command-line entry point."""

from __future__ import annotations

import sys
import threading
import time

from config import ConfigError, load_config
from core.audio_manager import AudioManager
from core.audio_state import VoiceState, VoiceStateMachine
from core.brain import Brain
from core.connectivity import ConnectivityChecker
from core.conversation import ConversationManager
from core.logger import get_logger
from core.model_clients.gemini_client import GeminiClient
from core.model_clients.ollama_client import OllamaClient
from core.mode_router import ModeRouter
from core.provider_manager import ProviderManager
from core.permission_manager import PermissionManager
from core.tool_executor import ToolExecutor
from core.tool_registry import create_default_tool_registry
from core.tool_router import ToolRouter
from core.memory.database import MemoryDatabase
from core.memory.memory_manager import MemoryManager
from core.memory.memory_extractor import MemoryExtractor
from core.memory.memory_policy import MemoryPolicy
from core.memory.memory_ranker import MemoryRanker
from core.memory.memory_retriever import MemoryRetriever
from core.tts.edge_tts_engine import EdgeTTSEngine
from core.tts.offline_tts_engine import OfflineTTSEngine
from core.tts.tts_manager import TTSManager
from core.system_monitor import SystemMonitor
from core.stt import SpeechToText
from core.voice_activity import VoiceActivityDetector
from core.wake_word import WakeWordDetector
from core.app_services import create_app_services, close_app_services


def print_banner(app_name: str, app_version: str) -> None:
    print("=" * 40)


def run_gui(config: object, logger: object) -> int:
    try:
        import os
        os.environ.setdefault("QT_OPENGL", "software")
        os.environ.setdefault("QT_QUICK_BACKEND", "software")
        os.environ.setdefault("QT_AUTO_SCREEN_SCALE_FACTOR", "1")
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QApplication, QMessageBox
    except ImportError as exc:
        print("[GUI ERROR] PySide6 is not installed.", file=sys.stderr)
        return 2

    QApplication.setAttribute(Qt.AA_UseSoftwareOpenGL)
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setApplicationName(config.app_name)
    app.setApplicationVersion(config.app_version)

    try:
        from core.app_services import create_app_services, close_app_services
        from core.connectivity import ConnectivityChecker
        from gui.main_window import MainWindow
    except Exception as exc:
        logger.exception("GUI module initialization failed")
        QMessageBox.critical(
            None,
            "ULTRON AI could not start",
            f"GUI initialization failed. Details were written to:\n{config.log_file}",
        )
        print(f"[GUI ERROR] Unable to initialize GUI: {exc}", file=sys.stderr)
        return 1

    connectivity = ConnectivityChecker(
        timeout=config.connectivity_timeout,
        endpoints=config.connectivity_endpoints,
    )
    try:
        services = create_app_services(config, logger, connectivity)
        window = MainWindow(services)
        window.showMaximized()
        screen = app.primaryScreen()
        if screen is not None:
            window.ensure_visible_on_screen(screen.availableGeometry())
        window.raise_()
        window.activateWindow()
        exit_code = app.exec()
        close_app_services(services)
        return exit_code
    except Exception as exc:
        logger.exception("GUI startup or runtime failed")
        QMessageBox.critical(
            None,
            "ULTRON AI could not start",
            f"Startup failed. Details were written to:\n{config.log_file}",
        )
        print(f"[GUI ERROR] Backend initialization failed: {exc}", file=sys.stderr)
        return 1
    print(app_name.center(40))
    print("HYBRID INTELLIGENCE SYSTEM".center(40))
    print(f"VERSION {app_version}".center(40))
    print("=" * 40)


def run_voice_engine(
    config: object,
    logger: object,
    router: ModeRouter,
    brain: Brain,
    tts_manager: object,
) -> int:
    state = VoiceStateMachine(logger=get_logger("ultron.voice_state"))
    audio = AudioManager(
        sample_rate=config.audio_sample_rate,
        channels=config.audio_channels,
        chunk_size=config.audio_chunk_size,
        device_index=config.microphone_device_index,
        logger=get_logger("ultron.audio"),
    )
    wake = WakeWordDetector(
        audio_manager=audio,
        threshold=config.wake_word_threshold,
        custom_model_path=config.wake_word_custom_model,
        logger=get_logger("ultron.wake_word"),
    )
    vad = VoiceActivityDetector(
        silence_duration=config.silence_duration,
        min_speech_duration=config.min_speech_duration,
        max_recording_duration=config.max_recording_duration,
        sample_rate=config.audio_sample_rate,
        logger=get_logger("ultron.vad"),
    )
    stt = SpeechToText(
        mode_router=router,
        sample_rate=config.audio_sample_rate,
        language=config.stt_language,
        whisper_model=config.whisper_model,
        whisper_device=config.whisper_device,
        whisper_compute_type=config.whisper_compute_type,
        eager_whisper=config.whisper_eager,
        online_enabled=config.online_stt_enabled,
        logger=get_logger("ultron.stt"),
    )

    wake_detected = threading.Event()

    def on_wake() -> None:
        if wake_detected.is_set():
            return
        state.transition(VoiceState.WAKE_WORD_DETECTED)
        print("\n[WAKE] Wake word detected.")
        print("ULTRON: Listening.")
        wake_detected.set()

    print("[VOICE] Initializing microphone...")
    if not audio.initialize():
        print("[VOICE] Microphone unavailable. Use --text mode or correct the microphone configuration.")
        state.transition(VoiceState.ERROR)
        return 1
    print("[VOICE] Microphone initialized.")

    print("[WAKE] Loading wake-word model...")
    state.transition(VoiceState.LISTENING_FOR_WAKE_WORD)
    if not wake.start_listening(callback=on_wake):
        print("[WAKE] Wake-word listener unavailable.")
        state.transition(VoiceState.ERROR)
        audio.close()
        return 1
    print(f"[WAKE] Using {wake.model_name}.")
    print("ULTRON: Voice systems operational.")
    print("ULTRON: Awaiting activation.")

    try:
        while True:
            wake_detected.wait()
            wake.pause_listening()
            vad.reset()
            state.transition(VoiceState.RECORDING_COMMAND)
            print("[VOICE] Recording command...")

            started = time.monotonic()
            while True:
                chunk = audio.read_chunk()
                if chunk:
                    vad_result = vad.process_audio_chunk(chunk)
                    if vad_result.recording_complete:
                        break
                if time.monotonic() - started >= config.max_recording_duration:
                    break

            recorded = vad.get_recorded_audio()
            wake_detected.clear()
            if not recorded:
                print("[VOICE] No speech captured.")
                state.transition(VoiceState.LISTENING_FOR_WAKE_WORD)
                wake.resume_listening()
                continue

            state.transition(VoiceState.PROCESSING_AUDIO)
            print("[VOICE] Command captured.")
            state.transition(VoiceState.TRANSCRIBING)
            result = stt.transcribe(recorded)
            if result.success:
                print(
                    f"[STT] Engine: {result.engine} | "
                    f"Mode: {result.mode}"
                )
                print(f"USER: {result.text}")
                if result.text.lower().strip().rstrip(".") in {
                    "stop",
                    "silence",
                    "be quiet",
                    "cancel speech",
                }:
                    tts_manager.stop()
                    state.transition(VoiceState.INTERRUPTED)
                    print("[TTS] Speech interrupted.")
                    state.transition(VoiceState.LISTENING_FOR_WAKE_WORD)
                    wake.resume_listening()
                    continue
                answer = brain.process(result.text)
                if answer.success:
                    print(f"ULTRON: {answer.response}")
                    print(f"Provider: {answer.provider_used}")
                    if answer.fallback_used:
                        print("Fallback: Ollama")
                    state.transition(VoiceState.SPEAKING)
                    speech_result = tts_manager.speak(answer.response)
                    if not speech_result.success:
                        print(
                            f"[TTS] {speech_result.error or 'Text-only response'}"
                        )
                else:
                    print(f"ULTRON: {answer.error}")
            else:
                print(f"[STT] {result.error or 'No transcription available.'}")

            vad.reset()
            state.transition(VoiceState.LISTENING_FOR_WAKE_WORD)
            wake.resume_listening()
            print("[VOICE] Returning to wake-word detection.")
    except KeyboardInterrupt:
        print("\nULTRON: Voice shutdown complete.")
        state.transition(VoiceState.STOPPED)
        return 130
    finally:
        wake.stop_listening()
        audio.close()
        tts_manager.close()


def main() -> int:
    logger = None
    print("[BOOT] Loading configuration...")
    try:
        config = load_config()
        config.log_file.parent.mkdir(parents=True, exist_ok=True)
        print("[BOOT] Initializing logging...")
        logger = get_logger(
            "ultron",
            level=config.log_level,
            log_file=config.log_file,
        )
        logger.info("ULTRON AI %s startup", config.app_version)

        if "--version" in sys.argv:
            print(f"{config.app_name} {config.app_version}")
            return 0

        if "--doctor" in sys.argv:
            from core.doctor import run_doctor

            print(f"{config.app_name} DIAGNOSTICS")
            failed = False
            for status, detail in run_doctor(config):
                print(f"[{status}] {detail}")
                if status == "FAIL":
                    failed = True
            return 1 if failed else 0

        gui_requested = "--gui" in sys.argv or (
            len(sys.argv) == 1 and config.gui_enabled
        )
        if gui_requested:
            return run_gui(config, logger)

        connectivity = ConnectivityChecker(
            timeout=config.connectivity_timeout,
            endpoints=config.connectivity_endpoints,
        )
        print("[BOOT] Checking connectivity...")
        services = create_app_services(config, logger, connectivity)
        router = services.router
        mode_result = router.select_mode()
        providers = services.providers
        conversation = services.conversation
        memory_manager = services.memory_manager
        memory_policy = services.memory_policy
        tool_registry = services.tool_registry
        brain = services.brain
        tts_manager = services.tts_manager

        print_banner(config.app_name, config.app_version)
        if "--text" not in sys.argv and "--cli" not in sys.argv:
            mode_details = router.select_mode()
            print(
                "[NETWORK] Internet: "
                f"{'AVAILABLE' if mode_details['internet_available'] else 'UNAVAILABLE'}"
            )
            print(f"[MODE] {mode_details['mode']}")
            result = run_voice_engine(config, logger, router, brain, tts_manager)
            close_app_services(services)
            return result

        monitor = SystemMonitor()
        status = monitor.get_system_status()
        ram = status["ram"]
        battery = status["battery"]
        print(
            f"[SYSTEM] CPU: {status['cpu_percent']}%"
        )
        print(
            f"[SYSTEM] RAM: {ram['percent']}% "
            f"(Available: {ram['available_gib']} GiB)"
        )
        if battery["available"]:
            print(
                f"[SYSTEM] Battery: {battery['percent']}% "
                f"{'(charging)' if battery['charging'] else '(not charging)'}"
            )

        internet_available = mode_result["internet_available"]
        print(
            "[NETWORK] Internet: "
            f"{'AVAILABLE' if internet_available else 'UNAVAILABLE'}"
        )
        print(f"[MODE] {mode_result['mode']}")
        print()
        print("ULTRON: Systems initialized.")
        print("ULTRON: Awaiting your command.")
        print()
        print("Commands:")
        print("ask <question>")
        print("provider")
        print("provider gemini")
        print("provider ollama")
        print("provider auto")
        print("history")
        print("clear")
        print("tools")
        print("permissions")
        print("memory")
        print("memory list")
        print("memory search <query>")
        print("memory preferences")
        print("memory clear-session")
        print("memory forget <id>")
        print("memory clear-all")
        print("memory on")
        print("memory off")
        print("speak <text>")
        print("tts status")
        print("tts online")
        print("tts offline")
        print("tts stop")
        print("tts voice")
        print("tts rate <value>")
        print("tts volume <value>")
        print("status")
        print("network")
        print("mode")
        print("exit")

        while True:
            try:
                command = input("\nULTRON> ").strip()
            except EOFError:
                print()
                command = "exit"

            lower_command = command.lower()
            if lower_command in {"exit", "quit"}:
                print("ULTRON: Shutdown complete.")
                logger.info("ULTRON AI shutdown")
                tts_manager.close()
                close_app_services(services)
                return 0
            if lower_command == "status":
                print(
                    f"CPU: {status['cpu_percent']}% | "
                    f"RAM: {ram['percent']}% | "
                    f"Available RAM: {ram['available_gib']} GiB"
                )
                print(
                    f"OS: {status['operating_system']['system']} "
                    f"{status['operating_system']['release']}"
                )
            elif lower_command == "network":
                network = connectivity.get_connectivity_status(
                    force_refresh=True
                )
                print(
                    f"{network.status} | "
                    f"DNS={'available' if network.dns_available else 'unavailable'} | "
                    f"HTTPS={'available' if network.https_available else 'unavailable'}"
                )
            elif lower_command == "mode":
                selected = router.select_mode()
                print(
                    f"{selected['mode']} | "
                    f"{selected['reason']} "
                    f"(connectivity: {selected['connectivity_status']})"
                )
            elif lower_command == "provider":
                provider_status = providers.get_status()
                print(
                    f"Active: {provider_status['active'] or 'none'} | "
                    f"Gemini={'available' if provider_status['gemini_available'] else 'unavailable'} | "
                    f"Ollama={'available' if provider_status['ollama_available'] else 'unavailable'}"
                )
            elif lower_command.startswith("provider "):
                requested = lower_command.split(None, 1)[1].strip()
                if providers.set_manual_provider(
                    None if requested == "auto" else requested
                ):
                    print(
                        "Automatic provider selection."
                        if requested == "auto"
                        else f"Provider preference set to {requested}."
                    )
                else:
                    print("Unknown provider. Use gemini, ollama, or auto.")
            elif lower_command == "history":
                messages = conversation.get_messages()
                if not messages:
                    print("Conversation history is empty.")
                else:
                    for message in messages:
                        print(
                            f"{message['role'].capitalize()}: "
                            f"{message['content']}"
                        )
            elif lower_command == "clear":
                conversation.clear()
                print("Conversation history cleared.")
            elif lower_command == "memory":
                records = memory_manager.list_memories()
                print(
                    f"{len(records)} active memories stored. "
                    f"Memory {'enabled' if memory_policy.enabled else 'disabled'}."
                )
            elif lower_command == "memory list":
                records = memory_manager.list_memories()
                if not records:
                    print("No stored memories.")
                for record in records:
                    print(
                        f"[{record.id}] {record.category}/{record.key}: "
                        f"{record.value}"
                    )
            elif lower_command.startswith("memory search "):
                query = command[len("memory search "):].strip()
                records = memory_manager.search_memories(query)
                if not records:
                    print("No matching memories.")
                for record in records:
                    print(
                        f"[{record.id}] {record.category}/{record.key}: "
                        f"{record.value}"
                    )
            elif lower_command == "memory preferences":
                preferences = memory_manager.get_preferences()
                if not preferences:
                    print("No saved preferences.")
                for key, value in preferences.items():
                    print(f"{key}: {value}")
            elif lower_command == "memory clear-session":
                count = conversation.clear_all_history()
                print(f"Cleared {count} persisted conversation messages.")
            elif lower_command.startswith("memory forget "):
                try:
                    memory_id = int(lower_command.split()[-1])
                except ValueError:
                    print("Memory ID must be an integer.")
                else:
                    if memory_manager.delete_memory(memory_id):
                        print(f"Memory {memory_id} deleted.")
                    else:
                        print(f"Memory {memory_id} was not found.")
            elif lower_command == "memory clear-all":
                answer = input(
                    "This permanently deletes all stored memories. Continue? [y/N]: "
                ).strip().lower()
                if answer in {"y", "yes"}:
                    count = memory_manager.clear_memories()
                    print(f"Cleared {count} stored memories.")
                else:
                    print("Memory clearing cancelled.")
            elif lower_command == "memory on":
                memory_policy.set_enabled(True)
                print("Memory enabled.")
            elif lower_command == "memory off":
                memory_policy.set_enabled(False)
                print("Memory disabled.")
            elif lower_command == "tools":
                for tool in tool_registry.get_schemas():
                    print(
                        f"{tool['name']} | {tool['permission']} | "
                        f"{tool['description']}"
                    )
            elif lower_command == "permissions":
                print(
                    "Low-risk confirmation: "
                    f"{config.application_launch_confirmation}"
                )
                print("Sensitive actions: always require confirmation")
                print(
                    "Allowed directories: "
                    f"{', '.join(config.approved_file_directories)}"
                )
            elif lower_command.startswith("speak "):
                speech_text = command[len("speak "):].strip()
                result = tts_manager.speak(speech_text)
                if result.success:
                    print(f"[TTS] Spoken using {result.provider}.")
                else:
                    print(f"[TTS] {result.error or 'Speech unavailable'}")
            elif lower_command == "tts status":
                status_result = tts_manager.get_status()
                print(
                    f"Provider: {status_result['active']} | "
                    f"Edge={'available' if status_result['edge_available'] else 'unavailable'} | "
                    f"Offline={'available' if status_result['offline_available'] else 'unavailable'}"
                )
            elif lower_command == "tts online":
                tts_manager.set_manual_provider("edge")
                print("TTS provider set to Edge.")
            elif lower_command == "tts offline":
                tts_manager.set_manual_provider("offline")
                print("TTS provider set to offline.")
            elif lower_command == "tts stop":
                tts_manager.stop()
                print("Speech stopped.")
            elif lower_command == "tts voice":
                if offline_tts.engine is not None:
                    print(f"Offline voice ID: {offline_tts.engine.getProperty('voice')}")
                print(f"Edge voice: {edge_tts.voice}")
            elif lower_command.startswith("tts rate "):
                try:
                    value = int(lower_command.split()[-1])
                    offline_tts.set_rate(value)
                    print(f"Offline speech rate set to {value}.")
                except ValueError:
                    print("Speech rate must be an integer.")
            elif lower_command.startswith("tts volume "):
                try:
                    value = float(lower_command.split()[-1])
                    offline_tts.set_volume(value)
                    print(f"Speech volume set to {value:.2f}.")
                except ValueError:
                    print("Speech volume must be a number.")
            elif lower_command.startswith("ask "):
                question = command[4:].strip()
                result = brain.process(question)
                if result.success:
                    print(f"ULTRON: {result.response}")
                    print(f"Provider: {result.provider_used}")
                    if result.fallback_used:
                        print("Fallback: Ollama")
                else:
                    print(f"ULTRON: {result.error}")
            elif lower_command == "":
                continue
            else:
                print(
                    "Unknown command. Try: ask, provider, history, clear, "
                    "status, network, mode, exit"
                )
    except ConfigError as exc:
        print(f"[CONFIG ERROR] {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("\nULTRON: Shutdown complete.")
        return 130
    except Exception as exc:
        if logger is None:
            logger = get_logger("ultron", level="INFO")
        logger.exception("Unexpected startup or runtime error")
        print(f"[ERROR] Unexpected application error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

"""Shared backend service construction for CLI and GUI entry points."""

from __future__ import annotations

from dataclasses import dataclass

from core.brain import Brain
from core.conversation import ConversationManager
from core.logger import get_logger
from core.memory.database import MemoryDatabase
from core.memory.memory_extractor import MemoryExtractor
from core.memory.memory_manager import MemoryManager
from core.memory.memory_policy import MemoryPolicy
from core.memory.memory_ranker import MemoryRanker
from core.memory.memory_retriever import MemoryRetriever
from core.mode_router import ModeRouter
from core.model_clients.gemini_client import GeminiClient
from core.model_clients.ollama_client import OllamaClient
from core.permission_manager import PermissionManager
from core.provider_manager import ProviderManager
from core.system_monitor import SystemMonitor
from core.tool_executor import ToolExecutor
from core.tool_registry import create_default_tool_registry
from core.tool_router import ToolRouter
from core.tts.edge_tts_engine import EdgeTTSEngine
from core.tts.offline_tts_engine import OfflineTTSEngine
from core.tts.tts_manager import TTSManager


@dataclass
class AppServices:
    config: object
    logger: object
    router: ModeRouter
    providers: ProviderManager
    conversation: ConversationManager
    memory_database: MemoryDatabase
    memory_manager: MemoryManager
    memory_policy: MemoryPolicy
    memory_retriever: MemoryRetriever
    tool_registry: object
    tool_executor: ToolExecutor
    tool_router: ToolRouter
    brain: Brain
    tts_manager: TTSManager
    system_monitor: SystemMonitor


def create_app_services(config: object, logger: object, connectivity: object) -> AppServices:
    router = ModeRouter(connectivity, logger=get_logger("ultron.mode_router"))

    gemini = GeminiClient(
        api_key=config.gemini_api_key,
        model=config.gemini_model,
        timeout_seconds=config.model_request_timeout,
        logger=get_logger("ultron.gemini"),
    )
    ollama = OllamaClient(
        model=config.ollama_model,
        base_url=config.ollama_base_url,
        timeout_seconds=config.model_request_timeout,
        logger=get_logger("ultron.ollama"),
    )
    providers = ProviderManager(
        gemini=gemini,
        ollama=ollama,
        preference=config.provider_preference,
        health_check_interval=config.provider_health_check_interval,
        fallback_enabled=config.fallback_enabled,
        logger=get_logger("ultron.providers"),
    )

    memory_database = MemoryDatabase(config.memory_database_path)
    memory_manager = MemoryManager(memory_database)
    memory_policy = MemoryPolicy(
        enabled=config.memory_enabled,
        extraction_enabled=config.memory_auto_extract,
    )
    memory_ranker = MemoryRanker(*config.memory_ranking_weights)
    memory_retriever = MemoryRetriever(
        memory_manager,
        memory_ranker,
        max_results=config.max_retrieved_memories,
    )
    conversation = ConversationManager(
        max_history=config.max_conversation_history,
        database=memory_database,
    )

    tool_registry = create_default_tool_registry(memory_manager)
    permissions = PermissionManager(
        low_risk_confirmation=config.application_launch_confirmation
    )
    tool_executor = ToolExecutor(
        registry=tool_registry,
        permissions=permissions,
        timeout_seconds=config.tool_execution_timeout,
        logger=get_logger("ultron.tools"),
    )
    tool_router = ToolRouter(
        registry=tool_registry,
        executor=tool_executor,
        max_iterations=config.max_tool_call_iterations,
    )
    brain = Brain(
        provider_manager=providers,
        conversation=conversation,
        tool_router=tool_router,
        tool_schemas=tool_registry.get_schemas(),
        max_tool_iterations=config.max_tool_call_iterations,
        memory_manager=memory_manager,
        memory_retriever=memory_retriever,
        memory_policy=memory_policy,
        memory_extractor=MemoryExtractor(),
    )

    edge_tts = EdgeTTSEngine(
        temp_directory=config.tts_temp_directory,
        voice=config.edge_tts_voice,
        rate=config.edge_tts_rate,
        pitch=config.edge_tts_pitch,
        logger=get_logger("ultron.edge_tts"),
    )
    offline_tts = OfflineTTSEngine(
        rate=config.offline_speech_rate,
        volume=config.speech_volume,
        voice_id=config.offline_voice_id,
        logger=get_logger("ultron.offline_tts"),
    )
    tts_manager = TTSManager(
        edge=edge_tts,
        offline=offline_tts,
        preferred_provider=config.tts_preferred_provider,
        auto_fallback=config.tts_auto_fallback,
        enabled=config.tts_enabled,
        logger=get_logger("ultron.tts"),
    )

    return AppServices(
        config=config,
        logger=logger,
        router=router,
        providers=providers,
        conversation=conversation,
        memory_database=memory_database,
        memory_manager=memory_manager,
        memory_policy=memory_policy,
        memory_retriever=memory_retriever,
        tool_registry=tool_registry,
        tool_executor=tool_executor,
        tool_router=tool_router,
        brain=brain,
        tts_manager=tts_manager,
        system_monitor=SystemMonitor(),
    )


def close_app_services(services: AppServices) -> None:
    services.tts_manager.close()
    services.memory_database.close()

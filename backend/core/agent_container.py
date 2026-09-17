from pathlib import Path

from agent.actions.command import CommandAction
from agent.actions.computer_use import ComputerUseActionExecutor
from agent.actions.create_directory import CreateDirectoryAction
from agent.actions.create_file import CreateFileAction
from agent.actions.delete_file import DeleteFileAction
from agent.actions.executor import ActionExecutor
from agent.actions.git import GitAction
from agent.actions.ide import IdeAction
from agent.actions.list_files import ListFilesAction
from agent.actions.move_file import MoveFileAction
from agent.actions.process import ProcessAction
from agent.actions.read_file import ReadFileAction
from agent.actions.registry import ActionRegistry
from agent.actions.search_files import SearchFilesAction
from agent.actions.write_file import WriteFileAction
from agent.command_executor import CommandExecutor
from agent.computer_use.engine import ComputerUseEngine
from agent.computer_use.macos_adapter import MacOSComputerAdapter
from agent.computer_use.models import ComputerUseAction, ComputerUsePolicy
from agent.context.context_event_listener import ContextEventListener
from agent.context.context_tracker import ContextTracker
from agent.context.project_context import ProjectContext
from agent.core.request_state import RequestStateManager
from agent.events.event_manager import event_manager
from agent.execution.execution_engine import ExecutionEngine
from agent.execution.provider_bridge import configure_provider_runtime
from agent.execution.request_worker import RequestWorker
from agent.filesystem import FileSystemManager
from agent.git_sandbox import GitSandbox
from agent.orchestrator import Orchestrator
from agent.planner.planner import ActionPlanner
from agent.process_manager import ProcessManager
from agent.provider_manager import ProviderManager
from agent.providers.chatgpt_web import ChatGPTWebProvider
from agent.providers.claude_web import ClaudeWebProvider
from agent.providers.copilot_web import CopilotWebProvider
from agent.providers.credential_resolver import ProviderCredentialResolver
from agent.providers.gemini_web import GeminiWebProvider
from agent.providers.native_secrets import NativeSecretStoreError, create_platform_secret_store
from agent.providers.persistence import ProviderStore
from agent.providers.perplexity_web import PerplexityWebProvider
from agent.providers.registry import ProviderRegistry
from agent.router.provider_registry import init_registry
from agent.workspace import WorkspaceManager


class _UnavailableSecretStore:
    def get(self, reference: str):
        raise NativeSecretStoreError("No supported OS-native secret store is available")

    def set(self, reference: str, value: str) -> None:
        raise NativeSecretStoreError("No supported OS-native secret store is available")

    def delete(self, reference: str) -> bool:
        raise NativeSecretStoreError("No supported OS-native secret store is available")

    def has(self, reference: str) -> bool:
        raise NativeSecretStoreError("No supported OS-native secret store is available")

    def references(self) -> tuple[str, ...]:
        return ()


class AgentContainer:

    def __init__(self):
        self.workspace_manager = WorkspaceManager()
        self.filesystem = FileSystemManager(self.workspace_manager)
        self.command_executor = CommandExecutor()
        self.process_manager = ProcessManager()
        self.git_sandbox = GitSandbox(self.workspace_manager)
        self.project_context = ProjectContext("default")
        self.context_tracker = ContextTracker(self.project_context)
        self.context_listener = ContextEventListener(self.context_tracker)
        event_manager.subscribe_global(self.context_listener)

        self.provider_manager = ProviderManager()
        self.providers = {
            "chatgpt_web": ChatGPTWebProvider(),
            "claude_web": ClaudeWebProvider(),
            "gemini_web": GeminiWebProvider(),
            "copilot_web": CopilotWebProvider(),
            "perplexity_web": PerplexityWebProvider(),
        }
        for provider in self.providers.values():
            self.provider_manager.register(provider)
        init_registry(self.provider_manager)

        provider_store = ProviderStore(Path(__file__).resolve().parent.parent / "data" / "providers.json")
        self.provider_registry = ProviderRegistry(provider_store)
        self.provider_registry.load()
        try:
            secret_store = create_platform_secret_store()
        except NativeSecretStoreError:
            secret_store = _UnavailableSecretStore()
        self.provider_credential_resolver = ProviderCredentialResolver(secret_store)
        self.provider_manager.sync_dynamic(
            self.provider_registry.list(),
            self.provider_credential_resolver,
        )
        configure_provider_runtime(
            self.provider_manager,
            self.provider_registry,
            self.provider_credential_resolver,
        )

        self.computer_use_engine = ComputerUseEngine(
            MacOSComputerAdapter(),
            ComputerUsePolicy(
                allowed_actions=frozenset({
                    ComputerUseAction.LAUNCH_APPLICATION,
                    ComputerUseAction.FOCUS_APPLICATION,
                    ComputerUseAction.CLOSE_APPLICATION,
                    ComputerUseAction.READ_SCREEN,
                    ComputerUseAction.CLICK,
                    ComputerUseAction.TYPE_TEXT,
                    ComputerUseAction.PRESS_KEY,
                }),
                allow_destructive=False,
                require_confirmation_for_destructive=True,
                max_timeout_seconds=120,
            ),
        )

        self.action_registry = ActionRegistry()
        self.action_registry.register(CreateFileAction(self.filesystem))
        self.action_registry.register(WriteFileAction(self.filesystem))
        self.action_registry.register(ReadFileAction(self.filesystem))
        self.action_registry.register(DeleteFileAction(self.filesystem))
        self.action_registry.register(MoveFileAction(self.filesystem))
        self.action_registry.register(CreateDirectoryAction(self.filesystem))
        self.action_registry.register(ListFilesAction(self.filesystem))
        self.action_registry.register(SearchFilesAction(self.filesystem))
        self.action_registry.register(CommandAction(self.command_executor, self.workspace_manager))
        self.action_registry.register(ProcessAction(self.process_manager, self.workspace_manager))
        self.action_registry.register(IdeAction(self.process_manager, self.workspace_manager))
        self.action_registry.register(GitAction(self.git_sandbox))
        self.action_registry.register(ComputerUseActionExecutor(self.computer_use_engine))

        self.action_executor = ActionExecutor(
            self.action_registry,
            self.workspace_manager,
            self.command_executor,
        )
        self.action_planner = ActionPlanner()
        self.orchestrator = Orchestrator(
            self.action_executor,
            self.action_planner,
            self.process_manager,
        )
        self.execution_engine = ExecutionEngine(
            self.orchestrator,
            self.project_context,
            self.process_manager,
        )

        self.request_manager = RequestStateManager()
        self.request_manager.recover_interrupted_requests()
        self.request_worker = RequestWorker(self.execution_engine)

    def sync_provider_runtime(self) -> None:
        self.provider_manager.sync_dynamic(
            self.provider_registry.list(),
            self.provider_credential_resolver,
        )


container = AgentContainer()

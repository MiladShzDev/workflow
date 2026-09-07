from agent.workspace import WorkspaceManager
from agent.filesystem import FileSystemManager
from agent.orchestrator import Orchestrator
from agent.command_executor import CommandExecutor

from agent.actions.command import CommandAction
from agent.actions.read_file import ReadFileAction
from agent.actions.registry import ActionRegistry
from agent.actions.executor import ActionExecutor
from agent.actions.create_file import CreateFileAction
from agent.actions.write_file import WriteFileAction
from agent.actions.delete_file import DeleteFileAction
from agent.actions.move_file import MoveFileAction
from agent.actions.create_directory import CreateDirectoryAction
from agent.actions.list_files import ListFilesAction
from agent.actions.search_files import SearchFilesAction

from agent.planner.planner import ActionPlanner

from agent.execution.execution_engine import ExecutionEngine
from agent.execution.request_worker import RequestWorker

from agent.provider_manager import ProviderManager
from agent.router.provider_registry import init_registry

from agent.providers.chatgpt_web import ChatGPTWebProvider
from agent.providers.claude_web import ClaudeWebProvider
from agent.providers.gemini_web import GeminiWebProvider
from agent.providers.copilot_web import CopilotWebProvider
from agent.providers.perplexity_web import PerplexityWebProvider


class AgentContainer:

    def __init__(self):

        self.workspace_manager = WorkspaceManager()

        self.filesystem = FileSystemManager(
            self.workspace_manager
        )

        self.command_executor = CommandExecutor()


        self.provider_manager = ProviderManager()

        self._register_providers()

        init_registry(
            self.provider_manager
        )


        self.action_registry = ActionRegistry()

        self._register_actions()


        self.action_executor = ActionExecutor(
            self.action_registry
        )


        self.orchestrator = Orchestrator(
            self.action_executor
        )


        self.planner = ActionPlanner()


        self.execution_engine = ExecutionEngine(
            self.action_executor,
            self.planner,
        )


        self.request_worker = RequestWorker(
            self.execution_engine
        )


    def _register_actions(self):

        self.action_registry.register(
            CreateFileAction(
                self.filesystem
            )
        )

        self.action_registry.register(
            ReadFileAction(
                self.filesystem
            )
        )

        self.action_registry.register(
            WriteFileAction(
                self.filesystem
            )
        )

        self.action_registry.register(
            DeleteFileAction(
                self.filesystem
            )
        )

        self.action_registry.register(
            MoveFileAction(
                self.filesystem
            )
        )

        self.action_registry.register(
            CreateDirectoryAction(
                self.filesystem
            )
        )

        self.action_registry.register(
            ListFilesAction(
                self.filesystem
            )
        )

        self.action_registry.register(
            SearchFilesAction(
                self.filesystem
            )
        )

        self.action_registry.register(
            CommandAction(
                self.command_executor,
                self.workspace_manager
            )
        )


    def _register_providers(self):

        self.provider_manager.register(
            ChatGPTWebProvider()
        )

        self.provider_manager.register(
            ClaudeWebProvider()
        )

        self.provider_manager.register(
            GeminiWebProvider()
        )

        self.provider_manager.register(
            CopilotWebProvider()
        )

        self.provider_manager.register(
            PerplexityWebProvider()
        )


container = AgentContainer()
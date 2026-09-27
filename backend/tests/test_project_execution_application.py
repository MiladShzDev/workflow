            os._exit(86)
        return result


class _DuplicateExecutionForbiddenTouchCommandAction(CommandAction):
    def execute(self, request):
        command = request.parameters.get("command")
        if command == "touch recovery/task-0.txt":
            raise AssertionError("recreated production runtime must not re-execute a reconciled command")
        return super().execute(request)


def _run_real_production_command_crash(workspace_root: str) -> None:
    workspace_manager = WorkspaceManager(project_workspaces_root=Path(workspace_root).parent)
    execution_workspace = WorkspaceManager(project_workspaces_root=Path(workspace_root).parent)
    execution_workspace.set_workspace(workspace_root)
    (Path(workspace_root) / "recovery").mkdir()
    registry = ProviderRegistry()
    registry.add(ProviderDefinition(
        id="provider-production",
        display_name="Production",
        provider_type=ProviderType.WEB,
        capabilities=("coding",),
    ))

    def request_for(task):
        return ActionRequest(
            "command",
            {"command": f"touch recovery/{task.id}.txt", "cwd": "."},
        )

    plan = ProjectExecutionApplicationBoundaryTests().make_plan()
    boundary = _FilesystemProductionCrashBoundary(
        workspace_manager=workspace_manager,
        process_manager=ProcessManager(),
        provider_registry=registry,
        revised_action_request_resolver=request_for,
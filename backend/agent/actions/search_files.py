from agent.actions.models import Action, ActionRequest, ActionResult
from agent.filesystem import FileSystemManager


class SearchFilesAction(Action):
    name = "search_files"

    def __init__(self, filesystem: FileSystemManager):
        self._filesystem = filesystem

    def execute(self, request: ActionRequest) -> ActionResult:
        query = request.parameters.get("query", "")
        path = request.parameters.get("path", ".")
        search_content = request.parameters.get(
            "search_content",
            True,
        )

        try:
            results = self._filesystem.search(
                query=query,
                relative_path=path,
                search_content=search_content,
            )

            return ActionResult(
                success=True,
                message=f"Search completed for: {query}",
                data={
                    "query": query,
                    "path": path,
                    "results": results,
                    "count": len(results),
                },
            )
        except Exception as exc:
            return ActionResult(
                success=False,
                message=str(exc),
            )
from pathlib import Path
from agent.context.project_context import ProjectContext


class ProjectManager:


    def __init__(
        self,
        base_path: str = "data/projects",
    ):
        self.base_path = Path(base_path)
        self.base_path.mkdir(
            parents=True,
            exist_ok=True,
        )


    def create_project(
        self,
        project_id: str,
        name: str,
    ):

        context = ProjectContext(
            project_id
        )

        context.update_project(
            "name",
            name,
        )

        return context.get_context()


    def get_project(
        self,
        project_id: str,
    ):

        return ProjectContext(
            project_id
        ).get_context()


    def list_projects(self):

        projects = []

        for file in self.base_path.glob("*.json"):
            projects.append(
                file.stem
            )

        return projects


    def delete_project(
        self,
        project_id: str,
    ):

        path = (
            self.base_path /
            f"{project_id}.json"
        )

        if path.exists():
            path.unlink()
            return True

        return False


    def exists(
        self,
        project_id: str,
    ):

        return (
            self.base_path /
            f"{project_id}.json"
        ).exists()

import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient


class ProjectApiTest(unittest.TestCase):
    def test_project_routes_are_read_only_and_expose_canonical_context(self):
        from main import app

        client = TestClient(app)
        with patch("api.project.project_manager.list_projects", return_value=["project-1"]), \
             patch("api.project.project_manager.get_project", return_value={
                 "project": {
                     "name": "Example",
                     "workspace_id": "workspace-1",
                     "mission_id": "mission-1",
                     "objective": "Build an example",
                     "workspace_path": "/tmp/example",
                 },
                 "tasks": [],
                 "decisions": [],
                 "files_changed": [],
                 "provider_history": [],
                 "updated_at": "2026-09-28T00:00:00+00:00",
             }), \
             patch("api.project.project_manager.exists", return_value=True):
            response = client.get("/api/v1/project")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["projects"][0]["id"], "project-1")

            detail = client.get("/api/v1/project/project-1")
            self.assertEqual(detail.status_code, 200)
            self.assertEqual(detail.json()["project"]["project"]["mission_id"], "mission-1")

            mutation = client.post("/api/v1/project/project-1")
            self.assertEqual(mutation.status_code, 405)

    def test_project_detail_rejects_invalid_id_without_raising_server_error(self):
        from main import app

        client = TestClient(app)
        invalid_id = "p" * 129
        response = client.get("/api/v1/project/" + invalid_id)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["success"], False)
        self.assertEqual(response.json()["status"], "invalid_request")


if __name__ == "__main__":
    unittest.main()

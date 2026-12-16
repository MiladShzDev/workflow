import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient


class ProjectApiTest(unittest.TestCase):
    def test_project_routes_expose_canonical_context_and_resume_command(self):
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

        with patch(
            "api.task.runner.resume_project",
            return_value={
                "success": True,
                "id": "resume-request-1",
                "project_id": "project-1",
                "status": "queued",
                "message": "Resume Build queued",
            },
        ):
            resumed = client.post("/api/v1/project/project-1/resume")
            self.assertEqual(resumed.status_code, 200)
            self.assertEqual(resumed.json()["status"], "queued")
            self.assertEqual(resumed.json()["project_id"], "project-1")

    def test_project_list_reports_unreadable_record_without_failing_entire_response(self):
        from main import app

        client = TestClient(app)
        valid_project = {
            "project": {
                "name": "Readable",
                "workspace_id": "workspace-1",
                "mission_id": "mission-1",
                "objective": "Build an example",
                "workspace_path": "/tmp/example",
            },
            "tasks": [],
            "updated_at": "2026-10-18T00:00:00+00:00",
        }
        with patch(
            "api.project.project_manager.list_projects",
            return_value=["valid-project", "corrupt-project"],
        ), patch(
            "api.project.project_manager.get_project",
            side_effect=[valid_project, ValueError("invalid JSON")],
        ):
            response = client.get("/api/v1/project")

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["count"], 1)
        self.assertEqual(payload["projects"][0]["id"], "valid-project")
        self.assertEqual(
            payload["errors"],
            [{
                "project_id": "corrupt-project",
                "code": "project_record_unreadable",
                "reason": "ValueError",
            }],
        )


    def test_project_detail_exposes_safe_execution_state_read_error(self):
        from main import app

        client = TestClient(app)
        project_record = {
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
            "updated_at": "2026-10-18T00:00:00+00:00",
        }
        with patch("api.project.project_manager.exists", return_value=True), \
             patch("api.project.project_manager.get_project", return_value=project_record), \
             patch(
                 "api.project.container.workspace_manager.get_project_workspace",
                 side_effect=ValueError("private execution-state detail"),
             ):
            response = client.get("/api/v1/project/project-1")

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload["success"])
        self.assertIsNone(payload["execution"])
        self.assertEqual(
            payload["execution_state_error"],
            {
                "code": "execution_state_invalid",
                "reason": "ValueError",
            },
        )
        self.assertNotIn("private execution-state detail", response.text)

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

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from agent.project.project_manager import ProjectManager


class ProjectManagerStoragePathTests(unittest.TestCase):
    def test_get_project_reads_from_the_configured_storage_path(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            manager = ProjectManager(base_path=temp_dir)
            manager.create_project("isolated-project", "Isolated project")

            loaded = manager.get_project("isolated-project")

            self.assertEqual(
                loaded["project"]["name"],
                "Isolated project",
            )
            self.assertTrue(
                (Path(temp_dir) / "isolated-project.json").is_file()
            )


if __name__ == "__main__":
    unittest.main()

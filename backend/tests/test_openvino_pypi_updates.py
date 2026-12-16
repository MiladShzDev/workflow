from __future__ import annotations

import unittest

import httpx

from agent.inference.openvino_pypi_updates import (
    OPENVINO_PYPI_PROJECTS,
    OpenVinoPyPiUpdateChecker,
    OpenVinoPyPiUpdateError,
)


def project_payload(project: str, version: str = "2026.5.0") -> dict:
    return {
        "info": {"name": project, "version": version},
        "urls": [
            {"upload_time_iso_8601": "2026-11-26T10:00:00Z"},
            {"upload_time_iso_8601": "2026-11-26T10:05:00Z"},
        ],
    }


class OpenVinoPyPiUpdateCheckerTests(unittest.IsolatedAsyncioTestCase):
    async def test_compares_all_packages_using_pep440_and_reports_release_dates(self):
        def handler(request: httpx.Request):
            project = request.url.path.split("/")[-2]
            return httpx.Response(200, json=project_payload(project))

        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        self.addAsyncCleanup(client.aclose)
        result = await OpenVinoPyPiUpdateChecker(client=client).check(
            installed_versions={
                "openvino": "2026.4.1",
                "openvino-genai": "2026.5.0",
                "openvino-tokenizers": "2026.4.1.0",
            }
        )

        self.assertEqual(result["source"], "pypi.org")
        self.assertTrue(result["update_available"])
        self.assertEqual(len(result["packages"]), 3)
        packages = {item["project"]: item for item in result["packages"]}
        self.assertTrue(packages["openvino"]["update_available"])
        self.assertFalse(packages["openvino-genai"]["update_available"])
        self.assertTrue(packages["openvino-tokenizers"]["update_available"])
        self.assertEqual(
            packages["openvino"]["latest_release_date"],
            "2026-11-26T10:00:00+00:00",
        )
        self.assertEqual(result["policy"]["version_ordering"], "pep440")
        self.assertFalse(result["policy"]["installed"])

    async def test_unknown_installed_versions_do_not_claim_update_or_current_state(self):
        def handler(request: httpx.Request):
            project = request.url.path.split("/")[-2]
            return httpx.Response(200, json=project_payload(project))

        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        self.addAsyncCleanup(client.aclose)
        result = await OpenVinoPyPiUpdateChecker(client=client).check(
            installed_versions={project: None for project in OPENVINO_PYPI_PROJECTS}
        )

        self.assertIsNone(result["update_available"])
        self.assertTrue(all(
            item["update_available"] is None for item in result["packages"]
        ))
        self.assertTrue(all(
            item["comparison_status"] == "installed_version_unknown"
            for item in result["packages"]
        ))

    async def test_invalid_installed_version_is_reported_without_guessing(self):
        def handler(request: httpx.Request):
            project = request.url.path.split("/")[-2]
            return httpx.Response(200, json=project_payload(project))

        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        self.addAsyncCleanup(client.aclose)
        result = await OpenVinoPyPiUpdateChecker(client=client).check(
            installed_versions={
                "openvino": "not-a-version",
                "openvino-genai": None,
                "openvino-tokenizers": None,
            }
        )
        packages = {item["project"]: item for item in result["packages"]}
        self.assertEqual(
            packages["openvino"]["comparison_status"],
            "installed_version_invalid",
        )
        self.assertIsNone(packages["openvino"]["update_available"])
        self.assertIsNone(result["update_available"])

    async def test_rejects_mismatched_project_identity(self):
        def handler(_request: httpx.Request):
            return httpx.Response(200, json=project_payload("unrelated-project"))

        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        self.addAsyncCleanup(client.aclose)
        with self.assertRaisesRegex(
            OpenVinoPyPiUpdateError, "openvino_pypi_update_release_invalid"
        ):
            await OpenVinoPyPiUpdateChecker(client=client).check(
                installed_versions={project: None for project in OPENVINO_PYPI_PROJECTS}
            )

    async def test_rejects_redirected_metadata_response(self):
        def handler(request: httpx.Request):
            return httpx.Response(
                302, headers={"Location": "https://example.com/metadata"}
            )

        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        self.addAsyncCleanup(client.aclose)
        with self.assertRaisesRegex(
            OpenVinoPyPiUpdateError, "openvino_pypi_update_metadata_unavailable"
        ):
            await OpenVinoPyPiUpdateChecker(client=client).check(
                installed_versions={project: None for project in OPENVINO_PYPI_PROJECTS}
            )


if __name__ == "__main__":
    unittest.main()

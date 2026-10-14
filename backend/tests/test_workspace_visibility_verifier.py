import asyncio

from agent.execution.workspace_visibility_verifier import WorkspaceVisibilityVerifier


def test_visibility_evidence_is_correlated_and_requires_every_expected_path():
    async def scenario():
        verifier = WorkspaceVisibilityVerifier(timeout_seconds=1)
        waiting = asyncio.create_task(
            verifier.verify(
                "request-1",
                ["Batch25Acceptance/README.md", "Batch25Acceptance/acceptance.txt"],
            )
        )
        await asyncio.sleep(0)
        challenge = verifier.get_challenge("request-1")
        assert challenge is not None
        assert challenge["paths"] == [
            "Batch25Acceptance/README.md",
            "Batch25Acceptance/acceptance.txt",
        ]

        rejected = verifier.submit_evidence(
            "request-1",
            "wrong-token",
            ["Batch25Acceptance/README.md"],
        )
        assert rejected["success"] is False
        assert rejected["reason"] == "invalid_evidence_token"

        partial = verifier.submit_evidence(
            "request-1",
            challenge["token"],
            ["Batch25Acceptance/README.md"],
        )
        assert partial["status"] == "partial"
        assert partial["missing_paths"] == ["Batch25Acceptance/acceptance.txt"]
        assert not waiting.done()

        complete = verifier.submit_evidence(
            "request-1",
            challenge["token"],
            ["Batch25Acceptance/acceptance.txt"],
        )
        assert complete["status"] == "verified"
        duplicate = verifier.submit_evidence(
            "request-1",
            challenge["token"],
            ["Batch25Acceptance/README.md"],
        )
        assert duplicate["status"] == "already_complete"

        result = await waiting
        assert result["success"] is True
        assert result["status"] == "verified"
        assert result["evidence"]["request_id"] == "request-1"
        assert result["evidence"]["rendered_paths"] == challenge["paths"]
        assert verifier.get_challenge("request-1") is None

    asyncio.run(scenario())


def test_visibility_verifier_rejects_paths_outside_workspace_contract():
    async def scenario():
        verifier = WorkspaceVisibilityVerifier(timeout_seconds=0.1)
        result = await verifier.verify("request-2", ["../outside.txt"])
        assert result["success"] is False
        assert result["reason"] == "invalid_expected_paths"

    asyncio.run(scenario())


def test_visibility_verifier_fails_closed_when_desktop_does_not_report():
    async def scenario():
        verifier = WorkspaceVisibilityVerifier(timeout_seconds=0.01)
        result = await verifier.verify("request-3", ["folder/file.txt"])
        assert result["success"] is False
        assert result["status"] == "not_verified"
        assert result["reason"] == "desktop_visibility_evidence_timeout"
        assert result["reported_paths"] == []

    asyncio.run(scenario())


def test_visibility_evidence_rejects_unexpected_rendered_path():
    async def scenario():
        verifier = WorkspaceVisibilityVerifier(timeout_seconds=1)
        waiting = asyncio.create_task(verifier.verify("request-4", ["folder/file.txt"]))
        await asyncio.sleep(0)
        challenge = verifier.get_challenge("request-4")
        assert challenge is not None
        result = verifier.submit_evidence(
            "request-4",
            challenge["token"],
            ["folder/other.txt"],
        )
        assert result["success"] is False
        assert result["reason"] == "unexpected_rendered_path"
        verifier.submit_evidence(
            "request-4",
            challenge["token"],
            ["folder/file.txt"],
        )
        assert (await waiting)["success"] is True

    asyncio.run(scenario())

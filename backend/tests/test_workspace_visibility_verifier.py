import asyncio

from agent.execution.workspace_visibility_verifier import WorkspaceVisibilityVerifier


def test_visibility_evidence_requires_all_paths_and_correlates_token():
    async def scenario():
        verifier = WorkspaceVisibilityVerifier(timeout_seconds=1)
        waiting = asyncio.create_task(verifier.verify("req-1", ["docs/a.md", "docs/b.txt"]))
        await asyncio.sleep(0)
        challenge = verifier.get_challenge("req-1")
        assert challenge is not None
        assert verifier.submit_evidence("req-1", "bad-token", ["docs/a.md"])["reason"] == "invalid_evidence_token"
        partial = verifier.submit_evidence("req-1", challenge["token"], ["docs/a.md"])
        assert partial["status"] == "partial"
        complete = verifier.submit_evidence("req-1", challenge["token"], ["docs/b.txt"])
        assert complete["status"] == "verified"
        result = await waiting
        assert result["success"] is True
        assert result["evidence"]["rendered_paths"] == ["docs/a.md", "docs/b.txt"]
        assert verifier.get_challenge("req-1") is None
    asyncio.run(scenario())


def test_visibility_verifier_fails_closed_for_invalid_path_and_timeout():
    async def scenario():
        verifier = WorkspaceVisibilityVerifier(timeout_seconds=0.01)
        invalid = await verifier.verify("req-2", ["../outside.txt"])
        assert invalid["success"] is False
        assert invalid["reason"] == "invalid_expected_paths"
        timeout = await verifier.verify("req-3", ["folder/file.txt"])
        assert timeout["status"] == "not_verified"
        assert timeout["reason"] == "desktop_visibility_evidence_timeout"
    asyncio.run(scenario())


def test_visibility_evidence_rejects_unexpected_path():
    async def scenario():
        verifier = WorkspaceVisibilityVerifier(timeout_seconds=1)
        waiting = asyncio.create_task(verifier.verify("req-4", ["folder/file.txt"]))
        await asyncio.sleep(0)
        challenge = verifier.get_challenge("req-4")
        assert challenge is not None
        result = verifier.submit_evidence("req-4", challenge["token"], ["folder/other.txt"])
        assert result["reason"] == "unexpected_rendered_path"
        verifier.submit_evidence("req-4", challenge["token"], ["folder/file.txt"])
        assert (await waiting)["success"] is True
    asyncio.run(scenario())

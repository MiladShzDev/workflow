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



def test_visibility_evidence_cannot_be_reused_after_verification_completes():
    async def scenario():
        verifier = WorkspaceVisibilityVerifier(timeout_seconds=1)
        waiting = asyncio.create_task(verifier.verify("req-5", ["folder/file.txt"]))
        await asyncio.sleep(0)
        challenge = verifier.get_challenge("req-5")
        assert challenge is not None

        verified = verifier.submit_evidence(
            "req-5", challenge["token"], ["folder/file.txt"]
        )
        assert verified["status"] == "verified"
        assert (await waiting)["status"] == "verified"

        duplicate = verifier.submit_evidence(
            "req-5", challenge["token"], ["folder/file.txt"]
        )
        assert duplicate["success"] is False
        assert duplicate["status"] == "already_complete"
        assert duplicate["reason"] == "evidence_already_consumed"

    asyncio.run(scenario())


def test_visibility_verifier_bounds_expected_path_count_and_requires_a_list():
    async def scenario():
        verifier = WorkspaceVisibilityVerifier(timeout_seconds=0.01)
        empty = await verifier.verify("req-6", [])
        assert empty["success"] is False
        assert empty["reason"] == "invalid_expected_paths"

        too_many = await verifier.verify(
            "req-7", [f"folder/file-{index}.txt" for index in range(65)]
        )
        assert too_many["success"] is False
        assert too_many["reason"] == "invalid_expected_paths"

        wrong_type = await verifier.verify("req-8", "folder/file.txt")
        assert wrong_type["success"] is False
        assert wrong_type["reason"] == "invalid_expected_paths"

    asyncio.run(scenario())

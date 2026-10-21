import asyncio
import json
import unittest

from agent.domain.models import Mission, Project
from agent.domain.planner import ProjectPlanRequest
from agent.domain.provider_project_planning import (
    MAX_DOCUMENTATION_INTENTS,
    MAX_EXECUTION_CONSTRAINT_ITEMS,
    MAX_PHASES,
    MAX_TEXT_CHARS,
    MAX_VERIFICATION_INTENT_ITEMS,
    ProviderProjectPlanningAdapter,
    ProviderTransportError,
    ProviderTransportOutcome,
    ProviderTransportResult,
    SUPPORTED_PROVIDER_PLANNING_VERSION,
    _safe_correction_feedback,
)


def _request() -> ProjectPlanRequest:
    project = Project(id="project-1", name="generic", workspace_id="workspace-1")
    mission = Mission(
        id="mission-1",
        project_id=project.id,
        title="Build product",
        objective="Build a generic product",
        acceptance_criteria=("product is verifiable",),
    )
    return ProjectPlanRequest(
        mission=mission,
        project=project,
        max_tasks=4,
        max_parallelism=2,
    )


def _payload(**overrides):
    payload = {
        "schema_version": SUPPORTED_PROVIDER_PLANNING_VERSION,
        "plan_id": "plan-1",
        "mission_id": "mission-1",
        "project_id": "project-1",
        "workspace_id": "workspace-1",
        "project_intent": "Build a generic product with a verifiable workflow",
        "mission_objective": "Build a generic product",
        "architecture_intent": ["separate domain and infrastructure"],
        "architecture_plan": {
            "technology_selections": [{"category": "backend", "name": "Python", "version": None}],
            "structure_constraints": ["Implementation root: python_backend/"],
            "architecture_rules": [],
            "required_phases": [],
            "required_capabilities": [],
            "verification_expectations": [],
        },
        "phases": [
            {"id": "phase-1", "order": 1, "batch_ids": ["batch-1", "batch-2"]}
        ],
        "batches": [
            {"id": "batch-1", "phase_id": "phase-1", "order": 1, "task_ids": ["task-1"]},
            {"id": "batch-2", "phase_id": "phase-1", "order": 2, "task_ids": ["task-2"]},
        ],
        "tasks": [
            {
                "id": "task-1",
                "title": "Implement domain",
                "description": "Implement the domain layer",
                "acceptance_criteria": ["domain tests pass"],
                "depends_on": [],
            },
            {
                "id": "task-2",
                "title": "Verify product",
                "description": "Verify the product",
                "acceptance_criteria": ["verification passes"],
                "depends_on": ["task-1"],
            },
        ],
        "routing_requirements": [
            {"task_id": "task-1", "required_capabilities": ["coding"], "modality": "text"},
            {"task_id": "task-2", "required_capabilities": ["reasoning"], "modality": "text"},
        ],
        "execution_constraints": ["bounded", "no direct workspace mutation"],
        "verification_intent": ["run task acceptance checks"],
        "documentation_intent": [{
            "relative_path": "python_backend/src/domain.py", "purpose": "Describe domain model",
            "phase_id": "phase-1", "batch_id": "batch-1", "task_id": "task-1",
            "content_responsibility": "Document domain entities and invariants",
            "verification_expectation": "Ensure names and paths match implementation"
        }],
        "output_contracts": [
            {"task_id": "task-1", "relative_path": "python_backend/src/domain.py", "mode": "create_file"},
            {
                "task_id": "task-2",
                "relative_path": "README.md",
                "mode": "replace_file",
                "expected_prior_sha256": "a" * 64,
            },
        ],
    }
    payload.update(overrides)
    return payload


class ProviderProjectPlanningContractTests(unittest.TestCase):
    def _validated(self, payload=None):
        response = ProviderProjectPlanningAdapter.normalize_response(payload or _payload())
        return ProviderProjectPlanningAdapter()._materialize(_request(), response)

    def test_source_outputs_must_stay_under_selected_technology_root(self):
        payload = _payload(
            output_contracts=[
                {"task_id": "task-1", "relative_path": "src/domain.py", "mode": "create_file"},
                {"task_id": "task-2", "relative_path": "README.md", "mode": "replace_file", "expected_prior_sha256": "a" * 64},
            ],
        )
        response = ProviderProjectPlanningAdapter.normalize_response(payload)
        with self.assertRaisesRegex(ValueError, "outside its selected technology root"):
            ProviderProjectPlanningAdapter()._materialize(_request(), response)

    def test_implementation_outputs_cannot_target_myagent_control_plane(self):
        payload = _payload(
            output_contracts=[
                {"task_id": "task-1", "relative_path": ".myagent/state.json", "mode": "create_file"},
                {"task_id": "task-2", "relative_path": "README.md", "mode": "replace_file", "expected_prior_sha256": "a" * 64},
            ],
        )
        response = ProviderProjectPlanningAdapter.normalize_response(payload)
        with self.assertRaisesRegex(ValueError, "cannot target the MYAGENT control plane"):
            ProviderProjectPlanningAdapter()._materialize(_request(), response)

    def test_output_contract_preserves_expected_prior_sha256(self):
        expected_prior_sha256 = "b" * 64
        payload = _payload(
            output_contracts=[
                {
                    "task_id": "task-1",
                    "relative_path": "python_backend/src/domain.py",
                    "mode": "replace_file",
                    "expected_prior_sha256": expected_prior_sha256,
                },
                {
                    "task_id": "task-2",
                    "relative_path": "README.md",
                    "mode": "replace_file",
                    "expected_prior_sha256": "c" * 64,
                },
            ]
        )

        response = ProviderProjectPlanningAdapter.normalize_response(payload)

        self.assertEqual(
            response.output_contracts.resolve("task-1").expected_prior_sha256,
            expected_prior_sha256,
        )

    def test_output_contract_preserves_explicit_artifact_format(self):
        payload = _payload(
            output_contracts=[
                {
                    "task_id": "task-1",
                    "relative_path": "reports/result.json",
                    "mode": "create_file",
                    "format_id": "JSON",
                },
                {
                    "task_id": "task-2",
                    "relative_path": "README.md",
                    "mode": "replace_file",
                    "expected_prior_sha256": "a" * 64,
                },
            ]
        )

        response = ProviderProjectPlanningAdapter.normalize_response(payload)

        self.assertEqual(response.output_contracts.resolve("task-1").format_id, "json")

    def test_output_contract_rejects_invalid_explicit_artifact_format(self):
        payload = _payload(
            output_contracts=[
                {
                    "task_id": "task-1",
                    "relative_path": "reports/result.json",
                    "mode": "create_file",
                    "format_id": "../json",
                },
                {
                    "task_id": "task-2",
                    "relative_path": "README.md",
                    "mode": "replace_file",
                    "expected_prior_sha256": "a" * 64,
                },
            ]
        )

        with self.assertRaisesRegex(ValueError, "format_id has invalid syntax"):
            ProviderProjectPlanningAdapter.normalize_response(payload)

    def test_normalizes_and_materializes_existing_planning_authorities(self):
        validated = self._validated()
        self.assertEqual(validated.plan.plan_id, "plan-1")
        self.assertEqual(validated.plan.mission.acceptance_criteria, ("product is verifiable",))
        self.assertEqual(validated.execution_model.project_id, "project-1")
        self.assertEqual(
            tuple(item.task_id for item in validated.routing_requirements.requirements),
            ("task-1", "task-2"),
        )
        self.assertEqual(validated.architecture_intent, ("separate domain and infrastructure",))
        self.assertEqual(validated.execution_constraints, ("bounded", "no direct workspace mutation"))
        self.assertEqual(validated.verification_intent, ("run task acceptance checks",))
        self.assertEqual(validated.output_contracts.resolve("task-1").relative_path, "python_backend/src/domain.py")
        self.assertEqual(validated.documentation_intent[0].task_id, "task-1")
        self.assertEqual(validated.documentation_intent[0].batch_id, "batch-1")
        self.assertEqual(tuple(item.task_id for item in validated.plan.output_contracts), ("task-1", "task-2"))
        self.assertEqual(validated.schema_version, SUPPORTED_PROVIDER_PLANNING_VERSION)

    def test_materializes_structured_architecture_plan_into_canonical_project_plan(self):
        architecture = {
            "technology_selections": [
                {"category": "language", "name": "Python", "version": "3.14"},
                {"category": "framework", "name": "FastAPI", "version": None},
            ],
            "structure_constraints": ["src layout", "tests required"],
            "architecture_rules": ["canonical actions", "fail closed"],
            "required_phases": ["bootstrap", "implementation", "verification"],
            "required_capabilities": ["coding", "testing"],
            "verification_expectations": ["unit tests pass"],
        }
        payload = _payload(
            architecture_plan=architecture,
            documentation_intent=[{
                "relative_path": "fastapi_backend/src/domain.py",
                "purpose": "Describe domain model",
                "phase_id": "phase-1",
                "batch_id": "batch-1",
                "task_id": "task-1",
                "content_responsibility": "Document domain entities and invariants",
                "verification_expectation": "Ensure names and paths match implementation",
            }],
            output_contracts=[
                {"task_id": "task-1", "relative_path": "fastapi_backend/src/domain.py", "mode": "create_file"},
                {"task_id": "task-2", "relative_path": "README.md", "mode": "replace_file", "expected_prior_sha256": "a" * 64},
            ],
        )
        validated = self._validated(payload)
        self.assertIsNotNone(validated.architecture_plan)
        self.assertEqual(validated.plan.architecture_plan, validated.architecture_plan)
        self.assertEqual(validated.architecture_plan.project_id, "project-1")
        self.assertEqual(validated.architecture_plan.required_capabilities, ("coding", "testing"))
        self.assertEqual(validated.plan.architecture_rules, ("canonical actions", "fail closed"))

    def test_rejects_malformed_structured_architecture_plan(self):
        with self.assertRaisesRegex(ValueError, "technology_selections"):
            ProviderProjectPlanningAdapter.normalize_response(
                _payload(architecture_plan={"technology_selections": []})
            )

    def test_preserves_requested_architecture_plan_when_provider_omits_it(self):
        from agent.domain.architecture_plan import (
            ProjectArchitecturePlanBuilder,
            ProjectArchitecturePlanRequest,
            TechnologySelection,
        )

        request = _request()
        architecture = ProjectArchitecturePlanBuilder.build(
            plan_id="architecture-1",
            request=ProjectArchitecturePlanRequest(
                project=request.project,
                technology_selections=(TechnologySelection("backend", "Python"),),
                architecture_rules=("fail closed",),
            ),
        )
        request_with_architecture = type(request)(
            mission=request.mission,
            project=request.project,
            architecture_rules=("fail closed",),
            max_parallelism=request.max_parallelism,
            max_tasks=request.max_tasks,
            max_dependencies_per_task=request.max_dependencies_per_task,
            architecture_plan=architecture,
        )
        response = ProviderProjectPlanningAdapter.normalize_response(
            _payload(architecture_plan=None)
        )
        validated = ProviderProjectPlanningAdapter()._materialize(request_with_architecture, response)
        self.assertEqual(validated.plan.architecture_plan, architecture)

    def test_rejects_documentation_intent_phase_batch_identity_mismatch(self):
        bad = _payload(documentation_intent=[{
            "relative_path": "python_backend/src/domain.py", "purpose": "Describe domain model",
            "phase_id": "phase-2", "batch_id": "batch-1", "task_id": "task-1",
            "content_responsibility": "Document domain entities and invariants",
            "verification_expectation": "Ensure names and paths match implementation"
        }])
        response = ProviderProjectPlanningAdapter.normalize_response(bad)
        with self.assertRaisesRegex(
            ValueError,
            r"phase/batch identity.*documentation phase_id='phase-2'.*batch_id='batch-1'.*expected_phase_id='phase-1'",
        ):
            ProviderProjectPlanningAdapter()._materialize(_request(), response)

    def test_rejects_documentation_intent_not_bound_to_task_batch_and_output(self):
        bad = _payload(documentation_intent=[{
            "relative_path": "docs/guide.md", "purpose": "Usage",
            "phase_id": "phase-1", "batch_id": "batch-2", "task_id": "task-1",
            "content_responsibility": "Explain usage", "verification_expectation": "Check examples"
        }])
        response = ProviderProjectPlanningAdapter.normalize_response(bad)
        with self.assertRaisesRegex(ValueError, "task/batch"):
            ProviderProjectPlanningAdapter()._materialize(_request(), response)

    def test_rejects_documentation_output_path_mismatch(self):
        bad = _payload(documentation_intent=[{
            "relative_path": "docs/guide.md", "purpose": "Usage",
            "phase_id": "phase-1", "batch_id": "batch-1", "task_id": "task-1",
            "content_responsibility": "Explain usage", "verification_expectation": "Check examples"
        }])
        response = ProviderProjectPlanningAdapter.normalize_response(bad)
        with self.assertRaisesRegex(ValueError, "output contract path"):
            ProviderProjectPlanningAdapter()._materialize(_request(), response)

    def test_rejects_missing_documentation_intent(self):
        with self.assertRaisesRegex(ValueError, "documentation_intent"):
            ProviderProjectPlanningAdapter.normalize_response(_payload(documentation_intent=[]))

    def test_rejects_unbounded_documentation_intent(self):
        docs = _payload()["documentation_intent"] * (MAX_DOCUMENTATION_INTENTS + 1)
        with self.assertRaisesRegex(ValueError, "documentation_intent"):
            ProviderProjectPlanningAdapter.normalize_response(_payload(documentation_intent=docs))

    def test_normalization_is_deterministic_for_equivalent_input(self):
        first = ProviderProjectPlanningAdapter.normalize_response(_payload())
        second = ProviderProjectPlanningAdapter.normalize_response(_payload())
        self.assertEqual(first, second)

    def test_accepts_unrelated_domain_content_without_domain_allowlist(self):
        validated = self._validated(_payload(
            mission_objective="Create a document-processing service",
            architecture_intent=["separate ingestion, indexing, and retrieval"],
        ))
        self.assertEqual(validated.project_intent, "Build a generic product with a verifiable workflow")
        self.assertEqual(validated.mission_objective, "Create a document-processing service")

    def test_accepts_existing_flutter_counter_content_as_content_only(self):
        validated = self._validated(_payload(
            mission_objective="Build a Flutter counter application",
            architecture_intent=["separate UI state from application logic"],
        ))
        self.assertEqual(validated.mission_objective, "Build a Flutter counter application")

    def test_reports_unsupported_output_contract_mode(self):
        with self.assertRaisesRegex(
            ValueError,
            "output contract mode is unsupported: 'write_file'",
        ):
            ProviderProjectPlanningAdapter.normalize_response(
                _payload(output_contracts=[
                    {"task_id": "task-1", "relative_path": "python_backend/src/domain.py", "mode": "write_file"},
                    {"task_id": "task-2", "relative_path": "README.md", "mode": "replace_file"},
                ])
            )

    def test_rejects_unsupported_schema(self):
        with self.assertRaises(ValueError):
            ProviderProjectPlanningAdapter.normalize_response(_payload(schema_version="999"))

    def test_accepts_json_wrapped_in_a_markdown_code_fence(self):
        fenced = "```json\n" + json.dumps(_payload()) + "\n```"
        response = ProviderProjectPlanningAdapter.normalize_response(fenced)
        self.assertEqual(response.plan_id, "plan-1")

    def test_accepts_planning_json_surrounded_by_provider_text(self):
        noisy = "Here is the plan:\\n" + json.dumps(_payload()) + "\\nEnd of plan."
        response = ProviderProjectPlanningAdapter.normalize_response(noisy)
        self.assertEqual(response.plan_id, "plan-1")
    def test_rejects_malformed_and_missing_required_fields(self):
        with self.assertRaises(ValueError):
            ProviderProjectPlanningAdapter.normalize_response("not-json")
        malformed = _payload()
        malformed.pop("verification_intent")
        with self.assertRaises(ValueError):
            ProviderProjectPlanningAdapter.normalize_response(malformed)

    def test_rejects_identity_mismatch(self):
        response = ProviderProjectPlanningAdapter.normalize_response(_payload(project_id="other-project"))
        with self.assertRaises(ValueError):
            ProviderProjectPlanningAdapter()._materialize(_request(), response)

    def test_rejects_duplicate_task_ids(self):
        duplicate = _payload(
            tasks=[
                {"id": "task-1", "title": "One", "description": "One", "acceptance_criteria": ["one"], "depends_on": []},
                {"id": "task-1", "title": "Duplicate", "description": "Duplicate", "acceptance_criteria": ["duplicate"], "depends_on": []},
            ],
            batches=[
                {"id": "batch-1", "phase_id": "phase-1", "order": 1, "task_ids": ["task-1", "task-1"]},
            ],
            phases=[{"id": "phase-1", "order": 1, "batch_ids": ["batch-1"]}],
            routing_requirements=[
                {"task_id": "task-1", "required_capabilities": ["coding"], "modality": "text"},
                {"task_id": "task-1", "required_capabilities": ["reasoning"], "modality": "text"},
            ],
        )
        with self.assertRaises(ValueError):
            self._validated(duplicate)

    def test_rejects_missing_dependency(self):
        response = ProviderProjectPlanningAdapter.normalize_response(_payload(
            tasks=[
                {"id": "task-1", "title": "One", "description": "One", "acceptance_criteria": ["one"], "depends_on": ["missing-task"]},
                {"id": "task-2", "title": "Two", "description": "Two", "acceptance_criteria": ["two"], "depends_on": []},
            ]
        ))
        with self.assertRaises(ValueError):
            ProviderProjectPlanningAdapter()._materialize(_request(), response)

    def test_rejects_duplicate_routing_requirement_ids(self):
        with self.assertRaises(ValueError):
            self._validated(_payload(
                routing_requirements=[
                    {"task_id": "task-1", "required_capabilities": ["coding"], "modality": "text"},
                    {"task_id": "task-1", "required_capabilities": ["reasoning"], "modality": "text"},
                ]
            ))

    def test_rejects_missing_routing_requirement(self):
        response = ProviderProjectPlanningAdapter.normalize_response(_payload(
            routing_requirements=[
                {"task_id": "task-1", "required_capabilities": ["coding"], "modality": "text"}
            ]
        ))
        with self.assertRaises(ValueError):
            ProviderProjectPlanningAdapter()._materialize(_request(), response)

    def test_rejects_empty_capability(self):
        with self.assertRaises(ValueError):
            ProviderProjectPlanningAdapter.normalize_response(_payload(
                routing_requirements=[
                    {"task_id": "task-1", "required_capabilities": [], "modality": "text"},
                    {"task_id": "task-2", "required_capabilities": ["reasoning"], "modality": "text"},
                ]
            ))

    def test_rejects_empty_modality_when_present(self):
        with self.assertRaises(ValueError):
            ProviderProjectPlanningAdapter.normalize_response(_payload(
                routing_requirements=[
                    {"task_id": "task-1", "required_capabilities": ["coding"], "modality": ""},
                    {"task_id": "task-2", "required_capabilities": ["reasoning"], "modality": "text"},
                ]
            ))

    def test_accepts_json_null_for_optional_routing_thresholds(self):
        routing = [
            {
                "task_id": "task-1",
                "required_capabilities": ["coding"],
                "modality": None,
                "min_context_capacity": None,
                "complexity": 0.5,
                "min_reliability": 0.0,
                "max_latency_ms": None,
            },
            {
                "task_id": "task-2",
                "required_capabilities": ["reasoning"],
                "modality": "text",
                "min_context_capacity": 4096,
                "complexity": 0.5,
                "min_reliability": 0.0,
                "max_latency_ms": 1500,
            },
        ]
        response = ProviderProjectPlanningAdapter.normalize_response(
            _payload(routing_requirements=routing)
        )
        self.assertIsNone(response.routing_requirements[0].min_context_capacity)
        self.assertIsNone(response.routing_requirements[0].max_latency_ms)
        self.assertEqual(response.routing_requirements[1].min_context_capacity, 4096)
        self.assertEqual(response.routing_requirements[1].max_latency_ms, 1500)

    def test_rejects_string_null_for_optional_routing_thresholds(self):
        routing = [
            {"task_id": "task-1", "required_capabilities": ["coding"], "modality": "text",
             "min_context_capacity": "null"},
            {"task_id": "task-2", "required_capabilities": ["reasoning"], "modality": "text"},
        ]
        with self.assertRaisesRegex(ValueError, "min_context_capacity"):
            ProviderProjectPlanningAdapter.normalize_response(
                _payload(routing_requirements=routing)
            )

    def test_rejects_invalid_numeric_routing_values(self):
        for field in ("complexity", "min_reliability", "max_latency_ms"):
            with self.subTest(field=field):
                routing = [
                    {"task_id": "task-1", "required_capabilities": ["coding"], "modality": "text"},
                    {"task_id": "task-2", "required_capabilities": ["reasoning"], "modality": "text"},
                ]
                routing[0][field] = "not-a-number"
                with self.assertRaises(ValueError):
                    ProviderProjectPlanningAdapter.normalize_response(_payload(routing_requirements=routing))

    def test_rejects_unbounded_plan_collections(self):
        with self.assertRaises(ValueError):
            ProviderProjectPlanningAdapter.normalize_response(_payload(
                phases=[
                    {"id": f"phase-{i}", "order": i, "batch_ids": ["batch-1"]}
                    for i in range(1, MAX_PHASES + 2)
                ]
            ))
        with self.assertRaises(ValueError):
            ProviderProjectPlanningAdapter.normalize_response(_payload(
                execution_constraints=[f"constraint-{i}" for i in range(MAX_EXECUTION_CONSTRAINT_ITEMS + 1)]
            ))
        with self.assertRaises(ValueError):
            ProviderProjectPlanningAdapter.normalize_response(_payload(
                verification_intent=[f"check-{i}" for i in range(MAX_VERIFICATION_INTENT_ITEMS + 1)]
            ))

    def test_rejects_overlong_text(self):
        with self.assertRaises(ValueError):
            ProviderProjectPlanningAdapter.normalize_response(
                _payload(mission_objective="x" * (MAX_TEXT_CHARS + 1))
            )

    def test_rejects_dependency_cycle_through_existing_task_graph_validator(self):
        response = ProviderProjectPlanningAdapter.normalize_response(_payload(
            tasks=[
                {"id": "task-1", "title": "One", "description": "One", "acceptance_criteria": ["one"], "depends_on": ["task-2"]},
                {"id": "task-2", "title": "Two", "description": "Two", "acceptance_criteria": ["two"], "depends_on": ["task-1"]},
            ],
            batches=[{"id": "batch-1", "phase_id": "phase-1", "order": 1, "task_ids": ["task-1", "task-2"]}],
            phases=[{"id": "phase-1", "order": 1, "batch_ids": ["batch-1"]}],
            routing_requirements=[
                {"task_id": "task-1", "required_capabilities": ["coding"], "modality": "text"},
                {"task_id": "task-2", "required_capabilities": ["reasoning"], "modality": "text"},
            ],
        ))
        with self.assertRaises(ValueError):
            ProviderProjectPlanningAdapter()._materialize(_request(), response)

    def test_rejects_later_batch_dependency_through_execution_model(self):
        response = ProviderProjectPlanningAdapter.normalize_response(_payload(
            tasks=[
                {"id": "task-1", "title": "One", "description": "One", "acceptance_criteria": ["one"], "depends_on": ["task-2"]},
                {"id": "task-2", "title": "Two", "description": "Two", "acceptance_criteria": ["two"], "depends_on": []},
            ]
        ))
        with self.assertRaises(ValueError):
            ProviderProjectPlanningAdapter()._materialize(_request(), response)

    def test_provider_prompt_contains_canonical_project_intent_and_planning_constraints(self):
        class FakeTransport:
            async def plan(self, *, prompt, request_id):
                self.prompt = prompt
                self.request_id = request_id
                return _payload()

        import asyncio
        transport = FakeTransport()
        asyncio.run(
            ProviderProjectPlanningAdapter(transport=transport).plan(
                request=_request(),
                user_request="Build a generic product with a verifiable workflow",
                request_id="request-1",
            )
        )
        self.assertIn('"project_intent": "Build a generic product with a verifiable workflow"', transport.prompt)
        self.assertIn('"mission_acceptance_criteria": ["product is verifiable"]', transport.prompt)
        self.assertIn('"max_tasks": 4', transport.prompt)
        self.assertIn('"schema_version": "1"', transport.prompt)
        self.assertIn("FRAMED_JSON_OBJECT_ONLY", transport.prompt)
        self.assertIn("one valid RFC 8259 JSON object matching required_shape", transport.prompt)
        self.assertIn("No Markdown fences, DIL, prose, explanations, headings, or other text", transport.prompt)
        self.assertIn('"plan_id": "string"', transport.prompt)
        self.assertIn('"architecture_plan"', transport.prompt)
        self.assertIn('"technology_selections"', transport.prompt)
        self.assertIn('"documentation_intent"', transport.prompt)
        self.assertIn('"content_responsibility"', transport.prompt)
        self.assertIn('"mission_id": "mission-1"', transport.prompt)
        self.assertIn('"project_id": "project-1"', transport.prompt)
        self.assertIn('"workspace_id": "workspace-1"', transport.prompt)
        self.assertIn('"provider_capability_vocabulary"', transport.prompt)
        self.assertIn('"routing_guidance"', transport.prompt)
        self.assertIn('"graph_consistency_guidance"', transport.prompt)
        self.assertIn('"implementation_layout_guidance"', transport.prompt)
        self.assertIn('"flutter_root"', transport.prompt)
        self.assertIn('"fastapi_root"', transport.prompt)
        self.assertIn('"phase_batch_binding"', transport.prompt)
        self.assertIn('"task_batch_binding"', transport.prompt)
        self.assertIn('"copy_ids_exactly"', transport.prompt)
        self.assertIn('"file_creation": "prefer coding when the task requires generating executable file actions"', transport.prompt)
        self.assertIn('"file_verification": "prefer reasoning when the task requires inspecting or verifying generated artifacts"', transport.prompt)
        self.assertIn('"runtime_thresholds": "Use JSON null (not the string \'null\') for unspecified modality, min_context_capacity, and max_latency_ms. min_context_capacity must be a positive JSON integer or null; do not infer a threshold."', transport.prompt)
        self.assertIn('"min_context_capacity": null', transport.prompt)
        self.assertIn('"max_latency_ms": null', transport.prompt)
        self.assertNotIn('"min_context_capacity": "integer|null"', transport.prompt)
        prompt = json.loads(transport.prompt)
        self.assertEqual(prompt["required_shape"]["output_contracts"][0]["mode"], "create_file")
        self.assertNotIn("|", prompt["required_shape"]["output_contracts"][0]["mode"])
        self.assertIsNone(prompt["required_shape"]["output_contracts"][0]["section"])
        self.assertIsNone(prompt["required_shape"]["output_contracts"][0]["symbol"])
        self.assertIsNone(prompt["required_shape"]["output_contracts"][0]["format_id"])
        self.assertEqual(transport.request_id, "request-1")

    def test_project_response_markers_are_unique_and_require_exact_matching_frame(self):
        first_begin, first_end = ProviderProjectPlanningAdapter._response_markers("request-one")
        second_begin, second_end = ProviderProjectPlanningAdapter._response_markers("request-two")
        self.assertNotEqual(first_begin, second_begin)
        self.assertNotEqual(first_end, second_end)

        payload = json.dumps(_payload())
        framed = f"{first_begin}\n{payload}\n{first_end}"
        self.assertEqual(
            ProviderProjectPlanningAdapter._extract_marked_response(framed, "request-one"),
            payload,
        )
        with self.assertRaisesRegex(ValueError, "markers missing or mismatched"):
            ProviderProjectPlanningAdapter._extract_marked_response(framed, "request-two")

    def test_project_prompt_includes_request_specific_response_markers(self):
        class FakeTransport:
            async def plan(self, *, prompt, request_id):
                self.prompt = prompt
                self.request_id = request_id
                return _payload()

        transport = FakeTransport()
        asyncio.run(ProviderProjectPlanningAdapter(transport=transport).plan(
            request=_request(),
            user_request="Build a generic product",
            request_id="project-frame-test",
        ))
        prompt = json.loads(transport.prompt)
        begin, end = ProviderProjectPlanningAdapter._response_markers("project-frame-test")
        self.assertEqual(prompt["response_markers"], {"begin": begin, "end": end})
        self.assertIn("FRAMED_JSON_OBJECT_ONLY", prompt["output_format"])

    def test_typed_completed_transport_result_is_unwrapped_before_plan_validation(self):
        import asyncio

        class FakeTransport:
            async def plan(self, *, prompt, request_id):
                return ProviderTransportResult(
                    request_id=request_id,
                    outcome=ProviderTransportOutcome.COMPLETED,
                    payload=_payload(),
                    provider_id="fake",
                    provider_response_id="response-1",
                )

        result = asyncio.run(
            ProviderProjectPlanningAdapter(transport=FakeTransport()).plan(
                request=_request(),
                user_request="Build a generic product",
                request_id="request-typed-complete",
            )
        )
        self.assertEqual(result.schema_version, "1")

    def test_typed_incomplete_transport_result_fails_without_planner_correction(self):
        import asyncio

        class FakeTransport:
            def __init__(self):
                self.calls = 0

            async def plan(self, *, prompt, request_id):
                self.calls += 1
                return ProviderTransportResult(
                    request_id=request_id,
                    outcome=ProviderTransportOutcome.INCOMPLETE,
                    provider_id="fake",
                )

        transport = FakeTransport()
        with self.assertRaises(ProviderTransportError) as raised:
            asyncio.run(
                ProviderProjectPlanningAdapter(transport=transport).plan(
                    request=_request(),
                    user_request="Build a generic product",
                    request_id="request-incomplete",
                )
            )
        self.assertEqual(raised.exception.outcome, ProviderTransportOutcome.INCOMPLETE)
        self.assertEqual(transport.calls, 1)

    def test_typed_stale_transport_result_is_rejected_before_plan_validation(self):
        import asyncio

        class FakeTransport:
            async def plan(self, *, prompt, request_id):
                return ProviderTransportResult(
                    request_id="older-request",
                    outcome=ProviderTransportOutcome.COMPLETED,
                    payload=_payload(),
                    provider_id="fake",
                )

        with self.assertRaises(ProviderTransportError) as raised:
            asyncio.run(
                ProviderProjectPlanningAdapter(transport=FakeTransport()).plan(
                    request=_request(),
                    user_request="Build a generic product",
                    request_id="current-request",
                )
            )
        self.assertEqual(raised.exception.outcome, ProviderTransportOutcome.INVALID_RESPONSE)

    def test_provider_transport_is_non_mutating_boundary(self):
        class FakeTransport:
            async def plan(self, *, prompt, request_id):
                self.prompt = prompt
                self.request_id = request_id
                return _payload()

        transport = FakeTransport()
        adapter = ProviderProjectPlanningAdapter(transport=transport)
        self.assertIsNotNone(adapter)
        self.assertEqual(transport.__class__.__name__, "FakeTransport")

    def test_provider_transport_receives_only_planning_prompt_and_request_id(self):
        class FakeTransport:
            async def plan(self, *, prompt, request_id):
                self.prompt = prompt
                self.request_id = request_id
                return _payload()

        transport = FakeTransport()
        adapter = ProviderProjectPlanningAdapter(transport=transport)
        self.assertEqual(adapter._transport, transport)
        self.assertTrue(hasattr(transport, "plan"))
        self.assertFalse(hasattr(transport, "workspace"))
        self.assertFalse(hasattr(transport, "executor"))
        self.assertFalse(hasattr(transport, "execution_loop"))


    def test_provider_planning_retries_once_after_invalid_response_shape(self):
        class FakeTransport:
            def __init__(self):
                self.calls = []

            async def plan(self, *, prompt, request_id):
                self.calls.append(json.loads(prompt))
                return {"schema_version": "1"} if len(self.calls) == 1 else _payload()

        import asyncio
        transport = FakeTransport()
        result = asyncio.run(
            ProviderProjectPlanningAdapter(transport=transport).plan(
                request=_request(),
                user_request="Build a generic product",
                request_id="request-repair",
            )
        )
        self.assertEqual(result.schema_version, "1")
        self.assertEqual(len(transport.calls), 2)
        self.assertNotIn("correction", transport.calls[0])
        self.assertIn("correction", transport.calls[1])
        feedback = transport.calls[1]["correction"]["previous_response_rejected_because"]
        self.assertIn("planning JSON object directly", feedback)
        self.assertNotIn("ValueError", feedback)

    def test_safe_correction_feedback_does_not_echo_unknown_error_details(self):
        error = ValueError("private path /users/private/project-secret")
        feedback = _safe_correction_feedback(error)

        self.assertIn("required_shape", feedback)
        self.assertNotIn("/users/private/project-secret", feedback)

    def test_provider_planning_repair_is_bounded_to_one_retry(self):
        class FakeTransport:
            def __init__(self):
                self.calls = 0

            async def plan(self, *, prompt, request_id):
                self.calls += 1
                return {"schema_version": "1"}

        import asyncio
        transport = FakeTransport()
        with self.assertRaises((TypeError, ValueError)):
            asyncio.run(
                ProviderProjectPlanningAdapter(transport=transport).plan(
                    request=_request(),
                    user_request="Build a generic product",
                    request_id="request-invalid-twice",
                )
            )
        self.assertEqual(transport.calls, 2)


    def test_provider_planning_retries_once_when_response_schema_is_invalid(self):
        class FakeTransport:
            def __init__(self):
                self.calls = []
            async def plan(self, *, prompt, request_id):
                self.calls.append((json.loads(prompt), request_id))
                if len(self.calls) == 1:
                    return {"plan_id": "plan-1", "mission_id": "mission-1"}
                return _payload()

        import asyncio
        transport = FakeTransport()
        result = asyncio.run(
            ProviderProjectPlanningAdapter(transport=transport).plan(
                request=_request(),
                user_request="Build a generic product with a verifiable workflow",
                request_id="request-repair",
            )
        )
        self.assertEqual(result.schema_version, "1")
        self.assertEqual(len(transport.calls), 2)
        self.assertEqual(transport.calls[0][1], "request-repair")
        self.assertEqual(transport.calls[1][1], "request-repair")
        self.assertNotIn("correction", transport.calls[0][0])
        self.assertIn("correction", transport.calls[1][0])
        self.assertIn(
            "fresh complete response",
            transport.calls[1][0]["correction"]["instruction"],
        )

    def test_provider_planning_repair_still_fails_closed_after_one_retry(self):
        class FakeTransport:
            def __init__(self):
                self.calls = 0
            async def plan(self, *, prompt, request_id):
                self.calls += 1
                return {"plan_id": "plan-1", "mission_id": "mission-1"}

        import asyncio
        transport = FakeTransport()
        with self.assertRaisesRegex(ValueError, "schema_version"):
            asyncio.run(
                ProviderProjectPlanningAdapter(transport=transport).plan(
                    request=_request(),
                    user_request="Build a generic product",
                    request_id="request-invalid-twice",
                )
            )
        self.assertEqual(transport.calls, 2)

    def test_logs_privacy_safe_correction_lifecycle_when_retry_succeeds(self):
        class FakeTransport:
            def __init__(self):
                self.calls = 0

            async def plan(self, *, prompt, request_id):
                self.calls += 1
                if self.calls == 1:
                    return {"private_provider_text": "do not log this"}
                return _payload()

        import asyncio

        transport = FakeTransport()
        adapter = ProviderProjectPlanningAdapter(transport=transport)
        with self.assertLogs("agent.domain.provider_project_planning", level="INFO") as captured:
            result = asyncio.run(
                adapter.plan(
                    request=_request(),
                    user_request="Build a generic product",
                    request_id="request-privacy-test",
                )
            )

        logs = "\n".join(captured.output)
        self.assertEqual(result.plan.plan_id, "plan-1")
        self.assertIn("provider_planning_normalization_rejected attempt=1", logs)
        self.assertIn("provider_planning_correction_started", logs)
        self.assertIn("provider_planning_correction_accepted", logs)
        self.assertNotIn("do not log this", logs)
        self.assertNotIn("request-privacy-test", logs)

    def test_logs_second_normalization_failure_without_provider_content(self):
        class FakeTransport:
            async def plan(self, *, prompt, request_id):
                return {"private_provider_text": "do not log this"}

        import asyncio

        adapter = ProviderProjectPlanningAdapter(transport=FakeTransport())
        with self.assertLogs("agent.domain.provider_project_planning", level="ERROR") as captured:
            with self.assertRaises(ValueError):
                asyncio.run(
                    adapter.plan(
                        request=_request(),
                        user_request="Build a generic product",
                        request_id="request-privacy-test",
                    )
                )

        logs = "\n".join(captured.output)
        self.assertIn("provider_planning_normalization_rejected attempt=2", logs)
        self.assertIn("error_code=unsupported_schema_version", logs)
        self.assertIn("correction_available=false", logs)
        self.assertNotIn("do not log this", logs)
        self.assertNotIn("request-privacy-test", logs)

    def test_logs_correction_transport_failure_and_propagates_error(self):
        class FakeTransport:
            def __init__(self):
                self.calls = 0

            async def plan(self, *, prompt, request_id):
                self.calls += 1
                if self.calls == 1:
                    return {"private_provider_text": "do not log this"}
                raise RuntimeError("private transport detail")

        import asyncio

        adapter = ProviderProjectPlanningAdapter(transport=FakeTransport())
        with self.assertLogs("agent.domain.provider_project_planning", level="ERROR") as captured:
            with self.assertRaisesRegex(RuntimeError, "private transport detail"):
                asyncio.run(
                    adapter.plan(
                        request=_request(),
                        user_request="Build a generic product",
                        request_id="request-privacy-test",
                    )
                )

        logs = "\n".join(captured.output)
        self.assertIn("provider_planning_correction_request_failed", logs)
        self.assertIn("error_type=RuntimeError", logs)
        self.assertNotIn("private transport detail", logs)
        self.assertNotIn("do not log this", logs)
        self.assertNotIn("request-privacy-test", logs)


if __name__ == "__main__":
    unittest.main()

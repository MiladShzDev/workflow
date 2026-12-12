from __future__ import annotations

import unittest

from agent.inference.comfyui_api_client import (
    ComfyUIReadOnlyApiClient,
)
from agent.inference.comfyui_workflow_compiler import (
    ComfyUIAdmittedNode,
    ComfyUIManagedReference,
    ComfyUIOutputLink,
    ComfyUIWorkflowCompiler,
    ComfyUIWorkflowError,
    ComfyUIWorkflowNode,
    ComfyUIWorkflowSpec,
)


class ComfyUIWorkflowCompilerTests(unittest.TestCase):
    PACKAGE_HASH = "a" * 64

    def setUp(self):
        payload = {
            "LoadImage": {
                "input": {"required": {"image": ["STRING"]}},
                "output": ["IMAGE"],
            },
            "SaveImage": {
                "input": {"required": {"images": ["IMAGE"]}},
                "output": [],
                "output_node": True,
            },
            "SaveVideo": {
                "input": {"required": {"video": ["VIDEO"]}},
                "output": [],
                "output_node": True,
            },
            "SaveMask": {
                "input": {"required": {"mask": ["MASK"]}},
                "output": [],
                "output_node": True,
            },
        }
        self.inventory = ComfyUIReadOnlyApiClient.parse_node_inventory(payload)
        self.admissions = {
            "LoadImage": ComfyUIAdmittedNode(
                class_type="LoadImage",
                package_id="comfyui-core",
                package_version="0.46.4",
                package_fingerprint=self.PACKAGE_HASH,
                tasks=("image",),
                required_input_types=(("image", "STRING"),),
                optional_input_types=(),
                output_types=("IMAGE",),
                output_node=False,
                path_input_names=("image",),
            ),
            "SaveImage": ComfyUIAdmittedNode(
                class_type="SaveImage",
                package_id="comfyui-core",
                package_version="0.46.4",
                package_fingerprint=self.PACKAGE_HASH,
                tasks=("image",),
                required_input_types=(("images", "IMAGE"),),
                optional_input_types=(),
                output_types=(),
                output_node=True,
            ),
            "SaveVideo": ComfyUIAdmittedNode(
                class_type="SaveVideo",
                package_id="comfyui-core",
                package_version="0.46.4",
                package_fingerprint=self.PACKAGE_HASH,
                tasks=("video",),
                required_input_types=(("video", "VIDEO"),),
                optional_input_types=(),
                output_types=(),
                output_node=True,
            ),
            "SaveMask": ComfyUIAdmittedNode(
                class_type="SaveMask",
                package_id="comfyui-core",
                package_version="0.46.4",
                package_fingerprint=self.PACKAGE_HASH,
                tasks=("image",),
                required_input_types=(("mask", "MASK"),),
                optional_input_types=(),
                output_types=(),
                output_node=True,
            ),
        }
        self.compiler = ComfyUIWorkflowCompiler()

    def _valid_spec(self):
        return ComfyUIWorkflowSpec(
            workflow_id="basic-image",
            task="image",
            nodes=(
                ComfyUIWorkflowNode(
                    node_id="load",
                    class_type="LoadImage",
                    inputs={
                        "image": ComfyUIManagedReference(
                            "input_asset", "image-asset-1"
                        )
                    },
                ),
                ComfyUIWorkflowNode(
                    node_id="save",
                    class_type="SaveImage",
                    inputs={"images": ComfyUIOutputLink("load", 0)},
                ),
            ),
            output_node_ids=("save",),
        )

    def test_compiles_admitted_graph_and_returns_fresh_prompt_graph(self):
        compiled = self.compiler.compile(
            self._valid_spec(),
            inventory=self.inventory,
            admissions=self.admissions,
            managed_references={"input_asset:image-asset-1": "inputs/image-asset-1.png"},
        )
        self.assertEqual(len(compiled.fingerprint), 64)
        self.assertEqual(compiled.package_fingerprints, (self.PACKAGE_HASH,))
        graph = compiled.to_prompt_graph()
        self.assertEqual(graph["load"]["class_type"], "LoadImage")
        self.assertEqual(graph["load"]["inputs"]["image"], "inputs/image-asset-1.png")
        self.assertEqual(graph["save"]["inputs"]["images"], ["load", 0])
        graph["save"]["inputs"]["images"] = ["forged", 99]
        graph["load"]["inputs"]["image"] = "../../outside.png"
        self.assertEqual(
            compiled.to_prompt_graph()["save"]["inputs"]["images"], ["load", 0]
        )
        self.assertEqual(
            compiled.to_prompt_graph()["load"]["inputs"]["image"],
            "inputs/image-asset-1.png",
        )

    def test_fingerprint_is_independent_of_node_declaration_order(self):
        spec = self._valid_spec()
        reversed_spec = ComfyUIWorkflowSpec(
            workflow_id=spec.workflow_id,
            task=spec.task,
            nodes=tuple(reversed(spec.nodes)),
            output_node_ids=spec.output_node_ids,
        )
        references = {"input_asset:image-asset-1": "inputs/image-asset-1.png"}
        first = self.compiler.compile(
            spec,
            inventory=self.inventory,
            admissions=self.admissions,
            managed_references=references,
        )
        second = self.compiler.compile(
            reversed_spec,
            inventory=self.inventory,
            admissions=self.admissions,
            managed_references=references,
        )
        self.assertEqual(first.fingerprint, second.fingerprint)

    def test_unknown_or_unadmitted_node_is_rejected(self):
        spec = ComfyUIWorkflowSpec(
            workflow_id="unknown-node",
            task="image",
            nodes=(ComfyUIWorkflowNode("one", "UnknownNode", {}),),
            output_node_ids=("one",),
        )
        with self.assertRaises(ComfyUIWorkflowError) as raised:
            self.compiler.compile(
                spec, inventory=self.inventory, admissions=self.admissions
            )
        self.assertEqual(raised.exception.code, "COMFYUI_NODE_NOT_ADMITTED")

    def test_missing_or_unexpected_inputs_are_rejected(self):
        cases = (
            ComfyUIWorkflowNode("load", "LoadImage", {}),
            ComfyUIWorkflowNode(
                "load", "LoadImage", {"image": "input.png", "arbitrary": "x"}
            ),
        )
        for node in cases:
            spec = ComfyUIWorkflowSpec(
                workflow_id="bad-inputs",
                task="image",
                nodes=(node,),
                output_node_ids=("load",),
            )
            with self.subTest(inputs=node.inputs), self.assertRaises(ComfyUIWorkflowError):
                self.compiler.compile(
                    spec, inventory=self.inventory, admissions=self.admissions
                )

    def test_schema_drift_fails_closed(self):
        altered = ComfyUIReadOnlyApiClient.parse_node_inventory({
            "LoadImage": {
                "input": {"required": {"image": ["IMAGE"]}},
                "output": ["IMAGE"],
            },
            "SaveImage": {
                "input": {"required": {"images": ["IMAGE"]}},
                "output": [],
                "output_node": True,
            },
        })
        with self.assertRaises(ComfyUIWorkflowError) as raised:
            self.compiler.compile(
                self._valid_spec(), inventory=altered, admissions=self.admissions
            )
        self.assertEqual(raised.exception.code, "COMFYUI_NODE_SCHEMA_DRIFT")

    def test_incompatible_and_out_of_range_links_are_rejected(self):
        for link in (ComfyUIOutputLink("load", 1), ComfyUIOutputLink("load", 0)):
            spec = ComfyUIWorkflowSpec(
                workflow_id="bad-link",
                task="image",
                nodes=(
                    ComfyUIWorkflowNode(
                        "load", "LoadImage",
                        {"image": ComfyUIManagedReference("input_asset", "image-asset-1")},
                    ),
                    ComfyUIWorkflowNode("save", "SaveMask", {"mask": link}),
                ),
                output_node_ids=("save",),
            )
            with self.subTest(link=link), self.assertRaises(ComfyUIWorkflowError):
                self.compiler.compile(
                    spec,
                    inventory=self.inventory,
                    admissions=self.admissions,
                    managed_references={"input_asset:image-asset-1": "input.png"},
                )

    def test_cycle_is_rejected(self):
        payload = {
            "PassImage": {
                "input": {"required": {"image": ["IMAGE"]}},
                "output": ["IMAGE"],
            },
            "SaveImage": {
                "input": {"required": {"images": ["IMAGE"]}},
                "output": [],
                "output_node": True,
            },
        }
        inventory = ComfyUIReadOnlyApiClient.parse_node_inventory(payload)
        admission = ComfyUIAdmittedNode(
            class_type="PassImage",
            package_id="comfyui-core",
            package_version="0.46.4",
            package_fingerprint=self.PACKAGE_HASH,
            tasks=("image",),
            required_input_types=(("image", "IMAGE"),),
            optional_input_types=(),
            output_types=("IMAGE",),
            output_node=False,
        )
        spec = ComfyUIWorkflowSpec(
            workflow_id="cycle",
            task="image",
            nodes=(
                ComfyUIWorkflowNode("a", "PassImage", {"image": ComfyUIOutputLink("b", 0)}),
                ComfyUIWorkflowNode("b", "PassImage", {"image": ComfyUIOutputLink("a", 0)}),
                ComfyUIWorkflowNode("save", "SaveImage", {"images": ComfyUIOutputLink("a", 0)}),
            ),
            output_node_ids=("save",),
        )
        save_admission = ComfyUIAdmittedNode(
            class_type="SaveImage",
            package_id="comfyui-core",
            package_version="0.46.4",
            package_fingerprint=self.PACKAGE_HASH,
            tasks=("image",),
            required_input_types=(("images", "IMAGE"),),
            optional_input_types=(),
            output_types=(),
            output_node=True,
        )
        with self.assertRaises(ComfyUIWorkflowError) as raised:
            self.compiler.compile(
                spec,
                inventory=inventory,
                admissions={"PassImage": admission, "SaveImage": save_admission},
            )
        self.assertEqual(
            raised.exception.code, "COMFYUI_WORKFLOW_CYCLE_REJECTED"
        )

    def test_output_must_be_an_admitted_output_node(self):
        spec = ComfyUIWorkflowSpec(
            workflow_id="bad-output",
            task="image",
            nodes=(ComfyUIWorkflowNode(
                "load", "LoadImage",
                {"image": ComfyUIManagedReference("input_asset", "image-asset-1")},
            ),),
            output_node_ids=("load",),
        )
        with self.assertRaises(ComfyUIWorkflowError) as raised:
            self.compiler.compile(
                spec,
                inventory=self.inventory,
                admissions=self.admissions,
                managed_references={"input_asset:image-asset-1": "input.png"},
            )
        self.assertEqual(
            raised.exception.code, "COMFYUI_WORKFLOW_OUTPUT_INVALID"
        )

    def test_node_task_must_be_explicitly_admitted(self):
        spec = ComfyUIWorkflowSpec(
            workflow_id="video-not-image",
            task="image",
            nodes=(ComfyUIWorkflowNode("save", "SaveVideo", {"video": "clip"}),),
            output_node_ids=("save",),
        )
        with self.assertRaises(ComfyUIWorkflowError) as raised:
            self.compiler.compile(
                spec, inventory=self.inventory, admissions=self.admissions
            )
        self.assertEqual(
            raised.exception.code, "COMFYUI_NODE_TASK_UNSUPPORTED"
        )

    def test_non_scalar_literals_are_rejected(self):
        spec = ComfyUIWorkflowSpec(
            workflow_id="object-input",
            task="image",
            nodes=(
                ComfyUIWorkflowNode(
                    "save", "SaveImage", {"images": {"path": "/etc/passwd"}}
                ),
            ),
            output_node_ids=("save",),
        )
        with self.assertRaises(ComfyUIWorkflowError) as raised:
            self.compiler.compile(
                spec, inventory=self.inventory, admissions=self.admissions
            )
        self.assertEqual(
            raised.exception.code, "COMFYUI_WORKFLOW_LITERAL_INVALID"
        )

    def test_path_inputs_require_resolved_managed_references(self):
        for value, mapping, expected in (
            (
                "input.png",
                {"input_asset:image-asset-1": "input.png"},
                "COMFYUI_MANAGED_REFERENCE_REQUIRED",
            ),
            (
                ComfyUIManagedReference("input_asset", "image-asset-1"),
                {},
                "COMFYUI_MANAGED_REFERENCE_UNRESOLVED",
            ),
            (
                ComfyUIManagedReference("input_asset", "image-asset-1"),
                {"input_asset:image-asset-1": "../outside.png"},
                "COMFYUI_MANAGED_REFERENCE_UNRESOLVED",
            ),
        ):
            spec = ComfyUIWorkflowSpec(
                workflow_id="unsafe-path",
                task="image",
                nodes=(
                    ComfyUIWorkflowNode("load", "LoadImage", {"image": value}),
                ),
                output_node_ids=("load",),
            )
            with self.subTest(expected=expected), self.assertRaises(
                ComfyUIWorkflowError
            ) as raised:
                self.compiler.compile(
                    spec,
                    inventory=self.inventory,
                    admissions=self.admissions,
                    managed_references=mapping,
                )
            self.assertEqual(raised.exception.code, expected)

    def test_scalar_literals_match_comfy_socket_types(self):
        valid_values = (
            (12, "INT"),
            (1.25, "FLOAT"),
            ("a prompt", "STRING"),
            (True, "BOOLEAN"),
            ("euler", "COMBO"),
        )
        for value, socket_type in valid_values:
            with self.subTest(value=value, socket_type=socket_type):
                ComfyUIWorkflowCompiler._validate_literal(value, socket_type)

        invalid_values = (
            (True, "INT"),
            ("12", "INT"),
            (1.5, "BOOLEAN"),
            ({"value": 1}, "STRING"),
            ("value", "IMAGE"),
        )
        for value, socket_type in invalid_values:
            with self.subTest(value=value, socket_type=socket_type), self.assertRaises(
                ComfyUIWorkflowError
            ):
                ComfyUIWorkflowCompiler._validate_literal(value, socket_type)

    def test_external_url_and_path_scheme_literals_are_rejected(self):
        for value in ("https://example.invalid", "  https://example.invalid", "file:///etc/passwd"):
            spec = ComfyUIWorkflowSpec(
                workflow_id="external-url",
                task="image",
                nodes=(ComfyUIWorkflowNode("save", "SaveImage", {"images": value}),),
                output_node_ids=("save",),
            )
            with self.subTest(value=value), self.assertRaises(
                ComfyUIWorkflowError
            ) as raised:
                self.compiler.compile(
                    spec, inventory=self.inventory, admissions=self.admissions
                )
            self.assertEqual(
                raised.exception.code, "COMFYUI_WORKFLOW_LITERAL_INVALID"
            )


if __name__ == "__main__":
    unittest.main()

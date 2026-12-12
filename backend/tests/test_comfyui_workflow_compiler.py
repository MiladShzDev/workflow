from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from agent.inference.comfyui_api_client import (
    ComfyUIReadOnlyApiClient,
)
from agent.inference.comfyui_artifact_resolver import (
    ComfyUIManagedArtifactRecord,
    ComfyUIManagedArtifactResolver,
    ComfyUIManagedReference,
    ComfyUIResolvedManagedReferences,
)
from agent.inference.comfyui_workflow_compiler import (
    ComfyUIAdmittedNode,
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
        self.temp = tempfile.TemporaryDirectory()
        self.comfy_root = Path(self.temp.name) / "comfyui"
        for relative in ("models/checkpoints", "input", "output"):
            (self.comfy_root / relative).mkdir(parents=True, exist_ok=True)
        image_bytes = b"managed image bytes"
        (self.comfy_root / "input" / "image-asset-1.png").write_bytes(image_bytes)
        reference = ComfyUIManagedReference("input_asset", "image-asset-1")
        record = ComfyUIManagedArtifactRecord(
            reference=reference,
            relative_path="image-asset-1.png",
            size_bytes=len(image_bytes),
            sha256=hashlib.sha256(image_bytes).hexdigest(),
        )
        self.managed_references = ComfyUIManagedArtifactResolver(
            self.comfy_root
        ).resolve(
            references=(reference,),
            records={"input_asset:image-asset-1": record},
        )

    def tearDown(self):
        self.temp.cleanup()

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
            managed_references=self.managed_references,
        )
        self.assertEqual(len(compiled.fingerprint), 64)
        self.assertEqual(compiled.package_fingerprints, (self.PACKAGE_HASH,))
        graph = compiled.to_prompt_graph()
        self.assertEqual(graph["load"]["class_type"], "LoadImage")
        self.assertEqual(graph["load"]["inputs"]["image"], "image-asset-1.png")
        self.assertEqual(
            compiled.managed_reference_fingerprint, self.managed_references.fingerprint
        )
        self.assertEqual(graph["save"]["inputs"]["images"], ["load", 0])
        graph["save"]["inputs"]["images"] = ["forged", 99]
        graph["load"]["inputs"]["image"] = "../../outside.png"
        self.assertEqual(
            compiled.to_prompt_graph()["save"]["inputs"]["images"], ["load", 0]
        )
        self.assertEqual(
            compiled.to_prompt_graph()["load"]["inputs"]["image"],
            "image-asset-1.png",
        )

    def test_fingerprint_is_independent_of_node_declaration_order(self):
        spec = self._valid_spec()
        reversed_spec = ComfyUIWorkflowSpec(
            workflow_id=spec.workflow_id,
            task=spec.task,
            nodes=tuple(reversed(spec.nodes)),
            output_node_ids=spec.output_node_ids,
        )
        first = self.compiler.compile(
            spec,
            inventory=self.inventory,
            admissions=self.admissions,
            managed_references=self.managed_references,
        )
        second = self.compiler.compile(
            reversed_spec,
            inventory=self.inventory,
            admissions=self.admissions,
            managed_references=self.managed_references,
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

    def test_input_constraints_are_pinned_and_enforced(self):
        payload = {
            "VideoSampler": {
                "input": {
                    "required": {
                        "steps": ["INT", {"default": 5, "min": 1, "max": 10, "step": 2}],
                        "sampler": [["euler", "dpmpp"], {"default": "euler"}],
                    }
                },
                "output": [],
                "output_node": True,
            }
        }
        inventory = ComfyUIReadOnlyApiClient.parse_node_inventory(payload)
        descriptor = inventory.nodes[0]
        admission = ComfyUIAdmittedNode(
            class_type="VideoSampler",
            package_id="comfyui-core",
            package_version="0.46.4",
            package_fingerprint=self.PACKAGE_HASH,
            tasks=("video",),
            required_input_types=descriptor.required_input_types,
            optional_input_types=descriptor.optional_input_types,
            output_types=descriptor.output_types,
            output_node=True,
            required_input_schema_json=descriptor.required_input_schema_json,
            optional_input_schema_json=descriptor.optional_input_schema_json,
        )

        def compile_values(steps, sampler):
            spec = ComfyUIWorkflowSpec(
                workflow_id="bounded-video-sampler",
                task="video",
                nodes=(ComfyUIWorkflowNode(
                    "sampler",
                    "VideoSampler",
                    {"steps": steps, "sampler": sampler},
                ),),
                output_node_ids=("sampler",),
            )
            return self.compiler.compile(
                spec,
                inventory=inventory,
                admissions={"VideoSampler": admission},
            )

        self.assertEqual(
            compile_values(5, "euler").to_prompt_graph()["sampler"]["inputs"],
            {"steps": 5, "sampler": "euler"},
        )
        for steps, sampler in ((11, "euler"), (4, "euler"), (5, "unknown")):
            with self.subTest(steps=steps, sampler=sampler), self.assertRaises(
                ComfyUIWorkflowError
            ) as raised:
                compile_values(steps, sampler)
            self.assertEqual(
                raised.exception.code, "COMFYUI_WORKFLOW_LITERAL_VALUE_OUT_OF_RANGE"
            )

        changed_inventory = ComfyUIReadOnlyApiClient.parse_node_inventory({
            "VideoSampler": {
                "input": {
                    "required": {
                        "steps": ["INT", {"default": 5, "min": 1, "max": 11, "step": 1}],
                        "sampler": [["euler", "dpmpp"], {"default": "euler"}],
                    }
                },
                "output": [],
                "output_node": True,
            }
        })
        valid_spec = ComfyUIWorkflowSpec(
            workflow_id="bounded-video-sampler",
            task="video",
            nodes=(ComfyUIWorkflowNode(
                "sampler", "VideoSampler", {"steps": 5, "sampler": "euler"}
            ),),
            output_node_ids=("sampler",),
        )
        with self.assertRaises(ComfyUIWorkflowError) as raised:
            self.compiler.compile(
                valid_spec,
                inventory=changed_inventory,
                admissions={"VideoSampler": admission},
            )
        self.assertEqual(raised.exception.code, "COMFYUI_NODE_SCHEMA_DRIFT")

        changed_descriptor = changed_inventory.nodes[0]
        changed_admission = ComfyUIAdmittedNode(
            class_type="VideoSampler",
            package_id="comfyui-core",
            package_version="0.46.4",
            package_fingerprint=self.PACKAGE_HASH,
            tasks=("video",),
            required_input_types=changed_descriptor.required_input_types,
            optional_input_types=changed_descriptor.optional_input_types,
            output_types=changed_descriptor.output_types,
            output_node=True,
            required_input_schema_json=changed_descriptor.required_input_schema_json,
            optional_input_schema_json=changed_descriptor.optional_input_schema_json,
        )
        changed_compiled = self.compiler.compile(
            valid_spec,
            inventory=changed_inventory,
            admissions={"VideoSampler": changed_admission},
        )
        self.assertNotEqual(
            compile_values(5, "euler").fingerprint,
            changed_compiled.fingerprint,
        )

    def test_managed_combo_model_inputs_require_an_admitted_filename(self):
        model_bytes = b"managed model artifact"
        model_path = self.comfy_root / "models" / "checkpoints" / "video-model.safetensors"
        model_path.write_bytes(model_bytes)
        reference = ComfyUIManagedReference("model", "video-model")
        managed = ComfyUIManagedArtifactResolver(self.comfy_root).resolve(
            references=(reference,),
            records={
                "model:video-model": ComfyUIManagedArtifactRecord(
                    reference=reference,
                    relative_path="video-model.safetensors",
                    size_bytes=len(model_bytes),
                    sha256=hashlib.sha256(model_bytes).hexdigest(),
                    model_category="checkpoints",
                )
            },
        )
        payload = {
            "CheckpointLoaderSimple": {
                "input": {
                    "required": {
                        "ckpt_name": [["video-model.safetensors", "other-model.safetensors"]]
                    }
                },
                "output": ["MODEL"],
            },
            "UseModel": {
                "input": {"required": {"model": ["MODEL"]}},
                "output": [],
                "output_node": True,
            },
        }
        inventory = ComfyUIReadOnlyApiClient.parse_node_inventory(payload)
        loader_descriptor, sink_descriptor = inventory.nodes
        admissions = {
            "CheckpointLoaderSimple": ComfyUIAdmittedNode(
                class_type="CheckpointLoaderSimple",
                package_id="comfyui-core",
                package_version="0.46.4",
                package_fingerprint=self.PACKAGE_HASH,
                tasks=("video",),
                required_input_types=loader_descriptor.required_input_types,
                optional_input_types=loader_descriptor.optional_input_types,
                output_types=loader_descriptor.output_types,
                output_node=False,
                path_input_names=("ckpt_name",),
                required_input_schema_json=loader_descriptor.required_input_schema_json,
                optional_input_schema_json=loader_descriptor.optional_input_schema_json,
            ),
            "UseModel": ComfyUIAdmittedNode(
                class_type="UseModel",
                package_id="comfyui-core",
                package_version="0.46.4",
                package_fingerprint=self.PACKAGE_HASH,
                tasks=("video",),
                required_input_types=sink_descriptor.required_input_types,
                optional_input_types=sink_descriptor.optional_input_types,
                output_types=sink_descriptor.output_types,
                output_node=True,
                required_input_schema_json=sink_descriptor.required_input_schema_json,
                optional_input_schema_json=sink_descriptor.optional_input_schema_json,
            ),
        }
        spec = ComfyUIWorkflowSpec(
            workflow_id="managed-combo-model",
            task="video",
            nodes=(
                ComfyUIWorkflowNode(
                    "loader", "CheckpointLoaderSimple", {"ckpt_name": reference}
                ),
                ComfyUIWorkflowNode(
                    "sink", "UseModel", {"model": ComfyUIOutputLink("loader", 0)}
                ),
            ),
            output_node_ids=("sink",),
        )
        compiled = self.compiler.compile(
            spec,
            inventory=inventory,
            admissions=admissions,
            managed_references=managed,
        )
        self.assertEqual(
            compiled.to_prompt_graph()["loader"]["inputs"]["ckpt_name"],
            "video-model.safetensors",
        )

        unavailable_inventory = ComfyUIReadOnlyApiClient.parse_node_inventory({
            "CheckpointLoaderSimple": {
                "input": {
                    "required": {"ckpt_name": [["other-model.safetensors"]]}
                },
                "output": ["MODEL"],
            },
            "UseModel": {
                "input": {"required": {"model": ["MODEL"]}},
                "output": [],
                "output_node": True,
            },
        })
        unavailable_loader = unavailable_inventory.nodes[0]
        unavailable_admission = ComfyUIAdmittedNode(
            class_type="CheckpointLoaderSimple",
            package_id="comfyui-core",
            package_version="0.46.4",
            package_fingerprint=self.PACKAGE_HASH,
            tasks=("video",),
            required_input_types=unavailable_loader.required_input_types,
            optional_input_types=unavailable_loader.optional_input_types,
            output_types=unavailable_loader.output_types,
            output_node=False,
            path_input_names=("ckpt_name",),
            required_input_schema_json=unavailable_loader.required_input_schema_json,
            optional_input_schema_json=unavailable_loader.optional_input_schema_json,
        )
        with self.assertRaises(ComfyUIWorkflowError) as raised:
            self.compiler.compile(
                spec,
                inventory=unavailable_inventory,
                admissions={
                    "CheckpointLoaderSimple": unavailable_admission,
                    "UseModel": admissions["UseModel"],
                },
                managed_references=managed,
            )
        self.assertEqual(
            raised.exception.code, "COMFYUI_MANAGED_REFERENCE_UNRESOLVED"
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
                    managed_references=self.managed_references,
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
                managed_references=self.managed_references,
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
        spec = ComfyUIWorkflowSpec(
            workflow_id="unsafe-path",
            task="image",
            nodes=(
                ComfyUIWorkflowNode("load", "LoadImage", {"image": "input.png"}),
            ),
            output_node_ids=("load",),
        )
        with self.assertRaises(ComfyUIWorkflowError) as raised:
            self.compiler.compile(
                spec,
                inventory=self.inventory,
                admissions=self.admissions,
                managed_references=self.managed_references,
            )
        self.assertEqual(
            raised.exception.code, "COMFYUI_MANAGED_REFERENCE_REQUIRED"
        )

        unresolved_spec = ComfyUIWorkflowSpec(
            workflow_id="unresolved-path",
            task="image",
            nodes=(
                ComfyUIWorkflowNode(
                    "load", "LoadImage",
                    {"image": ComfyUIManagedReference("input_asset", "unknown-asset")},
                ),
            ),
            output_node_ids=("load",),
        )
        empty_resolved = ComfyUIResolvedManagedReferences({}, "b" * 64)
        with self.assertRaises(ComfyUIWorkflowError) as raised:
            self.compiler.compile(
                unresolved_spec,
                inventory=self.inventory,
                admissions=self.admissions,
                managed_references=empty_resolved,
            )
        self.assertEqual(
            raised.exception.code, "COMFYUI_MANAGED_REFERENCE_UNRESOLVED"
        )

    def test_unused_resolved_reference_is_rejected(self):
        unused = ComfyUIManagedReference("input_asset", "unused-asset")
        payload = b"managed image bytes"
        unused_record = ComfyUIManagedArtifactRecord(
            reference=unused,
            relative_path="image-asset-1.png",
            size_bytes=len(payload),
            sha256=hashlib.sha256(payload).hexdigest(),
        )
        resolved_with_extra = ComfyUIManagedArtifactResolver(
            self.comfy_root
        ).resolve(
            references=(
                ComfyUIManagedReference("input_asset", "image-asset-1"),
                unused,
            ),
            records={
                "input_asset:image-asset-1": ComfyUIManagedArtifactRecord(
                    reference=ComfyUIManagedReference("input_asset", "image-asset-1"),
                    relative_path="image-asset-1.png",
                    size_bytes=len(payload),
                    sha256=hashlib.sha256(payload).hexdigest(),
                ),
                "input_asset:unused-asset": unused_record,
            },
        )
        with self.assertRaises(ComfyUIWorkflowError) as raised:
            self.compiler.compile(
                self._valid_spec(),
                inventory=self.inventory,
                admissions=self.admissions,
                managed_references=resolved_with_extra,
            )
        self.assertEqual(
            raised.exception.code, "COMFYUI_MANAGED_REFERENCE_SET_MISMATCH"
        )

    def test_untyped_managed_path_mapping_is_rejected(self):
        with self.assertRaises(ComfyUIWorkflowError) as raised:
            self.compiler.compile(
                self._valid_spec(),
                inventory=self.inventory,
                admissions=self.admissions,
                managed_references={"input_asset:image-asset-1": "input.png"},
            )
        self.assertEqual(raised.exception.code, "COMFYUI_WORKFLOW_INPUT_INVALID")

    def test_scalar_literals_match_comfy_socket_types(self):
        def schema_json(socket_type, options=()):
            return json.dumps({
                "socket_type": socket_type,
                "combo_options": list(options),
                "config": {},
            }, separators=(",", ":"), sort_keys=True)

        valid_values = (
            (12, "INT", ()),
            (1.25, "FLOAT", ()),
            ("a prompt", "STRING", ()),
            (True, "BOOLEAN", ()),
            ("euler", "COMBO", ("euler", "dpmpp")),
        )
        for value, socket_type, options in valid_values:
            with self.subTest(value=value, socket_type=socket_type):
                ComfyUIWorkflowCompiler._validate_literal(
                    value, socket_type, schema_json=schema_json(socket_type, options)
                )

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
                ComfyUIWorkflowCompiler._validate_literal(
                    value, socket_type, schema_json=schema_json(socket_type)
                )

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

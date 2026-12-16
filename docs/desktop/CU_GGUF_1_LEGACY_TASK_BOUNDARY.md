# CU-GGUF-1 — Legacy Operation Continuation / New Task Boundary

## Status

Source implementation is committed to `main`; developer-local Flutter validation is pending. This document records the bounded implementation contract, not full Computer Use acceptance.

## Entry-point separation

- New Composer Computer Use submissions enter `_sendComputerUseTaskPrompt` and the canonical `TaskService.queueTask` path.
- The Task entry point independently checks `ComputerUseModelSelectionPolicy.isEligibleForNewTask` before queueing. Only reviewed API adapters and Local Ollama are eligible. Local GGUF is rejected even if its protocol field is mislabeled as `ollama_chat_v1`.
- The Task gate is independent of persisted Operation continuation. A model's presence in a previous Operation does not grant eligibility for a new Task.
- Legacy inference/proposal code in `_sendLocalPrompt` is not used by the current Composer Computer Use branch. It is not deleted in this slice because historical Operation records and their lifecycle must remain available.

## Existing GGUF Operation continuity

- Existing Operation records continue to use `ComputerUseOperationService.list/get/decide` and the shared `ComputerUseOperationRunner` lifecycle.
- Local GGUF continuation resolves only when the persisted Operation's exact `provider_id` and `model_id` match the currently configured Provider ID and GGUF model-path basename.
- A changed Provider, changed model path/model identity, unsupported local runtime, or missing identity fails closed.
- The existing GGUF continuation remains text-only. It does not enable screenshot/visual inference, Provider Tool transport, new Task creation, automatic model substitution, or fallback.
- Backend remains authoritative for approval, Operation digest, Action admission, idempotency, execution, outcome reconciliation and terminal verification. The binding policy grants no execution authority.

## Explicit non-goals

No GGUF Tool adapter, Provider capability expansion, Backend Task eligibility, ADR-080 ingress/admission/consumer changes, new dispatcher/registry/ledger, schema migration, approval redesign, Action catalogue change, or Operation replay behavior is introduced.

## Focused regression tests

Run from `desktop/`:

```bash
flutter test test/computer_use_model_selection_policy_test.dart
flutter test test/computer_use_operation_model_binding_test.dart
flutter test test/computer_use_operation_service_test.dart
flutter test test/services/computer_use_operation_runner_test.dart
dart format --set-exit-if-changed lib/main.dart lib/models/computer_use_model_selection_policy.dart lib/models/computer_use_operation_model_binding.dart test/computer_use_model_selection_policy_test.dart test/computer_use_operation_model_binding_test.dart
flutter analyze lib/main.dart lib/models/computer_use_model_selection_policy.dart lib/models/computer_use_operation_model_binding.dart test/computer_use_model_selection_policy_test.dart test/computer_use_operation_model_binding_test.dart
```

Then run `git diff --check` from the repository root. These commands have not been run in the current implementation environment; no local PASS is claimed.

# Action Protocol

## Purpose
ActionProtocol canonical boundary بین semantic model output و execution layer است.

## Pipeline
`Provider Output → SemanticAnalyzer/IntentConverter/ActionMapper → ActionProtocol → ActionValidator → ActionExecutor → Workspace`

## Rules
- canonicalization با validation membership یکی نیست.
- ActionValidator/Executor مرجع نهایی مجاز بودن Action هستند.
- unknown/malformed/unauthorized action باید fail-closed شود.
- explanation-only semantic response نباید Action مصنوعی تولید کند.
- Actionهای انتخاب‌نشده Multi-Provider هرگز merge یا execute نمی‌شوند.

## Security
Action payload untrusted است؛ arguments و paths باید policy و Workspace boundary را پاس کنند.

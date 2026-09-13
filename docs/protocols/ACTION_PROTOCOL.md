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
- runtime exception در implementation یک Action نباید از ActionExecutor عبور کند؛ باید به `ActionResult(success=False, ...)` تبدیل شود.
- خروجی Action باید `ActionResult` معتبر باشد و `success`، `message` و `data` contract مشخص خود را رعایت کنند؛ malformed result باید fail-closed شود.
- خروجی `Orchestrator.execute()` نیز یک runtime boundary است؛ ExecutionEngine باید collection، تعداد و نوع `ActionResult`ها را قبل از per-action processing و event publication validate کند.
- exception یا malformed/نامتناسب output از Orchestrator نباید باعث partial action reporting یا false success شود و باید task را fail-closed به `failed` ببرد.

## Security
Action payload untrusted است؛ arguments و paths باید policy و Workspace boundary را پاس کنند.

# MYAGENT — Product Vision

## Mission
ساخت یک Coding Agent حرفه‌ای، امن و قابل توسعه شبیه Codex که چند Provider را از طریق WebView در اختیار Agent Core قرار می‌دهد، بدون اینکه Provider مستقیماً به Workspace دسترسی mutation داشته باشد.

## Product Goals
- اجرای taskهای coding/research/analysis با orchestration چند Provider
- جداسازی reasoning از execution
- اجرای deterministic و قابل audit برای عملیات Workspace
- resilience در برابر failure، timeout و cancellation
- observability و history قابل اتکا
- توسعه Provider و Action جدید بدون بازطراحی هسته

## Scope Boundaries
Provider مسئول generation/reasoning/planning/analysis است. Local Agent تنها مرجع اجرای Action و filesystem mutation است.

## Quality Bar
Correctness → Security → Architecture → Maintainability → Reliability → Performance → Simplicity

## Success Criteria
- هیچ LLM output خامی executable نباشد.
- Action execution قابل validation، محدود به Workspace و قابل ردیابی باشد.
- Multi-Provider bounded، deterministic در selection و بدون duplicate execution باشد.
- lifecycle درخواست‌ها terminal-state صحیح و قابل مشاهده داشته باشد.
- تغییرات با regression evidence و commit قابل ردیابی باشند.

## Out of Scope
اجرای مستقیم arbitrary provider output، دسترسی مستقیم Provider به filesystem، و fan-out نامحدود از scope معماری خارج است.

## Autonomous Software Agent Direction

MYAGENT is evolving from a request-oriented coding agent into a bounded autonomous software agent. A user Mission may be decomposed into a Project and Task Graph, routed dynamically across available Providers, executed through the existing canonical Action boundary, verified, diagnosed and recovered until the Mission reaches a verified terminal state.

Provider specialization is never hard-coded to a specific vendor. Capability is learned from definitions, probes and real outcomes. Quota/rate-limit states remove a Provider from normal routing and allow bounded failover or cooldown/re-probe.

Computer Use remains a general execution capability. Android Studio/Flutter is an acceptance scenario, not the product architecture.

The quality bar remains: Correctness → Security → Architecture → Maintainability → Reliability → Observability → Performance → Simplicity.

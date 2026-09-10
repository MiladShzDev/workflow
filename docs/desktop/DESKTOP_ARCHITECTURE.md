# Desktop Architecture

## Flow
Flutter Desktop UI → WebView Provider UI → Flutter Bridge → FastAPI.

Desktop مسئول presentation، provider lifecycle و bridge transport است؛ Workspace mutation در Backend/Local Agent انجام می‌شود.

## UI Surfaces
- Task submission/status/cancellation
- Provider WebView
- Request history
- Metrics
- Workspace explorer

## Reliability
WebView/Bridge باید request identity و lifecycle را حفظ کنند. UI نباید فرض کند operation موفق شده مگر backend state آن را تأیید کند.

## Compatibility
تغییرات UI نباید API یا request lifecycle contract را بدون تصمیم معماری بشکنند.

# Desktop WebView & Bridge

## Responsibility
Provider WebView فقط رابط تعامل با UI Provider است. Bridge پیام‌ها را به requestهای backend منتقل و identity/lifecycle را حفظ می‌کند.

## Boundary
WebView output trusted نیست و نباید مستقیم filesystem یا command execution انجام دهد.

## Request Lifecycle Contract

Bridge requestها باید با `request_id` قابل ردیابی باشند و lifecycle آن‌ها را از شروع تا terminal state حفظ کنند.

- `register(provider, controller)` کنترلر فعال Provider را ثبت می‌کند.
- `unregister(provider)` کنترلر Provider را از registry حذف می‌کند.
- `send(provider, prompt, request_id)` request را فعال ثبت می‌کند و در پایان، چه success و چه failure/cancellation، آن را cleanup می‌کند.
- requestهای فعال از طریق `isActive(request_id)` قابل تشخیص هستند.
- `cancel(request_id)` فقط request فعال را cancel می‌کند؛ request غیر‌فعال با `request_not_active` رد می‌شود.
- cancellation باید polling پاسخ را متوقف کند و نباید success جعلی تولید کند.

## Timeouts / Disconnect

- اجرای JavaScript Provider حداکثر `10s` منتظر می‌ماند و در timeout با `javascript_timeout` fail می‌شود.
- مشاهده پاسخ Provider حداکثر `60s` ادامه دارد و در timeout با `response_timeout` fail می‌شود.
- اگر controller Provider در طول observation جایگزین یا unregister شود، request با `provider_disconnected` fail می‌شود.
- خطاهای lifecycle باید به شکل observable و fail-closed propagate شوند.

## HTTP Bridge Contract

- `POST /send` برای payload نامعتبر `400` و `invalid_json` یا `invalid_request` برمی‌گرداند.
- `POST /send` در failureهای application-level همچنان JSON با `success: false` و `request_id` معتبر برمی‌گرداند.
- `POST /cancel` برای payload نامعتبر `400` می‌دهد؛ برای request فعال `success: true` و `status: cancelled` و برای request غیر‌فعال `success: false` و `reason: request_not_active` برمی‌گرداند.
- `GET /response` بدون provider معتبر `400 / invalid_provider` برمی‌گرداند.

## Failure Handling
Bridge باید malformed payload، timeout، disconnect و cancellation را به شکل قابل مشاهده مدیریت کند و state جعلی موفقیت تولید نکند.

## E2E Path
Provider Web → Flutter Bridge → FastAPI → Agent Core → Local Agent → Workspace.

## Validation Evidence
Slice 9.2 و Slice 9.3 با تست‌های Desktop و `flutter analyze` اعتبارسنجی شده‌اند. آخرین validation محلی Slice 9.3 شامل `flutter analyze` موفق و **16/16** تست Flutter موفق است.

## Generic Provider Submit Resolution

Provider send() uses a provider-neutral submit strategy resolver after input injection:

1. visible/enabled button[type=submit], scoped to the input form when available;
2. visible/enabled accessibility controls (button / role=button) whose accessible, name, title or text metadata indicates send or submit;
3. visible icon/button controls spatially adjacent to the discovered input, preferring the provider composer context and the trailing/right-hand control;
4. an Enter-key event sequence as the final fallback, with submission state verification.

The selected strategy is recorded per request_id in provider-session storage **before** the interaction is dispatched, so a navigation/re-render triggered by submission does not discard the bridge acknowledgement. The observer remains responsible for proving that a provider response was actually produced. Provider-specific selectors are not part of this resolver.

The generic interaction slice is locally validated and has passed real Claude macOS E2E for capability discovery; the separate full Project E2E remains a distinct acceptance boundary.


Generic composer readiness:
- composer discovery is provider-neutral and recognizes textarea, text input, and any non-false `contenteditable` mode;
- `NO_INPUT` is retried within a bounded readiness window before the request is failed;
- retry behavior does not select or activate any control and does not introduce provider-specific selectors.

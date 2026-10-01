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

## Declarative Web Provider Interaction

Web Provider interaction is driven by `ProviderDefinition.configuration.web_interaction`.

When the contract is present:

1. input/composer discovery uses only the configured `input_selectors`;
2. `submit_action=click` uses only the configured `submit_selectors`;
3. `submit_action=enter` dispatches Enter on the configured composer;
4. response observation uses only the configured `response_selectors` and `response_mode`.

A configured provider therefore never selects an interaction strategy from Provider ID, endpoint host, vendor name or a vendor-specific adapter.

If the contract is absent for a legacy Web Provider, the existing generic provider-neutral submit/read fallback remains available. This fallback does not classify the vendor or endpoint.

For the complete declarative contract see `docs/providers/WEB_PROVIDER_INTERACTION_CONTRACT.md`.

The separate full Project E2E remains a distinct acceptance boundary.


Generic composer readiness:
- composer discovery is provider-neutral and recognizes textarea, text input, and any non-false `contenteditable` mode;
- `NO_INPUT` is retried within a bounded readiness window before the request is failed;
- retry behavior does not select or activate any control and does not introduce provider-specific selectors.

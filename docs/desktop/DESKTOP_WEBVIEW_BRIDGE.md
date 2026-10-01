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

## Behavioral Web Provider Interaction Discovery

Web Provider interaction is discovered from the live WebView by observing one real user calibration message.

Calibration:

1. The WebView installs bounded capture listeners for composer input, click and Enter actions.
2. A MutationObserver watches the post-submit DOM transition.
3. The runtime generates bounded selectors/fingerprints for the observed composer, submit action and response element.
4. The generated version-2 `web_interaction` profile is persisted in the Provider definition.
5. Automatic requests remain blocked until the profile is valid.

The discovery is provider-neutral and never selects behavior from Provider ID, endpoint host, domain or vendor name.

Login is not part of MYAGENT runtime readiness. A remote Provider may require its own login flow, but MYAGENT does not require confirmation or store credentials.

If a generated profile becomes stale, the runtime must fail closed and re-enter calibration rather than restoring vendor-specific or manual selector heuristics.

For the complete contract see `docs/providers/WEB_PROVIDER_INTERACTION_CONTRACT.md`.

Generic composer readiness:
- composer discovery is provider-neutral and recognizes textarea, text input, and any non-false `contenteditable` mode;
- `NO_INPUT` is retried within a bounded readiness window before the request is failed;
- retry behavior does not select or activate any control and does not introduce provider-specific selectors.

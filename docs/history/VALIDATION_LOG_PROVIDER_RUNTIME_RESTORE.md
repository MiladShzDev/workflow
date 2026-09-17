# Provider Runtime Restore — Validation Evidence

این سند evidence تکمیلی برای PR #53 است و باید همراه با `docs/history/VALIDATION_LOG.md` خوانده شود.

## Target

فعال‌سازی خودکار Providerهای Web فعال و قبلاً authenticated در Desktop startup، بدون نیاز به باز کردن Provider Panel.

## Implementation

- PR: #53
- Branch: `fix/provider-runtime-restore`
- Head: `fb9854f9bc13407326c5024f0b1400f7328fbeda`
- Base: `main`

## Focused Desktop Validation

Command:

```text
flutter test test/services/provider_definition_service_test.dart test/screens/provider_panel_dynamic_test.dart test/webviews/ai_webview_manager_test.dart
```

Result:

```text
00:01 +15: All tests passed!
```

Status: **PASS**

Command:

```text
flutter analyze
```

Result:

```text
No issues found!
```

Status: **PASS**

Command:

```text
git diff --check
```

Result: no output.

Status: **PASS**

## Real macOS Startup Validation

Validation worktree:

```text
/Users/milad/Documents/Develop/myagent-provider-restore
```

Branch:

```text
fix/provider-runtime-restore
```

Commit:

```text
fb9854f9bc13407326c5024f0b1400f7328fbeda
```

Command:

```text
flutter run -d macos
```

Observed startup evidence without opening Provider Panel:

```text
AIWebView initState: https://chatgpt.com/
AIWebView page started: https://chatgpt.com/
AIWebView page finished: https://chatgpt.com/
```

This proves that the startup `ProviderRuntime` created and loaded the provider WebView.

## Backend Runtime Acceptance Evidence

Command:

```text
curl -s http://127.0.0.1:8765/api/v1/providers
```

Observed provider runtime state:

```json
{
  "name": "openai",
  "status": {
    "provider": "openai",
    "connected": true,
    "login_time": "2026-09-18T05:14:45.104166"
  }
}
```

Other listed Web providers reported `connected=false`.

## Acceptance Result

**PASS**

The real local Desktop startup path restored the previously authenticated/enabled Web provider and registered it as connected in the backend without requiring the Provider Panel to be opened.

The persisted state contains only the non-secret `authenticated` confirmation. No credentials, cookies, tokens, or passwords are persisted by this change.

## Separate UI Observations

During the same launch, Flutter reported:

- `RenderFlex overflowed by 21 pixels on the right` at `desktop/lib/screens/workspace_explorer.dart:199:22` with available width `99.5`.
- `setState() or markNeedsBuild() called during build`.

Neither observation prevented the provider restoration acceptance path from reaching `openai.connected=true`. They remain separate Desktop UI issues and require independent reproduction/fix.

# Runtime Release Runbook — llama.cpp / Manifest v2

## وضعیت و محدوده

این runbook روی مسیر موجود در Repository بنا شده است: build محلی از checkout ثابت، بازرسی آرشیو، ساخت manifest خام، و امضای manifest با کلید Ed25519 که اپراتور انتشار از قبل به‌صورت امن در اختیار دارد.

**این runbook تولیدی را فعال نمی‌کند.** تا زمانی که artifactهای واقعی بازبینی، public key/trust domain از مسیر release review وارد نسخه برنامه و endpoint/host allowlist تأیید نشده‌اند، `runtime-acquisition-config.json` باید خالی/fail-closed بماند. از URL، digest، کلید یا شناسه انتشار ساختگی استفاده نکنید.

## 1. پیش‌نیازهای اجباری اپراتور

- [ ] نسخه و commit دقیق upstream `ggml-org/llama.cpp` انتخاب و در review ثبت شده باشد.
- [ ] runner/ماشین build متناسب با target موجود باشد؛ اسکریپت فعلی cross-compilation را نمی‌پذیرد.
- [ ] نسخه‌های CMake، Ninja، compiler و SDK ثبت و برای release تأیید شده باشند. اسکریپت فعلی این toolchainها را pin نمی‌کند.
- [ ] artifact host و manifest host واقعی، تحت کنترل پروژه و با HTTPS تأیید شده باشند.
- [ ] SHA-256 و اندازه از artifact نهایی تولیدشده اندازه‌گیری شوند، نه از مقادیر حدسی.
- [ ] مجوز و provenance منبع/artifact بازبینی شده باشند.
- [ ] کلید خصوصی Ed25519 از secret storage کنترل‌شده release در دسترس اپراتور مجاز باشد؛ فایل روی POSIX باید دسترسی 0600 داشته باشد.
- [ ] تغییر public key، key ID، trust domain و host allowlist از مسیر review نسخه برنامه انجام شود. کلید private هرگز وارد Repository، artifact برنامه یا log نشود.

## 1.1 — Provisional upstream source pin (evaluation only; not release approval)

GitHub's official `ggml-org/llama.cpp` latest-release endpoint returned release `v1.0.0` (published 2026-11-13). Its annotated tag object is `a6d1a74dbebce3a16f4f2ceddbf38c21a08d8674`; the tag object itself is **unsigned** and points to commit `b1b770d90d94cad9e9ea5b993bdbc383a522fb28`. GitHub reports that commit's GPG signature as **verified**. The GitHub release metadata reports `immutable=false`. These facts justify using the exact commit as a reproducible *evaluation source pin* only; they do not establish an approved upstream release, artifact provenance, source-to-binary linkage, or MYAGENT runtime trust. Do not treat the tag signature as verified, and do not sign or publish a MYAGENT manifest until the release owner approves this baseline and completes the remaining review.

Pinned values:

- Upstream: `https://github.com/ggml-org/llama.cpp`
- Release label: `v1.0.0` (informational; checkout by commit, not mutable tag)
- Exact source commit: `b1b770d90d94cad9e9ea5b993bdbc383a522fb28`
- Tag object: `a6d1a74dbebce3a16f4f2ceddbf38c21a08d8674` (unsigned)
- Commit verification: GitHub API `verification.verified=true`, reason `valid`
- Release metadata: `immutable=false`

On the native macOS build host, use the immutable commit directly:

```bash
git clone https://github.com/ggml-org/llama.cpp /tmp/llama.cpp
git -C /tmp/llama.cpp checkout --detach b1b770d90d94cad9e9ea5b993bdbc383a522fb28
git -C /tmp/llama.cpp submodule update --init --recursive
test "$(git -C /tmp/llama.cpp rev-parse HEAD)" = "b1b770d90d94cad9e9ea5b993bdbc383a522fb28"
test -z "$(git -C /tmp/llama.cpp status --porcelain --untracked-files=all)"
git -C /tmp/llama.cpp submodule status --recursive
sw_vers
uname -srm
xcodebuild -version
cmake --version
ninja --version
clang --version
```

For Apple Silicon / Metal, build into fresh paths (the builder rejects non-native targets, dirty checkouts, non-empty build directories and existing output files):

```bash
cd backend
python scripts/build_llama_cpp_runtime.py \
  --source /tmp/llama.cpp \
  --revision b1b770d90d94cad9e9ea5b993bdbc383a522fb28 \
  --build-dir /tmp/myagent-llama-v1.0.0-build \
  --output /tmp/myagent-llama-v1.0.0-darwin-arm64-metal.tar.gz \
  --os darwin --architecture arm64 --backend metal \
  --jobs 4 --timeout 7200
python scripts/audit_llama_cpp_build.py \
  --source /tmp/llama.cpp \
  --revision b1b770d90d94cad9e9ea5b993bdbc383a522fb28 \
  --archive /tmp/myagent-llama-v1.0.0-darwin-arm64-metal.tar.gz \
  --format tar.gz --entrypoint bin/llama-cli \
  --output /tmp/myagent-llama-v1.0.0-build-audit.json
```

After build, preserve the complete JSON build report, audit JSON, toolchain/version output and build logs. Independently extract the archive into a new empty directory and inspect `bin/llama-cli --version` and `bin/llama-cli --help`; record the actual output and confirm the adapter-required `-m`, `-p`, `-n` and `--no-display-prompt` options are present. Do not invent signed probe arguments: derive them from observed executable behavior and review the exact health/capability commands before putting them into a Manifest v2. The build and audit scripts explicitly do **not** prove source/artifact linkage, reproducible native binaries, upstream provenance, or runtime trust.

The pin is a provisional evaluation baseline, not a release approval. The build step remains pending until it is executed on the actual native target host and the artifact/report are reviewed. The checked-in acquisition config remains `{}` and fail-closed.

## 2. Build و audit برای macOS Apple Silicon

دستورات نمونه زیر باید روی runner macOS arm64 اجرا شوند. مقدار `<PINNED_COMMIT>` را با commit واقعی 40 یا 64 کاراکتری جایگزین کنید؛ placeholder را اجرا نکنید.

```bash
git clone https://github.com/ggml-org/llama.cpp /tmp/llama.cpp
git -C /tmp/llama.cpp checkout --detach <PINNED_COMMIT>
git -C /tmp/llama.cpp submodule update --init --recursive
git -C /tmp/llama.cpp status --short
cmake --version
ninja --version
clang --version
```

اطمینان حاصل کنید checkout پاک است و revision برابر commit مورد تأیید release است. سپس build را با Metal فعال بسازید:

```bash
cd backend
python scripts/build_llama_cpp_runtime.py \
  --source /tmp/llama.cpp \
  --revision <PINNED_COMMIT> \
  --build-dir /tmp/myagent-llama-build \
  --output /tmp/myagent-llama-darwin-arm64-metal.tar.gz \
  --os darwin --architecture arm64 --backend metal
```

خروجی build شامل اندازه و SHA-256 اندازه‌گیری‌شده است، اما خود اسکریپت صراحتاً اعلام می‌کند که build بازتولیدپذیر بودن binary یا پیوند قطعی source به artifact را اثبات نمی‌کند. گزارش build، نسخه toolchain، تنظیمات، logها و artifact را به‌عنوان evidence نگه دارید. اجرای مستقل rebuild و مقایسه خروجی/بررسی اختلاف‌ها باید در review انجام شود.

برای ثبت audit جداگانه:

```bash
python scripts/audit_llama_cpp_build.py \
  --source /tmp/llama.cpp \
  --revision <PINNED_COMMIT> \
  --archive /tmp/myagent-llama-darwin-arm64-metal.tar.gz \
  --format tar.gz \
  --entrypoint bin/llama-cli \
  --output /tmp/myagent-llama-build-audit.json
```

این audit checkout و metadata آرشیو را بررسی می‌کند، اما source-artifact linkage یا trust را تأیید نمی‌کند. خروجی audit یک attestation امضاشده نیست.

## 2.1 Build و audit برای Windows x86_64 / CPU

این مسیر فقط روی runner بومی Windows x86_64 اجرا شود؛ builder فعلی cross-compilation را رد می‌کند. قبل از build، یک commit ثابت و بازبینی‌شده از upstream انتخاب و در دستورهای زیر جایگزین `<PINNED_COMMIT>` شود. placeholder را اجرا نکنید.

در PowerShell، ابزارهای Git، CMake، Ninja و compiler مناسب CMake باید نصب باشند. نسخهٔ دقیق هر ابزار را ثبت کنید؛ builder فعلی toolchain را pin نمی‌کند.

```powershell
New-Item -ItemType Directory -Force C:\myagent-release | Out-Null
git clone https://github.com/ggml-org/llama.cpp C:\myagent-release\llama.cpp
git -C C:\myagent-release\llama.cpp checkout --detach <PINNED_COMMIT>
git -C C:\myagent-release\llama.cpp submodule update --init --recursive
git -C C:\myagent-release\llama.cpp status --short
cmake --version
ninja --version
```

پس از تأیید clean checkout، build بستهٔ CPU را در مسیرهای خالی و خارج از checkout اجرا کنید:

```powershell
Set-Location backend
python scripts/build_llama_cpp_runtime.py `
  --source C:\myagent-release\llama.cpp `
  --revision <PINNED_COMMIT> `
  --build-dir C:\myagent-release\build-win-x64-cpu `
  --output C:\myagent-release\myagent-llama-windows-x86_64-cpu.tar.gz `
  --os windows --architecture x86_64 --backend cpu
```

در این target، entrypoint مورد انتظار `bin/llama-cli.exe` است. برای audit مستقل از build:

```powershell
python scripts/audit_llama_cpp_build.py `
  --source C:\myagent-release\llama.cpp `
  --revision <PINNED_COMMIT> `
  --archive C:\myagent-release\myagent-llama-windows-x86_64-cpu.tar.gz `
  --format tar.gz `
  --entrypoint bin/llama-cli.exe `
  --output C:\myagent-release\myagent-llama-windows-x86_64-cpu-audit.json
```

این مسیر فقط ساخت و audit اولیه را پوشش می‌دهد؛ سازگاری DLLها و وابستگی‌های runtime، اجرای executable روی Windows تمیز، source-artifact linkage و trust را به‌تنهایی اثبات نمی‌کند. گزارش‌ها، نسخهٔ compiler/SDK، logهای build، artifact و hash اندازه‌گیری‌شده را برای review نگه دارید. تا پیش از تکمیل trust root، host و manifest واقعی، این artifact نباید از طریق acquisition تولیدی توزیع شود.

---

## 3. ساخت unsigned Manifest draft

قبل از اجرای دستور، artifact باید روی host نهایی HTTPS منتشر شده باشد و URL واقعی و دقیق آن در اختیار باشد. `<APPROVED_ARTIFACT_HOST>`، `<REAL_ARTIFACT_URL>`، `<PINNED_COMMIT>`، نسخه‌ها و مقدارهای release را با مقادیر تأییدشده جایگزین کنید.

```bash
python scripts/prepare_runtime_manifest_v2.py \
  --archive /tmp/myagent-llama-darwin-arm64-metal.tar.gz \
  --format tar.gz \
  --entrypoint bin/llama-cli \
  --artifact-url <REAL_ARTIFACT_URL> \
  --allowed-host <APPROVED_ARTIFACT_HOST> \
  --version <REVIEWED_SEMVER> \
  --release-id <REVIEWED_RELEASE_ID> \
  --os darwin --architecture arm64 --backend metal \
  --abi macos-arm64-metal \
  --minimum-app-version <REVIEWED_MINIMUM_APP_VERSION> \
  --minimum-ram-bytes <REVIEWED_MINIMUM_RAM_BYTES> \
  --rollback-reserve-bytes <REVIEWED_ROLLBACK_RESERVE_BYTES> \
  --required-capability gguf-inference \
  --license-id <REVIEWED_LICENSE_ID> \
  --source-url https://github.com/ggml-org/llama.cpp \
  --source-revision <PINNED_COMMIT> \
  --provenance-url <REVIEWED_PROVENANCE_URL> \
  --sequence <NEXT_MONOTONIC_SEQUENCE> \
  --expires-days 7 \
  --output /tmp/runtime-manifest-v2.payload.json
```

Draft را به‌عنوان **unsigned/untrusted** نگه دارید تا review تمام شود. مقادیر واقعی target، نسخه، ABI، capability، مجوز، provenance، اندازه، SHA-256 و host باید با artifact و سیاست پشتیبانی منطبق باشند. این نمونه فقط برای هدف macOS arm64/Metal است؛ targetهای دیگر جداگانه build و بازبینی شوند.

## 4. Review قبل از امضا

- [ ] SHA-256 آرشیو از بیش از یک ابزار/مرحله بررسی شده و با manifest draft برابر است.
- [ ] artifact از مسیر HTTPS واقعی دریافت و همان hash تأیید شده است.
- [ ] executable در محیط هدف اجرا و نسخه/health آن بررسی شده است.
- [ ] مجوز و source revision بررسی شده‌اند.
- [ ] source/toolchain/build log/rebuild evidence بررسی شده‌اند؛ هر شکاف provenance به‌صراحت ثبت شود.
- [ ] host در allowlist و URL نهایی دقیقاً مطابق review است.
- [ ] sequence از آخرین manifest پذیرفته‌شده بزرگ‌تر است و تاریخ انقضا طبق سیاست است.
- [ ] تغییر manifest بعد از review ممنوع است؛ هر تغییر باید دوباره validate و sign شود.

## 5. امضای release

از کلید خصوصی واقعی که از secret storage خارج از Repository فراهم شده استفاده کنید. `<REAL_KEY_ID>` باید دقیقاً با key ID موجود در trust store نسخه برنامه مطابقت داشته باشد.

```bash
python scripts/sign_runtime_manifest_v2.py \
  --payload /tmp/runtime-manifest-v2.payload.json \
  --private-key-pem /secure/release/runtime-signing-key.pem \
  --key-id <REAL_KEY_ID> \
  --allowed-host <APPROVED_ARTIFACT_HOST> \
  --output /secure/release/runtime-manifest-v2.envelope.json
```

این ابزار payload خام را اعتبارسنجی و امضا را با کلید مشتق‌شده خود-بررسی می‌کند. این **به‌تنهایی** ثابت نمی‌کند که برنامه مقصد به این public key اعتماد دارد. envelope را با verifier همان نسخه برنامه و public key مورد تأیید به‌طور مستقل تأیید کنید.

## 6. انتشار و فعال‌سازی

- [ ] انتشار immutable artifact با نام/version ثابت روی host تأییدشده.
- [ ] انتشار envelope امضاشده از endpoint تأییدشده روی HTTPS.
- [ ] تأیید digest پس از upload و دریافت واقعی از endpoint.
- [ ] انتشار نسخه برنامه‌ای که trust store عمومی، key ID، trust domain و host allowlist را از review دریافت کرده است.
- [ ] تعیین امن `MYAGENT_RUNTIME_ACQUISITION_CONFIG` و `MYAGENT_APP_STATE_ROOT` در محیط واقعی طبق قرارداد بسته‌بندی برنامه.
- [ ] تأیید اینکه config خالی/خراب یا کلید ناشناخته acquisition را fail-closed می‌کند.
- [ ] اجرای آزمون‌های امضا، انقضا، sequence/replay، URL/redirect، hash mismatch، archive خراب و قطع شبکه.
- [ ] تنها پس از عبور این gateها، فعال‌کردن دریافت خودکار در release.

## 7. بسته شواهد release

برای هر release نگه دارید:

- commit upstream و repository origin؛
- نسخه toolchain، flags و logهای build؛
- artifact و SHA-256 اندازه‌گیری‌شده؛
- گزارش audit و گزارش بازبینی provenance؛
- unsigned payload دقیق و signed envelope؛
- key ID/trust domain (هرگز private key را ثبت نکنید)؛
- نتیجه verification مستقل و تست‌های fail-closed؛
- URLهای نهایی و نتیجه دانلود/health test؛
- reviewer، تاریخ، release ID و تصمیم rollback.

## 8. معیار اتمام

مورد انتشار فقط وقتی بسته می‌شود که artifact واقعی بازبینی‌شده، manifest امضاشده با trust root برنامه منتشرشده، endpoint/host مجاز و شواهد مستقل verification در دسترس باشند. تولید draft یا امضای محلی به‌تنهایی کافی نیست. آزمون نصب واقعی از داخل برنامه همچنان مرحله جداگانه End-to-End است.

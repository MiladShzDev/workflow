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

For Apple Silicon / Metal, build into fresh paths (the builder rejects non-native targets, dirty checkouts, non-empty build directories and existing output files). The build enables `LLAMA_BUILD_TOOLS=ON` and disables `LLAMA_BUILD_EXAMPLES=OFF`. Because CMake install includes install rules for every enabled tool (including helper libraries such as `llama-batched-bench-impl`), the builder builds the complete default target set for the enabled tools before running `cmake --install`; it does not restrict Ninja to only `llama-cli` and `llama-server`. If a prior build directory contains a failed/partial configuration, do not reuse or delete it; choose a new empty build directory and a new output filename:

```bash
cd backend
export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"
python scripts/build_llama_cpp_runtime.py \
  --source /tmp/llama.cpp \
  --revision b1b770d90d94cad9e9ea5b993bdbc383a522fb28 \
  --build-dir /tmp/myagent-llama-v1.0.0-build \
  --output /tmp/myagent-llama-v1.0.0-darwin-arm64-metal.tar.gz \
  --os darwin --architecture arm64 --backend metal \
  --jobs 4 --timeout 7200 \
  --report-output /tmp/myagent-llama-v1.0.0-build-report.json
python scripts/audit_llama_cpp_build.py \
  --source /tmp/llama.cpp \
  --revision b1b770d90d94cad9e9ea5b993bdbc383a522fb28 \
  --archive /tmp/myagent-llama-v1.0.0-darwin-arm64-metal.tar.gz \
  --format tar.gz --entrypoint bin/llama-cli \
  --macos-portability-audit \
  --output /tmp/myagent-llama-v1.0.0-build-audit.json
```

The macOS audit command must include `--macos-portability-audit`. This runs `/usr/bin/otool -L` and `otool -l` against every Mach-O executable and dylib in the archive, records dependencies and `LC_RPATH` values, and rejects `/opt/homebrew` or `/usr/local` references. It runs only on macOS and requires a TAR.GZ package; the normal structural audit remains available on other hosts. A successful portability scan is not a provenance, trust, code-signature or inference approval.\n\nAfter build, preserve the complete JSON build report, audit JSON, toolchain/version output and build logs. Independently extract the archive into a new empty directory and inspect `bin/llama-cli --version` and `bin/llama-cli --help`; record the actual output and confirm the adapter-required `-m`, `-p`, `-n` and `--no-display-prompt` options are present. Do not invent signed probe arguments: derive them from observed executable behavior and review the exact health/capability commands before putting them into a Manifest v2. The build and audit scripts explicitly do **not** prove source/artifact linkage, reproducible native binaries, upstream provenance, or runtime trust.

The pin is a provisional evaluation baseline, not a release approval. The build step remains pending until it is executed on the actual native target host and the artifact/report are reviewed. The checked-in acquisition config remains `{}` and fail-closed.

## 2. Build و audit برای macOS Apple Silicon — pinned evaluation build

این دستورها برای میزبان واقعی Apple Silicon (arm64) هستند و باید در ترمینال همان Mac اجرا شوند. هیچ Homebrew، Docker یا package manager دیگری در این مسیر استفاده نمی‌شود. پیش‌نیازها Git، Xcode Command Line Tools، Apple Clang، CMake و Ninja هستند. اگر هرکدام موجود نیست، build را متوقف کنید؛ ابزارها را فقط از توزیع رسمی و امضاشده/قابل‌اعتبارسنجی تهیه کنید و نسخه و digest آن‌ها را در شواهد ثبت کنید.

**Source pin ثابت (از tag mutable استفاده نکنید):**

- Repository: https://github.com/ggml-org/llama.cpp
- Commit: b1b770d90d94cad9e9ea5b993bdbc383a522fb28
- Backend: Metal
- Target: macOS arm64
- Entry point: bin/llama-cli

### 2.1 Preflight و checkout

ابتدا در ریشه clone محلی MYAGENT اجرا کنید. این دستورات مسیرهای موقت اختصاصی را می‌سازند و اگر checkout قبلی وجود داشته باشد آن را overwrite نمی‌کنند:

\`\`\`bash
set -euo pipefail
export RELEASE_ROOT="/tmp/myagent-llama-v1.0.0-darwin-arm64-metal"
mkdir -p "$RELEASE_ROOT"

test "$(uname -s)" = "Darwin"
test "$(uname -m)" = "arm64"
sw_vers
uname -srm
xcode-select -p
xcodebuild -version
clang --version
cmake --version
ninja --version
git --version
python3 --version

test ! -e "$RELEASE_ROOT/source"
git clone https://github.com/ggml-org/llama.cpp "$RELEASE_ROOT/source"
git -C "$RELEASE_ROOT/source" checkout --detach b1b770d90d94cad9e9ea5b993bdbc383a522fb28
git -C "$RELEASE_ROOT/source" submodule update --init --recursive

test "$(git -C "$RELEASE_ROOT/source" rev-parse HEAD)" = "b1b770d90d94cad9e9ea5b993bdbc383a522fb28"
test -z "$(git -C "$RELEASE_ROOT/source" status --porcelain --untracked-files=all)"
git -C "$RELEASE_ROOT/source" remote -v
git -C "$RELEASE_ROOT/source" submodule status --recursive
\`\`\`

اگر هرکدام از preflightها شکست خورد، build را اجرا نکنید. xcodebuild/Clang باید از Xcode یا Command Line Tools رسمی Apple باشند. CMake و Ninja را از منابع رسمی خودشان تهیه کنید؛ استفاده از Homebrew در این پروژه مجاز نیست.

### 2.2 Build بومی Metal

از ریشه Repository محلی MYAGENT:

\`\`\`bash
set -euo pipefail
export RELEASE_ROOT="/tmp/myagent-llama-v1.0.0-darwin-arm64-metal"
cd backend
python3 scripts/build_llama_cpp_runtime.py \\
  --source "$RELEASE_ROOT/source" \\
  --revision b1b770d90d94cad9e9ea5b993bdbc383a522fb28 \\
  --build-dir "$RELEASE_ROOT/build" \\
  --output "$RELEASE_ROOT/myagent-llama-v1.0.0-darwin-arm64-metal.tar.gz" \\
  --os darwin --architecture arm64 --backend metal \\
  --jobs 4 --timeout 7200 \\
  --report-output "$RELEASE_ROOT/build-report.json" \\
  > "$RELEASE_ROOT/build-console.log" 2>&1
\`\`\`

Builder عمداً فقط target بومی را می‌پذیرد؛ مسیر build باید خالی/جدید و فایل خروجی نباید از قبل وجود داشته باشد. اسکریپت llama-cli و llama-server را build و هر دو را در آرشیو قرار می‌دهد. گزارش console را کامل نگه دارید؛ این گزارش ممکن است خروجی CMake/Ninja و JSON نهایی builder را با هم داشته باشد و نباید به‌عنوان یک JSON خالص parse شود.

### 2.3 Audit مستقل و اندازه‌گیری digest

\`\`\`bash
set -euo pipefail
export RELEASE_ROOT="/tmp/myagent-llama-v1.0.0-darwin-arm64-metal"
cd backend
python3 scripts/audit_llama_cpp_build.py \\
  --source "$RELEASE_ROOT/source" \\
  --revision b1b770d90d94cad9e9ea5b993bdbc383a522fb28 \\
  --archive "$RELEASE_ROOT/myagent-llama-v1.0.0-darwin-arm64-metal.tar.gz" \\
  --format tar.gz --entrypoint bin/llama-cli \\
  --macos-portability-audit \\
  --output "$RELEASE_ROOT/build-audit.json"

shasum -a 256 "$RELEASE_ROOT/myagent-llama-v1.0.0-darwin-arm64-metal.tar.gz" \\
  | tee "$RELEASE_ROOT/artifact-sha256.txt"
\`\`\`

Audit مستقل، revision و cleanliness سورس و ساختار/metadata آرشیو را بررسی می‌کند. Audit، پیوند قطعی source به binary، provenance upstream، reproducible binary یا trust را اثبات نمی‌کند.

### 2.4 استخراج مستقل و CLI smoke test

\`\`\`bash
set -euo pipefail
export RELEASE_ROOT="/tmp/myagent-llama-v1.0.0-darwin-arm64-metal"
mkdir "$RELEASE_ROOT/extracted"
tar -xzf "$RELEASE_ROOT/myagent-llama-v1.0.0-darwin-arm64-metal.tar.gz" \\
  -C "$RELEASE_ROOT/extracted"

"$RELEASE_ROOT/extracted/bin/llama-cli" --version \\
  > "$RELEASE_ROOT/llama-cli-version.txt" 2>&1
"$RELEASE_ROOT/extracted/bin/llama-cli" --help \\
  > "$RELEASE_ROOT/llama-cli-help.txt" 2>&1

grep -E -- '(^|[[:space:],])-m([[:space:],]|$)' "$RELEASE_ROOT/llama-cli-help.txt"
grep -E -- '(^|[[:space:],])-p([[:space:],]|$)' "$RELEASE_ROOT/llama-cli-help.txt"
grep -E -- '(^|[[:space:],])-n([[:space:],]|$)' "$RELEASE_ROOT/llama-cli-help.txt"
grep -F -- '--no-display-prompt' "$RELEASE_ROOT/llama-cli-help.txt"
\`\`\`

این smoke test فقط CLI interface را بدون مدل بررسی می‌کند. برای آزمون تولید واقعی باید یک GGUF سازگار، دارای مجوز و محلی انتخاب شود؛ مدل را در این مرحله دانلود یا به‌صورت ضمنی اضافه نکنید. اجرای CLI با مدل و prompt ثابت، پس از ثبت digest مدل و تأیید مجوز، مرحله بعدی است.

### 2.5 Evidence موردنیاز برای تحویل

بسته زیر را برای review نگه دارید: build-console.log، build-report.json (گزارش JSON مستقل)، build-audit.json، artifact-sha256.txt، خروجی نسخه و help، خروجی تمام دستورات toolchain، commit/submodule state، خود آرشیو و مدل GGUF (در صورت انجام smoke inference) به همراه digest آن. گزارش Build شامل SHA-256 کامل CMakeCache و مقادیر مؤثر تنظیمات build/compiler است؛ این گزارش امضاشده نیست و source-to-binary linkage یا provenance را اثبات نمی‌کند. قبل از انتقال، هیچ private key یا secret را در این بسته قرار ندهید.

**Acceptance این مرحله:** فقط پس از اجرای واقعی روی Mac arm64، بررسی موفق audit، مشاهده و ثبت digest واقعی، و موفقیت CLI smoke test می‌توان گفت Native Build/Audit اولیه PASS است. این نتیجه هنوز Release Approval یا Runtime Trust نیست؛ signing، trust-root provisioning، Manifest v2، install/activation و restart recovery همچنان gateهای جداگانه‌اند.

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


## 9. macOS install RPATH و قابلیت حمل کتابخانه‌ها

در Build محلی 2026-11-25، آرشیو استخراج شد و `bin/llama-cli` در ابتدا به‌دلیل نبودن `LC_RPATH` نتوانست `lib/libllama-cli-impl.dylib` را بارگذاری کند. اضافه‌کردن موقت `@loader_path/../lib` با `install_name_tool` روی نسخه استخراج‌شده باعث شد `--version` و `--help` اجرا شوند و گزینه‌های `-m`، `-p`، `-n` و `--no-display-prompt` دیده شوند. این آزمایش فقط تشخیصی است و artifact اصلی را اصلاح نمی‌کند.

Builder اکنون باید هنگام CMake Configure مقدار زیر را برای install tree تنظیم کند:

```text
-DCMAKE_INSTALL_RPATH=@loader_path/../lib
```

پس از دریافت این اصلاح، artifact قبلی را دوباره استفاده نکنید. Build را با build directory خالی و output path جدید انجام دهید؛ سپس archive را audit و در مسیر مستقل استخراج کنید. پیش از CLI smoke، این موارد را بررسی کنید:

```bash
otool -l /path/to/extracted/bin/llama-cli | grep -A3 LC_RPATH
otool -L /path/to/extracted/bin/llama-cli
```

RPATH باید مسیر کتابخانه‌های داخل `lib/` را resolve کند. وابستگی‌های مطلق به Homebrew، از جمله OpenSSL که در اجرای تشخیصی مشاهده شد، مسئله جداگانه قابلیت حمل است و صرفاً با RPATH حل نمی‌شود. تا زمان بررسی/بسته‌بندی امن این وابستگی‌های خارجی و اجرای CLI روی محیط هدف مستقل، portability تأیید نشده است.

اجرای موفق `--version` و `--help` نیز فقط CLI smoke است؛ inference با GGUF واقعی، signed Manifest v2، provenance، trust و پذیرش Release همچنان gateهای مستقل هستند.


### v3 macOS arm64 diagnostic outcome — 2026-11-25

The fresh v3 archive validates the Darwin-only install RPATH: `otool -l bin/llama-cli` reports `@loader_path/../lib`, and the extracted, unmodified CLI passes `--version` and `--help`. The developer-reported audit created its report and the archive SHA-256 was independently captured. This remains a local smoke result, not a Release approval.

A dependency scan across packaged executables and dylibs found absolute references to `/opt/homebrew/opt/openssl@4/lib/libssl.4.dylib` and `libcrypto.4.dylib`; those libraries are not present in the archive. Consequently the artifact is not yet demonstrated to run on a clean macOS arm64 host. Before the next build, inspect the exact pinned source CMake options and determine whether disabling optional OpenSSL/HTTPS support preserves the supported local GGUF `llama.cpp-cli` inference contract. If it does not, design a deliberate dependency-bundling and install-name strategy, including license and transitive-dependency review. Do not mutate the extracted v3 archive with `install_name_tool` as a substitute for a corrected build. Rebuild only with a fresh build directory and output path after source/test changes are validated.


## 10. macOS OpenSSL portability policy

The pinned upstream CMake source defines `LLAMA_OPENSSL` as the optional switch for HTTPS support in the bundled `cpp-httplib` integration. When enabled, CMake's `find_package(OpenSSL)` links the discovered OpenSSL libraries into `llama-common`; the v3 dependency scan confirmed that this produced absolute Homebrew Cellar references in the CLI, server and shared libraries.

The MYAGENT managed inference vertical currently under validation is `llama.cpp-cli + local GGUF + text_generation`. It does not use llama.cpp's HTTPS client or require an HTTPS listener. The native macOS builder therefore configures `-DLLAMA_OPENSSL=OFF` on Darwin to avoid an undeclared machine-local OpenSSL runtime dependency. This deliberately disables the upstream cpp-httplib HTTPS integration for this artifact. It does **not** disable local GGUF inference through `llama-cli`; it also means `llama-server` in the same archive must not be represented as providing HTTPS/TLS. Do not expose that server as a secure network endpoint.

The setting is Darwin-scoped; other targets retain upstream CMake's default unless their own dependency policy is separately reviewed. The build report records `llama_openssl_option` (`OFF` or `upstream_default`) and `https_support` (`disabled_by_builder` or `upstream_cmake_default`); the latter is deliberately not a claim that OpenSSL was actually found on non-Darwin targets. A fresh build directory and output archive are mandatory because CMake caches discovered dependencies.

After pulling the change, run the focused builder tests, then produce a fresh macOS archive. Audit every packaged Mach-O executable and dylib—not only `llama-cli`—with `otool -L`; reject any unresolved `/opt/homebrew` or `/usr/local` dependency. Confirm the archive contains no bundled OpenSSL dylibs and that the CLI still passes `--version` and `--help`. Finally, run the supported local GGUF inference smoke test before considering the artifact operationally usable. If future requirements need HTTPS in llama.cpp, introduce a separately reviewed, pinned and relocatable TLS dependency strategy rather than re-enabling host-discovered OpenSSL.

## 2026-12-01 — Offline validator import-order follow-up

The developer's first local validation of the per-wheel SIGABRT isolation change reported 11 passing tests and one Ruff I001 finding in the test import block. That ordering was corrected in a test-only commit. Ruff and complete focused checks must be rerun before retrying the real wheelhouse. No install or security approval is implied.

---

## 2026-12-01 — Offline-install SIGABRT investigation

The developer's latest macOS validation attempt failed with subprocess status `-6` and no captured output. Since the previous validator executed all 49 wheels in one pip process, the failing stage could not be isolated. The validator now runs a sandboxed Python/pip startup preflight and installs one wheel per pip subprocess; each invocation is labeled with its wheel filename, and negative return codes are mapped to signal names. Python faulthandler and unbuffered output are enabled. The change is diagnostic only. Local tests/static checks and the real archive retry are pending; all wheel security reviews remain pending and no install/runtime approval is granted.

---

## 2026-12-01 — CLI exception-boundary lint correction (RETEST PENDING)

The developer reported 9 focused tests passing (one unrelated AnyIO/Pytest deprecation warning) and Ruff identifying BLE001 at the outer CLI exception boundary. That boundary intentionally sanitizes unexpected failures for command-line output; the single catch now carries a narrow BLE001 suppression and rationale. Targeted lint/compile/diff checks and actual offline wheelhouse validation remain pending.

---

## 2026-12-01 — Offline validator diagnostic visibility follow-up (LOCAL RETEST PENDING)

The developer reran the actual 49-wheel disposable install after the prior CLI suffix fix, but the output still contained only the generic offline_install_command_failed token. Main now reports the sandbox subprocess exit status if its captured log is empty and exposes bounded sanitized diagnostics for unexpected ordinary exceptions as well as typed validator failures. Local paths and URLs are redacted; a regression covers unexpected-exception redaction. Focused pytest/Ruff/compileall/diff-check and the real wheelhouse retry remain pending. No installation, MPS, CogVideoX, export, security or Runtime PASS is claimed.

---

## 2026-12-01 — Offline install validator first-run remediation (LOCAL REVALIDATION PENDING)

Developer-reported macOS run: 5 focused tests passed and 2 failed; Ruff reported I001, RUF100 and SIM117. The disposable wheel installation then failed with a generic offline_install_command_failed message because subprocess output was discarded.

Remediation committed on main:
- duplicate distribution project IDs are now tracked independently of wheel filename keys;
- sandbox path regression compares the resolved canonical path, matching the profile's realpath;
- CLI import bootstrap no longer needs a noqa directive;
- nested test contexts were combined;
- failed subprocesses now retain a bounded 8 KiB tail in the temporary sandbox log and expose at most 2,000 sanitized characters, with URLs and local paths redacted. Timeout still kills the process group.

The reported compileall and git diff --check commands emitted no diagnostics in the supplied transcript, but no rerun evidence exists for the corrected source. Focused pytest/Ruff/compileall/diff-check and the actual wheelhouse validation remain pending. The prior installation attempt failed; no installability or security PASS is claimed.

## 2026-12-01 — Disposable Diffusers offline-install validation (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Added backend/agent/inference/diffusers_offline_install_validation.py and CLI backend/scripts/validate_diffusers_offline_install.py. This is a validation-only path, not the managed Runtime installer. It binds the actual builder audit to the exact archive SHA-256/size and all wheel filenames, sizes, project/version identities and digests; checks the pinned four root versions; and extracts only the exact expected stored ZIP members.

The tool creates a temporary CPython 3.14 venv with copied interpreter files and installs direct wheel paths using --no-index --no-deps --only-binary=:all:. It then runs pip check, exact distribution-version checks, Torch/Diffusers/Transformers/Accelerate imports, CogVideoXPipeline import, MPS built/available assertions, and a synthetic two-frame MP4 export smoke. Each subprocess runs through macOS sandbox-exec with deny-default and deny-network rules; writes are confined to the temporary validation root. If sandbox-exec is unavailable, the run fails closed. The temporary venv is removed on success or failure.

Because installation/import executes wheel-controlled code, the CLI requires --acknowledge-unreviewed-wheel-execution. This is explicit operator acknowledgement only; it does not promote any Trust Decision, PEP 740 result, external attestation, human review status or security approval. The report always retains publisher_identity_verified=false, signed=false, security_approved=false, installable=false, and runtime_activation_eligible=false; it also records that no managed Registry write or Runtime activation occurred.

Local pytest, Ruff, compileall, diff-check and execution against the actual 49-wheel archive are pending. Do not claim offline installation success until the developer reports the target-host command output. Even a successful disposable smoke does not complete human security review or authorize production Runtime activation.

## 2026-12-01 — Diffusers 49-wheel structural security review (LOCAL PASS; HUMAN REVIEW OPEN)

The structural inspector now completes against the developer's real macOS ARM64 CPython 3.14 wheelhouse. It examined all 49 wheel archives without installing, importing or executing them. All nested archive structure, root distribution METADATA/WHEEL identity, platform tags and per-member RECORD checks passed.

Result:
- status=security_review_completed, package_count=49.
- Priority queue: P0=5, P1=11, P2=33.
- Categories: core_runtime=5, installer_tooling=1, native_or_startup_execution_surface=10, pure_python_distribution=33.
- manual_review_pending_count=49; all human_review_status=pending and security_approved=false.
- Global installable=false and runtime_activation_eligible=false.

Developer-local validation: focused pytest 7 passed (one unrelated AnyIO deprecation warning); targeted Ruff passed; compileall and git diff --check passed. The real-wheelhouse scan completed successfully.

This closes only the automated structural-inspection milestone. It does not establish that package code is benign, does not include source-code review or malware analysis, and does not authorize installation or Runtime activation. Next gate is prioritized human review, beginning with P0 and native/startup execution surfaces.

Implementation commits: source 827d75ce80fbe8b0b6fd1fddde2aa9fe2578efbd; regression 1ce3d84918fc05e5784a212bff0a57ec01632181. See docs/history/VALIDATION_LOG.md for exact local evidence.

---

## 2026-12-01 — Per-wheel Diffusers Trust Decision (SOURCE + REGRESSION COMMITTED; DEVELOPER VALIDATION PENDING)

Added `scripts/evaluate_diffusers_trust_decision.py` and focused tests. The evaluator joins the builder inventory, PEP 740 report, P0 GitHub/SLSA report and reviewed P0 policy into a sorted per-wheel decision matrix. It rehashes the complete wheelhouse archive and every wheel, validates the exact archive inventory, and requires the PEP 740 report to bind archive SHA-256, builder-audit SHA-256, publisher-allowlist SHA-256 and each package's version/filename/size/SHA-256/PyPI URL. Each positive PEP 740 result must carry the exact expected repository from the same reviewed allowlist. The external report must bind the exact archive, builder audit, PEP report and external policy file. The evaluator validates exact policy evidence URLs, signer repository/workflow constraints, successful verifier exit code and verification-output digest. Discovery-only Torch/Accelerate policy can never be promoted by a repository-only match.

The output preserves separate evidence channels and hardcodes `publisher_identity_verified=false`, `signed=false`, `installable=false`, and `runtime_activation_eligible=false`. No package is installed, imported, executed or activated. JSON report hashes bind the report set to its inputs but do not make local report files tamper-proof or independently signed.

Source commits: PEP report binding `ce89a7e5729928a99a19e20cb35e16a1075c05cf`, allowlist binding `1f227cd443a9e51616c511ad1d3e13a703122a6a`; external policy binding `647abfe43c834eb114673637db13784d151abba1`; evaluator `30f6a5a801531f7aa956c1d19cebe572c77d2ed3`, allowlist/evidence hardening `93062358b5ece610e3f56f37b8c20bf384f1244e`, strict external-policy validation `1b266484185a67c20d79734795266addb4a616a8`. Regression commits: evaluator `163f9248c6640bf00c3086616019073805875af0`, publisher binding `a1c6fee310f4aaf38161c6a28556f49c8bd3735c`, discovery-only gate `92455895a67e51e87996415275aaad914c223428`, verifier-output/policy evidence `a40e50a81647bb1f34999a32df4d916c56ad4b05`.

Developer-local pytest, Ruff, compileall and diff-check have NOT yet been run on the current main revision. Existing `provenance-audit-retry3.json` and `external-attestation-p0-retry2.json` predate the new bindings and cannot be consumed by the evaluator. Regenerate both reports before producing the final Trust Decision. Use the same exact manually reviewed `--publisher-allowlist` file for the PEP 740 audit and the evaluator.
---

## 2026-12-01 — P0 local test-fixture correction (SOURCE COMMITTED; DEVELOPER RERUN PENDING)

Developer-local focused test output on the prior main revision reported 1 passed and 9 failed. All nine failures stopped in policy validation because the synthetic test policy fixture omitted the now-required `policy_evidence` field; the production policy file already contains the required evidence URLs. Updated all three synthetic P0 policy rows with explicit evidence URLs. Also addressed the two Ruff findings in the test module (import ordering and nested context-manager style).

Test-only commit: `f0018a6f6cffd5a2381f2dbf45dd48b12a24b260`. The updated tests, Ruff and compileall have NOT yet been rerun by the developer. No PASS is claimed, and the real-wheelhouse external attestation audit remains pending.
---

## 2026-12-01 — P0 local diagnostic follow-up (SOURCE + REGRESSION; RE-RUN PENDING)

Developer-local P0 execution with GitHub CLI 2.106.0 exposed two verifier issues. First, GitHub's exact `/attestations/sha256:<digest>` endpoint returned HTTP 404 for the Torch 2.15.0 and Accelerate 1.16.0 wheel digests; this is now classified as `external_attestation_not_found` (absence of a matching published attestation, not proof of an invalid wheel). Second, the Safetensors invocation passed both `--signer-repo` and `--signer-workflow`, which GitHub CLI declares mutually exclusive. The verifier now supplies only the exact `--signer-workflow` selector, which includes owner/repository/path. Regression cases cover endpoint-scoped 404 classification and the mutually exclusive selector contract.

Source commit: `4885ff2b350590224a012d118a3356e4c99f1495`; regression commits: `f3e056965191f850220c897953057cdf1f7c55f8`, `cb3786f0c5c0451582fc51bd3a0b2bbbee92c458`.

The P0 command has NOT been rerun against the real 186 MB wheelhouse after these corrections. No external attestation PASS, publisher identity verification, signing, installability or offline installation is claimed. Torch and Accelerate remain discovery-only pending an exact independently reviewed release workflow identity.
---

# Diffusers External Attestation Audit Design

**Status:** P0 VERIFIER SOURCE + REGRESSION COMMITTED; LOCAL P0 EXECUTION AND VALIDATION PENDING  
**Scope:** The 20 distributions marked `provenance_absent` in the developer-generated `provenance-audit-retry3.json` for the 49-wheel macOS arm64 / CPython 3.14.6 wheelhouse.  
**Priority order:** `torch==2.15.0`, `accelerate==1.16.0`, `safetensors==0.8.0`, then the remaining 17 packages.

## 1. Objective

Find independently verifiable upstream attestations for the exact wheel bytes already present in the reviewed wheelhouse, where PyPI's PEP 740 Integrity API returned 404. The audit must establish all of the following before assigning a positive artifact-attestation result:

1. The evidence is a cryptographically verifiable attestation from a supported trust root (initially GitHub Artifact Attestations / Sigstore).
2. The attestation subject digest equals the SHA-256 of the exact local wheel.
3. The signer identity is bound to a separately reviewed repository and, where the evidence exposes it, an expected workflow, ref/tag and source commit.
4. The evidence is valid under the selected verifier's current trust roots and transparency-log policy.
5. The attestation predicate is understood: build provenance, release/publish provenance and a generic signature are different claims.

A source repository, release page, tag, checksum file, PyPI project URL, GitHub release asset name, or successful HTTPS download is not an artifact attestation by itself.

## 2. Non-goals and trust boundaries

- Do not install, import, execute, extract-to-import-path, or run package hooks from any wheel.
- Do not modify Runtime trust, Runtime Manifest v2, candidate activation, signing state or installation eligibility.
- Do not infer the expected publisher repository from the attestation being verified.
- Do not accept a repository-wide attestation whose subject digest does not match the local wheel.
- Do not treat a source tag or a source-tree commit as proof that a separately built wheel has those bytes.
- Do not equate PyPI JSON SHA-256 with publisher authentication.
- Do not automatically approve licenses, native dependency closure, package safety, or runtime compatibility.
- Do not silently fall back from a failed cryptographic verification to a metadata-only PASS.

The current PEP 740 audit remains an independent evidence channel. External evidence is additive and must retain its own provenance, verifier, trust root and result fields.

## 3. Input contract

The implementation should consume the existing immutable audit inputs:

- Wheelhouse ZIP.
- Builder `wheelhouse-audit.json`.
- Existing `provenance-audit-retry3.json` (or a schema-equivalent report).
- A new, separately reviewed external-attestation policy file.
- Explicitly pinned verifier executable/version and trust configuration.

For every package, bind the evidence request to the tuple:

`(canonical_project, exact_version, wheel_filename, wheel_size, local_sha256, PyPI_file_url)`.

Before evidence lookup, independently revalidate ZIP inventory, wheel bytes, size and SHA-256 against both the builder report and exact PyPI release-file metadata. Any mismatch is a hard failure and blocks external verification.

The policy file must not be generated from PyPI project URLs or attestation claims at runtime. It is a human-reviewed trust input, version-controlled separately from the generated evidence report, and records at minimum:

- canonical distribution name;
- expected GitHub repository (`owner/repo`);
- allowed attestation predicate(s);
- allowed workflow identity/path (exact, if known);
- allowed release ref/tag pattern (exact or narrowly bounded);
- allowed source repository and source tag/commit policy;
- reviewer, review date and evidence URL;
- rationale and any known release-pipeline exception.

Repository mapping alone is not sufficient for a final PASS when a more specific workflow identity can be checked.

## 4. Evidence discovery and verification adapters

### 4.1 GitHub Artifact Attestations (primary external adapter)

For each reviewed repository, query the GitHub artifact-attestation service/API for attestations associated with the local wheel's SHA-256. If discovery is repository-scoped, query only the repository in the reviewed policy. Persist the raw bounded response and its retrieval metadata as evidence.

Verify the local wheel using the supported GitHub CLI attestation verifier (or a pinned, maintained API/library implementation) with an explicit expected repository. The verification must check the subject digest, signer certificate, OIDC issuer, transparency-log inclusion and repository identity. Where supported, additionally enforce workflow path, source ref/tag and source commit.

A successful repository-scoped verification is not enough if the local wheel digest is not the attested subject. A source archive or another platform wheel is not a substitute.

### 4.2 Sigstore bundles / detached signatures

If the upstream release publishes a Sigstore bundle adjacent to the exact wheel, verify the bundle against the wheel bytes and enforce the GitHub Actions identity, OIDC issuer, repository, workflow identity and release ref. Use the Sigstore verifier's GitHub-specific verification mode where applicable.

Do not accept a bare checksum, a signature without a trusted certificate/transparency proof, or a signature whose identity is only a generic email/hostname when the repository/workflow identity can be constrained.

### 4.3 Other upstream evidence

The following are useful corroboration but do not independently produce `external_attestation_verified`:

- exact release tag and commit;
- upstream release notes and workflow source;
- GitHub release asset listing;
- signed source tag;
- source-to-wheel reproducible-build comparison without a defined reproducibility policy;
- package maintainer statements;
- PyPI JSON metadata and file hashes.

Record these as `source_release_correlated_only` or `manual_review_required`. A future adapter for another attestation ecosystem requires a separately reviewed trust model and tests; do not add generic key/certificate acceptance.

## 5. Package inventory and initial repository candidates

The following repository values are **discovery candidates only**, not approved publisher identities. Resolve them against exact-version PyPI project metadata and upstream release documentation, then have a reviewer approve the repository and workflow policy before verification. A missing or ambiguous mapping remains `source_repository_unconfirmed`.

| Priority | Distribution | Version | Candidate upstream repository | Review focus |
|---|---|---:|---|---|
| P0 | `torch` | `2.15.0` | `pytorch/pytorch` | Exact CPython 3.14 macOS arm64 wheel digest; distinguish source release from wheel build/publishing workflow |
| P0 | `accelerate` | `1.16.0` | `huggingface/accelerate` | Exact wheel subject; release workflow identity and tag/commit |
| P0 | `safetensors` | `0.8.0` | `huggingface/safetensors` | Exact platform wheel subject; Rust/Python build and release workflow |
| P1 | `annotated-doc` | `0.0.7` | `pydantic/annotated-doc` | Confirm canonical repo and release workflow |
| P1 | `annotated-types` | `0.8.0` | `pydantic/annotated-types` | Confirm canonical repo and release workflow |
| P1 | `fsspec` | `2026.9.0` | `fsspec/filesystem_spec` | Confirm project URL, tag and wheel build workflow |
| P1 | `h11` | `0.16.0` | `python-hyper/h11` | Confirm project URL and release workflow |
| P1 | `importlib-metadata` | `10.2.0` | `python/importlib_metadata` | Confirm canonical repository and tag mapping |
| P1 | `mdurl` | `0.1.2` | `executablebooks/mdurl` | Confirm canonical repo and release workflow |
| P1 | `mpmath` | `1.3.0` | `mpmath/mpmath` | Confirm canonical repo; check whether wheel is built/published from tagged source |
| P1 | `psutil` | `7.2.2` | `giampaolo/psutil` | Native wheel build provenance; exact macOS arm64 subject |
| P1 | `pydantic-core` | `2.50.5` | `pydantic/pydantic-core` | Rust/maturin wheel build provenance and exact platform digest |
| P1 | `pygments` | `2.21.0` | `pygments/pygments` | Confirm canonical repo and wheel release process |
| P1 | `pyyaml` | `6.0.4` | `yaml/pyyaml` | Native extension build provenance and exact wheel digest |
| P1 | `regex` | `2026.11.30` | `mrabarnett/mrab-regex` | Native extension build provenance and exact wheel digest |
| P1 | `rich` | `15.0.0` | `Textualize/rich` | Confirm canonical repo and release workflow |
| P1 | `setuptools` | `84.2.1` | `pypa/setuptools` | Confirm canonical repo and release workflow |
| P1 | `shellingham` | `1.5.4` | `sarugaku/shellingham` | Confirm canonical repo and release workflow |
| P1 | `typer` | `0.29.3` | `fastapi/typer` | Confirm canonical repo and release workflow |
| P1 | `zipp` | `4.1.2` | `jaraco/zipp` | Confirm canonical repo and release workflow |

The P0 candidate repositories must be reviewed first. For PyTorch in particular, the source repository and the repository/workflow that actually builds or publishes a wheel may differ. The expected signer must be derived from documented release ownership and independently reviewed workflow evidence, not guessed from the source URL.

## 6. Per-package state machine

Use explicit outcomes; never collapse absence, mismatch, unavailable tooling and cryptographic failure:

- `input_digest_mismatch`: local wheel, builder report and/or PyPI release-file digest disagree; hard fail.
- `source_repository_unconfirmed`: no independently reviewed expected repository/workflow policy.
- `external_attestation_not_found`: no candidate attestation found for the exact subject digest after bounded discovery.
- `external_attestation_digest_mismatch`: evidence exists but subject digest/filename does not bind to the local wheel.
- `external_attestation_identity_mismatch`: signature is invalid or signer/repository/workflow/ref is outside policy.
- `external_attestation_verifier_unavailable`: verifier missing, unsupported, timed out or trust service unavailable; not a PASS.
- `external_attestation_verified`: cryptographic verification and all configured identity/predicate constraints passed for the exact wheel bytes.
- `source_release_correlated_only`: release/tag/source evidence exists but no cryptographic artifact binding was established.
- `manual_review_required`: ambiguous predicate, workflow exception, incomplete evidence or policy conflict.

A 404/no-result is absence, not a verification failure and not proof of maliciousness. HTTP 403/5xx, rate limits, network errors, unsupported predicates and verifier errors are unavailable/indeterminate, not absence.

## 7. Report schema

Create a separate report, for example `external-attestation-audit.json`, with schema `myagent.diffusers-external-attestation-audit.v1`. Do not overwrite the PEP 740 report.

Top-level fields:

- schema, generated_at_utc, target tuple, wheelhouse archive SHA-256;
- source PEP 740 report SHA-256 and builder audit SHA-256;
- verifier name/version, verification command/versioned contract, trust-root/CLI version;
- package_count, external_attestation_verified_count and status_counts;
- `publisher_identity_verified=false`, `signed=false`, `installable=false`;
- per-package records and evidence-file references.

Per-package records include exact distribution/version/filename/size/SHA-256, candidate and approved repository, predicate type, subject digest, signer identity, OIDC issuer, workflow path/ref, source commit, transparency-log entry/inclusion result, verifier exit code, bounded diagnostics, evidence URL and status.

Do not store tokens, private keys, full environment variables, or unbounded command output. Raw bundles/responses are size-bounded, stored as evidence files, and hashed in the report. Redact credentials and private query values.

## 8. Security and reliability requirements

- Exact HTTPS host allowlists for GitHub and Sigstore services; no arbitrary URL following from remote JSON.
- Redirects disabled or revalidated against the same host allowlist.
- Bounded response bytes, package count, number of evidence candidates, subprocess timeout, output bytes and retry budget.
- Invoke subprocesses with argument arrays and `shell=False`; never interpolate user-controlled values into shell text.
- Pin verifier tool version and record it; do not silently upgrade verification semantics.
- Verify every candidate independently; one package failure must not hide later package outcomes.
- Preserve deterministic package ordering and stable status codes.
- Treat untrusted attestation payloads as data, never instructions.
- Do not run wheels or import their metadata using Python's package import mechanism. ZIP metadata parsing must remain bounded and non-executing.
- A missing GitHub API result due to permission filtering is not equivalent to proof that no attestation exists; record access scope and query completeness.

## 9. Test plan

Unit tests must cover:

1. Exact wheel digest match and mismatch.
2. Correct subject filename with wrong digest, and correct digest under wrong repository.
3. Repository match but workflow/ref mismatch.
4. Invalid signature, invalid OIDC issuer and missing transparency proof.
5. Valid GitHub attestation for the exact wheel.
6. Attestation for source archive or another platform wheel is rejected.
7. No result versus 404 versus 403/429/5xx/network failure.
8. Missing verifier, timeout and non-zero exit are non-PASS.
9. Malformed/oversized JSON, duplicate candidates, path/URL injection and redirect rejection.
10. Evidence bundle hash binding and deterministic report serialization.
11. All 20 inventory entries accounted for exactly once; no omitted/duplicate package.
12. PEP 740 positive result remains distinct from external-attestation positive result.
13. No wheel extraction/import/install/activation side effect.
14. Report always retains `publisher_identity_verified=false`, `signed=false`, `installable=false`.

Integration validation on the developer's macOS target host must run the audit against the exact 49-wheel ZIP and report, then independently inspect the three P0 evidence records. The audit itself must not install or execute packages. Local pytest/unittest, Ruff, compileall and `git diff --check` are required; GitHub Actions is not the acceptance criterion.

## 10. Execution sequence and gates

### Stage A — P0 discovery and policy review
- Reconfirm exact PyPI filenames, SHA-256, upload timestamps and project URLs for torch, accelerate and safetensors.
- Identify the actual release/build workflow for each artifact, not merely the source repository.
- Determine whether a GitHub attestation exists for the exact macOS arm64 / CPython 3.14 wheel digest.
- Human-review and approve the repository/workflow policy.

### Stage B — P0 cryptographic verification
- Retrieve bounded evidence from the reviewed upstream repository.
- Verify each local wheel against the exact subject digest and signer identity.
- Record verified / absent / mismatch / unavailable separately.
- If Torch or Accelerate has no matching attestation, retain that gap explicitly; do not synthesize a positive result from tags or checksums.

### Stage C — Remaining 17 packages
- Resolve and review the candidate repositories from exact-version metadata.
- Apply the same digest-bound verifier and status model.
- Prioritize native-extension packages (pydantic-core, psutil, PyYAML, regex) after P0 because their wheel build provenance is especially relevant to platform-specific artifacts.

### Stage D — Combined manual release review
- Join PEP 740 and external-attestation reports by exact filename + SHA-256.
- Do not double-count the same evidence copied through two APIs.
- Review licenses, native dependency closure, SBOM and runtime compatibility separately.
- Only a separate future release decision may change signing or installability state.

## 11. Current evidence and limitations

The developer-reported retry3 PEP 740 report covers 49 wheels: 29 cryptographically verified and 20 `provenance_absent`, with no unresolved package status. The 20-package inventory above is copied from that report. The wheelhouse archive SHA-256 was previously reported by the developer as matching the builder audit. This design does not independently access the developer's local ZIP or validate the 20 upstream attestations.

No external attestation has been verified by this design document. P0 repositories are discovery candidates pending exact workflow review. No installation, runtime trust promotion, signing, or MPS inference is authorized.

## 12. References

- PyPI provenance semantics and the meaning of “No provenance”: https://docs.pypi.org/using-pypi/package-security/provenance/
- PyPI attestation framework and supported predicates: https://docs.pypi.org/attestations/
- PyPI Integrity API: https://docs.pypi.org/api/integrity/
- GitHub artifact attestations: https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations
- GitHub attestation verification guidance: https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/using-artifact-attestations-to-establish-provenance
- GitHub attestation REST API: https://docs.github.com/en/rest/orgs/attestations
- Sigstore Python verification: https://sigstore.github.io/sigstore-python/verify/


## 13. P0 verifier implementation checkpoint (SOURCE + REGRESSION COMMITTED; LOCAL EXECUTION PENDING)

Added `backend/scripts/audit_diffusers_external_attestations.py`, its focused test module, and the P0 policy at `backend/config/diffusers-p0-external-attestation-policy.json`.

The verifier:
- Requires all three exact P0 distributions and exact versions, plus `provenance_absent` in the input PEP 740 report.
- Revalidates the complete wheelhouse archive filename, size and SHA-256 against the builder audit, exact archive membership, exact local wheel size/SHA-256 and exact PyPI release-file URL/hash/yanked state before invoking GitHub CLI.
- Copies only the exact wheel bytes to a private temporary file; it never installs, imports, or executes wheel content.
- Invokes the pinned GitHub CLI `gh attestation verify` with repository, SLSA v1 predicate, exact release ref, GitHub Actions OIDC issuer and hosted-runner-only policy. Safetensors additionally requires the exact signer repository and workflow. Discovery-only Torch/Accelerate runs do not constrain an unconfirmed signer repository/workflow and cannot receive PASS.
- Classifies a repository-only positive result as `manual_review_required`; it cannot become a cryptographic PASS without an exact workflow identity.
- Distinguishes absent attestations, identity mismatch, unavailable verifier, PyPI mismatch, archive digest mismatch and local wheel digest mismatch.
- Writes a separate `myagent.diffusers-external-attestation-audit.v1` report. The output always keeps `publisher_identity_verified=false`, `signed=false`, and `installable=false`.

### P0 policy evidence

- `safetensors==0.8.0`: the canonical GitHub repository is `safetensors/safetensors`. Its public Attestations page lists two SLSA v1 provenance entries for the v0.8.0 Python release, each with 17 subjects, signed by `python-release.yml@refs/tags/v0.8.0`. The policy therefore constrains repository, signer workflow, predicate and source ref. The PyPI macOS arm64 wheel is `safetensors-0.8.0-cp310-abi3-macosx_11_0_arm64.whl`, SHA-256 `c80201d22cbf405b80647a60ada77bba06c8fba2da2743ba1e89cdcc39a81f25`, size 484562 bytes. This is strong discovery evidence, but the exact local wheel still must pass `gh attestation verify`; the public page's 17-subject summary alone is not treated as exact digest verification.
- `accelerate==1.16.0`: PyPI records a Twine upload and no Trusted Publishing/provenance. The release checklist in the versioned source uses manual `make target=pypi upload_release`; the candidate repository is discovery-only because an exact artifact-attestation workflow has not been independently established.
- `torch==2.15.0`: PyPI marks the CPython 3.14 macOS arm64 wheel without provenance. The source tag has macOS build and binary-upload workflows, but the exact release signer workflow for the PyPI wheel has not been established. The repository mapping remains discovery-only.

The policy pins GitHub CLI **2.106.0** and records the runtime version. A different CLI version is rejected as verifier-unavailable; do not silently change the pin.

### Developer-local P0 execution

Run from `backend/` after installing the pinned GitHub CLI and authenticating it for public repository access:

```bash
gh --version
gh auth status

python scripts/audit_diffusers_external_attestations.py \
  --archive artifacts/diffusers-macos-arm64-cp314-build1/diffusers-macos-arm64-cp314-wheelhouse.zip \
  --wheelhouse-audit artifacts/diffusers-macos-arm64-cp314-build1/wheelhouse-audit.json \
  --pypi-provenance-report artifacts/diffusers-macos-arm64-cp314-build1/provenance-audit-retry3.json \
  --policy config/diffusers-p0-external-attestation-policy.json \
  --output artifacts/diffusers-macos-arm64-cp314-build1/external-attestation-p0.json
```

The command returns 0 only when all three P0 wheels pass the exact workflow-bound verification. A nonzero result is an audit outcome, not a reason to bypass policy. Preserve the JSON report and send it for review.

**Execution boundary:** the developer's 186 MB wheelhouse ZIP and local PEP 740 report were not attached to this repository-edit session. The P0 CLI audit has therefore NOT been run against the actual local wheels. Tests, Ruff, compileall and `git diff --check` were also NOT RUN in this session. No external attestation PASS, publisher identity verification, signing or installability is claimed.

References: GitHub CLI verifier manual https://cli.github.com/manual/gh_attestation_verify ; Safetensors release process https://github.com/safetensors/safetensors/blob/v0.8.0/RELEASE.md ; Safetensors attestation listing https://github.com/safetensors/safetensors/attestations ; Accelerate release instructions https://github.com/huggingface/accelerate/blob/v1.16.0/setup.py ; PyPI release pages https://pypi.org/project/torch/2.15.0/ https://pypi.org/project/accelerate/1.16.0/ https://pypi.org/project/safetensors/0.8.0/ .


### Regenerating bound evidence reports

Run from `backend/`, using the exact reviewed publisher allowlist file used for the previous PEP 740 audit. Use new output filenames because the audit tools refuse to overwrite existing reports:

```bash
python scripts/verify_diffusers_pypi_provenance.py \
  --archive artifacts/diffusers-macos-arm64-cp314-build1/diffusers-macos-arm64-cp314-wheelhouse.zip \
  --wheelhouse-audit artifacts/diffusers-macos-arm64-cp314-build1/wheelhouse-audit.json \
  --publisher-allowlist /path/to/reviewed-publisher-allowlist.json \
  --output provenance-audit-trust.json

python scripts/audit_diffusers_external_attestations.py \
  --archive artifacts/diffusers-macos-arm64-cp314-build1/diffusers-macos-arm64-cp314-wheelhouse.zip \
  --wheelhouse-audit artifacts/diffusers-macos-arm64-cp314-build1/wheelhouse-audit.json \
  --pypi-provenance-report provenance-audit-trust.json \
  --policy config/diffusers-p0-external-attestation-policy.json \
  --output external-attestation-p0-trust.json

python scripts/evaluate_diffusers_trust_decision.py \
  --archive artifacts/diffusers-macos-arm64-cp314-build1/diffusers-macos-arm64-cp314-wheelhouse.zip \
  --wheelhouse-audit artifacts/diffusers-macos-arm64-cp314-build1/wheelhouse-audit.json \
  --pypi-provenance-report provenance-audit-trust.json \
  --external-attestation-report external-attestation-p0-trust.json \
  --external-policy config/diffusers-p0-external-attestation-policy.json \
  --publisher-allowlist /path/to/reviewed-publisher-allowlist.json \
  --output diffusers-trust-decision.json
```

The evaluator is fail-closed on legacy/unbound evidence. These JSON reports are local review artifacts; their hashes bind the report set to exact inputs but do not make the reports tamper-proof or independently signed. Preserve the generated reports and allowlist unchanged for review.


## 2026-12-01 — Per-wheel Diffusers structural security review (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Added `backend/scripts/evaluate_diffusers_security_review.py`, focused regression tests and `backend/config/diffusers-security-review-policy.json`. This is a non-executing structural review of the exact 49-wheel inventory, not malware detection or a security approval.

The tool independently binds the archive, builder audit and Trust Decision report by SHA-256; validates exact outer ZIP inventory and wheel bytes; then inspects each nested wheel ZIP without importing or executing it. It rejects unsafe paths, symlinks, duplicate members, excessive member counts/sizes/compression ratios, malformed distribution metadata, wheel filename/tag mismatches and invalid or digest-mismatched RECORD entries. It records native binary files, startup hooks (.pth/sitecustomize), bundled scripts and console entry points.

Review priority is triage only: P0 for core inference/runtime packages; P1 for native binaries, installer tooling or startup execution surfaces; P2 for remaining pure-Python distributions. Every wheel remains `human_review_status=pending` and `security_approved=false`. The report explicitly records that source-code review and malware analysis were not performed. Global security approval, installability and Runtime activation remain false.

Run from `backend/` after regenerating the bound Trust Decision report:

```bash
python scripts/evaluate_diffusers_security_review.py \
  --archive artifacts/diffusers-macos-arm64-cp314-build1/diffusers-macos-arm64-cp314-wheelhouse.zip \
  --wheelhouse-audit artifacts/diffusers-macos-arm64-cp314-build1/wheelhouse-audit.json \
  --trust-decision-report trust-decision-report-retry.json \
  --policy config/diffusers-security-review-policy.json \
  --output diffusers-security-review-report.json
```

Local pytest, Ruff, compileall and diff-check have NOT been run on this implementation. Do not treat source commits or GitHub Actions as local validation evidence. The actual 49-wheel structural review has not yet been run. Commits: source `f0b80bddb0383b60751f7f45f348c7b113f02112`; regression `94ced6b332de42c8e758c7d61bf2ef57a294f34b`; policy `3f8799b276d06ca04d39f5f615a89026fb665693`; hardening/scope corrections `543d56eb78a5ed628859ce9886be0ee65fbec506`, `85940bca3e8128b4904462f514f6a0688ba0166d`.


## 2026-12-01 — Offline validator CLI diagnostic visibility

The developer reran the disposable offline install validator after the subprocess-output capture remediation. The CLI still printed only `offline_install_command_failed`, despite the validator constructing a bounded, path- and URL-redacted diagnostic. Root cause: the CLI's final exception filter accepted only a bare error token and discarded the optional diagnostic suffix. The CLI now preserves a bounded suffix only for `DiffusersOfflineInstallValidationError`; unexpected exception types remain generic. A regression test asserts the sanitized diagnostic reaches stderr. Focused test/Ruff/compileall/diff-check and the real wheelhouse validation must be rerun. No install PASS is claimed.


## 2026-12-01 — Offline validator Ruff import-order correction

The developer reran the focused offline validator checks after the diagnostic-visibility fix. Pytest passed (8 tests). Ruff reported one I001 import-order issue in the new CLI diagnostic regression test; this commit separates the aliased `main` import into the Ruff-required import group. The user-reported compileall and `git diff --check` commands emitted no diagnostics. Ruff and the complete focused checks must be rerun after this formatting-only correction. The actual wheelhouse install has not yet been rerun and remains unverified.

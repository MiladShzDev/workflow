# Runtime Extension Platform — Change Log

## Batch 2 — Dynamic source registry and host/dependency planning

- Added a Runtime-ID-independent registry for explicitly injected trusted-core source connectors, with bounded registration, query and result limits, source-kind binding and HTTPS origin allowlists.
- Added explicit unverified/not-assessed discovery states; descriptor metadata does not confer trust or install authority.
- Added host capability and target matching, requirement evaluation, exact required dependency resolution, optional dependency warnings, cycle detection and deterministic dependency-first plans.
- No network connector, signature verifier, installer, Manifest v2 bridge, extension loader or Desktop path is enabled by this batch.
- Local validation: pending user execution. No PASS is claimed.

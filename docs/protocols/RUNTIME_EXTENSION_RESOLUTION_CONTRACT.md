# Runtime Extension Resolution Contract — Batch 2

**Status:** SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING.

## Boundaries

- The connector registry accepts explicitly injected trusted-core connectors, with bounded connector count, source-kind identity, HTTPS origin allowlist, query bound and per-source result cap.
- Connector results are parsed by Descriptor v1. A source-kind or normalized-origin mismatch is rejected.
- Discovery returns unverified and not-assessed states. Metadata does not confer publisher trust or install authority.
- The registry does not load third-party connector code. Signed sandboxed connector extensions belong to Batch 3.

## Host and dependency planning

- Host capability inventory is supplied by a trusted host-inventory provider. Numeric values must use consistent units.
- Target selection requires exact OS and architecture and, when declared, exact ABI and accelerator.
- String and boolean requirements support equality/inequality only. Numeric host values support exact and numeric comparison operators (=, ==, !=, >, >=, <, <=), joined by commas; non-finite or incomparable values fail closed.
- Required dependencies resolve by exact Runtime ID and version. Optional missing dependencies become warnings. Cycles, missing required nodes, ambiguous identities and unsupported targets fail closed.
- Plans are deterministic and dependency-first. Installable means only that descriptor requirements and declared dependency closure resolve against the supplied inventory. It does not mean trusted, artifact-verified, consented, installed, activated or ready.

## Non-goals

No network implementation, signature verification, artifact fetching, Manifest v2 candidate creation, install execution, arbitrary scripts, extension loading, registration, activation, inference dispatch or Desktop integration is added.

#!/usr/bin/env bash
set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "${SCRIPT_DIR}/../../../.." && pwd)"
LOCK_FILE="${SCRIPT_DIR}/../build-lock.json"
SOURCE_ROOT="${MYAGENT_ENGINE_SOURCE_ROOT:-${REPO_ROOT}/build/macos-arm64-inference-sources}"

command -v git >/dev/null 2>&1 || { echo "ERROR: git is required." >&2; exit 2; }
command -v python3 >/dev/null 2>&1 || { echo "ERROR: python3 is required." >&2; exit 2; }
[[ -f "${LOCK_FILE}" ]] || { echo "ERROR: missing build lock: ${LOCK_FILE}" >&2; exit 2; }

mkdir -p "${SOURCE_ROOT}"
SOURCE_ROOT="$(cd -- "${SOURCE_ROOT}" && pwd -P)"

while IFS=$'\t' read -r name url revision; do
  [[ -n "${name}" && -n "${url}" && -n "${revision}" ]] || {
    echo "ERROR: invalid source entry in build lock." >&2; exit 2;
  }
  [[ "${revision}" =~ ^[0-9a-f]{40}$ ]] || {
    echo "ERROR: ${name} revision is not a full immutable Git SHA." >&2; exit 2;
  }

  checkout="${SOURCE_ROOT}/${name}"
  if [[ -e "${checkout}" && ! -d "${checkout}/.git" ]]; then
    echo "ERROR: refusing to overwrite non-Git path: ${checkout}" >&2
    exit 3
  fi

  if [[ ! -d "${checkout}/.git" ]]; then
    echo "==> Cloning ${name} at locked revision ${revision}"
    git clone --no-checkout "${url}" "${checkout}"
  else
    actual_remote="$(git -C "${checkout}" remote get-url origin)"
    if [[ "${actual_remote}" != "${url}" ]]; then
      echo "ERROR: origin mismatch for ${name}; expected ${url}, got ${actual_remote}" >&2
      exit 3
    fi
    if [[ -n "$(git -C "${checkout}" status --porcelain --untracked-files=all)" ]]; then
      echo "ERROR: ${name} checkout is dirty; refusing to modify it: ${checkout}" >&2
      exit 3
    fi
  fi

  git -C "${checkout}" fetch --no-tags origin "${revision}"
  git -C "${checkout}" checkout --detach "${revision}"
  actual_revision="$(git -C "${checkout}" rev-parse HEAD)"
  [[ "${actual_revision}" == "${revision}" ]] || {
    echo "ERROR: ${name} HEAD mismatch: ${actual_revision}" >&2; exit 4;
  }

  git -C "${checkout}" submodule sync --recursive
  git -C "${checkout}" submodule update --init --recursive
  if git -C "${checkout}" submodule status --recursive | grep -E '^[+-U]' >/dev/null; then
    echo "ERROR: submodule revision mismatch for ${name}" >&2
    git -C "${checkout}" submodule status --recursive >&2
    exit 4
  fi
  if [[ -n "$(git -C "${checkout}" status --porcelain --untracked-files=all)" ]]; then
    echo "ERROR: ${name} checkout is not clean after preparation." >&2
    exit 4
  fi
  printf 'PASS source=%s revision=%s submodules=locked-clean\n' "${name}" "${revision}"
done < <(python3 - "${LOCK_FILE}" <<'PY'
import json
import sys

with open(sys.argv[1], encoding="utf-8") as handle:
    lock = json.load(handle)

sources = lock.get("sources")
if not isinstance(sources, dict) or not sources:
    raise SystemExit("ERROR: build lock has no sources")
for name, item in sources.items():
    if not isinstance(item, dict):
        raise SystemExit(f"ERROR: malformed source entry: {name}")
    print("\t".join((name, item["repository"], item["commit"])))
PY
)

echo "PASS: all pinned source checkouts and recursive submodules are clean."
echo "NOTE: source preparation is not a build, package, signature, or runtime smoke test."

#!/usr/bin/env bash
# Backward-compatible stage runner; all new flags are accepted by chip run.
set -euo pipefail
exec "$(dirname -- "${BASH_SOURCE[0]}")/chip" run "$@"

#!/usr/bin/env bash
# Verify the generated, shipped application after completing Act 2.
set -euo pipefail
exec python3 "$(dirname "${BASH_SOURCE[0]}")/check.py" developer

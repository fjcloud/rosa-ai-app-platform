#!/usr/bin/env bash
# Verify the platform after completing the guide as workshop-admin.
set -euo pipefail
exec python3 "$(dirname "${BASH_SOURCE[0]}")/check.py" platform

#!/usr/bin/env bash
# Verify the dashboard data after exercising the app.
set -euo pipefail
exec python3 "$(dirname "${BASH_SOURCE[0]}")/check-observability.py"

#!/usr/bin/env bash
# Build and start Prelegal in Docker on Linux. Available at http://localhost:8000
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/lib/common.sh"
prelegal_start

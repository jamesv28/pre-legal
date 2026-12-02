#!/usr/bin/env bash
# Stop and remove the Prelegal container on Linux.
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/lib/common.sh"
prelegal_stop

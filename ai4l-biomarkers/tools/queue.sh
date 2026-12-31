#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# AI for Longevity Biomarkers, prototype — after the method of AI4L (Forever Healthy, MIT)
# Copyright (c) 2026 Associazione Hacking Biology — https://biohack.it
# queue.sh <test>...  : full reviews, two at a time. No new one starts while the file named by STOP_FILE exists,
# or when the command in MAY_START fails (for example a limit on use).
cd "$(dirname "$0")/.." || exit 1
export PYTHONDONTWRITEBYTECODE=1
one() {
  [ -e "${STOP_FILE:-/nonexistent}" ] && { echo "SKIPPED $1: stop file"; return; }
  bash -c "${MAY_START:-true}" || { echo "SKIPPED $1: limit"; return; }
  python3 -u tools/run.py full "$1" 3 > "${LOGS:-/tmp}/review-$1.log" 2>&1
  echo "END $1 $(tail -1 "${LOGS:-/tmp}/review-$1.log" | cut -c1-250)"
}
export -f one
printf '%s\n' "$@" | xargs -P 2 -I{} bash -c 'one {}'

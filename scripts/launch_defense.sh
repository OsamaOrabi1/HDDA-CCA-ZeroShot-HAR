#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
umask 077
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 BLIS_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1
exec 8>.lock
flock -n 8 || exit 2
test ! -e results
exec >run.log 2>&1
trap 'rc=$?; echo "$rc" > exit_code; date -u; exit "$rc"' EXIT
date -u
sha256sum --check --quiet SHA256SUMS
timeout --kill-after=20s 75m nice -n 5 "$1" -u scripts/run_defense.py

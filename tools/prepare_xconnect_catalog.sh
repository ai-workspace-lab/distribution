#!/usr/bin/env bash
set -euo pipefail
work_dir="${RUNNER_TEMP:?}/xconnect-catalog"
mkdir -p "$work_dir"
curl -fsSL --compressed --max-time 30 https://repo.svc.plus/repo-index.json -o "$work_dir/global-index.json"
curl -fsSL --compressed --max-time 30 https://cn-repo.svc.plus/repo-index.json -o "$work_dir/cn-index.json"
curl -fsSL --compressed --max-time 30 https://dl.svc.plus/releases/xconnect/release-matrix.json -o "$work_dir/global-matrix.json"
curl -fsSL --compressed --max-time 30 https://cn-dl.svc.plus/releases/xconnect/release-matrix.json -o "$work_dir/cn-matrix.json"
python3 tools/refresh_xconnect_catalog.py "$work_dir" | tee -a "${GITHUB_OUTPUT:?}"

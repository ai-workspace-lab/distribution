#!/usr/bin/env bash
set -euo pipefail
: "${AWS_ACCESS_KEY_ID:?}" "${AWS_SECRET_ACCESS_KEY:?}" "${R2_ENDPOINT:?}" "${R2_BUCKET:?}"
: "${OSS_ACCESS_KEY_ID:?}" "${OSS_ACCESS_KEY_SECRET:?}" "${OSS_ENDPOINT:?}" "${OSS_BUCKET:?}"
: "${OSSUTIL:?}"
work_dir="${RUNNER_TEMP:?}/xconnect-catalog"
mkdir -p "$work_dir"
curl -fsSL --compressed --max-time 30 https://repo.svc.plus/repo-index.json -o "$work_dir/global-index.json"
curl -fsSL --compressed --max-time 30 https://cn-repo.svc.plus/repo-index.json -o "$work_dir/cn-index.json"
curl -fsSL --compressed --max-time 30 https://dl.svc.plus/releases/xconnect/release-matrix.json -o "$work_dir/global-matrix.json"
curl -fsSL --compressed --max-time 30 https://cn-dl.svc.plus/releases/xconnect/release-matrix.json -o "$work_dir/cn-matrix.json"
result="$(python3 tools/refresh_xconnect_catalog.py "$work_dir")"
printf '%s\n' "$result"
if [[ "$result" != *'changed=true'* ]]; then exit 0; fi
config_file="$(mktemp "${RUNNER_TEMP}/ossutil.XXXXXX")"
trap 'rm -f "$config_file"' EXIT
chmod 600 "$config_file"
printf '[Credentials]\nlanguage=EN\nendpoint=%s\naccessKeyID=%s\naccessKeySecret=%s\n' "$OSS_ENDPOINT" "$OSS_ACCESS_KEY_ID" "$OSS_ACCESS_KEY_SECRET" > "$config_file"
AWS_DEFAULT_REGION=auto aws s3 cp "$work_dir/global-output.json" "s3://${R2_BUCKET}/repo-index.json" --endpoint-url "$R2_ENDPOINT" --content-type application/json --cache-control 'public, max-age=60, must-revalidate'
"$OSSUTIL" -c "$config_file" cp -f "$work_dir/cn-output.json" "oss://${OSS_BUCKET}/repo-index.json" --meta 'Content-Type:application/json#Cache-Control:public, max-age=60, must-revalidate'

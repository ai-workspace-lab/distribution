#!/usr/bin/env bash
set -euo pipefail
: "${AWS_ACCESS_KEY_ID:?}" "${AWS_SECRET_ACCESS_KEY:?}" "${R2_ENDPOINT:?}" "${R2_BUCKET:?}"
: "${OSS_ACCESS_KEY_ID:?}" "${OSS_ACCESS_KEY_SECRET:?}" "${OSS_ENDPOINT:?}" "${OSS_BUCKET:?}"
: "${OSSUTIL:?}"
work_dir="${RUNNER_TEMP:?}/xconnect-catalog"
config_file="$(mktemp "${RUNNER_TEMP}/ossutil.XXXXXX")"
trap 'rm -f "$config_file"' EXIT
chmod 600 "$config_file"
printf '[Credentials]\nlanguage=EN\nendpoint=%s\naccessKeyID=%s\naccessKeySecret=%s\n' "$OSS_ENDPOINT" "$OSS_ACCESS_KEY_ID" "$OSS_ACCESS_KEY_SECRET" > "$config_file"
AWS_DEFAULT_REGION=auto aws s3 cp "$work_dir/global-output.json" "s3://${R2_BUCKET}/repo-index.json" --endpoint-url "$R2_ENDPOINT" --content-type application/json --cache-control 'public, max-age=60, must-revalidate'
"$OSSUTIL" -c "$config_file" cp -f "$work_dir/cn-output.json" "oss://${OSS_BUCKET}/repo-index.json" --meta 'Content-Type:application/json#Cache-Control:public, max-age=60, must-revalidate'

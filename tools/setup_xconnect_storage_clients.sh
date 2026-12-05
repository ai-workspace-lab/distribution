#!/usr/bin/env bash
set -euo pipefail
sudo apt-get update
sudo apt-get install -y awscli unzip
curl -fsSL --max-time 60 'https://gosspublic.alicdn.com/ossutil/1.7.19/ossutil-v1.7.19-linux-amd64.zip' -o "${RUNNER_TEMP}/ossutil.zip"
unzip -oq "${RUNNER_TEMP}/ossutil.zip" -d "${RUNNER_TEMP}/ossutil-bin"
chmod +x "${RUNNER_TEMP}/ossutil-bin/ossutil-v1.7.19-linux-amd64/ossutil"

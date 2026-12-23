#!/usr/bin/env bash
# Installs the stated OpenTofu from its release page, checked against the stated sha256 (deploy.yml).
set -euo pipefail

mkdir -p "$RUNNER_TEMP/bin" "$RUNNER_TEMP/get"
cd "$RUNNER_TEMP/get"
curl -fsSL -o tofu.zip "https://github.com/opentofu/opentofu/releases/download/v$TOFU_VERSION/tofu_${TOFU_VERSION}_linux_amd64.zip"
echo "$TOFU_SHA256  tofu.zip" | sha256sum --strict -c
unzip -q tofu.zip tofu -d "$RUNNER_TEMP/bin"
echo "$RUNNER_TEMP/bin" >> "$GITHUB_PATH"

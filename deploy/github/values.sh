#!/usr/bin/env bash
# Reads the private values from Parameter Store, masks every one in the log, and starts OpenTofu with them.
set -euo pipefail

# One JSON object: "backend" holds backend.hcl's values, "variables" holds terraform.tfvars's, all but
# the image. It never reaches the log: every string in it is masked before anything else is done.
umask 077
aws ssm get-parameter --name "$VALUES" --with-decryption --query Parameter.Value --output text \
  > "$RUNNER_TEMP/values.json"
jq -r '.. | strings' "$RUNNER_TEMP/values.json" | while IFS= read -r value; do
  [ -z "$value" ] || echo "::add-mask::$value"
done
jq -e '(.backend | has("bucket") and has("region")) and (.variables | has("name") and has("state_key"))' \
  "$RUNNER_TEMP/values.json" >/dev/null \
  || { echo "::error::deploy: $VALUES is not the object deploy/README.md describes"; exit 1; }
jq '.variables | del(.image)' "$RUNNER_TEMP/values.json" > deploy/terraform.tfvars.json
tofu -chdir=deploy init -input=false -lockfile=readonly \
  -backend-config="bucket=$(jq -r .backend.bucket "$RUNNER_TEMP/values.json")" \
  -backend-config="region=$(jq -r .backend.region "$RUNNER_TEMP/values.json")" >/dev/null

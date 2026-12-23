#!/usr/bin/env bash
# Plans a deploy of the image DIGEST names, says what would change by address and action alone, and fails if the
# plan changes more than a deploy does (ADR 23). Writes the summary to $RUNNER_TEMP/summary.txt.
set -euo pipefail

# The plan itself names the copy and the account, so it is not printed. If it fails, its errors are.
tofu -chdir=deploy plan -input=false -lock-timeout=10m -var "image=$IMAGE@$DIGEST" -out ace.tfplan \
  > "$RUNNER_TEMP/plan.out" 2> "$RUNNER_TEMP/plan.err" \
  || { cat "$RUNNER_TEMP/plan.err"; echo "::error::deploy: the plan failed"; exit 1; }
# Each resource that would change, and how. Addresses and actions only.
tofu -chdir=deploy show -json ace.tfplan \
  | jq -r '.resource_changes[]? | select(.mode == "managed")
           | select(.change.actions != ["no-op"] and .change.actions != ["read"])
           | "\(.address): \(.change.actions | join(", then "))"' \
  | LC_ALL=C sort > "$RUNNER_TEMP/summary.txt"
{
  echo
  if [ -s "$RUNNER_TEMP/summary.txt" ]; then
    echo "The plan would change:"
    echo
    sed 's/^/- `/; s/$/`/' "$RUNNER_TEMP/summary.txt"
  else
    echo "The plan would change nothing: the copy already runs this image."
  fi
} | tee -a "$GITHUB_STEP_SUMMARY"
# A deploy changes the server and what is attached to it. Anything more is the operator's to apply.
other=$(cut -d: -f1 "$RUNNER_TEMP/summary.txt" | grep -vxF -f <(tr ' ' '\n' <<<"$MAY_CHANGE") || true)
if [ -n "$other" ]; then
  echo "::error::deploy: the plan changes more than a deploy does: $(tr '\n' ' ' <<<"$other"). Apply deploy/ by hand first (deploy/README.md)"
  exit 1
fi
if [ -n "${GITHUB_OUTPUT:-}" ]; then
  [ -s "$RUNNER_TEMP/summary.txt" ] && echo "changes=true" >> "$GITHUB_OUTPUT" || echo "changes=false" >> "$GITHUB_OUTPUT"
  {
    echo "summary<<END_OF_SUMMARY"
    cat "$RUNNER_TEMP/summary.txt"
    echo "END_OF_SUMMARY"
  } >> "$GITHUB_OUTPUT"
fi


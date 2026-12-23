#!/usr/bin/env bash
# Signs in to AWS with GitHub's short-lived token for this job, as the role AWS_ROLE names (ADR 23). No key is
# stored anywhere: the token names this repository and the job's environment, and the role trusts that one
# environment (deploy/bootstrap). The credentials last an hour, and are masked in the log.
set -euo pipefail

[ -n "$AWS_ROLE" ] && [ -n "$AWS_REGION" ] \
  || { echo "::error::deploy: this environment has no AWS_ROLE or no AWS_REGION (deploy/README.md)"; exit 1; }
# GitHub's token for this job. It names the repository and the environment, and lasts minutes.
token=$(curl -fsS -H "Authorization: bearer $ACTIONS_ID_TOKEN_REQUEST_TOKEN" \
  "$ACTIONS_ID_TOKEN_REQUEST_URL&audience=sts.amazonaws.com" | jq -r .value)
[ -n "$token" ] && [ "$token" != null ] || { echo "::error::deploy: GitHub gave no token"; exit 1; }
echo "::add-mask::$token"
got=$(aws sts assume-role-with-web-identity --region "$AWS_REGION" --role-arn "$AWS_ROLE" \
  --role-session-name "github-$GITHUB_RUN_ID-$GITHUB_RUN_ATTEMPT" --web-identity-token "$token" \
  --duration-seconds 3600 --query Credentials --output json)
for field in AccessKeyId SecretAccessKey SessionToken; do
  echo "::add-mask::$(jq -r ".$field" <<<"$got")"
done
account=$(cut -d: -f5 <<<"$AWS_ROLE")
echo "::add-mask::$account"
{
  echo "AWS_ACCESS_KEY_ID=$(jq -r .AccessKeyId <<<"$got")"
  echo "AWS_SECRET_ACCESS_KEY=$(jq -r .SecretAccessKey <<<"$got")"
  echo "AWS_SESSION_TOKEN=$(jq -r .SessionToken <<<"$got")"
  echo "AWS_REGION=$AWS_REGION"
  echo "AWS_DEFAULT_REGION=$AWS_REGION"
} >> "$GITHUB_ENV"

#!/usr/bin/env bash
# Invites people to the hosted copy (ADR 21). Cognito emails each of them a temporary password.
#
# No address is written anywhere: they come from the command line or from standard input, and go to
# Cognito and to this terminal alone. Needs the AWS CLI, signed in as someone who may manage the pool.
set -euo pipefail

usage() {
  cat <<'USAGE'
Usage: deploy/invite.sh [--dry-run] [--resend] EMAIL...
       deploy/invite.sh [--dry-run] [--resend] < addresses.txt
       deploy/invite.sh --list

  EMAIL...    Invite each address. With none, read them from standard input, one on a line;
              empty lines and lines that start with # are left out.
  --resend    Send the invitation again to someone who has not signed in yet, with a new
              temporary password. The first one stops working after 7 days.
  --dry-run   Say what would be done, and change nothing. It still asks Cognito who is there.
  --list      List everyone in the pool: when they were added, where they stand, their address.

The pool is ACE_USER_POOL if that is set, and otherwise `tofu output -raw user_pool` in this
folder. Its region is the start of its id.
USAGE
}

stop() {
  echo "invite: $1" >&2
  exit 2
}

resend=false
dry=false
list=false
addresses=()
while [ $# -gt 0 ]; do
  case "$1" in
    --resend) resend=true ;;
    --dry-run) dry=true ;;
    --list) list=true ;;
    -h | --help) usage; exit 0 ;;
    --) shift; addresses+=("$@"); break ;;
    -*) usage >&2; stop "no such option: $1" ;;
    *) addresses+=("$1") ;;
  esac
  shift
done

command -v aws >/dev/null || stop "the AWS CLI is not installed"

here=$(cd "$(dirname "$0")" && pwd)
pool=${ACE_USER_POOL:-}
if [ -z "$pool" ]; then
  command -v tofu >/dev/null || stop "set ACE_USER_POOL, or install OpenTofu so that the pool can be read"
  pool=$(tofu -chdir="$here" output -raw user_pool 2>/dev/null) \
    || stop "could not read the pool: set ACE_USER_POOL, or run 'tofu init' in deploy/ first (deploy/README.md)"
fi
case "$pool" in
  *_*) region=${pool%%_*} ;;
  *) stop "that is not a user pool's id" ;;
esac
cognito() { aws cognito-idp "$@" --region "$region" --user-pool-id "$pool"; }

if $list; then
  [ ${#addresses[@]} -eq 0 ] || stop "--list takes no address"
  cognito list-users --output text \
    --query 'Users[].[UserCreateDate, UserStatus, Attributes[?Name==`email`]|[0].Value]' | sort
  exit 0
fi

# With no address on the command line, they are read from standard input.
if [ ${#addresses[@]} -eq 0 ]; then
  [ ! -t 0 ] || { usage >&2; stop "no address given"; }
  while IFS= read -r line || [ -n "$line" ]; do
    line=$(printf '%s' "$line" | tr -d '[:space:]')
    case "$line" in '' | '#'*) continue ;; esac
    addresses+=("$line")
  done
fi
[ ${#addresses[@]} -gt 0 ] || stop "no address given"

# Where someone stands in the pool: nothing if they are not in it.
standing() {
  local out
  if out=$(cognito admin-get-user --username "$1" --query UserStatus --output text 2>&1); then
    printf '%s' "$out"
  elif printf '%s' "$out" | grep -q UserNotFoundException; then
    printf ''
  else
    printf '%s\n' "$out" >&2
    return 1
  fi
}

invited=0
skipped=0
failed=0
seen=" "
for raw in "${addresses[@]}"; do
  # Cognito compares addresses without regard to case, so one spelling is used.
  address=$(printf '%s' "$raw" | tr '[:upper:]' '[:lower:]')
  if ! printf '%s' "$address" | grep -Eq '^[^@[:space:]]+@[^@[:space:]]+\.[^@[:space:].]+$'; then
    echo "  not an address, left out: $raw"
    failed=$((failed + 1))
    continue
  fi
  case "$seen" in *" $address "*) continue ;; esac
  seen="$seen$address "

  if ! status=$(standing "$address"); then
    echo "  could not look up: $address"
    failed=$((failed + 1))
    continue
  fi
  case "$status" in
    '')
      action=(admin-create-user --username "$address" --desired-delivery-mediums EMAIL)
      did="invited"
      ;;
    FORCE_CHANGE_PASSWORD)
      if ! $resend; then
        echo "  already invited, and not signed in yet: $address (--resend sends it again)"
        skipped=$((skipped + 1))
        continue
      fi
      action=(admin-create-user --username "$address" --desired-delivery-mediums EMAIL --message-action RESEND)
      did="invited again"
      ;;
    *)
      echo "  already signed in ($status), nothing sent: $address"
      skipped=$((skipped + 1))
      continue
      ;;
  esac

  if $dry; then
    echo "  would be $did: $address"
    invited=$((invited + 1))
  elif cognito "${action[@]}" >/dev/null; then
    echo "  $did: $address"
    invited=$((invited + 1))
  else
    echo "  failed: $address"
    failed=$((failed + 1))
  fi
done

if $dry; then
  echo "Nothing was changed. Would invite $invited, leave $skipped as they are; $failed could not be done."
else
  echo "Invited $invited, left $skipped as they are; $failed could not be done."
fi
[ "$failed" -eq 0 ]

#!/usr/bin/env bash
# Resolve the connected OpenShift API to its ROSA cluster and AWS account.
set -euo pipefail

api="$(oc whoami --show-server)"
account="$(aws sts get-caller-identity --query Account --output text)"
cluster_json="$(rosa list clusters -o json | jq -ce --arg api "$api" '
  def host: sub("^https://"; "") | sub("/+$"; "") | sub(":443$"; "");
  ($api | host) as $expected |
  map(select((.api.url // "" | host) == $expected)) |
  if length == 1 then .[0] else error("Expected one ROSA cluster matching the OpenShift API") end
')"
cluster="$(jq -er '.id | select(test("^[[:alnum:]-]+$"))' <<<"$cluster_json")"
# Describe by the verified ID to obtain full AWS and HCP settings.
details="$(rosa describe cluster --cluster "$cluster" -o json)"
# ROSA STS responses can omit aws.account_id. The installer role identifies
# the account that owns the workers, while billing can belong to another account.
if ! jq -e --arg account "$account" '
  def installer_account:
    (.aws.sts.role_arn // "")
    | capture("^arn:aws:iam::(?<account>[0-9]{12}):role/.+$").account;
  (.aws.account_id // installer_account) as $owner |
  .hypershift.enabled == true and ($owner | tostring) == $account
' <<<"$details" >/dev/null; then
  echo 'The connected cluster must be ROSA HCP in the assigned AWS account.' >&2
  exit 1
fi
region="$(jq -er '.region.id | select(test("^[a-z]{2}(-[a-z]+)+-[0-9]+$"))' <<<"$details")"

umask 077
mkdir -p state
printf 'CLUSTER=%s\nREGION=%s\n' "$cluster" "$region" > state/workshop.env
printf 'Connected to ROSA HCP cluster %s in %s.\n' "$cluster" "$region"

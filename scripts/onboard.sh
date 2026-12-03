#!/usr/bin/env bash
# Validate an existing workshop environment without changing cloud or cluster resources.
set -euo pipefail
for tool in oc aws rosa git jq python3 curl htpasswd; do
  command -v "$tool" >/dev/null 2>&1 || { echo "Missing $tool. Ask the facilitator to prepare the RHDP bastion." >&2; exit 1; }
done
aws sts get-caller-identity >/dev/null
rosa whoami >/dev/null
oc whoami >/dev/null 2>&1 || {
  echo 'Log in to the existing cluster using the RHDP access details or the console Copy login command.' >&2
  exit 1
}
[[ "$(oc auth can-i '*' '*' --all-namespaces)" == yes ]] || {
  echo 'The platform labs require cluster-admin access. Ask the facilitator for the assigned administrator login.' >&2
  exit 1
}
bash "$(dirname "${BASH_SOURCE[0]}")/check-version.sh"
oc get nodes -o json | python3 -c '
import json,sys
nodes=json.load(sys.stdin).get("items",[])
workers=[n for n in nodes if "node-role.kubernetes.io/worker" in n.get("metadata",{}).get("labels",{})]
if not workers: sys.exit("No worker nodes found. Ask the facilitator to check the existing cluster.")
if any(not any(c.get("type")=="Ready" and c.get("status")=="True" for c in n.get("status",{}).get("conditions",[])) for n in workers):
    sys.exit("Workers are not all Ready. Wait or ask the facilitator before continuing.")
print("Existing cluster access verified; workers are Ready.")'
oc get storageclass gp3-csi -o name
echo 'Ready for Act 1.'

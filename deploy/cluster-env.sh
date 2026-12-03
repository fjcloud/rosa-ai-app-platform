#!/usr/bin/env bash
# Live cluster values — never commit a cluster id or apps domain.
# shellcheck disable=SC2034
workshop_apps_domain() {
  oc get ingresses.config.openshift.io cluster -o jsonpath='{.spec.domain}'
}

workshop_cluster_id() {
  oc get infrastructure cluster -o jsonpath='{.status.infrastructureName}'
}

# Prefer the certificate configured on the default IngressController.
workshop_maas_cert() {
  local cert
  cert=$(oc get ingresscontroller default -n openshift-ingress-operator \
    -o jsonpath='{.spec.defaultCertificate.name}')
  if [[ -z "$cert" ]]; then
    local managed_cert
    managed_cert="$(workshop_cluster_id)-primary-cert-bundle-secret"
    if oc get secret "$managed_cert" -n openshift-ingress >/dev/null 2>&1; then
      cert="$managed_cert"
    fi
  fi
  printf '%s\n' "${cert:-router-certs-default}"
}

workshop_maas_host() {
  local h
  h=$(oc get gateway maas-default-gateway -n openshift-ingress \
    -o jsonpath='{.spec.listeners[0].hostname}' 2>/dev/null || true)
  if [[ -n "${h}" && "${h}" != "maas.apps.cluster.example.com" ]]; then
    printf '%s\n' "${h}"
    return
  fi
  printf 'maas.%s\n' "$(workshop_apps_domain)"
}

workshop_maas_base() {
  printf 'https://%s/v1\n' "$(workshop_maas_host)"
}

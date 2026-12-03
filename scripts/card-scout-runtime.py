#!/usr/bin/env python3
"""Shared OpenShift, MaaS and MLflow access for Card Scout."""
import json
import subprocess
import urllib.error
import urllib.request

APP, IDENTITY = 'card-scout-dev', 'card-scout'


def oc(*args, data=None):
    result = subprocess.run(
        ['oc', *args], input=None if data is None else json.dumps(data),
        capture_output=True, text=True, timeout=240,
    )
    if result.returncode:
        raise RuntimeError('OpenShift command failed: ' + ' '.join(args[:3]))
    return result.stdout.strip()


def get(kind, name, namespace=None):
    return json.loads(oc('get', kind, name, *(['-n', namespace] if namespace else []), '-o', 'json'))


def apply(obj):
    oc('apply', '--server-side', '-f', '-', data=obj)


def request(url, token, body=None, workspace=None):
    headers = {'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json'}
    if workspace:
        headers['X-MLFLOW-WORKSPACE'] = workspace
    req = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(), headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=45) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        raise RuntimeError('Platform API returned HTTP ' + str(error.code) + '; check readiness and permissions') from None


def binding(name, role, namespace=None, subject=IDENTITY, role_kind='ClusterRole'):
    meta = {'name': name}
    if namespace:
        meta['namespace'] = namespace
    apply({'apiVersion': 'rbac.authorization.k8s.io/v1',
           'kind': 'RoleBinding' if namespace else 'ClusterRoleBinding', 'metadata': meta,
           'roleRef': {'apiGroup': 'rbac.authorization.k8s.io', 'kind': role_kind, 'name': role},
           'subjects': [{'kind': 'ServiceAccount', 'name': subject, 'namespace': APP}]})

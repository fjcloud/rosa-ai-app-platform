# Workshop validation

ROSA Card Scout reuses the ARO application contract, dataset, d3-mini image
and platform tests. OpenCode and the agent use Amazon Ergo through MaaS.
The [December RHDP preflight](results/rosa-rhdp-20261203/README.md) verified
onboarding and found two blockers for the end-to-end run.

## Local

```sh
python3 -m venv state/test
state/test/bin/pip install -r e2e/requirements.txt
make test PYTHON=state/test/bin/python
make docs
```

## Assigned ROSA HCP lab

Follow the guide in order. Use the actual `workshop-admin` and `dev` logins.

1. Complete Lab 1.8. Run `bash e2e/platform-run.sh` as workshop-admin to
   verify the worker, EBS volumes, provider, MaaS and a real completion.
2. Open the ROSA template as `dev`. Check the scoped CLI identity and run the
   API examples independently. From the cluster terminal, `E2E_NS=dev-devspaces
   DEV_POD=<workspace-pod> python3 e2e/check.py model-apis` repeats the same
   blocks inside the real workspace and verifies the price tool evidence.
3. Generate Card Scout with OpenCode. Let it run the starter acceptance suite
   and ship through Git, Pipelines and GitOps. Verify the app with its
   `APP_URL=<app-route> npm run test:live` in the workspace.
4. Run `bash e2e/dev-run.sh` as workshop-admin. Also set `E2E_NS` and
   `DEV_POD` to compare the actual workspace, pushed Git revision and image
   running in the cluster.
5. Check the console dashboard and MLflow. The optional
   `bash e2e/observability-run.sh` verifies that the queries return data.

Record any blocking step, resource state, elapsed time and trace links without
copying provider keys or OpenShift tokens. Earlier diagram evidence in
`results/` predates the Card Scout migration.

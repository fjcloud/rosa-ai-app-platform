"""Check that the AWS adapter uses the public API shape without leaking its key."""
import base64
import importlib.util
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import urllib.error

import yaml


ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("bedrock", ROOT / "scripts/configure-bedrock.py")
bedrock = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bedrock)


class RosaProvider(unittest.TestCase):
    def test_upstream_probe_and_gateway_resource_have_same_path_and_model(self):
        manifest = yaml.safe_load((ROOT / "deploy/coding/external-model.yaml").read_text())
        route = manifest["spec"]["externalProviderRefs"][0]
        host = bedrock.endpoint("us-east-1")
        with patch.object(bedrock.urllib.request, "build_opener") as build_opener:
            send = build_opener.return_value.open
            send.return_value = io.BytesIO(b'{"choices":[{"message":{"content":"OK"}}]}')
            bedrock.check_chat(host, "test-key")
        request = send.call_args.args[0]
        self.assertEqual(request.full_url, f"https://{host}{route['path']}")
        payload = json.loads(request.data)
        self.assertEqual(route["targetModel"], "us.amazon.ergo-1.0")
        self.assertEqual(payload["model"], route["targetModel"])
        self.assertGreaterEqual(payload["max_completion_tokens"], 8192)
        self.assertEqual(payload["reasoning_effort"], "medium")
        self.assertEqual(request.get_header("Authorization"), "Bearer test-key")
        secret, provider = bedrock.provider_resources(host, "test-key")["items"]
        self.assertEqual(provider["metadata"]["name"], route["ref"]["name"])
        self.assertEqual(provider["spec"]["auth"]["secretRef"]["name"], secret["metadata"]["name"])
        self.assertEqual(secret["metadata"]["labels"], {"inference.llm-d.ai/ipp-managed": "true"})
        self.assertEqual(base64.b64decode(secret["data"]["api-key"]), b"test-key")

    def test_http_failure_does_not_print_provider_body(self):
        with patch.object(bedrock.urllib.request, "build_opener") as build_opener:
            build_opener.return_value.open.side_effect = urllib.error.HTTPError(
                "https://bedrock-runtime.us-east-1.amazonaws.com", 403, "forbidden",
                {}, io.BytesIO(b"private-sample"),
            )
            with self.assertRaisesRegex(RuntimeError, "HTTP 403") as error:
                bedrock.check_chat(bedrock.endpoint("us-east-1"), "test-key")
        self.assertNotIn("private-sample", str(error.exception))
        self.assertNotIn("test-key", str(error.exception))

    def test_bearer_401_can_report_an_organization_policy_denial(self):
        message = b'{"error":{"message":"private principal with an explicit deny in a service control policy"}}'
        with patch.object(bedrock.urllib.request, "build_opener") as build_opener:
            build_opener.return_value.open.side_effect = urllib.error.HTTPError(
                "https://bedrock-runtime.us-east-1.amazonaws.com", 401, "unauthorized",
                {}, io.BytesIO(message),
            )
            with self.assertRaisesRegex(RuntimeError, "AWS Organizations blocks bedrock:InvokeModel") as error:
                bedrock.check_chat(bedrock.endpoint("us-east-1"), "test-key")
        self.assertNotIn("private principal", str(error.exception))

    def test_invalid_region_cannot_change_target_host(self):
        for region in ("eu-west-1", "us-east-1.invalid.test/path"):
            with self.subTest(region=region), self.assertRaises(ValueError):
                bedrock.endpoint(region)

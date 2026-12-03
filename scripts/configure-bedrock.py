#!/usr/bin/env python3
"""Check AWS inference and register a short-lived Bedrock key with MaaS."""
import argparse
import base64
import json
import subprocess
import urllib.error
import urllib.request

MODEL_ID = "us.amazon.ergo-1.0"
NAMESPACE = "llm-serving"
SECRET_NAME = "bedrock-provider-key"


def endpoint(region):
    if region not in {"us-east-1", "us-east-2", "us-west-1", "us-west-2"}:
        raise ValueError("Use a US Bedrock Region for the Ergo US inference profile.")
    return f"bedrock-runtime.{region}.amazonaws.com"


def check_chat(host, token):
    request = urllib.request.Request(
        f"https://{host}/openai/v1/chat/completions",
        data=json.dumps({
            "model": MODEL_ID,
            "messages": [{"role": "user", "content": "Reply with one short sentence."}],
            "max_completion_tokens": 8192,
            "reasoning_effort": "medium",
        }).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    try:
        # Do not follow a redirect with the bearer header.
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, req, fp, code, msg, headers, newurl):
                return None

        with urllib.request.build_opener(NoRedirect()).open(request, timeout=90) as response:
            payload = json.load(response)
    except urllib.error.HTTPError as error:
        # Match the AWS policy diagnostic without surfacing account IDs,
        # principal information or the provider's raw error body.
        if b"explicit deny in a service control policy" in error.read(16384).lower():
            raise RuntimeError(
                "AWS Organizations blocks bedrock:InvokeModel for this Ergo profile. "
                "Ask the facilitator for a lab account that allows Ergo inference."
            ) from None
        raise RuntimeError(
            f"Bedrock Chat Completions returned HTTP {error.code}. "
            "Check the Ergo US inference profile, allowed destination Regions, "
            "and the lab account's InvokeModel and CallWithBearerToken permissions."
        ) from None
    if not (payload.get("choices") and payload["choices"][0]["message"].get("content")):
        raise RuntimeError("Bedrock did not return a chat response.")


def provider_resources(host, token):
    return {
        "apiVersion": "v1",
        "kind": "List",
        "items": [
            {
                "apiVersion": "v1",
                "kind": "Secret",
                "metadata": {
                    "name": SECRET_NAME,
                    "namespace": NAMESPACE,
                    "labels": {"inference.llm-d.ai/ipp-managed": "true"},
                },
                "type": "Opaque",
                "data": {"api-key": base64.b64encode(token.encode()).decode()},
            },
            {
                "apiVersion": "inference.opendatahub.io/v1alpha1",
                "kind": "ExternalProvider",
                "metadata": {"name": "bedrock", "namespace": NAMESPACE},
                "spec": {
                    # The OpenAI-compatible endpoint expects a bearer token.
                    "provider": "bedrock-openai",
                    "endpoint": host,
                    "auth": {"type": "apikey", "secretRef": {"name": SECRET_NAME}},
                },
            },
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--region", default="us-east-1", help="US Bedrock inference region")
    args = parser.parse_args()
    host = endpoint(args.region)

    from aws_bedrock_token_generator import provide_token

    try:
        token = provide_token(region=args.region)
    except Exception:
        raise RuntimeError(
            "Could not generate a short-term Bedrock key. Check the bastion's AWS session."
        ) from None
    check_chat(host, token)

    result = subprocess.run(
        ["oc", "apply", "--server-side", "--field-manager=workshop-bedrock", "-f", "-"],
        input=json.dumps(provider_resources(host, token)),
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode:
        raise RuntimeError(
            "Could not register the Bedrock provider. Check the llm-serving namespace, "
            "ExternalProvider API and workshop-admin permissions."
        )
    print(f"Bedrock chat verified in {args.region}. Provider and key configured in {NAMESPACE}.")


if __name__ == "__main__":
    try:
        main()
    except (ImportError, OSError, RuntimeError, ValueError) as error:
        raise SystemExit(str(error)) from None

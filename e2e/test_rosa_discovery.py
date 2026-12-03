"""Verify account matching for the ROSA HCP STS response returned by the lab."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/discover-rosa.sh"


@unittest.skipUnless(shutil.which("jq"), "jq is required for ROSA discovery")
class RosaDiscovery(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)
        bin_dir = self.directory / "bin"
        bin_dir.mkdir()
        commands = {
            "oc": "printf '%s\\n' https://api.rosa.example.test:443",
            "aws": "printf '%s\\n' \"$LAB_ACCOUNT\"",
            "rosa": """case "$1" in
  list)
    printf '%s\\n' '[{"id":"test-cluster","api":{"url":"https://api.rosa.example.test"}}]'
    ;;
  describe)
    test "$4" = test-cluster || exit 1
    printf '%s\\n' '{"hypershift":{"enabled":true},"aws":{"billing_account_id":"222222222222","sts":{"role_arn":"arn:aws:iam::111111111111:role/workshops/test-HCP-ROSA-Installer-Role"}},"region":{"id":"us-east-1"}}'
    ;;
esac
""",
        }
        for name, body in commands.items():
            command = bin_dir / name
            command.write_text("#!/bin/sh\n" + body + "\n")
            command.chmod(0o755)
        self.env = dict(os.environ, PATH=f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
        self.state = self.directory / "state/workshop.env"

    def discover(self, account):
        return subprocess.run(
            ["bash", SCRIPT], cwd=self.directory, env=dict(self.env, LAB_ACCOUNT=account),
            capture_output=True, text=True, timeout=10,
        )

    def test_missing_aws_account_id_uses_installer_role(self):
        result = self.discover("111111111111")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.state.read_text(), "CLUSTER=test-cluster\nREGION=us-east-1\n")

    def test_billing_account_is_not_the_owner(self):
        result = self.discover("222222222222")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("assigned AWS account", result.stderr)
        self.assertFalse(self.state.exists())

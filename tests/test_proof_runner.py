import hashlib
import unittest
from unittest.mock import Mock, patch

from tools import check_proof as proof


class ProofRunner(unittest.TestCase):
    def test_reject_changed_inputs_before_render(self):
        image = Mock()
        image.read_bytes.return_value = b"changed"
        with patch("tools.verify_recursive_preview.verify") as render:
            with self.assertRaisesRegex(ValueError, "Storyboard"):
                proof.check_proof(b'{"start_image":"../untrusted"}', image)
            image.read_bytes.assert_not_called()
            with patch.object(proof, "BOARD", hashlib.sha256(b"{}").hexdigest()):
                with self.assertRaisesRegex(ValueError, "Starter"):
                    proof.check_proof(b"{}", image)
            render.assert_not_called()

    def test_manual_guard(self):
        path = proof.IMAGE.parents[1] / ".github/workflows/preview-proof.yml"
        workflow = path.read_text()
        self.assertEqual(workflow.split("on:\n", 1)[1].split("    inputs:")[0],
                         "  workflow_dispatch:\n")
        guard = workflow.split("    if: >-", 1)[1].split("    runs-on:", 1)[0]
        self.assertEqual({part.strip() for part in guard.split("&&")}, {
            "github.repository == 'bmantoni/thematic-evolution-ai-video-generator'",
            "github.ref == 'refs/heads/main'", "github.run_attempt == 1",
            "github.actor == 'bmantoni'", "github.triggering_actor == 'bmantoni'",
            "inputs.approve_runner", "github.sha == inputs.reviewed_sha",
        })
        self.assertIn("default: false", workflow)
        self.assertIn("ref: ${{ github.sha }}", workflow)
        self.assertIn("persist-credentials: false", workflow)
        self.assertIn("contents: read", workflow)
        for forbidden in ("write", "secrets.", "environment:", "pull_request", "modal-dev"):
            self.assertNotIn(forbidden, workflow)

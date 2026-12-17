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

    def test_committed_baseline_matches_reviewed_input(self):
        board = proof.IMAGE.with_name("storyboard_modal_proof.json")
        self.assertEqual(hashlib.sha256(board.read_bytes()).hexdigest(), proof.BOARD)
        self.assertEqual(hashlib.sha256(proof.IMAGE.read_bytes()).hexdigest(), proof.STARTER)
        workflow = (proof.IMAGE.parents[1] / ".github/workflows/deploy-engine.yml").read_text()
        self.assertNotIn("gh api", workflow)
        self.assertNotIn("storyboard.json", workflow)

import json, sys
sys.path.insert(0, "/opt/proof")
from tools.verify_recursive_preview import verify
packet = json.load(sys.stdin)
print(json.dumps(verify(json.loads(packet["files"]["samples/storyboard_modal_proof.json"]))))

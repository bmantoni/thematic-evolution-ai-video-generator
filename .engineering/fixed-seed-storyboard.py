import json, sys
sys.path.insert(0, "/opt/proof")
from tools.verify_recursive_preview import contract
packet = json.load(sys.stdin)
event = contract(json.loads(packet["candidate"]["content"]))
print(json.dumps({"fixed": True, "mode": event["seed_mode"], "seconds": 1}))

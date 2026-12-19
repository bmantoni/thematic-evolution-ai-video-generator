import ast, hashlib, json, sys
from pathlib import Path
packet = json.load(sys.stdin)
files = packet["files"]
root = Path("/opt/proof")
for name in ("chain_flux.py", "storyboard_timing.py", "storyboard_unified_demo.json",
             "flux-fp16-image-to-image.json", "checkpoint_store.py",
             "storyboard_resolution.py", "tools/verify_recursive_preview.py",
             "tools/verify_proof_video.py"):
    if (root / name).read_bytes() != files[name].encode():
        raise ValueError("Proof image differs from reviewed renderer")
seed = (root / "samples/seed1.png").read_bytes()
blob = hashlib.sha1(b"blob " + str(len(seed)).encode() + bytes([0]) + seed).hexdigest()
if blob != files["samples/seed1.png"]["blob"]:
    raise ValueError("Proof image differs from reviewed seed")
source = files["chain_flux.py"]
program = ast.parse(source)
timing = ast.parse(files["storyboard_timing.py"])
tests = ast.parse(files["tests/test_storyboard_timing.py"])
workflow = json.loads(files["flux-fp16-image-to-image.json"])
demo = json.loads(files["storyboard_unified_demo.json"])
calls = [node for node in ast.walk(program) if isinstance(node, ast.Call)]
assignments = [node for node in ast.walk(program) if isinstance(node, ast.Assign)]
preview = [ast.unparse(node) for node in calls if ast.unparse(node.func) == "subprocess.run"]
print(json.dumps({
    "seed_blob": files["samples/seed1.png"]["blob"],
    "sampler": workflow["56:52"]["class_type"],
    "fixed_default": any(k.arg == "seed_mode" and isinstance(k.value, ast.Constant)
                         and k.value.value == "fixed" for c in calls for k in c.keywords),
    "feedback_assignment": any(ast.unparse(a).startswith("im = stabilize(generated, transformed,")
                               for a in assignments),
    "timing": any(isinstance(f, ast.FunctionDef) and f.name == "generation_due"
                  for f in timing.body),
    "frame_count": any(ast.unparse(a) == "n = math.ceil(fps * duration)" for a in assignments),
    "h264_preview": any(all(t in line for t in ("ffmpeg", "libx264", "fps={outfps}", "yuv420p"))
                        for line in preview),
    "timing_tests": any(isinstance(t, ast.FunctionDef) and "frame_rounding" in t.name
                        for t in ast.walk(tests)),
    "demo_version": demo["storyboard_version"],
    "repo_instructions": bool(files["AGENTS.md"].strip()),
    "report_only": packet["candidate"]["content"] is None and packet["candidate"]["path"] is None
}))

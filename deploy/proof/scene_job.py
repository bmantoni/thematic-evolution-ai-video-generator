"""Scene-aware entry point for capable releases. Keep older pinned runners byte-stable."""
import json
from pathlib import Path
import shutil

from deploy.proof import custom_job as worker, render_job as job


def summary(output, matcher):
    """Keep prompts and full search traces inside the worker."""
    def get(name):
        return json.loads((output / name).read_bytes())

    anchors = []
    decisions = output / 'adaptive-holds.json'
    if decisions.exists():
        for decision in get(decisions.name):
            anchors.append(dict(first=decision['first'], anchor=decision['choice']))
    result = dict(anchors=anchors)
    if any(cue.get('adaptive_hold', {}).get('readiness') == matcher for cue in get('plan.json')):
        timing = get('scene-timing.json')
        if timing['model'] != matcher or timing['provider'] != 'cpu':
            raise ValueError('Unexpected scene matcher')
        result['matcher'] = timing
    return result


def run(request, root, *, inputs=Path('/inputs'), work=Path('/work')):
    # Ordinary renders retain the original validation, generation and receipt path.
    if not request.get('scenes'):
        return worker.run(request, root)

    from render_inputs import validate_bundle
    from storyboard_timing import uses_scenes
    from tools import scene_readiness as matcher

    if request.get('mode') != 'release' or request.get('scene_matcher') != matcher.CLIP:
        raise ValueError('A pinned scene-capable release is required')
    key = request['id']
    incoming, output = work / 'bundle', work / 'generated'
    shutil.copytree(inputs / key, incoming)
    validated = validate_bundle(incoming, output, expected_manifest_sha256=request['manifest'],
                                local_scenes=True)
    if vars(validated.plan) != request['plan'] or not uses_scenes(validated.storyboard):
        raise ValueError('Scene plan changed')
    # Never silently downgrade an approved cloud scene to timing-only matching.
    matcher.verify(matcher.MODEL)
    manifest = json.loads((incoming / 'manifest.json').read_bytes())
    source = work / 'inputs'
    for name, data in {manifest['storyboard']: validated.storyboard_bytes,
                       manifest['starter']: validated.starter_bytes, **validated.references}.items():
        location = source / name
        location.parent.mkdir(parents=True, exist_ok=True)
        job.write_new(location.parent, location.name, data)
    destination = job.OUTPUT_ROOT / key
    destination.mkdir()
    if 'resume' in request:
        worker.restore_parent(request, output, destination)
    job.check_inventory(job.MODEL_ROOT, job.RECEIPT)
    job.check_inventory(job.REDUX_ROOT, job.REDUX['inventory'], mismatch=54)
    job.SELECTION = {'release': {'redux': job.REDUX}}
    graph = job.discovery_graph(root)
    print('Scene model and inputs verified. Starting ComfyUI.', flush=True)
    report = job.check_server(graph, gpu=True, on_ready=lambda: worker.generate(
        root, source / manifest['storyboard'], source / manifest['starter'], output,
        validated.plan.generated_frames, destination, request))
    report['scenes'] = summary(output, matcher.CLIP)
    job.write_new(destination, 'complete.json', json.dumps(dict(request=request, **report)).encode())
    worker.sync_results()
    print('Generation complete.', flush=True)

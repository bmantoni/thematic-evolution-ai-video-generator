"""Submit and collect an LTX workflow on a local ComfyUI server."""
import hashlib
import json
from urllib.parse import urlencode

from tools.hybrid.files import read, save
from tools.hybrid.providers.comfy import ComfyClient
from tools.hybrid.providers.shots import update, wait_for


class Local:
    def __init__(self, port):
        self.client = ComfyClient(port)
        self.port = port

    def start(self, folder, job):
        graph = read(folder/'inputs/workflow-api.json')
        stats = self.client.request('system_stats')
        version = stats['system']['comfyui_version']
        for node in graph.values():
            if node['class_type'] == 'LoadImage':
                inputs = node['inputs']
                inputs['image'] = self.client.upload((folder/'inputs'/inputs['image']).read_bytes())
        update(folder, job, status='submitting', port=self.port, comfy=version, submitted_graph=graph)
        task = self.client.request('prompt', json.dumps({'prompt': graph}).encode())['prompt_id']
        update(folder, job, status='running', task=task)

    def collect(self, folder, job):
        if not job.get('task'):
            raise ValueError('Unconfirmed local submission. Check ComfyUI history before varying the seed.')
        client = ComfyClient(job['port'])
        task = job['task']
        result = wait_for(lambda: client.request('history/'+task).get(task),
                          'Local ComfyUI '+task, 3600)
        if result['status']['status_str'] != 'success' or result['prompt'][2] != job['submitted_graph']:
            raise RuntimeError('Local job failed or returned a different graph. No automatic retry.')
        images = result['outputs']['20']['images']
        if len(images) != 97:
            raise ValueError('Incomplete local shot')
        frames = {}
        for i, image in enumerate(images):
            data = client.request('view?'+urlencode(image))
            name = f'frame_{i:03d}.png'
            save(folder/'run'/name, data)
            frames[name] = hashlib.sha256(data).hexdigest()
        return dict(workflow_sha256=job['inputs']['workflow-api.json'], frames=frames)

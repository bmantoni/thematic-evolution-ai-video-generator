"""Generate recursive stills on a local ComfyUI server, without requiring shared paths."""
import json
import secrets
import sys
import time
from http.client import HTTPConnection
from urllib.parse import urlencode


def graph(source, prompt, seed, denoise, reference=None, steps=20):
    nodes = {}

    def add(kind, **inputs):
        key = str(len(nodes) + 1)
        nodes[key] = dict(class_type=kind, inputs=inputs)
        return [key, 0]

    model = add('UNETLoader', unet_name='z_image_bf16.safetensors', weight_dtype='default')
    clip = add('CLIPLoader', clip_name='qwen_3_4b.safetensors', type='lumina2', device='default')
    vae = add('VAELoader', vae_name='ae.safetensors')
    model = add('ModelSamplingAuraFlow', model=model, shift=3.0)
    positive = add('CLIPTextEncode', clip=clip, text=prompt)
    negative = add('CLIPTextEncode', clip=clip, text=(
        'flat illustration, diagram, text, watermark, smooth plastic, washed out, '
        'empty background, featureless surfaces, oversaturated highlights'))
    latent = add('VAEEncode', pixels=add('LoadImage', image=source), vae=vae)
    if reference:
        ref = add('VAEEncode', pixels=add('LoadImage', image=reference), vae=vae)
        inv = add('RFInversion', model=model, reference_latent=ref, ref_conditioning=positive,
                  rf_mode='flowturbo_pc', gamma=.5, pmi_alpha=0., otip_strength=0.,
                  otip_clip_norm=20., verbose=False)
        model = add('UntwistingRoPE', model=inv, rf_inversion=[inv[0], 1], beta=2.5,
                    high_scale_start=1., high_scale_end=0., low_scale_start=1.,
                    low_scale_end=1.4, adain_strength=.5,
                    blocks='0,1,2,3,4,5,6,7,8,9,11,13,15,18,20,22,24,26,28', verbose=False)
    sampled = add('KSampler', model=model, seed=seed, steps=steps, cfg=4.,
                  sampler_name='res_multistep', scheduler='simple', positive=positive,
                  negative=negative, latent_image=latent, denoise=denoise)
    add('SaveImage', images=add('VAEDecode', samples=sampled, vae=vae),
        filename_prefix='Discovery/candidate')
    return nodes


class LocalComfy:
    def __init__(self, port):
        if not 1 <= port <= 65535:
            raise ValueError('Invalid local ComfyUI port')
        self.port = port

    def request(self, path, data=None, content='application/json'):
        conn = HTTPConnection('127.0.0.1', self.port, timeout=45)
        try:
            conn.request('POST' if data else 'GET', '/' + path, body=data,
                         headers={'Content-Type': content})
            res = conn.getresponse()
            body = res.read()
            if res.status != 200:
                raise ValueError(f'Local ComfyUI {res.status}: {body[:400]!r}')
            return body if path.startswith('view?') else json.loads(body)
        finally:
            conn.close()

    def upload(self, png):
        boundary = secrets.token_hex(16)
        name = 'discovery-' + secrets.token_hex(12) + '.png'
        part = (f'--{boundary}\r\nContent-Disposition: form-data; name="image"; '
                f'filename="{name}"\r\nContent-Type: image/png\r\n\r\n').encode()
        data = part + png + f'\r\n--{boundary}--\r\n'.encode()
        return self.request('upload/image', data, 'multipart/form-data; boundary='+boundary)['name']

    def generate(self, source, prompt, seed, strength, reference):
        nodes = graph(self.upload(source), prompt, seed, strength,
                      self.upload(reference) if reference else None)
        task = self.request('prompt', json.dumps({'prompt': nodes}).encode())['prompt_id']
        print('Local ComfyUI job', task, flush=True, file=sys.stderr)
        start = time.monotonic()
        while time.monotonic() - start < 1200:
            time.sleep(2)
            result = self.request('history/' + task).get(task)
            if not result:
                continue
            if result['status']['status_str'] != 'success':
                raise ValueError(f'Local generation failed. Check ComfyUI job {task}')
            frame = result['outputs'][str(len(nodes))]['images'][0]
            return self.request('view?' + urlencode(frame)), nodes
        raise TimeoutError(f'Check local job {task} before retrying')

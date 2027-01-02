"""Exercise the public render path with offline receivers. No live provider calls."""
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, MagicMock
import zipfile
from types import SimpleNamespace

from PIL import Image

from tools.hybrid.cli import main
from tools.hybrid.files import digest, read, save_json
from tools.hybrid.providers import animation as real_backend, shots as backend


def frame(color, size=(1792, 1024)):
    target = io.BytesIO()
    Image.new('RGB', size, color).save(target, 'PNG')
    return target.getvalue()


class Receiver:
    def __init__(self):
        self.end = frame('yellow')
        self.calls = []
        self.interrupt = False

    def start(self, folder, job):
        self.calls.append(folder)
        backend.update(folder,job,task=str(len(self.calls)),status='running')
        if self.interrupt:
            raise TimeoutError('Disconnected')

    def collect(self, folder, job):
        receipt = {}
        for i in range(97):
            name = f'frame_{i:03d}.png'
            (folder/'run'/name).write_bytes(self.end)
            receipt[name] = hashlib.sha256(self.end).hexdigest()
        return dict(frames=receipt,workflow_sha256=job['inputs']['workflow-api.json'])


class Chapter(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.story = self.folder/'film.json'
        (self.folder/'start.png').write_bytes(frame('blue',(1792,1008)))
        (self.folder/'destination.png').write_bytes(frame('green',(1792,1008)))
        self.board = dict(starter='start.png', resolution=[1792,1008], style='Ink',duration=8,
                          scenes=[dict(seconds=0,prompt='Folded leaf'),
                                  dict(seconds=4,prompt='A boat', elaboration='The sail opens.')])
        save_json(self.story,self.board)
        self.fake = Receiver()
        mock = patch('tools.hybrid.providers.animation',return_value=self.fake)
        self.factory = mock.start()
        self.addCleanup(mock.stop)

    def cli(self, *args, cmd='render'):
        with patch('sys.argv', ['visualizer',str(self.story),*map(str,args)]), \
                patch('sys.stdout',new_callable=io.StringIO) as out, \
                patch('sys.stderr',new_callable=io.StringIO):
            main(cmd)
        return out.getvalue()

    def guide(self):
        self.cli('--guide','96=destination.png',cmd='discover')

    def run_two(self,*args):
        self.cli('--modal','--execute','--max-new-shots',2,*args)

    def test_preview_and_guards_never_dispatch(self):
        self.assertIn('blocked',self.cli('--modal'))
        with self.assertRaises(SystemExit):
            self.run_two()
        self.guide()
        self.assertIn('Up to 2',self.cli('--modal'))
        for args in [('--execute',),('--modal','--execute'),
                     ('--modal','--execute','--max-new-shots',1),
                     ('--local','--execute','--max-new-shots',0),
                     ('--assemble','--output',self.folder/'out')]:
            with self.assertRaises(SystemExit):
                self.cli(*args)
        self.cli('--resume')
        self.factory.assert_not_called()

    def test_disconnect_reconnect_and_reuse_across_providers(self):
        self.guide()
        self.fake.interrupt = True
        with self.assertRaises(SystemExit):
            self.run_two()
        with self.assertRaises(SystemExit):
            self.run_two()
        self.assertEqual(len(self.fake.calls),1)
        self.assertIn('Stopped before new work',self.cli('--resume'))
        self.assertEqual(len(self.fake.calls),1)
        self.fake.interrupt = False
        self.cli('--local','--execute','--max-new-shots',1)
        self.assertEqual(len(self.fake.calls),2)
        self.assertIn('Up to 0',self.cli('--modal'))
        self.assertEqual(read(self.fake.calls[1]/'job.json')['provider'],'local')
        self.assertEqual((self.fake.calls[1]/'inputs/start.png').read_bytes(),self.fake.end)

    def test_revision_preserves_guide_and_only_changed_dependents_run(self):
        self.guide()
        self.run_two()
        first,old = self.fake.calls
        self.run_two('--vary','0=42')
        self.assertEqual(len(self.fake.calls),3)
        self.assertEqual(digest(first/'inputs/end.png'),digest(self.fake.calls[2]/'inputs/end.png'))
        self.fake.end = frame('purple')
        self.run_two('--vary','0=43')
        self.assertEqual(len(self.fake.calls),5)
        self.assertTrue((old/'run/receipt.json').exists())
        self.assertIn('Up to 0',self.cli('--local'))
        self.assertIn('Up to 0',self.cli('--modal','--vary','0=42'))
        self.assertIn('Up to 0',self.cli('--modal','--vary','0=43'))

    def test_archived_cut_uses_saved_takes_after_story_changes(self):
        self.guide()
        self.run_two()
        self.story.write_text('{}')
        original = next(p for p in (self.folder/'.visualizer').glob('cut-*.json')
                        if len(read(p)['takes']) == 2)
        self.story = original
        self.factory.reset_mock()
        with patch('tools.hybrid.production.assembly.assemble') as assemble, patch('shutil.which',return_value='ffmpeg'):
            self.cli('--assemble','--output','cut-a')
            self.assertEqual(assemble.call_args.args[0]['takes'],[p.name for p in self.fake.calls])
            with self.assertRaises(SystemExit):
                self.run_two()
            save_json(original, dict(read(original), takes=[]))
            with self.assertRaises(SystemExit):
                self.cli('--assemble','--output','cut-b')
            assemble.assert_called_once()
        self.factory.assert_not_called()

    def test_modified_endpoint_does_not_trigger_replacement(self):
        self.guide()
        self.run_two('--through',4)
        (self.fake.calls[0]/'run/frame_096.png').write_bytes(self.fake.end+b'x')
        with self.assertRaises(SystemExit):
            self.run_two()
        self.assertEqual(len(self.fake.calls),1)

    def test_later_discovery_uses_actual_endpoint_and_reopens(self):
        from tests.test_hybrid_discovery import Encoder
        self.board['scenes'][1].update(seconds=8, transition_seconds=4, prompt='grove')
        save_json(self.story,self.board)
        with self.assertRaises(SystemExit):
            self.cli('--after',4,'--generate',cmd='discover')
        self.run_two('--through',4)
        frames = [frame(c, (1792,1008)) for c in ['red','green','purple']]
        with patch('tools.hybrid.providers.z_image.LocalComfy.generate',side_effect=[(f,{}) for f in frames]) as gen, \
                patch('tools.scene_readiness.Clip',return_value=Encoder()):
            self.cli('--after',4,'--generate','--candidates',3,cmd='discover')
        self.assertEqual(Image.open(io.BytesIO(gen.call_args_list[0].args[0])).getpixel((1,1)), (255,255,0))
        self.cli('--after',4,'--select','1,3',cmd='review')
        current=json.loads(self.cli('--json',cmd='plan'))
        self.assertEqual(current['discovery']['selected'],[1,3])
        self.assertEqual(current['shots'][1]['needs'],['animate'])
        self.assertIn('blocked',self.cli('--modal','--vary','0=1'))
        self.run_two()
        self.assertEqual(len(self.fake.calls),2)

    def test_local_retrieves_by_original_prompt_id(self):
        self.factory.side_effect = real_backend
        self.guide()
        prompts = []

        def request(path, data=None):
            if path == 'system_stats':
                return dict(system=dict(comfyui_version='0.46.0'))
            if path == 'prompt':
                prompts.append(json.loads(data)['prompt'])
                return dict(prompt_id='task')
            if path == 'history/task':
                if len(prompts) == 1 and not reconnected:
                    raise TimeoutError('lost connection')
                return dict(task=dict(status=dict(status_str='success'),
                                      prompt=[0,'task',prompts[0]],
                                      outputs={'20':dict(images=[dict(filename=str(i)) for i in range(97)])}))
            self.assertTrue(path.startswith('view?'))
            return self.fake.end

        reconnected = False
        with patch('tools.hybrid.providers.local.ComfyClient') as server:
            server.return_value.request.side_effect = request
            server.return_value.upload.side_effect = ['a.png','b.png']
            with self.assertRaises(SystemExit):
                self.cli('--through',4,'--local','--port',8189,'--execute','--max-new-shots',1)
            reconnected = True
            self.cli('--resume','--through',4)
            server.assert_called_with(8189)
        self.assertEqual(len(prompts),1)
        self.assertIn('Up to 0', self.cli('--modal','--through',4))

    def test_lost_modal_submission_reply_recovers_by_name(self):
        self.factory.side_effect = real_backend
        self.guide()
        api, weights, volume = MagicMock(), MagicMock(), MagicMock()
        api.Volume.from_name.side_effect = lambda name, **kw: weights if name==backend.WEIGHTS else volume
        weights.read_file.return_value = [json.dumps(backend.MODELS).encode()]
        weights.iterdir.return_value = [
            SimpleNamespace(path=kind+'/'+Path(name).name,size=size)
            for _,_,name,kind,size,_ in backend.MODELS]
        files = {}
        def put(path, name):
            files[name] = path.read_bytes()
        volume.batch_upload.return_value.__enter__.return_value.put_file.side_effect = put
        volume.read_file.side_effect = lambda name: [files[name]]
        api.Sandbox.create.side_effect = TimeoutError('lost reply')
        box = api.Sandbox.from_name.return_value
        box.object_id = 'sb-1'
        box.poll.return_value = 0
        with patch.dict('sys.modules',modal=api), patch.dict('os.environ',VISUALIZER_LTX_IMAGE='im-test'):
            with self.assertRaises(SystemExit):
                self.run_two('--through',4)
            with self.assertRaises(SystemExit):
                self.run_two('--through',4)
            name = api.Sandbox.create.call_args.kwargs['name']
            for key, value in backend.RESOURCES.items():
                self.assertEqual(api.Sandbox.create.call_args.kwargs[key], value)
            self.assertEqual(api.Sandbox.create.call_args.kwargs['timeout'],900)
            self.assertTrue(api.Sandbox.create.call_args.kwargs['block_network'])
            weights.with_mount_options.assert_called_once_with(read_only=True)
            body = io.BytesIO()
            hashes = {}
            with zipfile.ZipFile(body,'w') as archive:
                for i in range(97):
                    key = f'frame_{i:03d}.png'
                    archive.writestr(key,self.fake.end)
                    hashes[key] = hashlib.sha256(self.fake.end).hexdigest()
            files['/receipt.json'] = json.dumps(dict(
                archive_sha256=hashlib.sha256(body.getvalue()).hexdigest(),
                workflow_sha256=hashlib.sha256(files['/workflow-api.json']).hexdigest(),
                frames=hashes)).encode()
            files['/frames.zip'] = b'interrupted'
            marker = [SimpleNamespace(path='receipt.json')]
            volume.iterdir.side_effect = [[],marker,marker]
            with self.assertRaises(SystemExit):
                self.cli('--resume','--through',4)
            self.assertEqual(api.Sandbox.from_name.call_args.args,(backend.APP,name))
            files['/frames.zip'] = body.getvalue()
            self.cli('--resume','--through',4)
            self.run_two('--through',4)
            api.Sandbox.create.assert_called_once()
            api.Volume.objects.create.assert_called_once()
        self.assertIn('Up to 0',self.cli('--modal','--through',4))

    def test_failure_before_submit_does_not_reserve_permanently(self):
        self.guide()
        with patch.object(self.fake,'start',side_effect=ValueError('No credentials')):
            with self.assertRaises(SystemExit):
                self.run_two()
        self.run_two()
        self.assertEqual(len(self.fake.calls),2)

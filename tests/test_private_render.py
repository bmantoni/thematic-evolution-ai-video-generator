import errno
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from tools import private_render as client
from tools.verify_proof_video import decode

job = client.job
HEAD = "a" * 40
RUN = "51234"
MANIFEST = json.loads((client.ROOT / "deploy/models/model-sources.json").read_text())
RECEIPT = json.dumps(MANIFEST, sort_keys=True).encode()


class StoredPrivateRender(unittest.TestCase):
    def setUp(self):
        from PIL import Image
        from tools import engine_registry as registry, private_inputs

        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        parent = Path(temp.name).resolve()
        root = parent / 'synthetic-private-folder'
        root.mkdir()
        self.output = parent / 'output'
        Image.new('RGB', (64, 32), 'blue').save(root / 'start.png')
        Image.new('RGB', (64, 32), 'red').save(root / 'private-ref.png')
        self.board = json.dumps({'duration': 1, 'start_image': 'start.png',
                                 'timeline': [{'seconds': 0, 'reference_image': 'private-ref.png'}]}).encode()
        (root / 'private-board.json').write_bytes(self.board)
        self.starter = (root / 'start.png').read_bytes()
        self.reference = (root / 'private-ref.png').read_bytes()
        self.manifest = dict(version=1, storyboard='private-board.json', starter='start.png',
                             references=['private-ref.png'],
                             sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                                     for p in root.iterdir()})
        (root / 'manifest.json').write_bytes(json.dumps(self.manifest).encode())
        self.storage = private_inputs.PrivateStorage()
        self.digest = private_inputs.upload_bundle(root, self.storage)
        self.prefix = 'snapshots/' + self.digest + '/'
        self.objects = self.storage.inputs._objects
        files = {name: 'a' * 64 for name in registry.V2_FILES}
        files.update(registry.BASELINE['files'])
        files.update(registry.staging.REDUX_ASSETS)
        self.release = dict(registry.BASELINE, files=files, context=registry.digest(files),
                            version=2, capabilities=['private_jobs'], redux=job.REDUX)
        self.state = registry.promote(registry.initial(), self.release)
        self.worker = MagicMock(return_value='accepted')

    def dispatch(self, selector='default'):
        return client.run_private(self.storage, self.digest, self.state, RUN, selector,
                                  self.output, self.worker)

    def reject(self, selector='default'):
        import contextlib
        import io
        import traceback

        log = io.StringIO()
        with contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
            with self.assertRaisesRegex(ValueError, '^Private render preflight failed$') as error:
                self.dispatch(selector)
        public = log.getvalue() + ''.join(traceback.format_exception(error.exception))
        for private in ('private-ref.png', 'private-board.json', 'synthetic-private-folder',
                        'sensitive-storyboard-value', str(self.output.parent), self.digest):
            self.assertNotIn(private, public)
        self.worker.assert_not_called()
        self.assertNotIn(RUN, self.state['pins'])
        self.assertFalse(self.output.exists())

    def test_worker_gets_only_verified_snapshot_and_selected_pins(self):
        from dataclasses import asdict
        from tools import engine_registry as registry

        original = registry.bind_private

        def mutate_after_validation(*args, **kwargs):
            result = original(*args, **kwargs)
            self.objects.clear()
            return result

        with patch.object(registry, 'bind_private', side_effect=mutate_after_validation), \
                patch.object(self.storage.inputs, 'inventory', wraps=self.storage.inputs.inventory) as read:
            updated, result = self.dispatch()
        read.assert_called_once_with(self.prefix)
        self.worker.assert_called_once()
        inputs, config = self.worker.call_args.args
        self.assertEqual(result, 'accepted')
        self.assertEqual(inputs.manifest_sha256, self.digest)
        self.assertEqual(inputs.storyboard_bytes, self.board)
        self.assertEqual(inputs.starter_bytes, self.starter)
        self.assertEqual(inputs.references, {'private-ref.png': self.reference})
        self.assertEqual(inputs.output, self.output)
        self.assertEqual(config['release'], self.release)
        self.assertIsNone(config['resume'])
        pin = updated['pins'][RUN]
        self.assertEqual(config['pin'], pin)
        self.assertEqual(pin['release'], self.state['default'])
        self.assertEqual(pin['inventory'], self.release['inventory'])
        self.assertEqual(pin['redux_inventory'], self.release['redux']['inventory'])
        self.assertEqual(pin['private']['plan'], json.loads(json.dumps(asdict(inputs.plan))))
        self.assertEqual(pin['private']['manifest_sha256'], self.digest)
        self.assertNotIn('private-ref.png', json.dumps(updated))
        self.assertNotIn('private-board.json', json.dumps(config))

    def test_missing_changed_and_extra_objects_stop_before_worker(self):
        for name, value in [('manifest.json', None), ('manifest.json', b'{}'),
                            ('start.png', None), ('private-ref.png', b'damaged'),
                            ('private-board.json', b'sensitive-storyboard-value'),
                            ('extra.png', b'unlisted'), ('../escape', b'unlisted')]:
            with self.subTest(name=name), patch.dict(self.objects):
                key = self.prefix + name
                if value is None:
                    del self.objects[key]
                else:
                    self.objects[key] = value
                self.reject()

    def test_self_consistent_but_incompatible_storyboard_is_revalidated(self):
        board = json.loads(self.board)
        board['start_image'] = 'sensitive-storyboard-value'
        raw = json.dumps(board).encode()
        self.manifest['sha256']['private-board.json'] = hashlib.sha256(raw).hexdigest()
        manifest = json.dumps(self.manifest).encode()
        self.digest = hashlib.sha256(manifest).hexdigest()
        prefix = 'snapshots/' + self.digest + '/'
        for name, data in self.storage.inputs.inventory(self.prefix).items():
            self.objects[prefix + name] = data
        self.objects[prefix + 'manifest.json'] = manifest
        self.objects[prefix + 'private-board.json'] = raw
        self.reject()

    def prepare_resume(self, count=2, *, checkpoint_pin=None, starter=None, budget=None):
        from render_settings import RenderLimits
        from tools import engine_registry as registry

        self.limits = RenderLimits(max_generated_frames=17)
        self.state, _ = client.run_private(
            self.storage, self.digest, self.state, RUN, 'default', self.output,
            self.worker, limits=self.limits, budget=budget)
        self.original_inputs, self.original_config = self.worker.call_args.args
        self.worker.reset_mock()
        self.state = registry.promote(self.state, registry.BASELINE)
        self.assertNotEqual(self.state['default'], self.original_config['pin']['release'])
        self.save_resume_checkpoint(count, checkpoint_pin=checkpoint_pin, starter=starter)

    def save_resume_checkpoint(self, count=2, *, checkpoint_pin=None, starter=None):
        import io
        from checkpoint_store import Checkpoint
        from storyboard_resolution import fit_starter

        root = self.output.parent / 'saved'
        root.mkdir()
        checkpoint = Checkpoint(root)
        image = fit_starter(io.BytesIO(self.starter if starter is None else starter))
        identity = dict(source_sha256=hashlib.sha256(self.starter).hexdigest(), local=True,
                        resolution=None, effective_size=list(image.size))
        pin = self.original_config['pin'] if checkpoint_pin is None else checkpoint_pin
        checkpoint.initialize(pin, image, identity)
        for index in range(count):
            checkpoint.write_frame(index, image)
        self.saved = {path.relative_to(root).as_posix(): path.read_bytes()
                      for path in root.rglob('*') if path.is_file()}
        self.save_inventory(self.saved)

    def save_inventory(self, files, source=RUN):
        prefix = f'jobs/{source}/'
        records = {name: dict(size=len(data), sha256=hashlib.sha256(data).hexdigest())
                   for name, data in files.items()}
        raw = json.dumps(dict(version=1, job_id=source, files=records)).encode()
        objects = self.storage.outputs._objects
        for key in list(objects):
            if key.startswith(prefix):
                del objects[key]
        objects.update({prefix + name: data for name, data in files.items()})
        objects[prefix + 'inventory.json'] = raw
        self.checkpoint_sha = hashlib.sha256(raw).hexdigest()

    def resume(self, **changes):
        options = dict(storage=self.storage, digest=self.digest, state=self.state,
                       run_id='51235', selector='resume:' + RUN, output=self.output,
                       worker=self.worker, expected_root=RUN, checkpoint_sha256=self.checkpoint_sha)
        options.update(changes)
        return client.run_private(**options)

    def reject_resume(self, **changes):
        with self.assertRaisesRegex(ValueError, '^Private render preflight failed$'):
            self.resume(**changes)
        self.worker.assert_not_called()
        self.assertNotIn('51235', self.state['pins'])
        self.assertFalse(self.output.exists())

    def test_resume_uses_original_engine_inputs_limits_and_verified_prefix(self):
        from dataclasses import asdict

        self.prepare_resume()
        updated, result = self.resume()
        self.assertEqual(result, 'accepted')
        self.worker.assert_called_once()
        inputs, config = self.worker.call_args.args
        self.assertEqual(inputs, self.original_inputs)
        self.assertEqual(config['resume'], RUN)
        self.assertEqual(config['release'], self.release)
        self.assertEqual(config['pin'], self.original_config['pin'])
        self.assertEqual(config['pin']['root'], RUN)
        self.assertEqual(config['pin']['inventory'], self.release['inventory'])
        self.assertEqual(config['pin']['redux_inventory'], self.release['redux']['inventory'])
        self.assertEqual(config['pin']['private']['limits'], asdict(self.limits))
        self.assertEqual(updated['pins']['51235'], updated['pins'][RUN])
        self.assertNotIn('checkpoint', updated['pins']['51235'])
        self.storage.outputs._objects.clear()
        self.assertEqual(config['checkpoint'], dict(files=self.saved, completed_frames=2,
                                                   inventory_sha256=self.checkpoint_sha))

    def test_resume_rejects_wrong_root_missing_metadata_and_changed_settings(self):
        from render_settings import DEFAULT_LIMITS

        self.prepare_resume()
        for changes in (dict(expected_root=None), dict(expected_root='99999'),
                        dict(checkpoint_sha256=None), dict(checkpoint_sha256='0' * 64),
                        dict(selector='resume:99999'), dict(selector='retry:' + RUN),
                        dict(limits=DEFAULT_LIMITS), dict(digest='0' * 64)):
            with self.subTest(changes=changes):
                self.reject_resume(**changes)
        self.objects[self.prefix + 'private-ref.png'] = b'changed'
        self.reject_resume()

    def test_resume_rejects_changed_registry_pins_and_missing_release(self):
        self.prepare_resume()
        pin = self.state['pins'][RUN]
        for field in ('inventory', 'redux_inventory', 'release'):
            with self.subTest(field=field), patch.dict(pin, {field: 'f' * 64}):
                self.reject_resume()
        with patch.dict(self.state['releases'], {}, clear=True):
            self.reject_resume()

    def test_resume_rejects_missing_and_corrupt_checkpoint_even_with_fresh_inventory(self):
        self.prepare_resume()
        self.storage.outputs._objects.clear()
        self.reject_resume()
        for name in self.saved:
            with self.subTest(name=name):
                files = self.saved.copy()
                del files[name]
                self.save_inventory(files)
                self.reject_resume()
                self.save_inventory({**self.saved, name: b'corrupt'})
                self.reject_resume()
        self.save_inventory({**self.saved, 'frame_000003.png': self.saved['frame_000001.png']})
        self.reject_resume()
        self.save_inventory(self.saved)
        self.storage.outputs._objects[f'jobs/{RUN}/frame_000001.png'] = b'changed'
        self.reject_resume()

    def test_resume_rejects_self_consistent_checkpoint_from_another_root(self):
        self.prepare_resume(checkpoint_pin=dict(root='99999'))
        self.reject_resume()

    def test_resume_rejects_replaced_starter_with_valid_checkpoint_checksums(self):
        self.prepare_resume(starter=self.reference)
        self.reject_resume()

    def test_resume_rejects_empty_prefix(self):
        self.prepare_resume(count=0)
        self.reject_resume()

    def test_resume_rejects_frames_beyond_validated_plan(self):
        self.prepare_resume(count=5)
        self.reject_resume()

    def test_resume_accepts_single_frame_and_preserves_root_across_continuations(self):
        self.prepare_resume(count=1)
        self.state, _ = self.resume()
        self.worker.reset_mock()
        self.save_inventory(self.saved, source='51235')
        updated, _ = self.resume(run_id='51236', selector='resume:51235')
        self.worker.assert_called_once()
        _, config = self.worker.call_args.args
        self.assertEqual(config['resume'], '51235')
        self.assertEqual(config['checkpoint']['completed_frames'], 1)
        self.assertEqual(updated['pins']['51236'], self.state['pins'][RUN])

    def simulated_worker(self, startup=1, render=2, *, interrupted=False):
        def simulate(inputs, config):
            self.assertEqual(inputs.starter_bytes, self.starter)
            self.assertEqual(inputs.storyboard_bytes, self.board)
            if config['resume']:
                self.assertEqual(config['checkpoint']['files'], self.saved)
            yield 'startup', startup
            self.events.append(('ready', config['render_timeout']))
            yield 'render', render
            self.events.append(('rendered', render))
            if interrupted:
                return dict(status='interrupted', private_path=str(self.output), logs=self.board)
            return 'accepted'
        self.events = []
        self.worker.side_effect = simulate

    def private_context(self):
        from tools.engine_release import PrivateDispatch
        from render_settings import RenderBudget
        self.simulated_worker(interrupted=True)
        self.opaque = 'b' * 32
        self.budget = RenderBudget(6, 10, 12, 100, 3)
        return PrivateDispatch(self.storage, self.state, {self.opaque: self.digest},
                               {}, self.output, self.worker)

    def workflow_step(self, context, operation, *, run=RUN, selector='default',
                      actor='bmantoni', approved='true'):
        import io
        import traceback
        from contextlib import redirect_stderr, redirect_stdout
        from dataclasses import asdict
        from tools import engine_release as cli

        parent = self.output.parent
        event = parent / 'event.json'
        summary = parent / 'summary.txt'
        outputs = parent / 'outputs.txt'
        summary.touch()
        outputs.touch()
        inputs = dict(reviewed_sha=HEAD, approve_private_render=approved,
                      bounds_confirmed='true', target=f'private:{self.opaque}:{selector}',
                      private_budget=json.dumps(asdict(self.budget)))
        event.write_text(json.dumps({'inputs': inputs}), encoding='utf-8')
        env = dict(GITHUB_ACTOR=actor, GITHUB_TRIGGERING_ACTOR='bmantoni',
                   GITHUB_REPOSITORY=cli.build.REPOSITORY, GITHUB_EVENT_NAME='workflow_dispatch',
                   GITHUB_RUN_ATTEMPT='1', GITHUB_REF='refs/heads/main', GITHUB_SHA=HEAD,
                   GITHUB_RUN_ID=run, GITHUB_EVENT_PATH=str(event), RUNNER_TEMP=str(parent),
                   GITHUB_STEP_SUMMARY=str(summary), GITHUB_OUTPUT=str(outputs),
                   MODAL_ENVIRONMENT=job.ENVIRONMENT)
        logs = io.StringIO()
        receipt = None
        try:
            with (redirect_stdout(logs), redirect_stderr(logs),
                  patch.dict(env, MODAL_TOKEN_ID=MagicMock(), MODAL_TOKEN_SECRET=MagicMock()),
                  patch.object(subprocess, 'check_output', return_value=HEAD) as git,
                  patch.object(cli.client, 'run') as packaged):
                try:
                    receipt = cli.main(operation, env, private_context=context)
                except Exception:
                    traceback.print_exc(file=logs)
                    raise
                finally:
                    git.assert_called_once_with(['git', 'rev-parse', 'HEAD'], cwd=cli.ROOT, text=True)
                    packaged.assert_not_called()
        finally:
            public = '\n'.join((logs.getvalue(), summary.read_text(encoding='utf-8'),
                                outputs.read_text(encoding='utf-8'), json.dumps(receipt)))
            for marker in (self.opaque, self.digest, self.prefix, str(parent),
                           'synthetic-private-folder', 'private-board.json', 'private-ref.png',
                           'start.png', 'synthetic-provider-detail', 'finished.mp4'):
                self.assertNotIn(marker, public)
        return receipt

    def test_workflow_denial_never_reaches_worker(self):
        context = self.private_context()
        for denied in (dict(actor='unauthorized'), dict(approved='false')):
            with self.subTest(denied=denied), self.assertRaisesRegex(ValueError, 'Unapproved'):
                self.workflow_step(context, 'bind', **denied)
        self.assertNotIn(RUN, context.pending)
        self.assertIsNone(self.workflow_step(context, 'bind'))
        for denied in (dict(actor='unauthorized'), dict(approved='false')):
            with self.subTest(denied=denied), self.assertRaisesRegex(ValueError, 'Unapproved'):
                self.workflow_step(context, 'render', **denied)
        self.worker.assert_not_called()
        self.assertNotIn(RUN, context.state['pins'])

    def test_workflow_provider_failure_is_sanitized_without_retry(self):
        context = self.private_context()

        def fail(inputs, config):
            yield 'startup', 1
            raise RuntimeError(f'synthetic-provider-detail {self.output} {self.digest}')

        self.worker.side_effect = fail
        self.assertIsNone(self.workflow_step(context, 'bind'))
        self.worker.assert_not_called()
        with self.assertRaisesRegex(RuntimeError, '^Private render worker failed$') as caught:
            self.workflow_step(context, 'render')
        self.assertIsNone(caught.exception.__context__)
        self.worker.assert_called_once()
        self.assertTrue(self.storage.outputs._private_allowances[RUN].closed)
        with self.assertRaises(ValueError):
            self.workflow_step(context, 'render')
        self.worker.assert_called_once()

    def test_workflow_interruption_and_verified_resume(self):
        from tools import engine_registry as registry

        context = self.private_context()
        self.assertIsNone(self.workflow_step(context, 'bind'))
        self.worker.assert_not_called()
        interrupted = self.workflow_step(context, 'render')
        self.assertEqual(interrupted['status'], 'interrupted')
        self.assertEqual(interrupted['cumulative']['total_seconds'], 4)
        self.worker.assert_called_once()
        self.original_inputs, self.original_config = self.worker.call_args.args
        self.save_resume_checkpoint()
        context.checkpoints[self.opaque, RUN] = RUN, self.checkpoint_sha
        context.state = registry.promote(context.state, registry.BASELINE)
        self.assertNotEqual(context.state['default'], self.original_config['pin']['release'])
        continuation = dict(run='51235', selector='resume:' + RUN)
        self.assertIsNone(self.workflow_step(context, 'bind', **continuation))
        self.worker.assert_called_once()

        def finish(inputs, config):
            yield 'startup', 1
            yield 'render', 2
            path = config['finished_video']
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b'synthetic-provider-detail')
            return dict(status='completed', completed_frames=inputs.plan.generated_frames,
                        logs=self.board, path=str(path), video={'verified': False})

        self.worker.side_effect = finish
        frames = self.original_inputs.plan.output_frames
        evidence = dict(verified=True, decoded_frames=frames, private='synthetic-provider-detail')
        with patch('tools.verify_proof_video.verify_video', return_value=evidence) as verify:
            receipt = self.workflow_step(context, 'render', **continuation)
        self.assertEqual(self.worker.call_count, 2)
        inputs, config = self.worker.call_args.args
        self.assertEqual(inputs.storyboard_bytes, self.board)
        self.assertEqual(inputs.starter_bytes, self.starter)
        self.assertEqual(config['checkpoint']['files'], self.saved)
        self.assertEqual(config['checkpoint']['completed_frames'], 2)
        self.assertEqual(config['pin'], self.original_config['pin'])
        self.assertEqual(config['release'], self.release)
        self.assertEqual(config['resources']['timeout'], 8)
        verify.assert_called_once_with(config['finished_video'], inputs.plan)
        self.assertEqual(config['finished_video'].read_bytes(), b'synthetic-provider-detail')
        self.assertEqual(set(receipt), {'status', 'attempt', 'cumulative', 'video'})
        self.assertEqual(receipt['status'], 'completed')
        self.assertEqual(receipt['video'], dict(verified=True, decoded_frames=frames))
        self.assertEqual(receipt['cumulative']['total_seconds'], 8)
        self.assertEqual(context.state['private_usage'][RUN]['remaining_seconds'], 4)
        self.assertTrue(self.storage.outputs._private_allowances[RUN].closed)

    def test_dispatch_default_stays_pinned_between_bind_and_render(self):
        from tools import engine_registry as registry
        context = self.private_context()
        request = self.opaque, 'default', self.budget
        original = self.state['default']
        self.assertIsNone(context.dispatch('bind', HEAD, RUN, request))
        self.worker.assert_not_called()
        self.assertNotIn(RUN, context.state['pins'])
        context.state = registry.promote(context.state, registry.BASELINE)
        self.assertNotEqual(context.state['default'], original)
        result = context.dispatch('render', HEAD, RUN, request)
        self.assertEqual(result['status'], 'interrupted')
        self.assertEqual(set(result), {'status', 'attempt', 'cumulative'})
        self.assertEqual(result['cumulative']['total_seconds'], 4)
        self.assertEqual(context.state['private_usage'][RUN]['remaining_seconds'], 8)
        self.assertNotIn(str(self.output), json.dumps(result))
        self.assertFalse(self.storage.outputs._private_allowances[RUN].closed)
        self.assertEqual(context.state['pins'][RUN]['release'], original)
        self.assertEqual(self.worker.call_args.args[1]['release'], self.release)
        with self.assertRaises(ValueError):
            context.dispatch('render', HEAD, RUN, request)
        self.worker.assert_called_once()

    def test_dispatch_explicit_release_with_different_default(self):
        from tools import engine_registry as registry
        context = self.private_context()
        request = self.opaque, self.state['default'], self.budget
        context.state = registry.promote(context.state, registry.BASELINE)
        context.dispatch('bind', HEAD, RUN, request)
        context.dispatch('render', HEAD, RUN, request)
        self.assertEqual(context.state['pins'][RUN]['release'], request[1])
        self.worker.assert_called_once()

    def test_dispatch_resume_requires_independent_matching_records(self):
        from dataclasses import replace
        context = self.private_context()
        self.prepare_resume(budget=self.budget)
        context.state = self.state
        request = self.opaque, 'resume:' + RUN, self.budget
        key = self.opaque, RUN
        for record in (None, ('51230', self.checkpoint_sha), (RUN, '0' * 64)):
            if record is not None:
                context.checkpoints[key] = record
            with self.subTest(record=record), self.assertRaises(ValueError):
                context.dispatch('bind', HEAD, '51235', request)
        context.checkpoints[key] = RUN, self.checkpoint_sha
        with self.assertRaises(ValueError):
            context.dispatch('bind', HEAD, '51235',
                             (*request[:2], replace(self.budget, total_seconds=13)))
        context.dispatch('bind', HEAD, '51235', request)
        context.checkpoints[key] = RUN, '0' * 64
        with self.assertRaises(ValueError):
            context.dispatch('render', HEAD, '51235', request)
        self.worker.assert_not_called()
        context.checkpoints[key] = RUN, self.checkpoint_sha
        receipt = context.dispatch('render', HEAD, '51235', request)
        self.assertEqual(receipt['status'], 'interrupted')
        self.assertEqual(receipt['cumulative']['total_seconds'], 8)
        self.assertEqual(context.state['private_usage'][RUN]['remaining_seconds'], 4)
        self.assertEqual(context.state['private_usage'][RUN]['cost_micros'], 24)
        self.worker.assert_called_once()
        config = self.worker.call_args.args[1]
        self.assertEqual(config['checkpoint']['completed_frames'], 2)
        self.assertEqual(config['pin'], self.original_config['pin'])
        self.assertNotEqual(config['pin']['release'], context.state['default'])
        self.assertEqual(config['resources']['timeout'], 8)

    def test_dispatch_requires_explicit_budget_even_for_direct_calls(self):
        context = self.private_context()
        for budget in (None, {}, 12):
            with self.subTest(budget=budget), self.assertRaises(ValueError):
                context.dispatch('bind', HEAD, RUN, (self.opaque, 'default', budget))
        with self.assertRaises(ValueError):
            client.run_private(self.storage, self.digest, self.state, RUN, 'default',
                               self.output, self.worker, dispatch=True)
        self.assertFalse(context.pending)
        self.worker.assert_not_called()

    def test_dispatch_verified_completion_is_terminal_and_sanitized(self):
        context = self.private_context()
        request = self.opaque, 'default', self.budget

        def finish(inputs, config):
            yield 'startup', 1
            yield 'render', 2
            path = config['finished_video']
            self.assertEqual(path, self.output / RUN / 'finished.mp4')
            path.parent.mkdir(parents=True)
            path.write_bytes(b'synthetic simulated video')
            return dict(status='completed', completed_frames=inputs.plan.generated_frames,
                        path=str(path), logs=self.board, video={'verified': False})

        def evidence(path, plan):
            self.assertEqual(path.read_bytes(), b'synthetic simulated video')
            return dict(verified=True, decoded_frames=plan.output_frames, path=str(path))

        self.worker.side_effect = finish
        context.dispatch('bind', HEAD, RUN, request)
        with patch('tools.verify_proof_video.verify_video', side_effect=evidence) as verify:
            receipt = context.dispatch('render', HEAD, RUN, request)
        inputs, config = self.worker.call_args.args
        verify.assert_called_once_with(config['finished_video'], inputs.plan)
        self.assertEqual(set(receipt), {'status', 'attempt', 'cumulative', 'video'})
        self.assertEqual(receipt['status'], 'completed')
        self.assertEqual(receipt['video'], dict(verified=True, decoded_frames=inputs.plan.output_frames))
        self.assertNotIn(str(self.output), json.dumps(receipt))
        self.assertTrue(self.storage.outputs._private_allowances[RUN].closed)
        self.assertEqual(context.state['private_usage'][RUN]['total_seconds'], 4)
        self.worker.assert_called_once()

    def test_dispatch_missing_video_cannot_succeed_on_worker_acceptance(self):
        context = self.private_context()
        self.simulated_worker()
        request = self.opaque, 'default', self.budget
        context.dispatch('bind', HEAD, RUN, request)
        with self.assertRaisesRegex(ValueError, '^Invalid private render attempt$'):
            context.dispatch('render', HEAD, RUN, request)
        with self.assertRaises(ValueError):
            context.dispatch('render', HEAD, RUN, request)
        self.worker.assert_called_once()
        ledger = self.storage.outputs._private_allowances[RUN]
        self.assertTrue(ledger.closed)
        self.assertEqual(ledger.remaining, 8)

    def test_dispatch_invalid_video_closes_allowance_without_retry(self):
        context = self.private_context()
        request = self.opaque, 'default', self.budget

        def corrupt(inputs, config):
            yield 'startup', 1
            yield 'render', 2
            path = config['finished_video']
            path.parent.mkdir(parents=True)
            path.write_bytes(b'not a video')
            return dict(status='completed', video={'verified': True})

        self.worker.side_effect = corrupt
        context.dispatch('bind', HEAD, RUN, request)
        with self.assertRaisesRegex(ValueError, '^Invalid private render attempt$'):
            context.dispatch('render', HEAD, RUN, request)
        self.worker.assert_called_once()
        self.assertTrue(self.storage.outputs._private_allowances[RUN].closed)
        self.assertNotIn(RUN, context.state['pins'])

    def test_dispatch_rejects_lost_ledger_before_resumed_worker(self):
        context = self.private_context()
        self.prepare_resume(budget=self.budget)
        context.state = self.state
        context.checkpoints[self.opaque, RUN] = RUN, self.checkpoint_sha
        request = self.opaque, 'resume:' + RUN, self.budget
        context.dispatch('bind', HEAD, '51235', request)
        self.storage.outputs._private_allowances.clear()
        with self.assertRaises(ValueError):
            context.dispatch('render', HEAD, '51235', request)
        self.worker.assert_not_called()

    def test_dispatch_exhaustion_closes_attempt_without_retry(self):
        context = self.private_context()
        self.simulated_worker(startup=1, render=11, interrupted=True)
        request = self.opaque, 'default', self.budget
        context.dispatch('bind', HEAD, RUN, request)
        with self.assertRaises(client.PrivateLimitExceeded):
            context.dispatch('render', HEAD, RUN, request)
        ledger = self.storage.outputs._private_allowances[RUN]
        self.assertEqual(ledger.remaining, 0)
        self.assertTrue(ledger.closed)
        self.assertEqual(self.events, [('ready', 10)])
        self.worker.assert_called_once()

    def test_dispatch_rejects_unknown_changed_or_corrupt_selection_before_worker(self):
        context = self.private_context()
        request = self.opaque, 'default', self.budget
        with self.assertRaises(ValueError):
            context.dispatch('bind', HEAD, RUN, ('c' * 32, *request[1:]))
        with self.assertRaises(ValueError):
            context.dispatch('render', HEAD, RUN, request)
        context.dispatch('bind', HEAD, RUN, request)
        with self.assertRaises(ValueError):
            context.dispatch('render', 'c' * 40, RUN, request)
        context.snapshots[self.opaque] = 'd' * 64
        with self.assertRaises(ValueError):
            context.dispatch('render', HEAD, RUN, request)
        context.snapshots[self.opaque] = self.digest
        self.objects[self.prefix + 'private-ref.png'] = b'changed'
        with self.assertRaises(ValueError):
            context.dispatch('render', HEAD, RUN, request)
        self.worker.assert_not_called()
        self.assertNotIn(RUN, context.state['pins'])

    def test_pinned_allowance_spans_fresh_and_two_verified_resumes(self):
        from dataclasses import replace
        from render_settings import RenderBudget
        budget = RenderBudget(6, 10, 12, 100, 3)
        self.simulated_worker()
        self.prepare_resume(count=1, budget=budget)
        self.assertEqual(self.original_config['resources']['timeout'], 12)
        self.assertEqual(self.state['private_usage'][RUN]['cost_micros'], 12)
        self.reject_resume(budget=replace(budget, total_seconds=13))
        stale = self.state
        self.state, result = self.resume()
        self.assertEqual(result, 'accepted')
        self.assertEqual(self.worker.call_args.args[1]['resources']['timeout'], 8)
        self.worker.reset_mock()
        with self.assertRaises(ValueError):
            self.resume(state=stale, run_id='51237')
        self.worker.assert_not_called()
        self.save_inventory(self.saved, source='51235')
        self.state, _ = self.resume(run_id='51236', selector='resume:51235')
        self.assertEqual(self.worker.call_args.args[1]['resources']['timeout'], 4)
        self.assertEqual(self.events[-2:], [('ready', 2), ('rendered', 2)])
        self.assertEqual(self.state['private_usage'][RUN], dict(
            used_seconds=dict(startup=3, render=6, checkpoint=3), total_seconds=12,
            cost_micros=36, remaining_seconds=0))
        self.save_inventory(self.saved, source='51236')
        self.worker.reset_mock()
        with self.assertRaises(client.PrivateLimitExceeded):
            self.resume(run_id='51237', selector='resume:51236')
        self.worker.assert_not_called()

    def test_performance_counts_only_new_frames_and_separates_costs(self):
        from render_settings import RenderBudget

        def simulate(inputs, config):
            resumed = config['resume'] is not None
            yield 'startup', 2 if resumed else 1
            yield 'render', 2
            yield 'render', 3
            return dict(completed_frames=3 if resumed else 1,
                        generation_seconds=3.5 if resumed else 2,
                        peak_gpu_memory_bytes=400 if resumed else 500,
                        billed_cost_micros=11 if resumed else 7,
                        output='private-board.json', logs=self.board, path=str(self.output))

        self.worker.side_effect = simulate
        self.prepare_resume(count=1, budget=RenderBudget(10, 20, 40, 200, 3))
        first = self.state['private_performance'][RUN]
        self.assertEqual(first['attempt'], first['cumulative'])
        self.assertEqual(first['attempt']['seconds_per_generated_frame'], 2)
        state, public = self.resume()
        self.assertEqual(public, state['private_performance'][RUN])
        self.assertEqual(public, dict(
            attempt=dict(source='simulated', startup_seconds=2, generation_seconds=3.5,
                         total_seconds=8, generated_frames=2, seconds_per_generated_frame=1.75,
                         peak_gpu_memory_bytes=400, billed_cost_micros=11, estimated_cost_micros=24),
            cumulative=dict(source='simulated', startup_seconds=3, generation_seconds=5.5,
                            total_seconds=15, generated_frames=3,
                            seconds_per_generated_frame=5.5 / 3, peak_gpu_memory_bytes=500,
                            billed_cost_micros=18, estimated_cost_micros=45)))
        self.assertNotIn('private', json.dumps(public, allow_nan=False))
        self.assertEqual(public['cumulative']['total_seconds'], state['private_usage'][RUN]['total_seconds'])

    def test_performance_zero_new_frames_and_partial_measurements(self):
        from render_settings import RenderBudget

        def simulate(inputs, config):
            yield 'startup', 1
            yield 'render', 2
            if config['resume']:
                return dict(completed_frames=1, generation_seconds=0,
                            billed_cost_micros=0, peak_gpu_memory_bytes=100)
            return dict(completed_frames=1)

        self.worker.side_effect = simulate
        self.prepare_resume(count=1, budget=RenderBudget(10, 20, 40, 200, 3))
        first = self.state['private_performance'][RUN]['attempt']
        self.assertEqual(first['generation_seconds'], 2)
        self.assertIsNone(first['billed_cost_micros'])
        self.assertIsNone(first['peak_gpu_memory_bytes'])
        _, public = self.resume()
        self.assertEqual(public['attempt']['generated_frames'], 0)
        self.assertIsNone(public['attempt']['seconds_per_generated_frame'])
        self.assertEqual(public['attempt']['billed_cost_micros'], 0)
        self.assertEqual(public['cumulative']['seconds_per_generated_frame'], 2)
        self.assertEqual(public['cumulative']['estimated_cost_micros'], 24)
        self.assertIsNone(public['cumulative']['billed_cost_micros'])
        self.assertIsNone(public['cumulative']['peak_gpu_memory_bytes'])

    def test_bounded_finished_video_uses_bound_plan_and_public_evidence(self):
        from render_settings import RenderBudget

        self.simulated_worker()
        path = self.output / 'sensitive-finished.mp4'
        evidence = {'verified': True, 'decoded_frames': 4}
        with patch('tools.verify_proof_video.verify_video', return_value=evidence) as verify:
            updated, public = client.run_private(
                self.storage, self.digest, self.state, RUN, 'default', self.output,
                self.worker, budget=RenderBudget(5, 5, 12, 50, 1), finished_video=path)
        inputs = self.worker.call_args.args[0]
        verify.assert_called_once_with(path, inputs.plan)
        self.assertEqual(public['video'], evidence)
        self.assertEqual(updated['private_performance'][RUN]['video'], evidence)
        self.assertNotIn(str(path), repr(public))

    def test_failed_finished_video_closes_attempt_without_retry(self):
        from render_settings import RenderBudget

        self.simulated_worker()
        path = self.output / 'sensitive-missing.mp4'
        with self.assertRaisesRegex(ValueError, '^Invalid private render attempt$') as error:
            client.run_private(self.storage, self.digest, self.state, RUN, 'default',
                               self.output, self.worker, budget=RenderBudget(5, 5, 12, 50, 1),
                               finished_video=path)
        self.assertIsNone(error.exception.__context__)
        self.worker.assert_called_once()
        self.assertTrue(self.storage.outputs._private_allowances[RUN].closed)
        self.assertFalse(path.exists())

    def test_public_report_drops_arbitrary_worker_result(self):
        from render_settings import RenderBudget

        def simulate(inputs, config):
            yield 'startup', 1
            yield 'render', 1
            return 'private-board.json'

        self.worker.side_effect = simulate
        _, public = client.run_private(self.storage, self.digest, self.state, RUN, 'default',
                                       self.output, self.worker, budget=RenderBudget(5, 5, 12, 50, 1))
        self.assertNotIn('private-board', json.dumps(public))
        self.assertIsNone(public['attempt']['generated_frames'])
        self.assertIsNone(public['attempt']['seconds_per_generated_frame'])

    def test_invalid_performance_measurements_are_rejected(self):
        for bad in (dict(completed_frames=0), dict(completed_frames=4),
                    dict(completed_frames=True), dict(generation_seconds=float('nan')),
                    dict(generation_seconds=3), dict(peak_gpu_memory_bytes=-1),
                    dict(billed_cost_micros='private-board.json')):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                client._performance(None, bad, 1, 3, 1, 2, None)

    def test_compute_ceiling_truncates_resume_before_frame_completion(self):
        from render_settings import RenderBudget
        self.simulated_worker()
        self.prepare_resume(count=1, budget=RenderBudget(20, 20, 100, 23, 3))
        self.events.clear()
        with self.assertRaises(client.PrivateLimitExceeded):
            self.resume()
        self.worker.assert_called_once()
        self.assertEqual(self.events, [('ready', 1)])
        ledger = self.storage.outputs._private_allowances[RUN]
        self.assertEqual(ledger.snapshot()['cost_micros'], 21)
        self.assertEqual(ledger.remaining, 0)
        with self.assertRaises(ValueError):
            self.resume(run_id='51236')
        self.worker.assert_called_once()

    def test_startup_ceiling_stops_before_generation(self):
        from render_settings import RenderBudget
        self.simulated_worker(startup=3)
        with self.assertRaises(client.PrivateLimitExceeded):
            self.prepare_resume(budget=RenderBudget(2, 20, 100, 100, 1))
        self.worker.assert_called_once()
        self.assertEqual(self.events, [])
        self.assertEqual(self.storage.outputs._private_allowances[RUN].used,
                         dict(startup=2, render=0, checkpoint=1))

    def test_render_ceiling_is_cumulative(self):
        from render_settings import RenderBudget
        self.simulated_worker()
        self.prepare_resume(budget=RenderBudget(20, 3, 100, 100, 1))
        self.events.clear()
        with self.assertRaises(client.PrivateLimitExceeded):
            self.resume()
        self.worker.assert_called_once()
        self.assertEqual(self.events, [('ready', 1)])
        self.assertEqual(self.storage.outputs._private_allowances[RUN].used['render'], 3)

    def test_failed_worker_cannot_replay_the_same_allowance(self):
        from render_settings import RenderBudget
        self.simulated_worker()
        self.prepare_resume(budget=RenderBudget(20, 20, 100, 100, 1))
        def fail(inputs, config):
            yield 'startup', 2
            yield 'render', 1
            raise RuntimeError('private-board.json')
        self.worker.side_effect = fail
        with self.assertRaises(RuntimeError) as failure:
            self.resume()
        self.assertEqual(str(failure.exception), 'Private render worker failed')
        self.assertIsNone(failure.exception.__context__)
        with self.assertRaises(ValueError):
            self.resume(run_id='51236')
        self.worker.assert_called_once()
        self.assertEqual(self.storage.outputs._private_allowances[RUN].snapshot()['total_seconds'], 8)

    def test_invalid_budget_and_worker_intervals_fail_closed(self):
        from render_settings import RenderBudget
        for value in (0, -1, True, 1.5):
            with self.assertRaises(ValueError):
                RenderBudget(2, 3, 10, 100, value)
        with self.assertRaises(ValueError):
            RenderBudget(2, 3, 10, 1, 2)
        self.worker.side_effect = lambda inputs, config: iter([('startup', -1)])
        with self.assertRaises(ValueError):
            self.prepare_resume(budget=RenderBudget(2, 3, 10, 100, 1))
        self.worker.assert_called_once()

    def test_preview_timeout_leaves_checkpoint_reserve(self):
        with patch.object(job, 'SELECTION', None), patch.object(job, 'storyboard', return_value='board'), \
                patch.object(job, 'pausing', return_value=False), \
                patch.object(job.time, 'monotonic', return_value=95), \
                patch.object(job.subprocess, 'run', side_effect=subprocess.TimeoutExpired('render', 3)) as run:
            with self.assertRaises(job.Failure) as error:
                job.render_preview(render_seconds=50, sandbox_deadline=100, reserve=2)
        self.assertEqual(error.exception.args, (49,))
        run.assert_called_once()
        self.assertEqual(run.call_args.kwargs['timeout'], 3)
        self.assertIn('chain_flux.py', run.call_args.args[0])
        self.assertEqual(job.phase_timeout('startup'), job.STARTUP)
        self.assertEqual(job.phase_timeout('render'), job.RENDER)
        self.assertEqual(client.resources(rehearsal=False)['timeout'], job.STARTUP + job.RENDER)

    def test_incompatible_or_changed_release_stops_before_worker(self):
        from tools import engine_registry as registry

        self.reject(registry.digest(registry.BASELINE))
        self.release['image'] = 'im-changed'
        self.reject()


class PrivateRender(unittest.TestCase):
    def setUp(self):
        self.sdk = MagicMock()
        self.models = MagicMock()
        self.models.read_file.return_value = [RECEIPT]
        self.outputs = MagicMock()
        self.outputs.read_file.return_value = [job.evidence(RUN, HEAD)]
        self.sdk.Volume.from_name.side_effect = [self.models, self.outputs]
        self.box = self.sdk.Sandbox.create.return_value
        self.box.returncode = 0

    def test_plan_offline(self):
        with patch.dict(sys.modules, modal=None), patch.object(sys, "argv", ["script", "plan"]), patch("builtins.print"):
            client.main({})
        plan = client.plan()
        self.assertTrue(plan["gpu_dispatch_enabled"])
        self.assertEqual(plan["gpu_proof"]["gpu"], "L40S")
        self.assertEqual(plan["gpu_proof"]["timeout"], 900)
        self.assertEqual(plan["rehearsal"]["timeout"], 360)
        self.assertEqual(plan["server"], "127.0.0.1:8188")
        with patch.object(sys, "argv", ["script", "unknown"]), self.assertRaises(ValueError):
            client.main({})

    def test_owner_gate(self):
        env = dict(GITHUB_REPOSITORY="bmantoni/thematic-evolution-ai-video-generator",
                   GITHUB_EVENT_NAME="workflow_dispatch", GITHUB_REF="refs/heads/main",
                   GITHUB_ACTOR="bmantoni", GITHUB_TRIGGERING_ACTOR="bmantoni",
                   GITHUB_RUN_ATTEMPT="1", GITHUB_SHA=HEAD, MODAL_ENVIRONMENT="visualizer-dev",
                   MODAL_TOKEN_ID="id", MODAL_TOKEN_SECRET="secret", GITHUB_RUN_ID=RUN)
        inputs = dict(reviewed_sha=HEAD, bounds_confirmed="true", approve_rehearsal="true")
        client.authorize(env, inputs, HEAD)
        for fields in (env, inputs):
            for key in fields:
                with patch.dict(fields, {key: ""}), self.assertRaises(ValueError):
                    client.authorize(env, inputs, HEAD)
        with self.assertRaises(ValueError):
            client.authorize(env, dict(inputs, gpu="L40S"), HEAD)
        for invalid in ("../job", "0", "1/2", "1\n"):
            with self.assertRaises(ValueError):
                job.job_id(invalid)

    def test_only_private_cpu_job(self):
        client.run(self.sdk, RUN, HEAD)
        self.sdk.Image.from_id.assert_called_once_with("im-EouecHAZtLWCcWvbNoapQX")
        self.assertNotEqual(job.OUTPUTS, job.MODELS)
        self.models.with_mount_options.assert_called_once_with(read_only=True)
        self.sdk.Sandbox.create.assert_called_once()
        launch = self.sdk.Sandbox.create.call_args
        args = launch.kwargs
        self.assertEqual(set(args), {"app", "image", "name", "volumes", "block_network",
                                     "gpu", "cpu", "memory", "timeout"})
        self.assertIsNone(args["gpu"])
        self.assertTrue(args["block_network"])
        self.assertEqual(args["volumes"], {"/work/models": self.models.with_mount_options.return_value,
                                           "/results": self.outputs})
        self.assertEqual(launch.args[-2:], (RUN, HEAD))
        self.sdk.Secret.from_name.assert_not_called()
        self.outputs.read_file.assert_called_once_with("issue-39-51234/rehearsal.json")

    def test_bad_receipt_never_starts_worker(self):
        self.models.read_file.return_value = [RECEIPT, b"extra"]
        with self.assertRaises(ValueError):
            client.run(self.sdk, RUN, HEAD)
        self.sdk.Sandbox.create.assert_not_called()
        self.assertEqual(self.sdk.Volume.from_name.call_count, 1)

    def test_stop_without_retry(self):
        self.box.returncode = None
        self.box.wait.side_effect = TimeoutError
        with self.assertRaises(TimeoutError):
            client.run(self.sdk, RUN, HEAD)
        self.box.terminate.assert_called_once_with(wait=True)
        self.sdk.Sandbox.create.assert_called_once()
        self.outputs.read_file.assert_not_called()

    def test_receipt_must_match_this_run(self):
        self.outputs.read_file.return_value = [job.evidence("123", HEAD)]
        with self.assertRaises(ValueError):
            client.run(self.sdk, RUN, HEAD)

    def test_gpu_requires_its_own_approval(self):
        env = dict(GITHUB_REPOSITORY="bmantoni/thematic-evolution-ai-video-generator",
                   GITHUB_EVENT_NAME="workflow_dispatch", GITHUB_REF="refs/heads/main",
                   GITHUB_ACTOR="bmantoni", GITHUB_TRIGGERING_ACTOR="bmantoni",
                   GITHUB_RUN_ATTEMPT="1", GITHUB_SHA=HEAD, MODAL_ENVIRONMENT="visualizer-dev",
                   MODAL_TOKEN_ID="id", MODAL_TOKEN_SECRET="secret", GITHUB_RUN_ID=RUN)
        gpu = dict(reviewed_sha=HEAD, bounds_confirmed="true", approve_gpu="true")
        client.authorize(env, gpu, HEAD, gpu=True)
        with self.assertRaises(ValueError):
            client.authorize(env, gpu, HEAD)
        for fields in (env, gpu):
            for key in fields:
                with patch.dict(fields, {key: ""}), self.assertRaises(ValueError):
                    client.authorize(env, gpu, HEAD, gpu=True)
        with self.assertRaises(ValueError):
            client.authorize(env, dict(reviewed_sha=HEAD, bounds_confirmed="true",
                                       approve_rehearsal="true"), HEAD, gpu=True)
        workflow = (client.ROOT / ".github/workflows/render-engine.yml").read_text()
        for guard in ("github.run_attempt == 1", "inputs.approve_render && inputs.bounds_confirmed",
                      "github.sha == inputs.reviewed_sha", "group: visualizer-modal",
                      "environment: modal-dev", "tools/engine_release.py render",
                      "tools/verify_proof_video.py"):
            self.assertIn(guard, workflow)
        self.assertEqual(workflow.count("default: false"), 2)

    def test_one_gpu_and_bound_results(self):
        video = b"video"
        with patch.dict(job.INPUTS, {job.BOARD: hashlib.sha256(b"board").hexdigest()}):
            self.outputs.read_file.side_effect = [[b"board"], [video], [job.manifest(RUN, HEAD, video)]]
            self.assertEqual(client.run(self.sdk, RUN, HEAD, gpu=True), video)
            for wrong in (job.manifest("123", HEAD, video), job.manifest(RUN, HEAD, b"changed")):
                self.outputs.read_file.side_effect = [[b"board"], [video], [wrong]]
                with self.assertRaises(ValueError):
                    client.retrieve(self.outputs, RUN, HEAD)
            self.outputs.read_file.side_effect = [[b"board"], [b"vi", b"deo"]]
            with patch.object(job, "MAX_VIDEO", 4), self.assertRaises(ValueError):
                client.retrieve(self.outputs, RUN, HEAD)
        self.sdk.Sandbox.create.assert_called_once()
        call = self.sdk.Sandbox.create.call_args
        self.assertEqual(call.args[-3:], ("render", RUN, HEAD))
        self.assertTrue(call.kwargs["block_network"])
        self.assertEqual((call.kwargs["gpu"], call.kwargs["timeout"]), ("L40S", 900))
        self.models.with_mount_options.assert_called_once_with(read_only=True)
        self.sdk.Image.from_id.assert_called_once_with("im-EouecHAZtLWCcWvbNoapQX")

    def test_require_cuda_before_render_and_stop_on_failure(self):
        for primary in ("cpu", "cuda"):
            with (patch.object(job.subprocess, "Popen") as launch,
                  patch.object(job, "build_opener") as opener,
                  patch.object(job, "render_preview", side_effect=job.Failure(49)) as render,
                  self.assertRaises(job.Failure) as caught):
                launch.return_value.poll.return_value = None
                read = opener.return_value.open.return_value.__enter__.return_value.read
                read.side_effect = [b"{}", json.dumps({"devices": [{"type": primary}]})]
                job.check_server({}, gpu=True)
            self.assertNotIn("--cpu", launch.call_args.args[0])
            self.assertEqual(caught.exception.args, (49 if primary == "cuda" else 48,))
            self.assertEqual(render.call_count, int(primary == "cuda"))
            launch.return_value.terminate.assert_called_once()

    def test_renderer_timeout_no_retry(self):
        with (patch.object(job.subprocess, "run", side_effect=subprocess.TimeoutExpired("engine", 600)) as call,
              self.assertRaises(job.Failure) as caught):
            job.render_preview()
        self.assertEqual(caught.exception.args, (49,))
        call.assert_called_once()
        self.assertEqual(call.call_args.kwargs["timeout"], 600)
        self.assertEqual(call.call_args.kwargs["cwd"], job.PROOF)
        self.assertIn(job.BOARD, call.call_args.args[0])

    def test_decode_rejects_short_stream_and_wrong_dimensions(self):
        stream = dict(codec_name="h264", width=1024, height=576, avg_frame_rate="24/1",
                      nb_frames="24", duration="1")
        for width, pixels in [(1024, bytes(69)), (512, bytes(72))]:
            data = json.dumps({"streams": [dict(stream, width=width)]})
            with patch.object(subprocess, "check_output", side_effect=[data, pixels]), self.assertRaises(ValueError):
                decode("preview.mp4")

    def test_exact_frame_set(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "preview.mp4").write_bytes(b"mp4")
            for i in range(5):
                (root / f"frame_{i:06}.png").write_bytes(b"frame")
                if i == 3:
                    self.assertEqual(job.collect_preview(root), b"mp4")
                else:
                    with self.assertRaises(job.Failure):
                        job.collect_preview(root)

    def test_separate_benchmark_gate(self):
        env = dict(GITHUB_REPOSITORY="bmantoni/thematic-evolution-ai-video-generator",
                   GITHUB_EVENT_NAME="workflow_dispatch", GITHUB_REF="refs/heads/main",
                   GITHUB_ACTOR="bmantoni", GITHUB_TRIGGERING_ACTOR="bmantoni",
                   GITHUB_RUN_ATTEMPT="1", GITHUB_SHA=HEAD, MODAL_ENVIRONMENT="visualizer-dev",
                   MODAL_TOKEN_ID="id", MODAL_TOKEN_SECRET="secret", GITHUB_RUN_ID=RUN)
        inputs = dict(reviewed_sha=HEAD, bounds_confirmed="true", approve_benchmark="true")
        client.authorize(env, inputs, HEAD, gpu=True, benchmark=True)
        with self.assertRaises(ValueError):
            client.authorize(env, inputs, HEAD, gpu=True)
        with self.assertRaises(ValueError):
            client.authorize(env, dict(reviewed_sha=HEAD, bounds_confirmed="true", approve_gpu="true"),
                             HEAD, gpu=True, benchmark=True)
        with self.assertRaises(ValueError):
            client.authorize(dict(env, GITHUB_RUN_ATTEMPT="2"), inputs, HEAD, gpu=True, benchmark=True)

    def test_benchmark_round_trip(self):
        board, video = b"board", b"video"
        digest = hashlib.sha256(board).hexdigest()
        timings = dict(entry_epoch=100, comfy=5, frames=[1]*20, renderer=22,
                       encoding=1, storage=1, storyboard_sha256=digest,
                       video_sha256=hashlib.sha256(video).hexdigest())
        with patch.object(job, "BENCHMARK_SHA", digest), patch("builtins.print") as report:
            self.outputs.read_file.side_effect = [[board], [video],
                [job.manifest(RUN, HEAD, video, benchmark=True)], [json.dumps(timings).encode()]]
            client.run(self.sdk, RUN, HEAD, gpu=True, benchmark=True)
            self.assertIn("BENCHMARK_SECONDS", report.call_args.args[0])
            self.sdk.Sandbox.create.assert_called_once()
            call = self.sdk.Sandbox.create.call_args
            self.assertEqual(call.args[-3:], ("benchmark", RUN, HEAD))
            self.assertEqual((call.kwargs["gpu"], call.kwargs["timeout"]), ("L40S", 900))
            for bad in (dict(frames=[1]*19), dict(frames=[-1]*20), dict(renderer=10),
                        dict(video_sha256="wrong"), dict(storyboard_sha256="wrong")):
                self.outputs.read_file.side_effect = [[json.dumps(dict(timings, **bad)).encode()]]
                with self.assertRaises(ValueError):
                    client.read_timing(self.outputs, RUN, video, 99)
        with self.assertRaises(job.Failure):
            job.benchmark_board(b"arbitrary")

    def test_benchmark_decode_needs_120_frames(self):
        data = json.dumps(dict(streams=[dict(codec_name="h264", width=1024, height=576,
                               avg_frame_rate="24/1", nb_frames="120", duration="5")]))
        with patch.object(subprocess, "check_output", side_effect=[data, bytes(360)]):
            decode("video", benchmark=True)
        with patch.object(subprocess, "check_output", side_effect=[data, bytes(72)]), self.assertRaises(ValueError):
            decode("video", benchmark=True)

    def test_dispatch(self):
        text = (client.ROOT / ".github/workflows/deploy-engine.yml").read_text().split("\n  hybrid:")[0]
        for guard in ("on:\n  workflow_dispatch:", "github.run_attempt == 1", "contents: read",
                      "inputs.approve_deploy && inputs.bounds_confirmed",
                      "github.sha == inputs.reviewed_sha", "group: visualizer-modal",
                      "environment: modal-dev", "tools/engine_release.py rehearse"):
            self.assertIn(guard, text)
        self.assertEqual(text.count("default: false"), 2)
        self.assertEqual(text.count("secrets."), 4)
        self.assertNotIn("HF_TOKEN", text)


class Rehearsal(unittest.TestCase):
    def test_readonly_inputs_and_integrity(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "verified.json").write_bytes(RECEIPT)
            for item in MANIFEST["files"]:
                folder = root / item["folder"]
                folder.mkdir(exist_ok=True)
                (folder / item["filename"]).write_bytes(b"x")
            small = {"files": [dict(item, bytes=1) for item in MANIFEST["files"]]}
            data = json.dumps(small).encode()
            (root / "verified.json").write_bytes(data)
            (root / "source").write_bytes(b"ok")
            with (patch.object(job, "INPUTS", {"source": hashlib.sha256(b"ok").hexdigest()}),
                  patch.object(job, "RECEIPT", hashlib.sha256(data).hexdigest()),
                  patch.object(job.os, "O_NOFOLLOW", 0, create=True)):
                with self.assertRaises(job.Failure) as writable:
                    job.check_inputs(root, root)
                self.assertEqual(writable.exception.args, (42,))
                with patch.object(job.os, "open", side_effect=OSError(errno.EROFS, "read only")):
                    job.check_inputs(root, root)
                    (root / "vae/ae.safetensors").write_bytes(b"xx")
                    with self.assertRaises(job.Failure):
                        job.check_inputs(root, root)
                    (root / "source").write_bytes(b"changed")
                    with self.assertRaises(job.Failure) as mismatch:
                        job.check_inputs(root, root)
                    self.assertEqual(mismatch.exception.args, (40,))

    def test_node_and_model_discovery(self):
        graph = json.loads((client.ROOT / "flux-fp16-image-to-image.json").read_text())
        info = {n["class_type"]: {"input": {"required": {
            k: [[v], {}] for k, v in n["inputs"].items()}}} for n in graph.values()}
        job.check_nodes(graph, info)
        info["VAELoader"]["input"]["required"]["vae_name"] = ["COMBO", {"options": ["ae.safetensors"]}]
        job.check_nodes(graph, info)
        info["VAELoader"]["input"]["required"]["vae_name"] = [[], {}]
        with self.assertRaises(job.Failure):
            job.check_nodes(graph, info)

    def test_loopback_only_and_cleanup(self):
        with (patch.object(job.subprocess, "Popen") as launch,
              patch.object(job, "build_opener") as opener):
            launch.return_value.poll.return_value = None
            opener.return_value.open.return_value.__enter__.return_value.read.return_value = b"{}"
            job.check_server({})
            args = launch.call_args.args[0]
            self.assertIn("--cpu", args)
            self.assertIn("--offline", args)
            self.assertIn("--disable-all-custom-nodes", args)
            self.assertEqual(args[args.index("--listen")+1], "127.0.0.1")
            opener.return_value.open.assert_called_once_with("http://127.0.0.1:8188/object_info", timeout=5)
            launch.return_value.terminate.assert_called_once()

    def test_deadline_cleans_up_and_does_not_retry(self):
        with (patch.object(job.subprocess, "Popen") as launch,
              patch.object(job.time, "monotonic", side_effect=[1, 302]),
              self.assertRaises(job.Failure) as caught):
            launch.return_value.poll.return_value = None
            job.check_server({})
        self.assertEqual(caught.exception.args, (44,))
        launch.assert_called_once()
        launch.return_value.terminate.assert_called_once()

    def test_unique_output_directory(self):
        with (tempfile.TemporaryDirectory() as tmp, patch.object(job, "OUTPUT_ROOT", Path(tmp)),
              patch.object(job, "PROOF", client.ROOT), patch.object(job, "check_inputs"),
              patch.object(job, "check_server") as check, patch.object(job.subprocess, "run") as sync):
            job.execute("rehearse", RUN, HEAD)
            self.assertEqual((Path(tmp) / job.job_id(RUN) / "rehearsal.json").read_bytes(),
                             job.evidence(RUN, HEAD))
            with self.assertRaises(job.Failure):
                job.execute("rehearse", RUN, HEAD)
            check.assert_called_once()
            sync.assert_called_once()

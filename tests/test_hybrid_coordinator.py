"""Exercise full production on real PNGs with offline Z-Image, CLIP and LTX doubles."""
import io
import json
from unittest import TestCase
from unittest.mock import patch

from PIL import Image

from tests import test_hybrid_run as chapter
from tests.test_hybrid_discovery import Encoder
from tools.hybrid_discovery import save_json
from tools.reference_replay import read


class Production(TestCase):
    cli = chapter.Chapter.cli

    def setUp(self):
        chapter.Chapter.setUp(self)
        self.board.update(duration=16, scenes=[
            dict(seconds=0, prompt='Blue sky'),
            dict(seconds=4, prompt='A grove', transition='evolution', elaboration='Leaves turn.'),
            dict(seconds=12, prompt='The heart of an amber flower', transition='journey_inward')])
        save_json(self.story, self.board)
        self.generated = self.enterContext(patch('tools.z_image.LocalComfy.generate'))
        self.generated.return_value = chapter.frame('red', (1792, 1008)), {}
        self.clip = self.enterContext(patch('tools.scene_readiness.Clip', return_value=Encoder()))

    def produce(self, *args, limit=4):
        return self.cli('--local', '--execute', '--max-new-shots', limit,
                        '--candidates', 3, *args, cmd='produce')

    def test_preview_and_resume_do_not_run_models(self):
        preview = self.cli('--modal', cmd='produce')
        self.assertIn('Up to 4 new', preview)
        self.assertIn('L40S', preview)
        self.assertEqual(self.cli(cmd='produce'), preview)
        self.assertNotIn('L40S', self.cli('--local', cmd='produce'))
        self.assertFalse(self.story.with_suffix('.production.json').exists())
        self.assertFalse((self.folder/'.visualizer').exists())
        for args in [('--local', '--execute'), ('--execute','--max-new-shots',4),
                     ('--resume','--execute','--max-new-shots',4),
                     ('--modal','--execute','--max-new-shots',0)]:
            with self.assertRaises(SystemExit):
                self.cli(*args, cmd='produce')
        self.assertIn('Stopped before discovery', self.cli('--resume',cmd='produce'))
        self.factory.assert_not_called()
        self.generated.assert_not_called()
        self.clip.assert_not_called()

    def test_actual_handoff_global_limit_and_final_assembly(self):
        self.assertIn('Stopped before discovery', self.produce(limit=2))
        self.assertEqual(len(self.fake.calls), 2)
        self.assertEqual(self.generated.call_count, 3)
        self.assertEqual(self.generated.call_args_list[0].args[0], (self.folder/'start.png').read_bytes())
        self.assertEqual(len(list((self.folder/'.visualizer').glob('cut-*.json'))), 2)
        self.assertIn('Saved cut', self.produce('--output', self.folder/'film', limit=2))
        self.assertEqual(len(self.fake.calls), 4)
        self.assertEqual(self.generated.call_count, 6)
        # The selected red guide is different from the rendered yellow endpoint.
        with Image.open(io.BytesIO(self.generated.call_args_list[3].args[0])) as src:
            self.assertEqual(src.getpixel((1,1)), (255,255,0))
        self.assertEqual((self.fake.calls[2]/'inputs/start.png').read_bytes(), self.fake.end)
        cut = read(self.folder/'film/cut.json')
        self.assertEqual(cut['through'], 384)
        self.assertEqual(cut['takes'], [p.name for p in self.fake.calls])
        self.assertIn('Up to 0 new', self.cli('--modal', cmd='produce'))
        self.assertIn('Up to 0 new', self.cli('--local'))
        self.produce(limit=1)
        self.assertEqual(len(self.fake.calls), 4)
        self.assertEqual(self.generated.call_count, 6)

    def test_review_pause_accept_and_override(self):
        self.assertIn('--after 0', self.produce('--review'))
        self.assertEqual(len(self.fake.calls), 0)
        self.cli('--after', 0, '--select', 'auto', cmd='review')
        self.assertIn('--after 8', self.produce('--review'))
        self.assertEqual(len(self.fake.calls), 2)
        self.cli('--after', 8, '--select', '1,3', cmd='review')
        self.produce('--review')
        self.assertEqual(len(self.fake.calls), 4)
        self.assertEqual(self.generated.call_count, 6)
        plan = json.loads(self.cli('--json', cmd='plan'))
        self.assertEqual(plan['discoveries'][1]['selected'], [1,3])
        self.assertEqual(read(self.fake.calls[2]/'job.json')['positions'], plan['shots'][2]['guide_frames'])

    def test_late_edit_keeps_earlier_takes_and_reverting_recovers_original(self):
        self.produce()
        old = self.fake.calls[:]
        self.board['scenes'][-1]['prompt'] = 'A field of lanterns'
        save_json(self.story,self.board)
        self.produce(limit=2)
        self.assertEqual(len(self.fake.calls), 6)
        self.assertEqual(self.generated.call_count, 9)
        self.board['scenes'][-1]['prompt'] = 'The heart of an amber flower'
        save_json(self.story,self.board)
        self.produce(limit=1)
        self.assertEqual(len(self.fake.calls), 6)
        self.assertEqual(self.generated.call_count, 9)
        self.assertTrue(all((p/'run/receipt.json').is_file() for p in old))

    def test_edit_animation_keeps_stills_and_matching_downstream_inputs(self):
        self.produce()
        self.board['scenes'][1]['transformation'] = 'Unfold a grove from the clouds.'
        save_json(self.story, self.board)
        self.produce(limit=1)
        self.assertEqual(len(self.fake.calls), 5)
        self.assertEqual(self.generated.call_count, 6)
        self.assertIn('Up to 0 new', self.cli('--local',cmd='produce'))

    def test_revising_first_discovery_keeps_artist_choices_for_reversion(self):
        self.produce('--review')
        self.cli('--select', '2,3',cmd='review')
        self.board['scenes'][1]['prompt'] = 'A grove of crystals'
        save_json(self.story,self.board)
        self.assertIn('--after 0', self.produce('--review'))
        self.cli('--select', '1,2',cmd='review')
        self.board['scenes'][1]['prompt'] = 'A grove'
        save_json(self.story,self.board)
        self.assertEqual(json.loads(self.cli('--json',cmd='plan'))['discovery']['selected'], [2,3])
        self.assertEqual(self.generated.call_count, 6)
        self.factory.assert_not_called()

    def test_stop_elaborate_and_rediscover(self):
        self.board['scenes'] = [self.board['scenes'][0],
                                dict(seconds=12, transition_seconds=12, prompt='A grove')]
        save_json(self.story,self.board)
        self.produce('--review')
        self.cli('--stop-at', 2, cmd='review')
        self.assertIn('--after 8', self.produce('--review'))
        self.assertEqual(len(self.fake.calls), 2)
        self.assertEqual(self.generated.call_count, 6)
        self.cli('--after',8,'--select','auto',cmd='review')
        self.produce('--review')
        self.assertEqual(len(self.fake.calls),4)
        self.assertIn('Up to 0 new', self.cli('--local'))

    def test_preview_does_not_assume_a_take_before_multi_shot_discovery(self):
        self.board['scenes'] = [self.board['scenes'][0],
                                dict(seconds=8, transition_seconds=8, prompt='A grove')]
        save_json(self.story, self.board)
        self.assertIn('discover at the handoff', self.cli('--local','--through',4,cmd='produce'))
        self.produce('--through',4)
        self.assertEqual(len(self.fake.calls), 1)
        self.assertEqual(self.generated.call_count, 3)

    def test_shared_guides_after_an_opening_resolve_once_per_shot(self):
        self.board['scenes'] = [self.board['scenes'][0],
                                dict(seconds=16, transition_seconds=12, transition='evolution',
                                     prompt='A grove')]
        save_json(self.story, self.board)
        self.produce('--through', 4, limit=1)
        self.cli('--after', 4, '--generate', '--candidates', 3, cmd='discover')
        plan = json.loads(self.cli('--json', cmd='plan'))
        self.assertEqual(plan['discovery']['automatic'], [1, 2, 3])
        for left, right in zip(plan['shots'][1:3], plan['shots'][2:]):
            guide = left['guides']['96']
            self.assertEqual(guide, right['guides']['0'])
            self.assertTrue((self.folder/guide['path']).is_file())
        self.assertIn('Up to 3 new', self.cli('--local', cmd='produce'))
        self.produce(limit=3)
        self.assertEqual(len(self.fake.calls), 4)
        self.assertEqual(self.generated.call_count, 3)

    def test_manual_destination_skips_discovery_and_respects_time_limit(self):
        self.cli('--guide','96=destination.png',cmd='discover')
        self.produce('--review','--through',8)
        self.generated.assert_not_called()
        self.assertEqual(len(self.fake.calls),2)
        self.assertIn('--after 8', self.produce('--review'))
        self.assertEqual(self.generated.call_count,3)
        self.assertEqual(len(self.fake.calls),2)

    def test_changed_handoff_requires_new_discovery(self):
        self.produce()
        self.fake.end = chapter.frame('orange')
        self.produce('--vary','4=17')
        self.assertEqual(self.generated.call_count,9)
        self.assertEqual(len(self.fake.calls),7)
        self.produce()
        self.assertEqual(self.generated.call_count,9)
        self.assertEqual(len(self.fake.calls),7)

    def test_disconnect_never_submits_during_retrieval(self):
        self.fake.interrupt = True
        with self.assertRaises(SystemExit):
            self.produce()
        with self.assertRaises(SystemExit):
            self.produce()
        self.fake.interrupt = False
        self.cli('--resume',cmd='produce')
        self.assertEqual(len(self.fake.calls),1)
        self.assertEqual(self.generated.call_count,3)
        self.produce(limit=3)
        self.assertEqual(len(self.fake.calls),4)
        self.assertEqual(self.generated.call_count,6)

"""Scene edits use the original clock and must preserve the release before the cut."""
from pathlib import Path
import json
import tempfile
from types import SimpleNamespace
import unittest

from tools.branch_edits import check_kept_frames, edit_board


class RevisionTests(unittest.TestCase):
    def test_next_scene_uses_clock_order_and_retains_other_prompts(self):
        board = dict(storyboard_version=2, music=dict(bpm=120, offset_seconds=.25),
                     timeline=[dict(bar=6, beat=2, scene='valley', transition_prompt='through the trees'),
                               dict(seconds=0, scene='sea'), dict(bar=4, scene='forest')])
        revised, changes = edit_board(board, 4, 26, None, {'scene': 'hills'})
        self.assertEqual(changes, [dict(frame=43, fields=['scene'])])
        self.assertEqual(revised['timeline'][0], dict(board['timeline'][0], scene='hills'))
        self.assertEqual(board['timeline'][0]['scene'], 'valley')
        with self.assertRaisesRegex(ValueError, 'after-frame 42'):
            edit_board(board, 4, 44, None, {'scene': 'night'})

    def test_timing_effects_and_grid_are_fixed(self):
        event = dict(bar=2, beat=3, scene='night', effects=[dict(effect='hue_pulse', strength=8)])
        board = dict(storyboard_version=2, music=dict(bpm=120), timeline=[event])
        with tempfile.TemporaryDirectory() as tmp:
            draft = Path(tmp) / 'edited.json'
            for patch in (dict(music=dict(bpm=140)), dict(timeline=[dict(event, beat=2)]),
                          dict(timeline=[dict(event, effects=[])]), dict(timeline=[])):
                draft.write_text(json.dumps(dict(board, **patch)))
                with self.assertRaisesRegex(ValueError, 'settings|timing|timeline'):
                    edit_board(board, 4, 4, draft, {})

    def test_downloaded_anchor_release_is_part_of_the_kept_sequence(self):
        cues = [dict(prompt='spiral', denoise=.5, feedback_blend=.7) for _ in range(64)]
        cues[20]['adaptive_hold'] = dict(end=40, frames=20, evolution='scene-v1',
                                         elaboration_prompt='silver curls')
        report = dict(request=dict(mode='release'), scenes=dict(anchors=[dict(first=20, anchor=29)]))
        parent = SimpleNamespace(cues=cues, report=report, plan=SimpleNamespace(generation_fps=4))
        changed = list(cues)
        changed[40] = dict(cues[40], feedback_blend=.9)
        for keep in (40, 41, 48):
            with self.assertRaisesRegex(ValueError, 'after-frame 37'):
                check_kept_frames(parent, changed, keep)
        check_kept_frames(parent, changed, 38)
        report['scenes']['anchors'][0]['anchor'] = None
        check_kept_frames(parent, changed, 40)

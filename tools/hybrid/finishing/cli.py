"""Inspect or apply automatic motion finishing to a silent constant-rate film."""
import argparse
import json
from pathlib import Path
import subprocess

import cv2

from tools.hybrid.finishing.motion import finish


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video', type=Path)
    parser.add_argument('--output', type=Path, required=True, help='New folder for the timing plan and optional film')
    parser.add_argument('--pin', type=float, action='append', default=[], help='Keep a cue at this second')
    parser.add_argument('--protect', type=float, nargs=2, action='append', default=[],
                        metavar=('START','END'), help='Keep timing throughout an interval in seconds')
    parser.add_argument('--story', type=Path, help='Pin scene arrivals from a matching hybrid storyboard')
    parser.add_argument('--rife', type=Path, help='Write the finished film with this local RIFE executable')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--auto', action='store_true',
                      help='Plan whole-film timing, cadence and forward glides together')
    parser.add_argument('--loop', action='store_true', help='Allow a gentle return to frame zero with --auto')
    parser.add_argument('--no-glide', action='store_true', help='Keep the original framing with --auto')
    parser.add_argument('--no-continuity', action='store_true', help='Skip cadence repair with --auto')
    mode.add_argument('--continuity', action='store_true',
                      help='Smooth uneven transformations on a hybrid film after camera finishing')
    mode.add_argument('--glide', action='store_true',
                        help='Carry the forward approach through an assembled hybrid chapter')
    args = parser.parse_args()
    cv2.setNumThreads(4)
    try:
        if (args.loop or args.no_glide or args.no_continuity) and not args.auto:
            raise ValueError('Use --auto for loop, glide and continuity controls')
        if args.glide:
            if args.pin or args.protect or args.story or args.rife:
                raise ValueError('Use --glide separately from changes to timing')
            from tools.hybrid.finishing.glide import finish_chapter
            return finish_chapter(args.video.resolve(), args.output.resolve())
        story = json.loads(args.story.read_text(encoding='utf-8')) if args.story else None
        if args.auto:
            from tools.hybrid.finishing.whole import finish as whole
            return whole(args.video.resolve(), args.output, args.pin, args.protect, story, args.rife,
                         loop=args.loop, glide=not args.no_glide, continuity=not args.no_continuity)
        process = finish
        if args.continuity:
            from tools.hybrid.finishing.continuity import finish as process
        process(args.video.resolve(), args.output, args.pin, args.protect, story, args.rife)
    except (OSError, ValueError, TypeError, KeyError, RuntimeError, subprocess.CalledProcessError) as error:
        parser.error(str(error))

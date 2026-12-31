"""Assemble half-open LTX shots and optionally stream-copy an approved opening."""
from pathlib import Path
import shutil
import subprocess
import tempfile

from tools import reference_replay
from tools.finish_film import inspect_video, check_times
from tools.hybrid_discovery import save_json
from tools.hybrid_takes import inspect
from tools.reference_replay import digest


def replay_cut(path, args):
    """Rebuild a saved revision without reading current prompts or review choices."""
    from tools.hybrid_story import signature
    if (not args.assemble or not args.output or args.execute or args.vary or args.production
            or args.max_new_shots is not None or args.through is not None):
        raise ValueError('Use a saved cut with --assemble --output NEW_DIRECTORY only')
    cut = reference_replay.read(path)
    if path.name != 'cut-'+signature(cut)+'.json' or cut.get('version') != 1:
        raise ValueError('Changed or unknown saved cut')
    encoder = shutil.which(args.ffmpeg)
    if not encoder:
        raise ValueError('Missing FFmpeg')
    assemble(cut, path.parent.parent, args.output, encoder)


def frames(store, keys):
    for key in keys:
        folder = store/key
        if inspect(folder)[0] != 'reuse':
            raise ValueError('Incomplete shot in assembly')
        for i in range(96):
            yield (folder/'run'/f'frame_{i:03d}.png').read_bytes()


def assemble(cut, parent, output, encoder):
    if output.exists():
        raise ValueError('Choose a new output folder')
    output.parent.mkdir(parents=True, exist_ok=True)
    state = cut['production']
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        root = Path(tmp)
        extra = 0
        intro = None
        if 'cache' in state:
            cache = state['cache']
            reference_replay.replay(parent/cache['path'], root/'reference', cache['sha256'], encoder=encoder)
            intro = root/'reference/finished.mp4'
        elif 'prefix' in state:
            prefix = state['prefix']
            intro = root/'opening.mp4'
            shutil.copyfile(parent/prefix['path'], intro)
            if digest(intro) != prefix['sha256']:
                raise ValueError('Opening changed before assembly')
            extra = prefix['frames']
        folder = root/'cut'
        folder.mkdir()
        chapter = folder/'chapter.mp4'
        reference_replay.encode(frames(parent/'.visualizer', cut['takes']), chapter, False, encoder)
        final = folder/'film.mp4'
        if intro:
            concat = root/'parts.txt'
            concat.write_text(f"file '{intro.relative_to(root).as_posix()}'\nfile 'cut/chapter.mp4'\n")
            subprocess.run([encoder,'-n','-v','error','-f','concat','-safe','0','-i',concat.name,
                            '-c','copy','-movflags','+faststart','cut/film.mp4'],cwd=root,check=True)
        else:
            chapter.rename(final)
        check_times(inspect_video(final),24,cut['through']+extra)
        save_json(folder/'cut.json', dict(cut, film_sha256=digest(final)))
        folder.rename(output)
        print('Verified film',output/'film.mp4')

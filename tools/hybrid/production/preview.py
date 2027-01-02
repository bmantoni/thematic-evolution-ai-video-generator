"""Plan reuse against saved shot inputs and receipts without submitting jobs."""
from tools.hybrid.files import digest
from tools.hybrid.frames import endpoint
from tools.hybrid.production import takes
from tools.hybrid.receipts import inspect
from tools.hybrid.timing import SPAN, boundary


def variations(values, start, end):
    result = {}
    for value in values:
        second, _, raw = value.partition('=')
        frame = boundary(float(second))
        seed = int(raw)
        if not start <= frame < end or frame in result or not 0 <= seed < 2**64:
            raise ValueError('Use one seed per pending shot, e.g. --vary 4=27')
        result[frame] = seed
    return result


def opening(plan, state, story, record, temp):
    if plan['cached']:
        if plan['cached'] != len(state['cache']['intents']):
            raise ValueError('The reference changed. Bind a matching opening or use a new chapter.')
        data = endpoint(state, record.parent, plan['cached']-1, tuple(plan['resolution']), padded=True)
        path = temp/'opening.png'
        path.write_bytes(data)
        return path
    if 'cache' in state:
        raise ValueError('Changed cached opening. Use a separate production record.')
    if 'handoff' in state:
        path = record.parent/state['handoff']['path']/'frame_096.png'
        if digest(path) != plan['handoff']['endpoint']:
            raise ValueError('Changed handoff')
        return path
    guide = plan['shots'][0]['guides'].get('0')
    return record.parent/guide['path'] if guide else story.parent/plan['starter']['path']


def preview(plan, state, record, source, end, seeds):
    folder = record.parent
    rows = []
    current = takes.fingerprint(source)
    for i, shot in enumerate(plan['shots'][:end//SPAN]):
        if shot['status'] == 'cached':
            continue
        seed = seeds.get(shot['start'])
        guides = [takes.fingerprint(p) for p in takes.inputs(shot, folder)]
        item = dict(index=i, frame=shot['start'], seed=seed, guides=guides, action='dependent')
        missing = [x for x in shot['needs'] if x not in ('animate','establish opening from starter')]
        if missing:
            item.update(action='blocked', reason=', '.join(missing))
            current = None
        elif current:
            key = takes.identify(shot, seed, current, guides)
            action, last = inspect(folder/'.visualizer'/key)
            item.update(action=action, key=key)
            current = takes.fingerprint(last) if last else None
        rows.append(item)
    return rows

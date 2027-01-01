"""Turn scene intent and local discovery evidence into inspectable LTX shot decisions."""
from tools.hybrid_storyboard import SPAN, STRIDE

# Early, middle, arrival. Content and camera come from the artist.
BEATS = {
    'morph': (
        'Keep the silhouette legible as its material begins to change.',
        'Reshape connected contours from within, carrying texture and highlights across the change.',
        'Complete the new silhouette in one continuous transformation.'),
    'evolution': (
        'Let the first changes emerge from existing surfaces in place.',
        'Develop those changes outward from their points of origin while preserving the surrounding layout.',
        'Let the new forms mature in the same space with the original perspective intact.'),
    'journey_inward': (
        'Reveal a glimpse of the interior within an existing opening.',
        'Travel through the opening as its near edges pass naturally out of view.',
        'Open into the interior, retaining the direction of travel and light.'),
    'journey_outward': (
        'Keep the original subject visible as the first surrounding details enter at the edges.',
        'Reveal the wider setting around the receding subject in continuous perspective.',
        'Establish the larger world with the original subject still embedded within it.'),
}


def legacy_direction(plan, scene):
    """Saved jobs keep their original graph unless this cue is explicitly revised."""
    return plan.get('director', 2) == 1 and 'transformation' not in scene


def physical_direction(plan, shot, scene):
    kind = shot['behavior']
    first = shot['start'] == scene['begin']
    last = shot['end'] == scene['arrival']
    source = plan['scenes'][shot['cue']-1]['prompt']
    beats = BEATS[kind]
    parts = [source if first else 'Continue the incoming movement through the same space']
    if first:
        parts.append(beats[0])
    # An optional visual mapping belongs to animation only. The still prompt
    # and candidate chain stay valid when the artist changes this sentence.
    parts.append(scene.get('transformation', beats[1]))
    if not first or last or 'transformation' not in scene:
        parts.append(('Arrive at ' if last else 'Develop toward ') + scene['prompt'])
    if last:
        parts.append(beats[2])
    else:
        parts.append('Carry the change through the end of this view')
    parts.append('Keep surfaces connected as they reshape, with edges visible throughout')
    parts.extend([scene.get('camera'), 'Ease any change in camera speed',
                  plan['style'], 'One continuous shot'])
    return ' '.join(x.rstrip().rstrip('.') + '.' for x in parts if x)


def direction(plan, shot):
    cue = shot['cue']
    scene = plan['scenes'][cue]
    if shot['action'] == 'transform' and not legacy_direction(plan, scene):
        return physical_direction(plan, shot, scene)
    if shot['action'] == 'elaborate':
        parts = [scene['prompt'], scene.get('elaboration', 'Sustain subtle motion within the scene.'),
                 'Preserve the established forms and fine textures.']
    else:
        beats = BEATS[shot['behavior']]
        first = shot['start'] == scene['begin']
        last = shot['end'] == scene['arrival']
        parts = ['Begin with ' + plan['scenes'][cue-1]['prompt'] if first else
                 'Continue from the incoming view without resetting.']
        if first:
            parts.append(beats[0])
        if first == last:  # A one-shot transition or a middle shot.
            parts.append(beats[1])
        parts.append(('Arrive at ' if last else 'Move toward ') + scene['prompt'])
        if last:
            parts.append(beats[2])
    parts.extend([scene.get('camera', ''), plan['style'], 'One continuous shot.'])
    return ' '.join(x.rstrip().rstrip('.') + '.' for x in parts if x)


def guide_limit(kind, shots, distances, *, version=2):
    """Prefer whole shots on long changes. Keep short bursts and legacy schedules."""
    if version >= 3 and shots >= 3:
        return shots
    budget = {'morph': 5, 'journey_inward': 4, 'journey_outward': 4, 'evolution': 3}[kind]
    # CLIP distances are a heuristic for spacing, never a motion guarantee.
    travel = sum(distances)
    return max(shots, min(budget, 1 + int(travel / .32)))


def offsets(kind, length, count, *, legacy=False):
    """Schedule a single rise and release while landing on required shot boundaries."""
    shots = length // SPAN
    if not legacy and shots > 1 and count > shots:
        return _across_shots(shots, count)
    return _per_shot(kind, length, count)


def _across_shots(shots, count):
    # Fit the whole phrase first. For four intervals the desired ratio is
    # 2:1:1:2. Rescale each group onto the model grid BETWEEN fixed endpoints.
    from itertools import combinations
    from math import cos, tau
    weights = [max(.75, 1 + .5*cos(tau*i/(count-1))) for i in range(count)]
    total = sum(weights)
    def error(indices):
        return sum((sum(weights[:k])/total - j/shots)**2
                   for j, k in enumerate(indices, 1))
    # At most six selections. Break symmetric ties toward the earlier handoff.
    boundaries = min(combinations(range(1, count), shots-1),
                     key=lambda ks: (round(error(ks), 12), ks))
    result = []
    first = 0
    blocks = SPAN // STRIDE
    for shot, last in enumerate((*boundaries, count)):
        group = weights[first:last]
        for j in range(1, len(group)+1):
            grid = round(blocks * sum(group[:j])/sum(group))
            result.append(shot*SPAN + grid*STRIDE)
        first = last
    return result


def _per_shot(kind, length, count):
    """Allocate destination-inclusive groups. An intermediate always has a shot endpoint."""
    shots = length // SPAN
    if count <= shots:
        return [round(i*shots/count)*SPAN for i in range(1, count+1)]
    result = []
    for i in range(shots):
        n = count // shots + (i >= shots - count % shots)
        if kind == 'evolution':
            # Introduce growth early and give it room to finish.
            steps = [round((j/n)**1.5 * (SPAN//STRIDE)) * STRIDE for j in range(1, n+1)]
            steps[0] = max(STRIDE, steps[0])
        elif kind == 'morph':
            from tools.keyframe_plan import positions
            steps = positions(n+1, SPAN, STRIDE)[1:]
        else:
            steps = [round(j/n * (SPAN//STRIDE)) * STRIDE for j in range(1, n+1)]
        result.extend(i*SPAN + t for t in steps)
    return result


def suggest_stop(scores, selected, start, end):
    """A strong, coherent step can be useful even when the destination is still missing."""
    if scores[selected[-1]]['ready']:
        return None
    base = scores[0]
    options = []
    for i in selected:
        row = scores[i]
        interest = (row['detail'] + row['composition']) / 2
        progress = row['gain'] + row['margin'] - base['margin']
        continuity = row['continuity']
        if progress <= 0 or interest < (base['detail'] + base['composition']) / 2 or continuity < .55:
            continue
        options.append((progress + .05*interest + .05*continuity, i, interest, progress, continuity))
    if not options:
        return None
    _, i, interest, progress, continuity = max(options)
    return dict(candidate=i, interest=round(interest, 4), progress=round(progress, 4),
                continuity=continuity, fits=end-start >= 3*SPAN,
                reason='Promising visual change with similar composition. The destination remains uncertain.')


def guide_strength(plan, shot, times):
    """A coarse layout difference is a cue for influence, never a scene verdict."""
    if len(times) <= 2:
        return 1., None
    if any(g['origin'] == 'manual' and 0 < int(t) < SPAN
           for t, g in shot['guides'].items()):
        return 1., 'Keep the manually pinned image at full strength.'
    if shot['behavior'] != 'morph':
        return .5, 'Allow growth or travel between anchored endpoints.'
    if legacy_direction(plan, plan['scenes'][shot['cue']]):
        return 1., 'Keep the original production settings.'
    if len(times) >= 5 and min(b-a for a, b in zip(times, times[1:])) == STRIDE:
        return 1., 'Keep distinct shapes through the tightly spaced guide burst.'
    change = shot.get('layout_change', 0.)
    if change >= .20:
        return .75, 'Give a large layout change more influence without locking the middle.'
    return .5, 'Let nearby shapes move continuously between anchored endpoints.'


def direct(plan):
    """Preserve all bindings and cache signatures. Describe only the work still pending."""
    discoveries = plan.get('discoveries', [plan.get('discovery', {})])
    for shot in plan['shots']:
        if shot['status'] == 'cached':
            continue
        shot['direction'] = direction(plan, shot)
        shot['start_from'] = 'previous endpoint' if shot['start'] else 'starter'
        if shot['guides'].get('0', {}).get('origin') == 'manual':
            shot['start_from'] = 'manual guide'
        if not shot['start'] and 'handoff' in plan:
            shot['start_from'] = 'verified endpoint'
        d = next((entry for entry in reversed(discoveries) if entry.get('stop')
                  and entry['start'] <= shot['start'] < entry['end']), {})
        stop = d.get('stop')
        if stop:
            if shot['end'] <= stop['arrival']:
                shot['direction'] = ' '.join(filter(None, (
                    'Follow the incoming forms toward the supplied intermediate image.',
                    BEATS[shot['behavior']][0], plan['scenes'][shot['cue']].get('camera'), plan['style'])))
            elif shot['start'] == stop['arrival']:
                shot.update(behavior='elaboration', action='elaborate',
                            direction='Explore the existing textures in subtle motion. Keep the same '
                                      'perspective and carry the incoming movement forward. ' + plan['style'])
            elif shot['start'] == stop['resume'] and not any(
                    item.get('start') == shot['start'] for item in discoveries):
                shot['needs'].insert(0, 'rediscover from actual endpoint')
        times = sorted({0, *map(int, shot['guides'])})
        if len(times) > 1 and times[-1] != SPAN:
            shot['needs'].insert(0, 'choose endpoint for intermediate guides')
        shot['guide_frames'] = times
        shot['middle_strength'], reason = guide_strength(plan, shot, times)
        if reason:
            shot['guide_reason'] = reason
    return plan

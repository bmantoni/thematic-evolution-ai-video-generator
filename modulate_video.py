"""Beat-aligned, nonrecursive video modulation. Requires numpy, opencv-python, FFmpeg."""
import argparse, json, math, subprocess, shutil
from pathlib import Path
from uuid import uuid4
import cv2
import numpy as np

from checkpoint_store import digest, publish, signature
from storyboard_timing import MusicalClock, is_unified, modulation_for_stage, output_frame, split_storyboard

PROVENANCE_TAG = "thematic_evolution_modulation"

EFFECTS = {'hue_pulse','saturation_pulse','brightness_pulse','zoom_pulse','rotation_pulse','bloom_pulse'}

def schedule(config, duration):
    clock = MusicalClock.from_config(config)
    beat, bars, offset = clock.beat_seconds, clock.beats_per_bar, clock.offset
    events = []
    if not config.get('enabled',True): return events
    for rule in config.get('modulations',[]):
        n=int(rule['every_bars']);
        if n<=0: raise ValueError('every_bars must be positive')
        for b in range(n, math.ceil((duration-offset)/(beat*bars))+1,n):
            t=clock.recurring_seconds(b)
            if 0<=t<duration and not any(a<=t<z for a,z in config.get('exclude_ranges',[])):
                events.append((t,rule,False))
    for rule in config.get('events',[]):
        t=float(rule['seconds']) if 'seconds' in rule else clock.recurring_seconds(float(rule['bar'])-1)
        if 0<=t<duration: events.append((t,rule,True))
    result=[]
    for t,r,manual in events:
        effect=r['effect']; strength=float(r['strength']); attack=float(r.get('attack_beats',0))*beat; decay=float(r.get('decay_beats',2))*beat
        if effect not in EFFECTS or not all(map(math.isfinite,(strength,attack,decay))) or attack<0 or decay<=0: raise ValueError(f'Invalid effect: {r}')
        result.append((t,effect,strength,attack,decay,manual))
    # Explicit events replace recurring effects of the same kind at the same boundary.
    return sorted(e for e in result if e[-1] or not any(m[-1] and m[1]==e[1] and abs(m[0]-e[0])<1e-6 for m in result))

def values(events,t,fps):
    out={k:0. for k in EFFECTS}
    for start,e,s,a,d,_ in events:
        # Quantize in the consuming stage’s frame grid.
        x=t-output_frame(start, fps)/fps
        if x< -1e-9 or x>=a+d: continue
        x=max(0,x)
        weight=x/a if a>0 and x<a else 0.5*(1+math.cos(math.pi*max(0,x-a)/d))
        out[e]+=s*weight
    return out

class BloomPersistence:
    """Keep a decaying screen-space afterimage of the highlight layer."""

    def __init__(self, half_life, fps):
        self.retention = 0.5 ** (1 / (half_life * fps))
        self.previous = None

    def blend(self, glow):
        if self.previous is not None:
            glow = np.maximum(glow, self.previous * self.retention)
        self.previous = glow
        return glow


def apply_bloom(frame, strength, persistence=None):
    """Spread bright, colored highlights into nearby pixels with a soft cutoff."""
    rgb = frame.astype(np.float32) / 255
    highlight_weight = np.clip((rgb.max(axis=2) - .60) / .40, 0, 1)
    highlights = rgb * highlight_weight[..., None]
    sigma = max(1.0, min(frame.shape[:2]) * .018)
    glow = cv2.GaussianBlur(highlights, (0, 0), sigma)
    glow *= strength
    if persistence is not None:
        # Store some intensity above the display limit so bright cores linger.
        glow = persistence.blend(np.clip(glow, 0, 1.5))
    glow = np.clip(glow, 0, 1)
    # Screen blend keeps the glow bounded and retains the original highlights.
    return np.rint((rgb + (1 - rgb) * glow) * 255).astype(np.uint8)


def transform(frame,v, persistence=None):
    h,w=frame.shape[:2]
    z=max(1.,1+v['zoom_pulse']); angle=v['rotation_pulse']
    if z!=1 or angle:
        # Ensure rotated image covers output rectangle; avoid exposed borders.
        a=math.radians(angle); c=abs(math.cos(a)); s=abs(math.sin(a)); z*=max(c+s*h/w,c+s*w/h)
        m=cv2.getRotationMatrix2D(((w-1)/2,(h-1)/2),angle,z)
        frame=cv2.warpAffine(frame,m,(w,h),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)
    if v['hue_pulse'] or v['saturation_pulse'] or v['brightness_pulse']:
        hsv=cv2.cvtColor(frame.astype(np.float32)/255,cv2.COLOR_BGR2HSV)
        hsv[:,:,0]=(hsv[:,:,0]+v['hue_pulse'])%360
        hsv[:,:,1]=np.clip(hsv[:,:,1]*(1+v['saturation_pulse']),0,1)
        hsv[:,:,2]=np.clip(hsv[:,:,2]*(1+v['brightness_pulse']),0,1)
        frame=np.rint(cv2.cvtColor(hsv,cv2.COLOR_HSV2BGR)*255).clip(0,255).astype(np.uint8)
    bloom = v.get('bloom_pulse', 0)
    if bloom > 0:
        frame = apply_bloom(frame, bloom, persistence)
    elif persistence is not None:
        persistence.previous = None
    return frame

def feedback_color(image, pulse):
    """Use the same HSV pulse transform on an RGB Pillow feedback image."""
    from PIL import Image

    settings = dict.fromkeys(EFFECTS, 0)
    settings.update(pulse)
    bgr = np.asarray(image)[:, :, ::-1]
    return Image.fromarray(transform(bgr, settings)[:, :, ::-1])


def source_metadata(ffmpeg, video):
    result = subprocess.run([ffmpeg, '-v', 'error', '-i', str(video), '-f', 'ffmetadata', 'pipe:1'],
                            check=True, capture_output=True, text=True, encoding='utf-8', errors='replace')
    return result.stdout


def modulation_config(raw):
    if is_unified(raw):
        return modulation_for_stage(split_storyboard(raw)[2], 'post')
    return raw.get('music', raw)


def bloom_half_life(config):
    half_life = float(config.get('bloom_persistence_seconds', 0))
    if not math.isfinite(half_life) or half_life < 0:
        raise ValueError('bloom_persistence_seconds must be finite and nonnegative')
    return half_life


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('video',type=Path); p.add_argument('--config',required=True,type=Path); p.add_argument('--output',type=Path); p.add_argument('--audio',type=Path,help='Optional separate mastered audio, starting at video time zero'); p.add_argument('--dry-run',action='store_true'); p.add_argument('--crf',type=int,default=17); args=p.parse_args()
    raw = json.loads(args.config.read_text(encoding='utf-8-sig'))
    config = modulation_config(raw)
    ff = shutil.which('ffmpeg')
    if ff and any(line.startswith(PROVENANCE_TAG + '=') for line in source_metadata(ff, args.video).splitlines()):
        p.error('Input is already modulated. Use the original unmodulated video.')
    cap=cv2.VideoCapture(str(args.video));
    if not cap.isOpened(): raise SystemExit('Cannot open input video')
    fps=cap.get(cv2.CAP_PROP_FPS); count=int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); w=int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)); h=int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    if fps<=0 or count<=0: raise SystemExit('Invalid video metadata')
    events=schedule(config,count/fps)
    half_life = bloom_half_life(config)
    persistence = BloomPersistence(half_life, fps) if half_life else None
    print(f'{count} frames, {fps:g} FPS, {count/fps:.3f}s, {len(events)} effects')
    for t,e,s,a,d,m in events: print(f'{t:9.3f}s -> frame {output_frame(t, fps):5d}  {e:18s} {s:+g}  {"manual" if m else "grid"}')
    if args.dry_run: cap.release(); return
    output=args.output or args.video.with_name(args.video.stem+'_modulated.mp4')
    if output.exists() or output.resolve()==args.video.resolve(): raise SystemExit('Output already exists or matches input')
    if not ff: raise SystemExit('FFmpeg not found on PATH')
    provenance = json.dumps({
        'version': 1, 'source_sha256': digest(args.video),
        'config_sha256': signature(raw), 'schedule_sha256': signature(events),
        'audio_sha256': digest(args.audio) if args.audio else None,
    }, separators=(',', ':'))
    temp = output.with_name(f'.{output.stem}-{uuid4().hex}.partial.mp4')
    cmd=[ff,'-hide_banner','-loglevel','error','-n','-f','rawvideo','-pix_fmt','bgr24','-s',f'{w}x{h}','-r',str(fps),'-i','pipe:0','-i',str(args.audio or args.video),'-map','0:v:0','-map','1:a:0?','-c:v','libx264','-crf',str(args.crf),'-pix_fmt','yuv420p','-c:a','aac','-b:a','320k','-af','apad','-t',str(count/fps),'-metadata',f'{PROVENANCE_TAG}={provenance}',
         '-movflags','+faststart+use_metadata_tags',str(temp)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        i=0
        while True:
            ok,frame=cap.read()
            if not ok: break
            proc.stdin.write(transform(frame,values(events,i/fps,fps),persistence).tobytes()); i+=1
            if i%240==0: print(f'{i}/{count}',flush=True)
        proc.stdin.close()
        if proc.wait()!=0 or i!=count: raise RuntimeError(f'Encoding failed or frame count mismatch: {i}/{count}')
        publish(temp, output)
        print(f'Saved {output}')
    finally:
        cap.release()
        if proc.poll() is None: proc.kill(); proc.wait()
        if temp.exists(): temp.unlink()

if __name__=='__main__': main()

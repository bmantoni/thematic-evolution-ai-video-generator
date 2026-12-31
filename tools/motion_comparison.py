"""Render a synchronized motion chart and side-by-side video from a motion study."""
import argparse
import json
from pathlib import Path
import subprocess

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE = '#0c121d'
WHITE = '#f1f6fa'
MUTED = '#aabbd0'
GOLD = '#ffba72'
TEAL = '#4dded4'
W = 1920
TOP = 64
BOTTOM = 244


def font(size, bold=False):
    for name in (('segoeuib.ttf', 'DejaVuSans-Bold.ttf') if bold else ('segoeui.ttf', 'DejaVuSans.ttf')):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default()


def chart(report, picture_h):
    total = len(report['source'])
    fps = report['original']['fps']
    left, right = 75, W-48
    bottom = TOP+picture_h+BOTTOM
    zero = bottom-50
    def xpos(i):
        return round(left+(right-left)*i/total)
    def ypos(v):
        return round(zero-5*max(0, min(24, v)))
    canvas = Image.new('RGB', (W,bottom), BASE)
    d = ImageDraw.Draw(canvas)
    for x, color, label in [(30,GOLD,'ORIGINAL'),(W//2+30,TEAL,'EASED')]:
        d.ellipse((x,26,x+13,39),fill=color)
        d.text((x+28,14),label,font=font(25,True),fill=color)
    d.text((30,bottom-230),'Outward motion',font=font(25,True),fill=WHITE)
    d.text((W-48,bottom-226),'Source pixels per frame     /     Shaded intervals retimed     /     Dots indicate uncertain tracking',
           font=font(21),fill=MUTED,anchor='ra')
    for a,b in report['windows']:
        d.rectangle((xpos(a*fps),ypos(24),xpos(b*fps),zero),fill='#1d2b3c')
    for n in [0,8,16,24]:
        d.line((left,ypos(n),right,ypos(n)),fill='#354152',width=1)
        d.text((left-15,ypos(n)),str(n)+('+' if n==24 else ''),font=font(18),fill=MUTED,anchor='rm')
    for i in range(0,total+1,max(1,round(fps*max(1,round(total/fps/16))))):
        x=xpos(i)
        d.text((x,zero+10),f'{i/fps:g}s',font=font(19),fill=MUTED,anchor='ma')
    for key,color in [('original',GOLD),('eased',TEAL)]:
        m = np.array(report[key]['motion'])
        prev = None
        for i, sample in enumerate(m):
            y = ypos(np.median(m[max(0,i-1):i+2,0]))
            x = xpos(i+1)
            if sample[2] < .35:
                if i%2==0:
                    d.ellipse((x-2,y-2,x+2,y+2),fill=color)
                prev = None
            else:
                if prev is not None:
                    d.line((prev,(x,y)), fill=color,width=3)
                prev=(x,y)
    return canvas, xpos, zero


def compare(video, directory):
    report = json.loads((directory/'comparison.json').read_text())
    fps = report['original']['fps']
    height = round(W/4*report['original']['height']/report['original']['width'])*2
    bg, xpos, zero = chart(report, height)
    films = [cv2.VideoCapture(str(path)) for path in [video, directory/'eased.mp4']]
    if any(not v.isOpened() or abs(v.get(cv2.CAP_PROP_FPS)-fps)>.001 or
           int(v.get(cv2.CAP_PROP_FRAME_COUNT))!=len(report['source']) for v in films):
        raise ValueError('Mismatched frame counts or rates')
    cmd = ['ffmpeg','-v','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{bg.height}',
           '-r',str(fps),'-i','-','-an','-c:v','libx264','-crf','16','-preset','fast','-threads','6',
           '-pix_fmt','yuv420p','-movflags','+faststart', str(directory/'compare.mp4')]
    clock = font(24,True)
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for i in range(len(report['source'])):
            canvas=bg.copy()
            d = ImageDraw.Draw(canvas)
            for k,v in enumerate(films):
                ok,f = v.read()
                if not ok:
                    raise ValueError('Incomplete video')
                rgb=cv2.cvtColor(cv2.resize(f,(W//2,height),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2RGB)
                canvas.paste(Image.fromarray(rgb),(k*(W//2),TOP))
            now = xpos(i)
            d.line((now,zero-128,now,zero+5),fill=WHITE,width=2)
            d.polygon([(now-6,zero-132),(now+6,zero-132),(now,zero-122)],fill=WHITE)
            d.text((W-32,14),f'{i/fps:05.2f} s',fill=WHITE,font=clock,anchor='ra')
            proc.stdin.write(canvas.tobytes())
    for v in films:
        v.release()
    if proc.returncode:
        raise RuntimeError('Comparison encoding failed')


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video',type=Path)
    parser.add_argument('directory',type=Path)
    args=parser.parse_args()
    compare(args.video,args.directory)

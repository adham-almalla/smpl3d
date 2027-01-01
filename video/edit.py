#!/usr/bin/env python3
"""Cuts the before/after film from captured frames: edit.py FRAMES_DIR OUT.mp4 [--stills]"""
import sys, os, math, json, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); SRC, OUT = sys.argv[1].rstrip('/') + '/', sys.argv[2]
W, H, FPS = 1920, 1080, 30
WX, WY, WW, WH = 128, 112, 1664, 936
BG = (14, 14, 16)
FONT = os.environ['FONT']   # IBMPlexSans-Variable.ttf
def font(size, w='SemiBold'):
    f = ImageFont.truetype(FONT, size); f.set_variation_by_axes([{'Weight': 600 if w == 'SemiBold' else 400, 'Width': 100}.get(a['name'].decode() if isinstance(a['name'], bytes) else a['name'], a['default']) for a in f.get_variation_axes()]); return f
F_CAP, F_BIG, F_SUB, F_SM = font(40), font(112), font(44, 'Regular'), font(26, 'Regular')
ease = lambda u: (lambda x: x * x * (3 - 2 * x))(min(1, max(0, u)))
cache = {}
def win(path):
    if path not in cache:
        if len(cache) > 6: cache.pop(next(iter(cache)))
        cache[path] = Image.open(SRC + path).convert('RGB').resize((WW, WH), Image.LANCZOS)
    return cache[path]
mask = Image.new('L', (WW * 2, WH * 2)); ImageDraw.Draw(mask).rounded_rectangle((0, 0, WW * 2 - 1, WH * 2 - 1), 36, fill=255); mask = mask.resize((WW, WH), Image.LANCZOS)
def centred(d, y, text, f, fill): d.text((W / 2, y), text, font=f, fill=fill, anchor='mm')
def frame(img, caption, cursor=None, press=0, alpha=1):
    c = Image.new('RGB', (W, H), BG); c.paste(img, (WX, WY), mask); d = ImageDraw.Draw(c)
    if caption: centred(d, 58, caption, F_CAP, tuple(int(BG[i] + (245 - BG[i]) * alpha) for i in range(3)))
    if cursor:
        x, y = WX + cursor[0] * WW / 1600, WY + cursor[1] * WH / 900
        if press: 
            o = Image.new('RGBA', c.size, (0, 0, 0, 0)); r = 14 + 22 * press
            ImageDraw.Draw(o).ellipse((x - r, y - r, x + r, y + r), outline=(10, 132, 255, int(255 * (1 - press))), width=5); c.paste(o, (0, 0), o)
        p = [(0, 0), (0, 27), (6.5, 21), (11, 31), (15.5, 29), (11, 19.5), (19.5, 19.5)]
        d = ImageDraw.Draw(c); d.polygon([(x + a * 1.15, y + b * 1.15) for a, b in p], fill=(255, 255, 255), outline=(20, 20, 20), width=2)
    return c
def card(lines, u, extra=None):
    c = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(c); a = ease(u * 5) 
    for y, t, f, col in lines: centred(d, y + 14 * (1 - a), t, f, tuple(int(BG[i] + (col[i] - BG[i]) * a) for i in range(3)))
    return c
WHITE, GREY = (245, 245, 247), (161, 161, 166)
LOGO = Image.open(HERE + '/icon.png').convert('RGBA').resize((190, 190), Image.LANCZOS)
def title(u):
    c = card([(600, 'Smpl3D', F_BIG, WHITE), (712, 'An easier move from Shapr3D to SolidCraft', F_SUB, GREY)], u)
    L = LOGO.copy(); L.putalpha(L.getchannel('A').point(lambda v: int(v * ease(u * 5)))); c.paste(L, (W // 2 - 95, 300), L); return c
def end(u):
    return card([(400, 'Your SolidCraft, still updating.', font(84), WHITE), (520, 'The plugin sits on top, so you keep every new version.', F_SUB, GREY),
                 (690, 'github.com/adham-almalla/smpl3d', font(48), (64, 156, 255)), (960, 'Free and open source. Independent: not affiliated with SolidCraft or Shapr3D.', F_SM, GREY)], u)

frames = []   # functions, one per frame
add = lambda f: frames.append(f)
def sec(s): return int(round(s * FPS))
for i in range(sec(2.8)): add(lambda u=i / sec(2.8): title(u))
marks = {'before': len(frames)}
for i in range(110): add(lambda i=i: frame(win(f'before/{i:03}.png'), 'Before', alpha=ease(i / 10)))
marks['install'] = len(frames)
for i in range(sec(2.6)): add(lambda i=i: frame(win('plugins_page.png'), 'Install the plugin, pick its workspace', alpha=ease(i / 10)))
marks['wipe'] = len(frames)
def wipe(i):
    k = 109 - i; a, b = win(f'before/{k:03}.png'), win(f'after/{k:03}.png'); x = int(WW * (1 - ease((i - 22) / 58)))
    m = a.copy(); m.paste(b.crop((x, 0, WW, WH)), (x, 0)); c = frame(m, None); d = ImageDraw.Draw(c)
    if 0 < x < WW: d.rectangle((WX + x - 2, WY, WX + x + 2, WY + WH), fill=(10, 132, 255))
    t = ease((i - 22) / 58); mix = lambda q: tuple(int(BG[j] + (245 - BG[j]) * q) for j in range(3))
    d.text((WX + 8, 58), 'Before', font=F_CAP, fill=mix(1 - t), anchor='lm'); d.text((WX + WW - 8, 58), 'After', font=F_CAP, fill=mix(min(1, t * 3)), anchor='rm'); return c
for i in range(110): add(lambda i=i: wipe(i))
marks['after'] = len(frames)
for i in range(70): add(lambda i=i: frame(win(f'after/{i:03}.png'), 'Everyday tools, one ribbon', alpha=ease(i / 10)))
marks['flow'] = len(frames)
# workflow: (frame number, caption, seconds, cursor target in 1600x900, click at the end)
B = lambda x: (x * 1600 / 1500, 93 * 1600 / 1500); R = lambda x, y: (x * 1600 / 1500, y * 1600 / 1500)
steps = [(0, 'Draw', .9, B(129), 1), (1, 'Draw', .45, None, 0), (2, 'Draw', .8, R(1446, 534), 1), (3, 'Draw', .6, B(299), 1),
         (4, 'Extrude', .8, R(700, 500), 1)] + [(n, 'Extrude', .1, None, 0) for n in range(7, 22)] + [(21, 'Extrude', .8, R(1446, 534), 1), (22, 'Extrude', .7, B(406), 1),
         (23, 'Fillet', .8, R(804, 594), 1)] + [(n, 'Fillet', .13, None, 0) for n in range(25, 35)] + [(34, 'Fillet', .8, R(1446, 472), 1), (35, 'Fillet', .7, B(1308), 1),
         (36, 'Look', .8, R(1405, 359), 1), (37, 'Look', .9, R(1349, 532), 1), (38, 'Look', .9, None, 0)]
pos, cap0 = R(1000, 620), None
for n, cap, s, target, click in steps:
    k = sec(s); tgt = target or pos
    for i in range(k):
        move = k - 7 if click else k; u = ease(i / max(1, move)); pr = (i - move) / 7 if click and i >= move else 0
        c = (pos[0] + (tgt[0] - pos[0]) * u, pos[1] + (tgt[1] - pos[1]) * u); al = ease(i / 8) if cap != cap0 else 1
        add(lambda n=n, cap=cap, c=c, pr=pr, al=al: frame(win(f'flow/{n:03}.png'), cap, c, pr, al))
    pos, cap0 = tgt, cap
marks['orbit'] = len(frames)
for i in range(75): add(lambda i=i: frame(win(f'end/{i:03}.png'), 'Every step stays editable', alpha=ease(i / 10)))
marks['end'] = len(frames)
for i in range(sec(4.2)): add(lambda u=i / sec(4.2): end(u))
TOTAL = len(frames) / FPS; print({k: round(v / FPS, 2) for k, v in marks.items()}, 'total', TOTAL)
CUTS = [marks['before'], marks['install'], marks['wipe'], marks['orbit'], marks['end']]   # short dissolves

def render(i):
    for c in CUTS:
        if c <= i < c + 9: return Image.blend(frames[c - 1](), frames[i](), (i - c + 1) / 10)
    im = frames[i]()
    if i > len(frames) - 15: im = Image.blend(Image.new('RGB', (W, H), (0, 0, 0)), im, (len(frames) - 1 - i) / 14)
    return im

if '--stills' in sys.argv:
    os.makedirs(OUT, exist_ok=True)
    for j, i in enumerate([40, 120, 230, 330, 430, *range(marks['flow'] + 20, marks['orbit'], 42), marks['orbit'] + 40, len(frames) - 40]): render(i).resize((640, 360)).save(f'{OUT}/{j:02}.png')
    sys.exit()

# Music: soft pads and a low note under each chord. No ticks, no effects.
SR = 48000; n = int(TOTAL * SR); mix = np.zeros((n, 2)); rng = np.random.default_rng(5)
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
chords = [(45, 57, 60, 64, 71), (41, 53, 57, 60, 67), (48, 55, 60, 64, 71), (43, 55, 59, 62, 69)]; bar = TOTAL / 8
for b in range(8):
    t0 = b * bar; L = int((bar + 2.2) * SR); t = np.arange(L) / SR
    env = np.minimum(1, t / 1.6) * np.minimum(1, np.maximum(0, (bar + 2.2 - t) / 2.2))
    for q, m in enumerate(chords[b % 4] + ((76,) if b >= 3 else ())):
        for det in (-.07, 0, .07):
            ph = rng.uniform(0, 6.28); f = hz(m) * 2 ** (det / 12); s = sum(np.sin(2 * math.pi * f * h * t + ph * h) / h ** 2.1 for h in range(1, 6))
            s *= env * (.05 if q else .085) * (1 + .15 * np.sin(2 * math.pi * .13 * t + ph)); pan = .5 + .35 * math.sin(ph)
            i0 = int(t0 * SR); e = min(n, i0 + L); mix[i0:e, 0] += s[:e - i0] * (1 - pan); mix[i0:e, 1] += s[:e - i0] * pan
fade = np.minimum(1, np.arange(n) / SR / 1.0) * np.minimum(1, (n - np.arange(n)) / SR / 2.5)
mix *= fade[:, None]; mix *= .42 / np.abs(mix).max()
wav = OUT[:-4] + '.wav'; w = wave.open(wav, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype('<i2').tobytes()); w.close()
ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', wav, '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
for i in range(len(frames)): ff.stdin.write(render(i).tobytes())
ff.stdin.close(); ff.wait(); os.remove(wav)

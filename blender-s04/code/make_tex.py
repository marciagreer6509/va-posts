# Story 4 textures (Pillow): chip faces, roulette table layout, slot-machine screens.
import math, os, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
D = os.path.dirname(os.path.abspath(__file__))
FB = '/usr/share/fonts/opentype/inter/Inter-Bold.otf'
FX = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
FS = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
def font(p, s):
    try: return ImageFont.truetype(p, s)
    except Exception: return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', s)

CHIPS = {'10': (24, 70, 170), '100': (18, 18, 20), '25': (20, 120, 60), '5': (175, 22, 30), '1': (225, 225, 220)}

def chip(label, col, n=1024):
    """top face: base colour, 6 edge inserts, inner ring, centre inlay with the value"""
    im = Image.new('RGB', (n, n), col); d = ImageDraw.Draw(im); c = n / 2; R = n / 2
    ins = (240, 240, 235) if sum(col) < 600 else (30, 60, 150)
    for k in range(6):                                   # edge spots (match the side stripes)
        a0 = k * 60 - 9; d.pieslice([0, 0, n, n], a0, a0 + 18, fill=ins)
    d.ellipse([c - R * 0.80, c - R * 0.80, c + R * 0.80, c + R * 0.80], fill=col)
    d.ellipse([c - R * 0.72, c - R * 0.72, c + R * 0.72, c + R * 0.72], outline=ins, width=int(n * 0.012))
    for k in range(24):                                  # dashed inner ring
        a = math.radians(k * 15); r1, r2 = R * 0.64, R * 0.70
        d.line([c + r1 * math.cos(a), c + r1 * math.sin(a), c + r2 * math.cos(a), c + r2 * math.sin(a)], fill=ins, width=int(n * 0.01))
    inl = (236, 232, 220); d.ellipse([c - R * 0.56, c - R * 0.56, c + R * 0.56, c + R * 0.56], fill=inl)
    d.ellipse([c - R * 0.53, c - R * 0.53, c + R * 0.53, c + R * 0.53], outline=col, width=int(n * 0.008))
    f = font(FX, int(n * (0.30 if len(label) < 3 else 0.22))); t = '$' + label if len(label) < 3 else label
    w = d.textlength(t, font=f); d.text((c - w / 2, c - n * 0.19), t, font=f, fill=col)
    f2 = font(FB, int(n * 0.055)); s = 'CASINO'; w = d.textlength(s, font=f2); d.text((c - w / 2, c + n * 0.15), s, font=f2, fill=col)
    im = im.filter(ImageFilter.GaussianBlur(0.6)); im.save(os.path.join(D, f'chip_{label}.png'))

RED = {1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36}
def layout(W=4096, H=1700):
    """American single-table layout, printed white on green felt (alpha = ink), used as a mask in the felt shader"""
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); ink = (245, 242, 230, 255); lw = 7
    x0, y0, cw, ch = 520, 120, 250, 330          # number grid: 12 columns x 3 rows
    f = font(FB, 120); fs = font(FB, 74)
    # 0 / 00 at the left
    d.polygon([(x0, y0), (x0, y0 + ch * 1.5), (x0 - 300, y0 + ch * 1.5), (x0 - 380, y0 + ch * 0.75), (x0 - 300, y0)], outline=ink, width=lw)
    d.polygon([(x0, y0 + ch * 1.5), (x0, y0 + ch * 3), (x0 - 300, y0 + ch * 3), (x0 - 380, y0 + ch * 2.25), (x0 - 300, y0 + ch * 1.5)], outline=ink, width=lw)
    for t, yy in (('0', y0 + ch * 0.75), ('00', y0 + ch * 2.25)):
        w = d.textlength(t, font=f); d.text((x0 - 200 - w / 2, yy - 70), t, font=f, fill=ink)
    for col in range(12):
        for row in range(3):
            n = col * 3 + (3 - row); x, y = x0 + col * cw, y0 + row * ch
            d.rectangle([x, y, x + cw, y + ch], outline=ink, width=lw)
            rr = 92; cx, cy = x + cw / 2, y + ch / 2
            fillc = (178, 24, 30, 255) if n in RED else (14, 14, 16, 255)
            d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=fillc)
            w = d.textlength(str(n), font=f); d.text((cx - w / 2, cy - 72), str(n), font=f, fill=ink)
    xe = x0 + 12 * cw
    for row in range(3):                           # 2 to 1
        d.rectangle([xe, y0 + row * ch, xe + 230, y0 + (row + 1) * ch], outline=ink, width=lw)
        w = d.textlength('2 to 1', font=fs); d.text((xe + 115 - w / 2, y0 + row * ch + ch / 2 - 40), '2 to 1', font=fs, fill=ink)
    y1 = y0 + 3 * ch; h1 = 200
    for k, t in enumerate(('1st 12', '2nd 12', '3rd 12')):
        d.rectangle([x0 + k * 4 * cw, y1, x0 + (k + 1) * 4 * cw, y1 + h1], outline=ink, width=lw)
        w = d.textlength(t, font=f); d.text((x0 + (k * 4 + 2) * cw - w / 2, y1 + 30), t, font=f, fill=ink)
    y2 = y1 + h1; h2 = 330
    labels = ['1 to 18', 'EVEN', 'RED', 'BLACK', 'ODD', '19 to 36']
    for k, t in enumerate(labels):
        x = x0 + k * 2 * cw; d.rectangle([x, y2, x + 2 * cw, y2 + h2], outline=ink, width=lw); cx, cy = x + cw, y2 + h2 / 2
        if t in ('RED', 'BLACK'):
            fillc = (178, 24, 30, 255) if t == 'RED' else (14, 14, 16, 255)
            d.polygon([(cx - 200, cy), (cx, cy - 120), (cx + 200, cy), (cx, cy + 120)], fill=fillc, outline=ink)
        else:
            w = d.textlength(t, font=fs); d.text((cx - w / 2, cy - 40), t, font=fs, fill=ink)
    im.save(os.path.join(D, 'layout.png'))
    meta = dict(W=W, H=H, red_center=(x0 + 2 * 2 * cw + cw, y2 + h2 / 2), black_center=(x0 + 3 * 2 * cw + cw, y2 + h2 / 2))
    print('layout', meta)

def slot_screen(seed, n=(768, 1024)):
    """slot machine screen: 3 reels of symbols under a lit top glass"""
    random.seed(seed); W, H = n; im = Image.new('RGB', (W, H), (8, 6, 20)); d = ImageDraw.Draw(im)
    top = [(255, 40, 120), (40, 200, 255), (255, 190, 30), (150, 60, 255)][seed % 4]
    for y in range(int(H * 0.32)):                     # top glass gradient with title
        k = y / (H * 0.32); d.line([0, y, W, y], fill=tuple(int(c * (0.35 + 0.65 * (1 - k))) for c in top))
    t = random.choice(['LUCKY 7', 'GOLD RUSH', 'MEGA', 'JACKPOT', 'DIAMOND', 'FIRE 777']); f = font(FX, 110)
    w = d.textlength(t, font=f); d.text((W / 2 - w / 2, H * 0.10), t, font=f, fill=(255, 250, 230))
    syms = ['7', 'BAR', '$', 'x2', '*', '7', 'BAR']; cols = [(230, 30, 40), (240, 240, 240), (60, 220, 90), (255, 200, 40), (90, 160, 255)]
    rw = W / 3
    for r in range(3):
        x = r * rw; d.rectangle([x + 14, H * 0.36, x + rw - 14, H * 0.86], fill=(245, 242, 235))
        for k in range(3):
            s = random.choice(syms); c = random.choice(cols); fs = font(FX, 120 if len(s) == 1 else 76)
            w = d.textlength(s, font=fs); d.text((x + rw / 2 - w / 2, H * (0.39 + 0.16 * k)), s, font=fs, fill=c)
    d.rectangle([0, H * 0.88, W, H], fill=(20, 16, 40)); f2 = font(FB, 46)
    d.text((30, H * 0.90), 'CREDIT 0', font=f2, fill=(255, 80, 60)); d.text((W * 0.55, H * 0.90), 'BET 5', font=f2, fill=(255, 200, 60))
    im.save(os.path.join(D, f'slot_{seed}.png'))

if __name__ == '__main__':
    for k, c in CHIPS.items(): chip(k, c)
    layout()
    for s in range(8): slot_screen(s)
    print('ok', sorted(os.listdir(D)))

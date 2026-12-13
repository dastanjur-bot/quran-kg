# Daily ayah poster for @quran_kgz (runs on GitHub Actions).
# MODE=daily  -> image of today's ayah + caption + buttons, sent to the channel
# MODE=promo  -> app announcement with an "open app" button
# MODE=test   -> only renders images into out/ (nothing is sent)
import json, os, random, datetime, math, sys
from PIL import Image, ImageDraw, ImageFont, features

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_AR = os.path.join(ROOT, 'fonts', 'hafs.otf')
FONT_B = os.path.join(ROOT, 'fonts', 'Inter-Bold.otf')
FONT_M = os.path.join(ROOT, 'fonts', 'Inter-Medium.otf')
CHAT = os.environ.get('CHAT', '@quran_kgz')
BOT = 'quran_kgz_bot'
START = datetime.date(2026, 10, 30)
# Tawhid series: posts every other day starting from this date (10:00 Bishkek)
T0 = datetime.date(2026, 12, 14)
G1, G2 = (10, 38, 30), (24, 74, 59)
GOLD, CREAM, SOFT = (214, 180, 110), (243, 236, 216), (190, 205, 195)
AN = '٠١٢٣٤٥٦٧٨٩'

if not features.check('raqm'):
    sys.exit('Pillow is missing raqm: Arabic text would be broken')


PALETTES = [  # (dark, light, accent)
    ((10, 38, 30), (24, 74, 59), (214, 180, 110)),     # emerald
    ((8, 20, 48), (22, 48, 96), (222, 190, 120)),      # night blue
    ((48, 12, 20), (92, 28, 40), (226, 188, 120)),     # burgundy
    ((6, 40, 46), (16, 84, 90), (220, 196, 132)),      # teal
    ((30, 16, 50), (64, 36, 96), (224, 192, 128)),     # purple
    ((22, 22, 26), (52, 50, 56), (212, 178, 106)),     # charcoal
    ((44, 28, 14), (96, 64, 32), (236, 204, 140)),     # desert
]


def _lerp(a, b, t):
    return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3))


def _star8(d, cx, cy, r, col, wdt):
    for rot in (0, math.pi / 4):
        pts = [(cx + r * math.cos(rot + k * math.pi / 2), cy + r * math.sin(rot + k * math.pi / 2)) for k in range(4)]
        d.polygon(pts, outline=col, width=wdt)


def _pat_star8(d, w, h, col):
    st = 135
    for y in range(-st, h + st, st):
        for x in range(-st, w + st, st):
            _star8(d, x, y, st * 0.5, col, 2)
            d.ellipse([x - 6, y - 6, x + 6, y + 6], outline=col, width=2)
            _star8(d, x + st / 2, y + st / 2, st * 0.22, col, 1)


def _pat_hex(d, w, h, col):
    # hexagons with 6-petal flowers (no hexagram)
    r = 70
    dx, dy = r * math.sqrt(3), r * 1.5
    for j in range(-1, int(h / dy) + 2):
        for i in range(-1, int(w / dx) + 2):
            cx, cy = i * dx + (dx / 2 if j % 2 else 0), j * dy
            hexp = [(cx + r * math.cos(math.pi / 6 + k * math.pi / 3), cy + r * math.sin(math.pi / 6 + k * math.pi / 3)) for k in range(6)]
            d.polygon(hexp, outline=col, width=1)
            pr = r * 0.42
            for k in range(6):
                a = k * math.pi / 3
                px, py = cx + pr * math.cos(a), cy + pr * math.sin(a)
                d.ellipse([px - pr, py - pr, px + pr, py + pr], outline=col, width=1)
            d.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=col)


def _pat_rosette(d, w, h, col):
    cx, cy = w / 2, h * 0.45
    for R in range(80, int(max(w, h) * 0.8), 70):
        n = 12 + (R // 140) * 12
        for k in range(n):
            a = 2 * math.pi * k / n
            x, y = cx + R * math.cos(a), cy + R * math.sin(a)
            rr = R * math.pi / n
            d.ellipse([x - rr, y - rr, x + rr, y + rr], outline=col, width=1)
    _star8(d, cx, cy, 70, col, 2)


def _pat_lattice(d, w, h, col):
    st = 90
    for y in range(-st, h + st, st):
        for x in range(-st, w + st, st):
            q = st / 2
            d.polygon([(x, y - q), (x + q, y), (x, y + q), (x - q, y)], outline=col, width=1)
            d.arc([x - q, y - q, x + q, y + q], 0, 360, fill=col, width=1)
            d.line([(x - q, y), (x + q, y)], fill=col, width=1)
            d.line([(x, y - q), (x, y + q)], fill=col, width=1)


def _mosque(d, w, h, col):
    base = h - 40
    d.rectangle([0, base - 40, w, h], fill=col)
    for cx, r in [(w * 0.5, 120), (w * 0.3, 70), (w * 0.7, 70), (w * 0.14, 45), (w * 0.86, 45)]:
        d.rectangle([cx - r, base - 40 - r * 0.9, cx + r, base - 40], fill=col)
        d.ellipse([cx - r, base - 40 - r * 1.9, cx + r, base - 40 - r * 0.1], fill=col)
        d.line([(cx, base - 40 - r * 1.9), (cx, base - 40 - r * 1.9 - 30)], fill=col, width=4)
    for mx in (w * 0.06, w * 0.94, w * 0.38, w * 0.62):
        tall = 380 if mx in (w * 0.06, w * 0.94) else 300
        d.rectangle([mx - 12, base - tall, mx + 12, base], fill=col)
        d.polygon([(mx - 16, base - tall), (mx + 16, base - tall), (mx, base - tall - 50)], fill=col)


def _crescent(d, x, y, r, col, bgc):
    d.ellipse([x - r, y - r, x + r, y + r], fill=col)
    d.ellipse([x - r + r * 0.45, y - r - r * 0.15, x + r + r * 0.45, y + r - r * 0.15], fill=bgc)


PATTERNS = [_pat_star8, _pat_hex, _pat_rosette, _pat_lattice]


def bg(w, h, k=0):
    dark, light, acc = PALETTES[k % len(PALETTES)]
    im = Image.new('RGB', (w, h), dark)
    d = ImageDraw.Draw(im)
    cx, cy, R = w / 2, h * 0.42, math.hypot(w, h) / 1.6
    for r in range(int(R), 0, -6):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=_lerp(light, dark, r / R))
    lay = Image.new('L', (w, h), 0)
    ld = ImageDraw.Draw(lay)
    PATTERNS[(k // len(PALETTES) + k) % len(PATTERNS)](ld, w, h, 255)
    im.paste(Image.new('RGB', (w, h), acc), (0, 0), lay.point(lambda v: int(v * 0.17)))
    if k % 3 == 1:
        sil = Image.new('L', (w, h), 0)
        _mosque(ImageDraw.Draw(sil), w, h, 255)
        im.paste(Image.new('RGB', (w, h), _lerp(dark, (0, 0, 0), 0.35)), (0, 0), sil.point(lambda v: int(v * 0.55)))
    if k % 3 == 2:
        _crescent(ImageDraw.Draw(im), w - 150, 150, 34, _lerp(acc, dark, 0.45), dark)
    # soft dark panel behind the text so any pattern stays readable
    pan = Image.new('L', (w, h), 0)
    ImageDraw.Draw(pan).rounded_rectangle([90, 150, w - 90, h - 190], radius=40, fill=255)
    from PIL import ImageFilter
    pan = pan.filter(ImageFilter.GaussianBlur(40)).point(lambda v: int(v * 0.45))
    im.paste(Image.new('RGB', (w, h), dark), (0, 0), pan)
    return im


def frame(d, w, h, s):
    d.rectangle([int(26 * s), int(26 * s), w - int(26 * s), h - int(26 * s)], outline=GOLD, width=max(2, int(3 * s)))
    d.rectangle([int(38 * s), int(38 * s), w - int(38 * s), h - int(38 * s)], outline=(120, 100, 60), width=max(1, int(1 * s)))


def wrap(d, text, font, maxw, rtl=False):
    words, lines, cur = text.split(), [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=font, direction='rtl' if rtl else None) <= maxw:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def ayah_image(n, a, ar_full, kg, name, path, ref=None, k=0):
    W = H = 1080
    im = bg(W, H, k)
    GOLD = PALETTES[k % len(PALETTES)][2]
    d = ImageDraw.Draw(im)
    frame(d, W, H, 1.6)
    fl = ImageFont.truetype(FONT_B, 30)
    d.text((W / 2, 108), 'ТАУХИД АЯТЫ', font=fl, fill=GOLD, anchor='mm')
    maxw = W - 220
    # fit Arabic + Kyrgyz into the middle area (y 160..900)
    for sa, sk in [(64, 40), (58, 37), (52, 34), (46, 31), (42, 28), (38, 26), (34, 24), (31, 22), (28, 20), (26, 19)]:
        fa = ImageFont.truetype(FONT_AR, sa)
        fk = ImageFont.truetype(FONT_M, sk)
        la = wrap(d, ar_full, fa, maxw, rtl=True)
        lk = wrap(d, kg, fk, maxw)
        ha, hk = len(la) * sa * 1.75, len(lk) * sk * 1.42
        total = ha + 70 + hk
        if total <= 720:
            break
    y = 160 + (740 - total) / 2
    for ln in la:
        d.text((W / 2, y + sa * 0.85), ln, font=fa, fill=GOLD, anchor='mm', direction='rtl')
        y += sa * 1.75
    y += 20
    d.line([(W / 2 - 110, y + 14), (W / 2 + 110, y + 14)], fill=GOLD, width=2)
    d.ellipse([W / 2 - 6, y + 8, W / 2 + 6, y + 20], fill=GOLD)
    y += 50
    for ln in lk:
        d.text((W / 2, y + sk * 0.7), ln, font=fk, fill=CREAM, anchor='mm')
        y += sk * 1.42
    fr = ImageFont.truetype(FONT_B, 32)
    d.text((W / 2, 948), f'«{name}» сүрөсү, {n}:{ref or a}', font=fr, fill=CREAM, anchor='mm')
    fs = ImageFont.truetype(FONT_M, 24)
    d.text((W / 2, 992), 'Курандын кыргызча мааниси · @quran_kgz', font=fs, fill=SOFT, anchor='mm')
    im.save(path, quality=92)


def promo_image(path):
    W, H, s = 1280, 720, 2
    im = bg(W, H)
    d = ImageDraw.Draw(im)
    frame(d, W, H, 1.2)
    d.text((W / 2, 175), 'القرآن الكريم', font=ImageFont.truetype(FONT_AR, 120), fill=GOLD, anchor='mm', direction='rtl')
    d.text((W / 2, 350), 'Курандын кыргызча мааниси', font=ImageFont.truetype(FONT_B, 66), fill=CREAM, anchor='mm')
    d.line([(W / 2 - 180, 425), (W / 2 + 180, 425)], fill=GOLD, width=3)
    d.ellipse([W / 2 - 9, 416, W / 2 + 9, 434], fill=GOLD)
    fm = ImageFont.truetype(FONT_M, 40)
    d.text((W / 2, 500), 'Арабча текст · кыргызча жана орусча мааниси', font=fm, fill=SOFT, anchor='mm')
    d.text((W / 2, 562), 'Шейх Махер аль-Муайклинин окуусу · 114 сүрө', font=fm, fill=SOFT, anchor='mm')
    im.save(path, quality=92)


def candidates():
    idx = json.load(open(os.path.join(ROOT, 'data', 'index.json'), encoding='utf-8'))
    out = []
    for s in idx:
        d = json.load(open(os.path.join(ROOT, 'data', f's{s["n"]}.json'), encoding='utf-8'))
        for i, ar, kg, ru in d['ayat']:
            if 40 <= len(kg) <= 330 and len(ar) <= 260:
                out.append((s['n'], i, ar, kg, d['kg']))
    random.Random(2026).shuffle(out)
    return out


def tawhid():
    out = []
    for ln in open(os.path.join(ROOT, 'data', 'tawhid.txt'), encoding='utf-8'):
        ln = ln.split('#')[0].strip()
        if not ln:
            continue
        s, a = ln.split(':')
        a1, a2 = (a.split('-') + [a])[:2]
        n = int(s)
        d = json.load(open(os.path.join(ROOT, 'data', f's{n}.json'), encoding='utf-8'))
        ay = {x[0]: x for x in d['ayat']}
        rng = range(int(a1), int(a2) + 1)
        ar = ' '.join(ay[i][1].replace('۞', '').strip() + ' ' + ''.join(AN[int(c)] for c in str(i)) for i in rng)
        kg = ' '.join(ay[i][2] for i in rng)
        ref = a1 if a1 == a2 else f'{a1}-{a2}'
        out.append((n, int(a1), ref, ar, kg, d['kg']))
    return out


def send(method, files=None, **data):
    import requests
    tok = os.environ['BOT_TOKEN']
    r = requests.post(f'https://api.telegram.org/bot{tok}/{method}', data=data, files=files, timeout=60)
    print(method, r.status_code, r.text[:300])
    r.raise_for_status()
    return r.json()


def main():
    mode = os.environ.get('MODE', 'daily')
    os.makedirs(os.path.join(ROOT, 'out'), exist_ok=True)
    if mode in ('daily', 'test'):
        # GitHub starts scheduled runs hours late, so runs start early and wait for 04:00 UTC (10:00 Bishkek)
        now = datetime.datetime.utcnow()
        slot = datetime.datetime.combine(now.date(), datetime.time(4, 0))
        if now.hour >= 20:
            slot += datetime.timedelta(days=1)
        today = slot.date()
        day = (today - T0).days
        last = open(os.path.join(ROOT, 'last_post.txt')).read().strip() if os.path.exists(os.path.join(ROOT, 'last_post.txt')) else ''
        if mode == 'daily' and (day < 0 or day % 2):
            print('not a posting day (every other day)', today)
            return
        if mode == 'daily' and last.startswith(today.isoformat()):
            print('already posted today', today)
            return
        wait = (slot - datetime.datetime.utcnow()).total_seconds()
        if mode == 'daily' and wait > 0:
            print('waiting', int(wait), 's until', slot)
            import time
            time.sleep(wait)
        c = tawhid()
        n, a, ref, ar, kg, name = c[(max(day, 0) // 2) % len(c)]
        p = os.path.join(ROOT, 'out', f'ayah_{n}_{ref}.jpg')
        ayah_image(n, a, ar, kg, name, p, ref, k=max(day, 0) // 2)
        caption = f'📖 Таухид аяты\n\n{kg}\n\n— «{name}» сүрөсү, {n}:{ref}\n\n📢 @quran_kgz'
        if len(caption) > 1024:
            caption = f'📖 Таухид аяты\n\n{kg[:1024 - 120].rsplit(" ", 1)[0]}…\n\n— «{name}» сүрөсү, {n}:{ref}\n\n📢 @quran_kgz'
        kb = {'inline_keyboard': [
            [{'text': '📖 Тиркемеде окуу жана угуу', 'url': f'https://t.me/{BOT}?startapp=s{n}-{a}'}],
            [{'text': '📢 Канал: Курандын кыргызча мааниси', 'url': 'https://t.me/quran_kgz'}]]}
        print('ayah', n, ref, len(c), 'in tawhid list')
        if mode == 'daily':
            with open(p, 'rb') as f:
                send('sendPhoto', files={'photo': f}, chat_id=CHAT, caption=caption, reply_markup=json.dumps(kb))
            open(os.path.join(ROOT, 'out', 'posted'), 'w').write(today.isoformat())
    if mode in ('promo', 'test'):
        p = os.path.join(ROOT, 'out', 'promo.jpg')
        promo_image(p)
        caption = ('📖 Курандын кыргызча мааниси — эми Telegram тиркемесинде!\n\n'
                   'Арабча текст, кыргызча жана орусча мааниси, Шейх Махер аль-Муайклинин окуусу — бир жерде.\n\n'
                   '▶️ Ар бир аятты угуу, окулуп жаткан аят белгиленип турат\n'
                   '⭐ Аяттарды сактоо\n🔍 Котормодон сөз издөө\n\n'
                   '👇 Төмөнкү баскычты басып ачыңыз')
        kb = {'inline_keyboard': [[{'text': '📖 Тиркемени ачуу', 'url': f'https://t.me/{BOT}?startapp'}]]}
        if mode == 'promo':
            with open(p, 'rb') as f:
                send('sendPhoto', files={'photo': f}, chat_id=CHAT, caption=caption, reply_markup=json.dumps(kb))


if __name__ == '__main__':
    main()

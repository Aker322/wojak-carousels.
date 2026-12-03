"""Gentleman noir carousel renderer: full-bleed ink illustration + serif text.
python3 gent.py spec.json outdir
"""
import json, os, re, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

W, H = 1080, 1350
G = '/usr/share/fonts/truetype/google-fonts/ofl/'
SERIF_B = G + 'crimsontext/CrimsonText-Bold.ttf'
SERIF_I = G + 'crimsontext/CrimsonText-BoldItalic.ttf'
SERIF_R = G + 'crimsontext/CrimsonText-Regular.ttf'
SANS = G + 'montserrat/Montserrat[wght].ttf'
CREAM = (242, 234, 218)
GOLD = (214, 178, 106)
INK = (12, 11, 10)
HANDLE = '@dailytipsonself'
HERE = os.path.dirname(os.path.abspath(__file__))


def sans(size, weight=600):
    f = ImageFont.truetype(SANS, size)
    try:
        f.set_variation_by_axes([weight])
    except Exception:
        pass
    return f


def cover_fit(im):
    s = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x, y = (im.width - W) // 2, (im.height - H) // 2
    im = im.crop((x, y, x + W, y + H)).convert('L')
    im = im.filter(ImageFilter.UnsharpMask(radius=2, percent=90, threshold=2))
    im = ImageEnhance.Contrast(im).enhance(1.08)
    # warm paper tint for the whites
    return Image.merge('RGB', [im.point(lambda v: v * c / 255) for c in (246, 240, 228)])


def gradient(img, top_h, strength=235):
    g = Image.new('L', (1, H))
    for y in range(H):
        a = strength * max(0, 1 - y / top_h) ** 1.2 if y < top_h else 0
        g.putpixel((0, y), int(a))
    g = g.resize((W, H))
    img.paste(INK, (0, 0), g)
    b = Image.new('L', (1, H))
    for y in range(H):
        t = (y - (H - 260)) / 260
        b.putpixel((0, y), int(200 * max(0, t) ** 1.5) if t > 0 else 0)
    img.paste(INK, (0, 0), b.resize((W, H)))


def tokens(text):
    out, hi = [], False
    for part in re.split(r'(\*)', text):
        if part == '*':
            hi = not hi
            continue
        for w in part.split(' '):
            if w:
                out.append((w, hi))
    return out


def wrap_rich(d, text, font, hfont, maxw):
    lines, cur, curw = [], [], 0
    sp = d.textlength(' ', font=font)
    for w, hi in tokens(text):
        f = hfont if hi else font
        ww = d.textlength(w, font=f)
        if cur and curw + sp + ww > maxw:
            lines.append(cur); cur, curw = [], 0
        cur.append((w, hi, ww)); curw += (sp if len(cur) > 1 else 0) + ww
    if cur:
        lines.append(cur)
    return lines, sp


def draw_rich(d, text, y, size, maxw=920, color=CREAM, align='center', lh=1.08):
    font = ImageFont.truetype(SERIF_B, size)
    hfont = ImageFont.truetype(SERIF_I, size)
    lines, sp = wrap_rich(d, text, font, hfont, maxw)
    n0, mw = len(lines), maxw
    while mw > 300:
        l2, _ = wrap_rich(d, text, font, hfont, mw - 10)
        if len(l2) > n0:
            break
        lines, mw = l2, mw - 10
    for ln in lines:
        tw = sum(w for _, _, w in ln) + sp * (len(ln) - 1)
        x = (W - tw) / 2 if align == 'center' else 80
        for word, hi, ww in ln:
            d.text((x + 2, y + 3), word, font=hfont if hi else font, fill=(0, 0, 0))
            d.text((x, y), word, font=hfont if hi else font, fill=GOLD if hi else color)
            x += ww + sp
        y += int(size * lh)
    return y


def _wrap(d, text, font, maxw):
    lines, cur = [], ''
    for w in text.split():
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=font) > maxw and cur:
            lines.append(cur); cur = w
        else:
            cur = t
    lines.append(cur)
    return lines


def draw_plain(d, text, y, font, color, maxw=900, lh=1.3, measure=False):
    lines = _wrap(d, text, font, maxw)
    mw = maxw
    while mw > 300 and len(_wrap(d, text, font, mw - 10)) == len(lines):
        mw -= 10
    lines = _wrap(d, text, font, mw)
    if measure:
        return y + int(font.size * lh) * len(lines)
    for ln in lines:
        tw = d.textlength(ln, font=font)
        d.text(((W - tw) / 2 + 2, y + 2), ln, font=font, fill=(0, 0, 0))
        d.text(((W - tw) / 2, y), ln, font=font, fill=color)
        y += int(font.size * lh)
    return y


def label(d, text, y, color=GOLD, size=26):
    f = sans(size, 700)
    spaced = ' '.join(text)
    tw = d.textlength(spaced, font=f)
    d.text(((W - tw) / 2, y), spaced, font=f, fill=color)
    ly = y + size // 2 + 2
    d.line(((W - tw) / 2 - 90, ly, (W - tw) / 2 - 24, ly), fill=color, width=2)
    d.line(((W + tw) / 2 + 24, ly, (W + tw) / 2 + 90, ly), fill=color, width=2)
    return y + size + 26


def footer(d, i, n, swipe=False):
    f = sans(24, 500)
    d.text((60, H - 70), HANDLE, font=f, fill=CREAM)
    t = f'{i}/{n}'
    d.text((W - 60 - d.textlength(t, font=f), H - 70), t, font=f, fill=CREAM)
    if swipe and not os.environ.get('NO_SWIPE'):
        s = 'SWIPE  →'
        fs = sans(24, 700)
        d.text(((W - d.textlength(s, font=fs)) / 2, H - 72), s, font=fs, fill=GOLD)


def frame(d):
    d.rectangle((28, 28, W - 29, H - 29), outline=GOLD, width=2)


def render(spec, out):
    os.makedirs(out, exist_ok=True)
    n = len(spec)
    for i, s in enumerate(spec, 1):
        k = s['kind']
        img = Image.new('RGB', (W, H), INK)
        d = ImageDraw.Draw(img)
        if s.get('img'):
            # measure the text block on a scratch canvas
            scratch = ImageDraw.Draw(Image.new('RGB', (W, H)))
            if k == 'cover':
                ty = draw_rich(scratch, s['title'], label(scratch, s['kicker'], 110) + 6, s.get('size', 96), maxw=940)
            else:
                ty = draw_rich(scratch, s['head'], label(scratch, s['label'], 110) + 4, s.get('size', 76), maxw=920)
                ty = draw_plain(scratch, s['sub'], ty + 18, ImageFont.truetype(SERIF_R, s.get('subsize', 38)), CREAM, measure=True)
            top = max(0, ty - 50 + s.get('nudge', 0))
            art = cover_fit(Image.open(os.path.join(HERE, s['img'])))
            ct = s.get('crop_top', 0)
            img.paste(art.crop((0, ct, W, H - top + ct)), (0, top))
            fade = Image.new('L', (1, H))
            for yy in range(H):
                t = (yy - top - 30) / 230
                fade.putpixel((0, yy), 255 if t <= 0 else int(255 * max(0, 1 - t) ** 1.4))
            img.paste(INK, (0, 0), fade.resize((W, H)))
            b = Image.new('L', (1, H))
            for yy in range(H):
                t = (yy - (H - 220)) / 220
                b.putpixel((0, yy), int(190 * t ** 1.5) if t > 0 else 0)
            img.paste(INK, (0, 0), b.resize((W, H)))
            d = ImageDraw.Draw(img)
        frame(d)
        if k == 'cover':
            y = label(d, s['kicker'], 110)
            draw_rich(d, s['title'], y + 6, s.get('size', 96), maxw=940)
        elif k == 'rule':
            y = label(d, s['label'], 110)
            y = draw_rich(d, s['head'], y + 4, s.get('size', 76), maxw=920)
            draw_plain(d, s['sub'], y + 18, ImageFont.truetype(SERIF_R, s.get('subsize', 38)), CREAM)
        elif k == 'statement':
            f = ImageFont.truetype(SERIF_I, 40)
            y = 470
            y = draw_plain(d, s['pre'], y, f, (190, 180, 165))
            draw_rich(d, s['text'], y + 30, s.get('size', 78), maxw=900)
        elif k == 'end':
            y = label(d, s.get('kicker', 'GENTLEMAN RULES'), 430)
            y = draw_rich(d, s['head'], y + 10, s.get('size', 84), maxw=900)
            fb = sans(34, 700)
            t = f'Follow {HANDLE}'
            tw = d.textlength(t, font=fb)
            bx, by = (W - tw) / 2 - 40, y + 50
            d.rounded_rectangle((bx, by, bx + tw + 80, by + 84), 42, fill=GOLD)
            d.text((bx + 40, by + 20), t, font=fb, fill=INK)
            draw_plain(d, 'for more short and actionable advice', by + 120, sans(28, 500), (200, 190, 175))
        if k != 'end':
            footer(d, i, n, swipe=(k == 'cover'))
        img.save(os.path.join(out, f'slide_{i:02d}.jpg'), quality=93)
    print('rendered', n, 'slides to', out)


if __name__ == '__main__':
    render(json.load(open(sys.argv[1])), sys.argv[2])

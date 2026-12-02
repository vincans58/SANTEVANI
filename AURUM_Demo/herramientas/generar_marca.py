"""Regenera las imágenes de marca con el nombre Santevani.

Genera: assets/aurum-social.png (imagen para compartir), los logotipos del pase de Wallet
(wallet-logo, wallet-primaryLogo en 1x/2x/3x) y la miniatura del sello (wallet-thumbnail,
con el mismo diseño de assets/wallet-seal.svg). Usa las tipografías de la página (Cormorant Garamond y
Montserrat, licencia SIL OFL). Requiere: pillow, fonttools y brotli.

Uso: python3 herramientas/generar_marca.py
"""
import tempfile
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / 'assets'
WINE, CREAM, GREEN, GOLD, INK = (98, 43, 54), (242, 238, 230), (27, 52, 45), (212, 186, 148), (33, 38, 35)
TMP = Path(tempfile.mkdtemp())


def font(kind, weight, size):
    """Instancia estática de la tipografía variable de la página."""
    path = TMP / f'{kind}-{weight}.ttf'
    if not path.exists():
        source = {'cormorant': 'cormorant-garamond-latin-wght-normal.woff2', 'montserrat': 'montserrat-latin-wght-normal.woff2'}[kind]
        variable = TTFont(ASSETS / 'fuentes' / source)
        variable.flavor = None
        instantiateVariableFont(variable, {'wght': weight}).save(path)
    return ImageFont.truetype(str(path), size)


def spaced(draw, xy, text, face, fill, tracking):
    """Texto con separación entre letras (tracking en píxeles)."""
    x, y = xy
    for char in text:
        draw.text((x, y), char, font=face, fill=fill)
        x += face.getlength(char) + tracking
    return x - tracking


def spaced_width(text, face, tracking):
    return sum(face.getlength(c) for c in text) + tracking * (len(text) - 1)


def goat(color, height):
    """El emblema de la cabra en un solo color, con su transparencia original."""
    source = Image.open(ASSETS / 'aurum-goat.png').convert('RGBA')
    source = source.crop(source.getbbox())
    width = round(source.width * height / source.height)
    alpha = source.resize((width, height), Image.LANCZOS).getchannel('A')
    tinted = Image.new('RGBA', (width, height), color + (255,))
    tinted.putalpha(alpha)
    return tinted


def social():
    image = Image.open(ASSETS / 'aurum-social.png').convert('RGB')
    draw = ImageDraw.Draw(image)
    # Se cubre solo el nombre anterior; el resto de la composición (ondas, cabra, frase) se conserva.
    draw.rectangle((60, 205, 830, 330), fill=CREAM)
    face = font('cormorant', 500, 128)
    tracking = 6
    while spaced_width('SANTEVANI', face, tracking) > 690:
        face = font('cormorant', 500, face.size - 4)
    top = 312 - face.getbbox('SANTEVANI')[3]
    spaced(draw, (80, top), 'SANTEVANI', face, WINE, tracking)
    image.save(ASSETS / 'aurum-social.png', optimize=True)


def logo(name, base_size, scale):
    """Logotipo del pase: cabra + SANTEVANI + CLUB, en crema y dorado sobre transparente."""
    width, height = base_size[0] * scale, base_size[1] * scale
    canvas = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    emblem = goat(CREAM, round(height * 0.86))
    canvas.alpha_composite(emblem, (0, round((height - emblem.height) / 2)))
    left = emblem.width + round(height * 0.16)
    room = width - left
    title = font('cormorant', 500, round(height * 0.5))
    tracking = round(title.size * 0.08)
    while spaced_width('SANTEVANI', title, tracking) > room and title.size > 6:
        title = font('cormorant', 500, title.size - 1)
        tracking = round(title.size * 0.08)
    sub = font('montserrat', 500, max(6, round(height * 0.15)))
    draw = ImageDraw.Draw(canvas)
    title_box = title.getbbox('SANTEVANI')
    block = (title_box[3] - title_box[1]) + round(height * 0.12) + (sub.getbbox('CLUB')[3] - sub.getbbox('CLUB')[1])
    y = round((height - block) / 2) - title_box[1]
    spaced(draw, (left, y), 'SANTEVANI', title, CREAM, tracking)
    sub_y = y + title_box[3] + round(height * 0.12) - sub.getbbox('CLUB')[1]
    spaced(draw, (left + round(tracking / 2), sub_y), 'CLUB', sub, GOLD, round(sub.size * 0.45))
    suffix = '' if scale == 1 else f'@{scale}x'
    canvas.save(ASSETS / f'{name}{suffix}.png', optimize=True)


def seal(size):
    """Sello circular del Club (el mismo diseño que assets/wallet-seal.svg), dibujado letra por letra sobre el círculo."""
    import math
    big = size * 4  # se dibuja grande y se reduce para suavizar
    k = big / 240
    canvas = Image.new('RGBA', (big, big), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    for radius, alpha in ((111, 255), (106, 166), (82, 140)):
        r = radius * k
        draw.ellipse((120 * k - r, 120 * k - r, 120 * k + r, 120 * k + r), outline=GOLD + (alpha,), width=max(1, round(k)))
    text = 'SANTEVANI CLUB · SPECIALTY COFFEE · CALIFORNIA · '
    face = font('montserrat', 500, round(10.6 * k))
    radius = 92 * k
    total = 2 * math.pi * radius
    widths = [face.getlength(c) for c in text]
    gap = (total - sum(widths)) / len(text)
    angle = -math.pi / 2  # empieza arriba, como el SVG
    for char, width in zip(text, widths):
        step = (width + gap) / radius
        middle = angle + step / 2
        glyph = Image.new('RGBA', (round(face.size * 1.6), round(face.size * 1.6)), (0, 0, 0, 0))
        ImageDraw.Draw(glyph).text((glyph.width / 2, glyph.height / 2), char, font=face, fill=GOLD + (255,), anchor='mm')
        glyph = glyph.rotate(-math.degrees(middle) - 90, resample=Image.BICUBIC)
        x = 120 * k + radius * math.cos(middle) - glyph.width / 2
        y = 120 * k + radius * math.sin(middle) - glyph.height / 2
        canvas.alpha_composite(glyph, (round(x), round(y)))
        angle += step
    emblem = goat(GOLD, round(68 * k))
    canvas.alpha_composite(emblem, (round(120 * k - emblem.width / 2), round(83 * k)))
    return canvas.resize((size, size), Image.LANCZOS)


def thumbnail():
    for scale in (1, 2, 3):
        suffix = '' if scale == 1 else f'@{scale}x'
        seal(90 * scale).save(ASSETS / f'wallet-thumbnail{suffix}.png', optimize=True)


if __name__ == '__main__':
    social()
    for scale in (1, 2, 3):
        logo('wallet-logo', (160, 50), scale)
        logo('wallet-primaryLogo', (126, 30), scale)
    thumbnail()
    print('Imágenes de marca regeneradas en', ASSETS)

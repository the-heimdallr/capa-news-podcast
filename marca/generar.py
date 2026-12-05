"""Rehace el logo, los íconos de la app y la portada de Capa 8 (ver marca/MARCA.md).

Necesita Pillow, que no es dependencia del podcast: instalarlo aparte y solo para esto.
    pip install --target /tmp/pil pillow && python3 marca/generar.py /tmp/pil
"""
import sys

sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else "")
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

FONDO, AMARILLO, TEXTO, AZUL = "#111827", "#FFD54A", (229, 231, 235), (96, 165, 250)
GRISES = ["#4B5563", "#374151", "#2B3442"]
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
# Logo en una grilla de 512: la capa 8 arriba (amarilla, con el 8) y tres capas técnicas debajo.
CAPAS = [(96, 97, 416, 217, AMARILLO)] + [(96, 239 + i * 66, 416, 283 + i * 66, GRISES[i]) for i in range(3)]


def logo_png(n: int, ruta: str) -> None:
    k = n / 512
    img = Image.new("RGB", (n, n), FONDO)
    d = ImageDraw.Draw(img)
    for x0, y0, x1, y1, color in CAPAS:
        d.rounded_rectangle([x0 * k, y0 * k, x1 * k, y1 * k], radius=22 * k, fill=color)
    d.text((256 * k, 157 * k), "8", font=ImageFont.truetype(MONO, int(110 * k)), anchor="mm", fill=FONDO)
    img.save(ruta, optimize=True)


def logo_svg(ruta: str) -> None:
    rects = "".join(f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" rx="22" fill="{c}"/>'
                    for x0, y0, x1, y1, c in CAPAS)
    ocho = ('<text x="256" y="157" font-family="\'DejaVu Sans Mono\',\'JetBrains Mono\',monospace" font-weight="700" '
            f'font-size="110" text-anchor="middle" dominant-baseline="central" fill="{FONDO}">8</text>')
    with open(ruta, "w") as archivo:
        archivo.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><title>Capa 8</title>'
                      f'<rect width="512" height="512" fill="{FONDO}"/>{rects}{ocho}</svg>\n')


def portada(ruta: str, n: int = 3000) -> None:
    """Las 8 capas numeradas (la 8 en amarillo), CAPA 8, el lema y la firma."""
    img = Image.new("RGB", (n, n), FONDO)
    d = ImageDraw.Draw(img)
    ancho, alto, x0, y0 = 1500, 95, 750, 520
    for i in range(8):
        y = y0 + (7 - i) * (alto + 35)
        color = AMARILLO if i == 7 else (55 + i * 6, 65 + i * 6, 85 + i * 6)
        d.rounded_rectangle([x0, y, x0 + ancho, y + alto], radius=28, fill=color)
        d.text((x0 + 50, y + alto / 2), f"{i + 1}", font=ImageFont.truetype(MONO, 64), anchor="lm",
               fill=FONDO if i == 7 else (156, 163, 175))
    d.text((n / 2, 1950), "CAPA 8", font=ImageFont.truetype(MONO, 420), anchor="mm", fill=AMARILLO)
    d.text((n / 2, 2330), "Tecnología · Ciberdefensa · Poder", font=ImageFont.truetype(SANS, 125), anchor="mm", fill=TEXTO)
    d.text((n / 2, 2620), "con Javier Velazquez", font=ImageFont.truetype(SANS, 95), anchor="mm", fill=AZUL)
    img.save(ruta, optimize=True)


if __name__ == "__main__":
    logo_png(192, "radio/app/icono-192.png")
    logo_png(512, "radio/app/icono-512.png")
    logo_png(1024, "marca/logo-1024.png")
    logo_svg("marca/logo.svg")
    portada("marca/portada-3000.png")
    portada("radio/app/portada.png")
    print("Listo: logo, íconos y portada.")

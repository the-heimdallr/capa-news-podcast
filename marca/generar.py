"""Rehace el logo, los íconos de la app y la portada de Línea de Comando (ver marca/MARCA.md).

Necesita Pillow, que no es dependencia del podcast: instalarlo aparte y solo para esto.
    pip install --target /tmp/pil pillow && python3 marca/generar.py /tmp/pil
"""
import sys

sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else "")
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

FONDO, PANEL, BARRA, PUNTO = "#111827", "#1F2937", "#374151", "#6B7280"
AMARILLO, TEXTO, GRIS, AZUL = "#FFD54A", "#E5E7EB", "#9CA3AF", "#60A5FA"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# Logo en una grilla de 512: una ventana de terminal con el cursor >_ en amarillo.
# Todo queda dentro del 80 % central, así el ícono se puede recortar en círculo (maskable).
VENTANA = (80, 112, 432, 400)
ALTO_BARRA = 50
PUNTOS = [(118, 137), (150, 137), (182, 137)]
SIGNO = (205, 262, 150)        # el ">": x, y, tamaño de letra
BLOQUE = (262, 298, 352, 320)  # el cursor "_" como bloque: x0, y0, x1, y1


def _ventana(d: ImageDraw.ImageDraw, x0, y0, x1, y1, barra, radio, puntos, r_punto) -> None:
    d.rounded_rectangle([x0, y0, x1, y1], radius=radio, fill=BARRA)          # toda la ventana del color de la barra
    d.rounded_rectangle([x0, y0 + barra, x1, y1], radius=radio, fill=PANEL)  # el cuerpo encima
    d.rectangle([x0, y0 + barra, x1, y0 + barra + radio], fill=PANEL)       # el cuerpo arranca recto bajo la barra
    for cx, cy in puntos:
        d.ellipse([cx - r_punto, cy - r_punto, cx + r_punto, cy + r_punto], fill=PUNTO)


def logo_png(n: int, ruta: str) -> None:
    k = n / 512
    img = Image.new("RGB", (n, n), FONDO)
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = (v * k for v in VENTANA)
    _ventana(d, x0, y0, x1, y1, ALTO_BARRA * k, 36 * k, [(x * k, y * k) for x, y in PUNTOS], 9 * k)
    x, y, tam = SIGNO
    d.text((x * k, y * k), ">", font=ImageFont.truetype(MONO, int(tam * k)), anchor="mm", fill=AMARILLO)
    d.rectangle([v * k for v in BLOQUE], fill=AMARILLO)
    img.save(ruta, optimize=True)


def logo_svg(ruta: str) -> None:
    x0, y0, x1, y1 = VENTANA
    puntos = "".join(f'<circle cx="{x}" cy="{y}" r="9" fill="{PUNTO}"/>' for x, y in PUNTOS)
    x, y, tam = SIGNO
    b0, b1, b2, b3 = BLOQUE
    with open(ruta, "w") as archivo:
        archivo.write(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><title>Línea de Comando</title>'
            f'<rect width="512" height="512" fill="{FONDO}"/>'
            f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" rx="36" fill="{PANEL}"/>'
            f'<path d="M{x0} {y0 + 36}a36 36 0 0 1 36-36h{x1 - x0 - 72}a36 36 0 0 1 36 36v{ALTO_BARRA - 36}h-{x1 - x0}z" fill="{BARRA}"/>'
            f'<rect x="{b0}" y="{b1}" width="{b2 - b0}" height="{b3 - b1}" fill="{AMARILLO}"/>'
            f'{puntos}<text x="{x}" y="{y}" font-family="\'DejaVu Sans Mono\',\'JetBrains Mono\',monospace" '
            f'font-weight="700" font-size="{tam}" text-anchor="middle" dominant-baseline="central" fill="{AMARILLO}">&gt;</text>'
            f'</svg>\n')


def portada(ruta: str, n: int = 3000) -> None:
    """Una terminal con los tres temas como comandos, el nombre, el lema y la firma."""
    img = Image.new("RGB", (n, n), FONDO)
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = 420, 380, 2580, 1640
    _ventana(d, x0, y0, x1, y1, 150, 70, [(x0 + 110 + i * 95, y0 + 75) for i in range(3)], 28)
    mono = ImageFont.truetype(MONO, 150)
    for i, palabra in enumerate(("tecnología", "ciberdefensa", "poder")):
        y = y0 + 380 + i * 300
        d.text((x0 + 160, y), ">", font=mono, anchor="lm", fill=AMARILLO)
        d.text((x0 + 330, y), palabra, font=mono, anchor="lm", fill=TEXTO)
        if i == 2:  # el cursor al final de la última línea
            fin = x0 + 330 + d.textlength(palabra, font=mono) + 40
            d.text((fin, y), "_", font=mono, anchor="lm", fill=AMARILLO)
    d.text((n / 2, 2040), "LÍNEA DE COMANDO", font=ImageFont.truetype(MONO, 250), anchor="mm", fill=AMARILLO)
    d.text((n / 2, 2380), "Tecnología · Ciberdefensa · Poder", font=ImageFont.truetype(SANS, 125), anchor="mm", fill=TEXTO)
    d.text((n / 2, 2660), "con Javier Velazquez", font=ImageFont.truetype(SANS, 95), anchor="mm", fill=AZUL)
    img.save(ruta, optimize=True)


if __name__ == "__main__":
    logo_png(192, "radio/app/icono-192.png")
    logo_png(512, "radio/app/icono-512.png")
    logo_png(1024, "marca/logo-1024.png")
    logo_svg("marca/logo.svg")
    portada("marca/portada-3000.png")
    portada("radio/app/portada.png")
    print("Listo: logo, íconos y portada.")

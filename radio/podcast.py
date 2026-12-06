"""La carpeta pública del podcast: MP3, lista de episodios, feed RSS y una página simple.

Estructura de `publico/` (es lo que se sube a la rama gh-pages):
    episodios/AAAA-MM-DD.mp3
    episodios/AAAA-MM-DD.json  transcripción con el tiempo de cada palabra (la usa escuchar.html)
    episodios/AAAA-MM-DD.vtt   subtítulos (AntennaPod los muestra como transcripción)
    episodios.json   lista de episodios, del más nuevo al más viejo
    vistos.json      enlaces ya leídos (para no repetir), con su fecha
    feed.xml         el feed de podcast que se agrega en AntennaPod
    index.html, archivo.html, blog/, contenido/, estilo.css   el blog (ver blog.py)
    escuchar.html    página para escuchar y leer a la vez: marca cada palabra mientras suena y comparte
    manifest.webmanifest, sw.js, icono-*.png   para instalarlo como app en el celular (PWA)
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta
from importlib import resources
from email.utils import format_datetime
from html import escape
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

from . import blog
from .voz import Tramo, fichas

DIAS_VISTOS = 10
PALABRAS_POR_SUBTITULO = 14
EXTENSIONES = (".mp3", ".json", ".vtt")


def _leer_json(ruta: Path, defecto):
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return defecto


def _guardar_json(ruta: Path, datos) -> None:
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def cargar_vistos(carpeta: Path) -> dict[str, str]:
    return _leer_json(carpeta / "vistos.json", {})


def guardar_vistos(carpeta: Path, vistos: dict[str, str], enlaces: list[str], hoy: datetime) -> None:
    limite = (hoy - timedelta(days=DIAS_VISTOS)).date().isoformat()
    vistos = {e: f for e, f in vistos.items() if f >= limite}
    for enlace in enlaces:
        vistos[enlace] = hoy.date().isoformat()
    _guardar_json(carpeta / "vistos.json", vistos)


def cargar_episodios(carpeta: Path) -> list[dict]:
    return _leer_json(carpeta / "episodios.json", [])


def hay_episodio(carpeta: Path, dia: str) -> bool:
    return any(e["archivo"] == f"episodios/{dia}.mp3" for e in _leer_json(carpeta / "episodios.json", []))


def agregar_episodio(carpeta: Path, audio: bytes, episodio: dict, guardar: int) -> list[dict]:
    """Guarda el MP3, suma el episodio a la lista y borra los que pasan de `guardar`."""
    (carpeta / "episodios").mkdir(parents=True, exist_ok=True)
    (carpeta / episodio["archivo"]).write_bytes(audio)
    episodios = [e for e in _leer_json(carpeta / "episodios.json", []) if e["id"] != episodio["id"]]
    episodios.insert(0, episodio)
    for viejo in episodios[guardar:]:
        for extension in EXTENSIONES:
            (carpeta / viejo["archivo"]).with_suffix(extension).unlink(missing_ok=True)
    episodios = episodios[:guardar]
    _guardar_json(carpeta / "episodios.json", episodios)
    return episodios


def _hora_capitulo(ms: int) -> str:
    s = ms // 1000
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60:02d}:{s % 60:02d}"


def capitulos_html(tramos: list[Tramo]) -> str:
    """Capítulos para Spotify y otras apps: "(mm:ss) Sección" en la descripción, el primero en 00:00."""
    marcas = [(0, "Apertura")] + [(t.inicio_ms, t.texto.rstrip(".")) for t in tramos if t.tipo == "seccion"]
    if len(marcas) < 3:  # Spotify pide al menos tres
        return ""
    return "<p><b>Capítulos</b><br>" + "<br>".join(f"({_hora_capitulo(ms)}) {escape(nombre)}" for ms, nombre in marcas) + "</p>"


def titulo_episodio(nombre: str, fecha: str, destacados: list[str], largo: int = 95) -> str:
    """Título con los temas del día (lo que la gente busca) y la fecha corta al final."""
    if not destacados:
        return f"{nombre} · {fecha}"
    titulo = destacados[0]
    for otro in destacados[1:]:
        if len(f"{titulo}, {otro}") > largo - 20:
            break
        titulo = f"{titulo}, {otro}"
    return f"{titulo} | {nombre} {fecha}"


def guardar_transcripcion(carpeta: Path, dia: str, tramos: list[Tramo]) -> None:
    """Escribe la transcripción del episodio en JSON (para escuchar.html) y en VTT (subtítulos)."""
    (carpeta / "episodios").mkdir(parents=True, exist_ok=True)
    datos = {"tramos": [{"idioma": t.idioma, "tipo": t.tipo, "inicio": t.inicio_ms, "fin": t.fin_ms,
                         "fichas": fichas(t)} for t in tramos]}
    (carpeta / f"episodios/{dia}.json").write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")),
                                                   encoding="utf-8")
    (carpeta / f"episodios/{dia}.vtt").write_text(vtt(tramos), encoding="utf-8")


def _hora_vtt(ms: int) -> str:
    return f"{ms // 3_600_000:02d}:{ms // 60_000 % 60:02d}:{ms // 1000 % 60:02d}.{ms % 1000:03d}"


def vtt(tramos: list[Tramo]) -> str:
    """Subtítulos WebVTT: cada tramo se parte en renglones de unas 14 palabras, con su puntuación."""
    lineas = ["WEBVTT", ""]
    for t in tramos:
        grupos: list[tuple[int, str]] = []  # (ms de inicio, texto)
        inicio, texto, cuenta = None, "", 0
        for ms, trozo in fichas(t):
            if ms >= 0:
                if cuenta == PALABRAS_POR_SUBTITULO:
                    grupos.append((inicio, texto))
                    inicio, texto, cuenta = None, "", 0
                inicio = ms if inicio is None else inicio
                cuenta += 1
            texto += trozo
        if texto.strip():
            grupos.append((t.inicio_ms if inicio is None else inicio, texto))
        for i, (desde, renglon) in enumerate(grupos):
            hasta = grupos[i + 1][0] if i + 1 < len(grupos) else t.fin_ms
            lineas += [f"{_hora_vtt(desde)} --> {_hora_vtt(max(hasta, desde + 1))}", renglon.strip(), ""]
    return "\n".join(lineas)


def _duracion(segundos: int) -> str:
    return f"{segundos // 3600:02d}:{segundos % 3600 // 60:02d}:{segundos % 60:02d}"


def _dueño_y_portada(cfg: dict, base: str) -> str:
    """Datos que pide Spotify: la portada (1400 a 3000 px) y el dueño, con el mail para verificarlo."""
    extra = ""
    if cfg.get("portada"):
        url = xml_escape(f"{base}/{cfg['portada']}")
        extra += (f'\n    <itunes:image href="{url}"/>'
                  f'\n    <image><url>{url}</url><title>{xml_escape(cfg["titulo"])}</title><link>{xml_escape(base)}/</link></image>')
    if cfg.get("email"):
        extra += (f'\n    <itunes:owner><itunes:name>{xml_escape(cfg.get("autor", cfg["titulo"]))}</itunes:name>'
                  f'<itunes:email>{xml_escape(cfg["email"])}</itunes:email></itunes:owner>')
    return extra


def escribir_feed(carpeta: Path, episodios: list[dict], cfg: dict, base_url: str) -> None:
    base = base_url.rstrip("/")
    items = []
    for e in episodios:
        fecha = format_datetime(datetime.fromisoformat(e["publicado"]))
        transcripcion = ""
        if e.get("vtt"):
            transcripcion = (f'\n      <podcast:transcript url="{xml_escape(f"{base}/{e['vtt']}")}" type="text/vtt"/>'
                             f'\n      <link>{xml_escape(f"{base}/blog/{e['id'][-10:]}.html")}</link>')
        items.append(f"""    <item>
      <title>{xml_escape(e["titulo"])}</title>
      <description><![CDATA[{e["notas"]}]]></description>
      <guid isPermaLink="false">{xml_escape(e["id"])}</guid>
      <pubDate>{fecha}</pubDate>
      <enclosure url="{xml_escape(f'{base}/{e["archivo"]}')}" length="{e["bytes"]}" type="audio/mpeg"/>
      <itunes:duration>{_duracion(e["segundos"])}</itunes:duration>
      <itunes:explicit>false</itunes:explicit>{transcripcion}
    </item>""")
    feed = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:podcast="https://podcastindex.org/namespace/1.0">
  <channel>
    <title>{xml_escape(cfg.get("titulo_feed", cfg["titulo"]))}</title>
    <link>{xml_escape(base)}/</link>
    <atom:link href="{xml_escape(base)}/feed.xml" rel="self" type="application/rss+xml"/>
    <description>{xml_escape(cfg["descripcion"])}</description>
    <language>{xml_escape(cfg.get("idioma", "es"))}</language>
    <itunes:author>{xml_escape(cfg.get("autor", cfg["titulo"]))}</itunes:author>
    <itunes:explicit>false</itunes:explicit>
    <itunes:category text="Technology"/>
    <itunes:category text="News"><itunes:category text="Tech News"/></itunes:category>{_dueño_y_portada(cfg, base)}
{chr(10).join(items)}
  </channel>
</rss>
"""
    (carpeta / "feed.xml").write_text(feed, encoding="utf-8")


MANIFIESTO = {"lang": "es", "start_url": "./", "scope": "./", "display": "standalone",
              "background_color": "#111827", "theme_color": "#111827",
              "icons": [{"src": f"icono-{n}.png", "sizes": f"{n}x{n}", "type": "image/png", "purpose": "any maskable"}
                        for n in (192, 512)]}
ARCHIVOS_APP = ("sw.js", "icono-192.png", "icono-512.png", "portada.png")
def escribir_app(carpeta: Path, cfg: dict) -> None:
    """Archivos para instalar el sitio como app en el celular (PWA): manifiesto, íconos y service worker."""
    manifiesto = {"name": cfg["titulo"], "short_name": cfg["titulo"], "description": cfg["descripcion"], **MANIFIESTO}
    _guardar_json(carpeta / "manifest.webmanifest", manifiesto)
    app = resources.files("radio").joinpath("app")
    for nombre in ARCHIVOS_APP:
        (carpeta / nombre).write_bytes(app.joinpath(nombre).read_bytes())


def escribir_pagina(carpeta: Path, episodios: list[dict], cfg: dict, base_url: str = "") -> None:
    """El blog (portada, entradas y archivo), la página de escuchar leyendo y la app."""
    blog.escribir(carpeta, cfg, base_url)
    plantilla = resources.files("radio").joinpath("escuchar.html").read_text(encoding="utf-8")
    (carpeta / "escuchar.html").write_text(plantilla.replace("{{TITULO}}", escape(cfg["titulo"])), encoding="utf-8")
    escribir_app(carpeta, cfg)
    (carpeta / ".nojekyll").touch()

"""Builds today's episode.

    python -m radio --dry-run          # shows the script without generating audio
    python -m radio                    # generates the MP3 and updates publico/
    python -m radio --base-url https://usuario.github.io/capa-news-podcast
    python -m radio --solo-sitio       # rebuilds feed, blog and app without a new episode
"""
from __future__ import annotations

import argparse
import os
import sys
import time
import tomllib
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from . import analisis, blog, feeds, guion, podcast, voz

try:  # on the PC keys are in secrets.env; on GitHub they arrive as secrets
    from dotenv import load_dotenv
    load_dotenv(Path.home() / ".config/javier/secrets.env")
except ImportError:
    pass

RAIZ = Path(__file__).resolve().parent.parent
ZONA = ZoneInfo("America/Argentina/Buenos_Aires")
INTENTOS_FEED = 2
MINIMO_RELLENO = 0.85  # if the script falls below this percentage of the duration, expand the search


def cargar_config(ruta: Path) -> dict:
    with ruta.open("rb") as archivo:
        return tomllib.load(archivo)


def bajar_todo(fuentes: list[guion.Fuente]) -> list[tuple[guion.Fuente, list[feeds.Noticia]]]:
    """Downloads all sources in parallel. A failed source does not stop the episode."""

    def una(fuente: guion.Fuente) -> tuple[guion.Fuente, list[feeds.Noticia]]:
        for intento in range(1, INTENTOS_FEED + 1):
            try:
                noticias = feeds.leer(feeds.bajar(fuente.url))
                break
            except Exception as exc:  # network, broken XML, etc.
                if intento == INTENTOS_FEED:
                    print(f"  ! {fuente.seccion} / {fuente.nombre}: {exc}", file=sys.stderr)
                    return fuente, []
                time.sleep(3)
        for n in noticias:
            n.fuente, n.idioma, n.seccion = fuente.nombre, fuente.idioma, fuente.seccion
        return fuente, noticias

    with ThreadPoolExecutor(max_workers=6) as pool:
        return list(pool.map(una, fuentes))


def ampliar(por_fuente: list[tuple[guion.Fuente, list[feeds.Noticia]]]
            ) -> list[tuple[guion.Fuente, list[feeds.Noticia]]]:
    """For days with few stories (weekends): twice the hours and one more story per source."""
    return [(replace(f, horas=f.horas * 2, maximo=f.maximo + 1), ns) for f, ns in por_fuente]


def avisar_github(nuevo: bool) -> None:
    """Tells the GitHub Actions workflow whether a new episode is ready to publish."""
    if salida := os.environ.get("GITHUB_OUTPUT"):
        with open(salida, "a", encoding="utf-8") as archivo:
            archivo.write(f"nuevo={'true' if nuevo else 'false'}\n")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Radio Tecno: noticias de tecnología en un podcast diario.")
    p.add_argument("--config", type=Path, default=RAIZ / "feeds.toml")
    p.add_argument("--salida", type=Path, default=RAIZ / "publico")
    p.add_argument("--base-url", default="http://localhost:8000", help="dirección donde se publica la carpeta de salida")
    p.add_argument("--dry-run", action="store_true", help="solo mostrar el guion")
    p.add_argument("--forzar", action="store_true", help="rehacer el episodio de hoy si ya existe")
    p.add_argument("--sin-ia", action="store_true", help="no usar IA: leer las fuentes como antes")
    p.add_argument("--solo-sitio", action="store_true",
                   help="rehacer el feed, el blog y la app con lo ya publicado, sin episodio nuevo (cambio de diseño o de dirección)")
    args = p.parse_args(argv)

    config = cargar_config(args.config)
    cfg = config["radio"]
    if args.solo_sitio:
        episodios = podcast.cargar_episodios(args.salida)
        if not episodios:
            print("No hay episodios publicados: nada que rehacer.")
            return 0
        podcast.escribir_feed(args.salida, episodios, cfg, args.base_url)
        podcast.escribir_pagina(args.salida, episodios, cfg, args.base_url)
        avisar_github(True)
        print(f"Sitio rehecho con {len(episodios)} episodios para {args.base_url}")
        return 0
    ahora = datetime.now(ZONA)
    vistos = podcast.cargar_vistos(args.salida)
    hoy = ahora.date().isoformat()
    if podcast.hay_episodio(args.salida, hoy) and not args.dry_run:
        if not args.forzar:
            print(f"Ya hay episodio del {hoy}; para rehacerlo: --forzar")
            return 0
        vistos = {e: f for e, f in vistos.items() if f < hoy}  # today's entries are read again

    por_fuente = bajar_todo(guion.fuentes_de(config))
    programa = None
    if not args.sin_ia:
        cola = guion.candidatas(por_fuente, set(vistos), ahora)
        programa = analisis.preparar(config.get("ia", {}), cola)
        if programa is None and analisis.disponible(config.get("ia", {})):
            print("La IA no respondió: el episodio sale con la lectura de las fuentes.")
    caracteres_buscados = cfg["minutos"] * cfg["caracteres_por_minuto"]
    proporcion_en = float(cfg.get("proporcion_en", 0.5))
    noticias = guion.elegir(por_fuente, set(vistos), ahora, caracteres_buscados, cfg["max_caracteres_resumen"], proporcion_en)
    segmentos = guion.armar(noticias, cfg["titulo"], ahora, cfg["max_caracteres_resumen"])
    if programa is None and sum(len(s.texto) for s in segmentos) < caracteres_buscados * MINIMO_RELLENO:
        noticias = guion.elegir(ampliar(por_fuente), set(vistos), ahora, caracteres_buscados,
                                cfg["max_caracteres_resumen"], proporcion_en)
        segmentos = guion.armar(noticias, cfg["titulo"], ahora, cfg["max_caracteres_resumen"])
        print(f"Pocas noticias: se amplió la búsqueda ({len(noticias)} noticias).")

    enlaces = [n.enlace for _, n in noticias]
    notas = guion.notas_html(noticias)
    # without AI, the blog stores only titles and links: source text is not ours
    contenido = {"piezas": [{"seccion": f.seccion, "fuente": f.nombre, "titulo": n.titulo, "titulo_original": n.titulo,
                             "enlace": n.enlace, "resumen": "", "analisis": ""} for f, n in noticias],
                 "ingles": None, "modelos": []}
    if programa is not None:
        segmentos = analisis.armar(programa, cfg["titulo"], cfg.get("autor", cfg["titulo"]), ahora)
        noticias, enlaces, notas = programa.piezas, analisis.enlaces(programa), analisis.notas_html(programa)
        contenido = analisis.contenido(programa)
    if not noticias and not args.dry_run:
        print("No hay noticias nuevas: hoy no se arma episodio.")
        return 0
    if args.dry_run:
        for seg in segmentos:
            print(f"[{seg.idioma}] {seg.texto}")
        caracteres = sum(len(s.texto) for s in segmentos)
        modo = f"con IA ({', '.join(sorted(programa.modelos))})" if programa else "sin IA"
        print(f"\n{len(noticias)} noticias {modo}, {caracteres} caracteres "
              f"(~{caracteres // cfg['caracteres_por_minuto']} min de audio)")
        return 0

    audio, tramos = voz.sintetizar(segmentos, {"es": cfg["voz_es"], "en": cfg["voz_en"]},
                                   {"es": cfg.get("velocidad_es", "+0%"), "en": cfg.get("velocidad_en", "+0%")})
    dia = hoy
    episodio = {
        "id": f"radio-tecno-{dia}",
        "titulo": podcast.titulo_episodio(cfg["titulo"], f"{ahora.day}/{ahora.month}",
                                          [p["titulo"] for p in contenido["piezas"] if p.get("analisis")]),
        "publicado": ahora.isoformat(timespec="seconds"),
        "archivo": f"episodios/{dia}.mp3",
        "bytes": len(audio),
        "segundos": voz.duracion_segundos(len(audio)),
        "notas": podcast.capitulos_html(tramos) + notas,
        "vtt": f"episodios/{dia}.vtt",
    }
    args.salida.mkdir(parents=True, exist_ok=True)
    podcast.guardar_transcripcion(args.salida, dia, tramos)
    blog.guardar_contenido(args.salida, dia, contenido)
    episodios = podcast.agregar_episodio(args.salida, audio, episodio, cfg["episodios_guardados"])
    podcast.guardar_vistos(args.salida, vistos, enlaces, ahora)
    podcast.escribir_feed(args.salida, episodios, cfg, args.base_url)
    podcast.escribir_pagina(args.salida, episodios, cfg, args.base_url)
    avisar_github(True)
    print(f"Episodio {episodio['archivo']}: {len(noticias)} noticias, "
          f"{episodio['segundos'] // 60} min {episodio['segundos'] % 60} s, {len(audio) / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())

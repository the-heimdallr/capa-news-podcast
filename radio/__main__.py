"""Arma el episodio del día.

    python -m radio --dry-run          # muestra el guion, no genera audio
    python -m radio                    # genera el MP3 y actualiza publico/
    python -m radio --base-url https://usuario.github.io/radio-tecno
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

from . import feeds, guion, podcast, voz

RAIZ = Path(__file__).resolve().parent.parent
ZONA = ZoneInfo("America/Argentina/Buenos_Aires")
INTENTOS_FEED = 2
MINIMO_RELLENO = 0.85  # si el guion no llega a este porcentaje de la duración, se amplía la búsqueda


def cargar_config(ruta: Path) -> dict:
    with ruta.open("rb") as archivo:
        return tomllib.load(archivo)


def bajar_todo(fuentes: list[guion.Fuente]) -> list[tuple[guion.Fuente, list[feeds.Noticia]]]:
    """Baja todas las fuentes en paralelo. Una fuente caída no frena el episodio."""

    def una(fuente: guion.Fuente) -> tuple[guion.Fuente, list[feeds.Noticia]]:
        for intento in range(1, INTENTOS_FEED + 1):
            try:
                noticias = feeds.leer(feeds.bajar(fuente.url))
                break
            except Exception as exc:  # red, XML roto, etc.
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
    """Para días con pocas noticias (fines de semana): el doble de horas y una noticia más por fuente."""
    return [(replace(f, horas=f.horas * 2, maximo=f.maximo + 1), ns) for f, ns in por_fuente]


def avisar_github(nuevo: bool) -> None:
    """Le dice al workflow de GitHub Actions si hay un episodio nuevo para publicar."""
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
    args = p.parse_args(argv)

    config = cargar_config(args.config)
    cfg = config["radio"]
    ahora = datetime.now(ZONA)
    vistos = podcast.cargar_vistos(args.salida)
    hoy = ahora.date().isoformat()
    if podcast.hay_episodio(args.salida, hoy) and not args.dry_run:
        if not args.forzar:
            print(f"Ya hay episodio del {hoy}; para rehacerlo: --forzar")
            return 0
        vistos = {e: f for e, f in vistos.items() if f < hoy}  # se vuelve a leer lo de hoy

    por_fuente = bajar_todo(guion.fuentes_de(config))
    caracteres_buscados = cfg["minutos"] * cfg["caracteres_por_minuto"]
    proporcion_en = float(cfg.get("proporcion_en", 0.5))
    noticias = guion.elegir(por_fuente, set(vistos), ahora, caracteres_buscados, cfg["max_caracteres_resumen"], proporcion_en)
    segmentos = guion.armar(noticias, cfg["titulo"], ahora, cfg["max_caracteres_resumen"])
    if sum(len(s.texto) for s in segmentos) < caracteres_buscados * MINIMO_RELLENO:
        noticias = guion.elegir(ampliar(por_fuente), set(vistos), ahora, caracteres_buscados,
                                cfg["max_caracteres_resumen"], proporcion_en)
        segmentos = guion.armar(noticias, cfg["titulo"], ahora, cfg["max_caracteres_resumen"])
        print(f"Pocas noticias: se amplió la búsqueda ({len(noticias)} noticias).")

    if not noticias and not args.dry_run:
        print("No hay noticias nuevas: hoy no se arma episodio.")
        return 0
    if args.dry_run:
        for seg in segmentos:
            print(f"[{seg.idioma}] {seg.texto}")
        caracteres = sum(len(s.texto) for s in segmentos)
        es = sum(1 for f, _ in noticias if f.idioma == "es")
        print(f"\n{es} noticias en español y {len(noticias) - es} en inglés, {caracteres} caracteres "
              f"(~{caracteres // cfg['caracteres_por_minuto']} min de audio)")
        return 0

    audio, tramos = voz.sintetizar(segmentos, {"es": cfg["voz_es"], "en": cfg["voz_en"]},
                                   {"es": cfg.get("velocidad_es", "+0%"), "en": cfg.get("velocidad_en", "+0%")})
    dia = hoy
    episodio = {
        "id": f"radio-tecno-{dia}",
        "titulo": f"{cfg['titulo']} · {guion.fecha_hablada(ahora).capitalize()}",
        "publicado": ahora.isoformat(timespec="seconds"),
        "archivo": f"episodios/{dia}.mp3",
        "bytes": len(audio),
        "segundos": voz.duracion_segundos(len(audio)),
        "notas": guion.notas_html(noticias),
        "vtt": f"episodios/{dia}.vtt",
    }
    args.salida.mkdir(parents=True, exist_ok=True)
    podcast.guardar_transcripcion(args.salida, dia, tramos)
    episodios = podcast.agregar_episodio(args.salida, audio, episodio, cfg["episodios_guardados"])
    podcast.guardar_vistos(args.salida, vistos, [n.enlace for _, n in noticias], ahora)
    podcast.escribir_feed(args.salida, episodios, cfg, args.base_url)
    podcast.escribir_pagina(args.salida, episodios, cfg)
    avisar_github(True)
    print(f"Episodio {episodio['archivo']}: {len(noticias)} noticias, "
          f"{episodio['segundos'] // 60} min {episodio['segundos'] % 60} s, {len(audio) / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())

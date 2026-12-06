"""Publica el episodio del día en los canales de Telegram de Javier (uno por tema).

Cada canal recibe solo las noticias de sus secciones (sección [telegram] de feeds.toml):
título, resumen, análisis si lo hay y enlace a la fuente; después el audio y el enlace a
la entrada del blog. Lee contenido/AAAA-MM-DD.json, el mismo que usa el blog.

    python -m radio.telegram --salida publico --base-url https://...   # publica (necesita el token)
    python -m radio.telegram --salida publico --dry-run                 # muestra los mensajes

El token del bot va en un secreto (variable de entorno, nombre en [telegram].token). Nunca
se imprime: los errores muestran solo el código y la descripción que devuelve Telegram.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import tomllib
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime
from html import escape
from pathlib import Path
from zoneinfo import ZoneInfo

from .blog import fecha_larga

API = "https://api.telegram.org"
LIMITE = 3800          # Telegram corta en 4096 caracteres; queda margen para las etiquetas
MAX_NOTICIAS = 5       # por canal y por día: más que eso satura el canal
ESPERA_BLOG = 360      # segundos que se espera a que la entrada del blog esté en línea
RAIZ = Path(__file__).resolve().parent.parent
ZONA = ZoneInfo("America/Argentina/Buenos_Aires")


# ---------------------------------------------------------------- mensajes

def _bloque(pieza: dict) -> str:
    partes = [f"<b>{escape(pieza['titulo'])}</b>"]
    if pieza.get("resumen"):
        partes.append(escape(pieza["resumen"]))
    if pieza.get("analisis"):
        partes.append(f"<i>Análisis:</i> {escape(pieza['analisis'])}")
    partes.append(f'<a href="{escape(pieza["enlace"])}">Fuente: {escape(pieza["fuente"])}</a>')
    return "\n".join(partes)


def mensajes(canal: dict, datos: dict, titulo_radio: str, url_entrada: str, dia: str) -> list[str]:
    """Los mensajes de texto para un canal, partidos para no pasar el límite de Telegram."""
    secciones = set(canal["secciones"])
    piezas = [p for p in datos.get("piezas", []) if p["seccion"] in secciones]
    piezas.sort(key=lambda p: not p.get("analisis"))  # las analizadas primero
    piezas = piezas[:canal.get("max", MAX_NOTICIAS)]  # el resto queda en el blog
    encabezado = f"&gt;_ <b>{escape(titulo_radio)}</b> · {escape(canal['nombre'])} · {escape(fecha_larga(dia))}"
    cierre = f'🎧 Episodio completo, con el texto y todas las fuentes: <a href="{escape(url_entrada)}">escuchar y leer</a>'
    if not piezas:
        return [f"{encabezado}\n\nHoy no hubo noticias de {escape(canal['nombre'].lower())}.\n\n{cierre}"]
    salida, actual = [], encabezado
    for pieza in piezas:
        bloque = _bloque(pieza)
        if len(actual) + len(bloque) + 2 > LIMITE:
            salida.append(actual)
            actual = bloque
        else:
            actual = f"{actual}\n\n{bloque}"
    if len(actual) + len(cierre) + 2 > LIMITE:
        salida += [actual, cierre]
    else:
        salida.append(f"{actual}\n\n{cierre}")
    return salida


# ---------------------------------------------------------------- llamadas a Telegram

def _multipart(campos: dict, archivo: tuple[str, str, bytes, str]) -> tuple[bytes, str]:
    limite = uuid.uuid4().hex
    cuerpo = b""
    for clave, valor in campos.items():
        cuerpo += (f'--{limite}\r\nContent-Disposition: form-data; name="{clave}"\r\n\r\n{valor}\r\n').encode()
    campo, nombre, datos, tipo = archivo
    cuerpo += (f'--{limite}\r\nContent-Disposition: form-data; name="{campo}"; filename="{nombre}"\r\n'
               f"Content-Type: {tipo}\r\n\r\n").encode() + datos + b"\r\n"
    cuerpo += f"--{limite}--\r\n".encode()
    return cuerpo, f"multipart/form-data; boundary={limite}"


def llamar(token: str, metodo: str, campos: dict, archivo: tuple | None = None) -> dict:
    if archivo:
        cuerpo, tipo = _multipart(campos, archivo)
    else:
        cuerpo, tipo = urllib.parse.urlencode(campos).encode(), "application/x-www-form-urlencoded"
    pedido = urllib.request.Request(f"{API}/bot{token}/{metodo}", data=cuerpo, headers={"Content-Type": tipo})
    try:
        with urllib.request.urlopen(pedido, timeout=180) as respuesta:
            return json.loads(respuesta.read())
    except urllib.error.HTTPError as error:  # sin el token: solo código y descripción
        try:
            descripcion = json.loads(error.read()).get("description", "")
        except ValueError:
            descripcion = ""
        raise RuntimeError(f"Telegram {metodo}: HTTP {error.code} {descripcion}") from None
    except urllib.error.URLError as error:
        raise RuntimeError(f"Telegram {metodo}: sin conexión ({type(error.reason).__name__})") from None


def esperar_en_linea(url: str, segundos: int = ESPERA_BLOG) -> bool:
    """GitHub Pages tarda un poco en publicar: espera a que la entrada responda."""
    limite = time.time() + segundos
    while time.time() < limite:
        try:
            with urllib.request.urlopen(url, timeout=20) as respuesta:
                if respuesta.status == 200:
                    return True
        except (urllib.error.URLError, TimeoutError):
            pass
        time.sleep(15)
    return False


def publicar(carpeta: Path, cfg: dict, cfg_tg: dict, base_url: str, dia: str, token: str) -> int:
    """Publica en cada canal configurado. Devuelve cuántos canales fallaron."""
    datos = json.loads((carpeta / f"contenido/{dia}.json").read_text(encoding="utf-8"))
    url_entrada = f"{base_url.rstrip('/')}/blog/{dia}.html"
    if not esperar_en_linea(url_entrada):
        print(f"  ! La entrada {url_entrada} no respondió: publico igual", file=sys.stderr)
    audio = carpeta / f"episodios/{dia}.mp3"
    fallas = 0
    for canal in cfg_tg.get("canales", []):
        if not canal.get("chat"):
            continue
        try:
            textos = mensajes(canal, datos, cfg["titulo"], url_entrada, dia)
            for i, texto in enumerate(textos):
                vista_previa = i == len(textos) - 1  # solo el último mensaje muestra la vista previa del blog
                llamar(token, "sendMessage", {"chat_id": canal["chat"], "text": texto, "parse_mode": "HTML",
                                              "link_preview_options": json.dumps({"is_disabled": not vista_previa})})
            if cfg_tg.get("audio", True) and audio.exists():
                llamar(token, "sendAudio", {"chat_id": canal["chat"], "title": f"{cfg['titulo']} · {fecha_larga(dia)}",
                                            "performer": cfg.get("autor", cfg["titulo"])},
                       ("audio", f"linea-de-comando-{dia}.mp3", audio.read_bytes(), "audio/mpeg"))
            print(f"Telegram: publicado en {canal['nombre']} ({len(textos)} mensajes)")
        except RuntimeError as error:
            fallas += 1
            print(f"  ! {canal['nombre']}: {error}", file=sys.stderr)
    return fallas


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Publica el episodio del día en los canales de Telegram.")
    p.add_argument("--config", type=Path, default=RAIZ / "feeds.toml")
    p.add_argument("--salida", type=Path, default=RAIZ / "publico")
    p.add_argument("--base-url", default="http://localhost:8000")
    p.add_argument("--dia", default=datetime.now(ZONA).date().isoformat())
    p.add_argument("--dry-run", action="store_true", help="mostrar los mensajes sin publicar")
    args = p.parse_args(argv)

    with args.config.open("rb") as archivo:
        config = tomllib.load(archivo)
    cfg, cfg_tg = config["radio"], config.get("telegram", {})
    if not (args.salida / f"contenido/{args.dia}.json").exists():
        print(f"No hay contenido del {args.dia}: nada que publicar.")
        return 0
    if args.dry_run:
        datos = json.loads((args.salida / f"contenido/{args.dia}.json").read_text(encoding="utf-8"))
        for canal in cfg_tg.get("canales", []):
            for texto in mensajes(canal, datos, cfg["titulo"], f"{args.base_url}/blog/{args.dia}.html", args.dia):
                print(f"===== {canal['nombre']} ({len(texto)} caracteres)\n{texto}\n")
        return 0
    token = os.environ.get(cfg_tg.get("token", ""), "")
    if not token or not any(c.get("chat") for c in cfg_tg.get("canales", [])):
        print("Telegram: falta el token o los canales; no se publica.")
        return 0
    return 1 if publicar(args.salida, cfg, cfg_tg, args.base_url, args.dia, token) else 0


if __name__ == "__main__":
    sys.exit(main())

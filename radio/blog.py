"""El blog de Línea de Comando: la portada del sitio, una entrada por día y el archivo completo.

Cada episodio deja `contenido/AAAA-MM-DD.json` (secciones, títulos, resúmenes, análisis
y enlaces). Esos archivos no se borran nunca: son el historial. El audio sí se borra
a los pocos días (pesa unos 10 MB), así que las entradas viejas quedan solo con texto.
Las páginas se rehacen enteras en cada corrida, así un cambio de diseño llega a todas.

    contenido/AAAA-MM-DD.json   lo que dijo el episodio (lo escribe guardar_contenido)
    blog/AAAA-MM-DD.html        la entrada de ese día
    index.html                  portada: último episodio, la app y las últimas entradas
    archivo.html                todos los días, por mes
    estilo.css                  el diseño (tema oscuro) que comparten todas las páginas
"""
from __future__ import annotations

import json
import re
from html import escape, unescape
from pathlib import Path

from .guion import DIAS, MESES

ENTRADAS_EN_PORTADA = 10

ESTILO = """:root{color-scheme:dark;--fondo:#111827;--panel:#1f2937;--letra:#e5e7eb;--suave:#9ca3af;--marca:#ffd54a;--link:#60a5fa}
*{box-sizing:border-box}
[hidden]{display:none!important}
.aviso{color:var(--marca);font-size:1rem}
body{margin:0;background:var(--fondo);color:var(--letra);font-family:system-ui,sans-serif;line-height:1.6;font-size:1.05rem}
.ancho{max-width:46rem;margin:auto;padding:0 1rem}
a{color:var(--link)}
header.sitio{border-bottom:1px solid #fff2;padding:.8rem 0}
header.sitio .ancho{display:flex;gap:.8rem;align-items:center;flex-wrap:wrap}
header.sitio img{width:40px;height:40px;border-radius:8px}
header.sitio .marca{font-weight:800;font-size:1.3rem;color:var(--marca);text-decoration:none}
header.sitio nav{margin-left:auto;display:flex;gap:1rem;font-size:.95rem}
.lema{color:var(--suave);margin:.2rem 0 1rem}
.panel{background:var(--panel);border-radius:12px;padding:1rem 1.2rem;margin:1.2rem 0}
.panel h2{margin-top:0}
audio{width:100%;margin:.5rem 0}
.botones{display:flex;gap:.6rem;flex-wrap:wrap}
.boton,button{display:inline-block;background:var(--marca);color:#111;border:0;border-radius:8px;padding:.5rem .9rem;
  font:inherit;font-weight:600;text-decoration:none;cursor:pointer}
.boton.secundario{background:transparent;color:var(--marca);outline:1px solid var(--marca)}
.fecha{color:var(--suave);font-size:.9rem}
article.entrada{border-top:1px solid #fff2;padding:.8rem 0}
article.entrada h3{margin:.2rem 0}
ul.analisis{margin:.3rem 0;padding-left:1.2rem}
h2.seccion{color:var(--marca);margin-top:2rem}
.noticia h3{margin-bottom:.2rem}
.fuente{color:var(--suave);font-size:.9rem}
blockquote{margin:.8rem 0;padding:.6rem 1rem;border-left:4px solid var(--marca);background:var(--panel);border-radius:0 8px 8px 0}
blockquote b{color:var(--marca)}
.ingles{border-left:4px solid var(--link)}
footer{color:var(--suave);font-size:.85rem;border-top:1px solid #fff2;margin-top:2rem;padding:1rem 0 3rem}
"""

INSTALAR = """<div class="panel" id="app">
<h2>📲 La app de Línea de Comando</h2>
<p>Instalala en el celular para escuchar cada mañana, leer el texto mientras suena y compartir el audio o el texto por WhatsApp.
Es gratis, no ocupa casi lugar y no pide datos.</p>
<p class="botones"><button id="instalar">Instalar la app</button>
<a class="boton secundario" href="feed.xml">Feed del podcast (RSS)</a></p>
<p class="fecha" id="ayuda"><b>Android:</b> abrí esta página en Chrome y tocá «Instalar la app» (o menú ⋮ → Instalar app).
<b>iPhone:</b> abrila con Safari, tocá Compartir → «Agregar a pantalla de inicio».
<b>Como podcast:</b> agregá el feed RSS en AntennaPod u otra app de podcasts.</p>
</div>
<script>
// Chrome avisa (beforeinstallprompt) cuando la app se puede instalar: ahí el botón la instala directo.
// Si no avisó (iPhone, navegador de Telegram o WhatsApp, Firefox, o ya instalada), el botón muestra los pasos.
let pedido = null;
const panel = document.getElementById("app"), boton = document.getElementById("instalar"), ayuda = document.getElementById("ayuda");
addEventListener("beforeinstallprompt", e => { e.preventDefault(); pedido = e; });
addEventListener("appinstalled", () => { panel.hidden = true; });
if (matchMedia("(display-mode: standalone)").matches) panel.hidden = true;  // ya se abrió como app
boton.onclick = async () => {
  if (pedido) {
    pedido.prompt();
    const { outcome } = await pedido.userChoice;
    pedido = null;
    if (outcome === "accepted") panel.hidden = true;
    return;
  }
  const ua = navigator.userAgent;
  const dentroDeApp = /Telegram|WhatsApp|Instagram|FBAN|FBAV|; wv\\)/i.test(ua);
  ayuda.className = "aviso";
  if (/iPhone|iPad|iPod/i.test(ua)) {
    ayuda.textContent = "En iPhone: abrí esta página en Safari, tocá el botón Compartir (el cuadrado con la flecha) y elegí «Agregar a pantalla de inicio».";
  } else if (dentroDeApp) {
    ayuda.textContent = "Estás en el navegador de otra app (Telegram, WhatsApp…), que no deja instalar. Tocá el menú ⋮ de arriba y elegí «Abrir en Chrome» (o en el navegador), y ahí tocá «Instalar la app» de nuevo.";
  } else {
    ayuda.textContent = "Tocá el menú ⋮ de Chrome (arriba a la derecha) y elegí «Instalar app» o «Agregar a la pantalla principal». Si ya la instalaste, buscala entre tus apps.";
  }
};
if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js");
</script>"""


# ---------------------------------------------------------------- contenido de cada día

def guardar_contenido(carpeta: Path, dia: str, contenido: dict) -> None:
    (carpeta / "contenido").mkdir(parents=True, exist_ok=True)
    (carpeta / f"contenido/{dia}.json").write_text(json.dumps(contenido, ensure_ascii=False, indent=1) + "\n",
                                                   encoding="utf-8")


def rellenar_desde_notas(carpeta: Path) -> None:
    """Episodios de antes del blog: arma su contenido con los títulos y enlaces de las notas."""
    try:
        episodios = json.loads((carpeta / "episodios.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return
    for e in episodios:
        dia = e["archivo"][-14:-4]
        if (carpeta / f"contenido/{dia}.json").exists():
            continue
        piezas = [{"seccion": unescape(s), "fuente": unescape(f), "titulo": unescape(t), "titulo_original": unescape(t),
                   "enlace": unescape(u), "resumen": "", "analisis": ""}
                  for s, f, u, t in re.findall(r'<li>(.*?) · (.*?): <a href="(.*?)">(.*?)</a></li>', e.get("notas", ""))]
        if piezas:
            guardar_contenido(carpeta, dia, {"piezas": piezas, "ingles": None, "modelos": []})


def cargar_historial(carpeta: Path) -> list[dict]:
    """Todos los días guardados, del más nuevo al más viejo."""
    dias = []
    for ruta in sorted((carpeta / "contenido").glob("*.json"), reverse=True):
        try:
            datos = json.loads(ruta.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        datos["dia"] = ruta.stem
        dias.append(datos)
    return dias


def fecha_larga(dia: str) -> str:
    from datetime import date
    f = date.fromisoformat(dia)
    return f"{DIAS[f.weekday()].capitalize()} {f.day} de {MESES[f.month - 1]} de {f.year}"


# ---------------------------------------------------------------- piezas de página

def _pagina(cfg: dict, titulo: str, descripcion: str, cuerpo: str, raiz: str = "", url: str = "",
            imagen: str = "") -> str:
    """Esqueleto común. `raiz` es "../" para las páginas dentro de blog/."""
    og = (f'<meta property="og:title" content="{escape(titulo)}">'
          f'<meta property="og:description" content="{escape(descripcion)}">'
          f'<meta property="og:type" content="article">'
          + (f'<meta property="og:url" content="{escape(url)}">' if url else "")
          + (f'<meta property="og:image" content="{escape(imagen)}"><meta name="twitter:card" content="summary_large_image">'
             if imagen else ""))
    return f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(titulo)}</title>
<meta name="description" content="{escape(descripcion)}">
{og}
<link rel="stylesheet" href="{raiz}estilo.css">
<link rel="manifest" href="{raiz}manifest.webmanifest"><meta name="theme-color" content="#111827">
<link rel="icon" href="{raiz}icono-192.png"><link rel="apple-touch-icon" href="{raiz}icono-192.png">
<link rel="alternate" type="application/rss+xml" title="{escape(cfg['titulo'])}" href="{raiz}feed.xml">
</head><body>
<header class="sitio"><div class="ancho">
<img src="{raiz}icono-192.png" alt=""><a class="marca" href="{raiz}./">{escape(cfg['titulo'])}</a>
<nav><a href="{raiz}./">Inicio</a><a href="{raiz}archivo.html">Archivo</a><a href="{raiz}./#app">App</a></nav>
</div></header>
<main class="ancho">
{cuerpo}
</main>
<footer><div class="ancho">{escape(cfg['titulo'])} · {escape(cfg.get('autor', ''))}.
Resúmenes y análisis generados con inteligencia artificial a partir de las fuentes citadas; las noticias pertenecen a sus medios.
· <a href="{raiz}feed.xml">RSS</a> · <a href="{raiz}archivo.html">Archivo</a></div></footer>
</body></html>
"""


def _hay_audio(carpeta: Path, dia: str) -> bool:
    return (carpeta / f"episodios/{dia}.mp3").exists()


def _reproductor(carpeta: Path, dia: str, raiz: str) -> str:
    if not _hay_audio(carpeta, dia):
        return '<p class="fecha">El audio de este día ya no está disponible (se guardan los últimos episodios); el texto queda.</p>'
    return (f'<audio controls preload="none" src="{raiz}episodios/{dia}.mp3"></audio>'
            f'<p class="botones"><a class="boton" href="{raiz}escuchar.html?e={dia}">📖 Escuchar leyendo y compartir</a></p>')


def _analizadas(datos: dict) -> list[dict]:
    return [p for p in datos.get("piezas", []) if p.get("analisis")]


def titular(datos: dict) -> str:
    """El título de la tarjeta: la primera noticia analizada (o la primera del día) y cuántas más hay."""
    piezas = datos.get("piezas", [])
    if not piezas:
        return "Episodio del día"
    principal = (_analizadas(datos) or piezas)[0]["titulo"]
    return f"{principal} y {len(piezas) - 1} noticias más" if len(piezas) > 1 else principal


def descripcion_de(datos: dict) -> str:
    destacadas = _analizadas(datos) or datos.get("piezas", [])
    texto = " · ".join(p["titulo"] for p in destacadas[:3])
    return (texto[:157] + "…") if len(texto) > 160 else texto


# ---------------------------------------------------------------- páginas

def _entrada(carpeta: Path, cfg: dict, datos: dict, base: str) -> str:
    dia = datos["dia"]
    partes = [f'<h1>{escape(cfg["titulo"])} · {escape(fecha_larga(dia))}</h1>', _reproductor(carpeta, dia, "../")]
    seccion = None
    for p in datos.get("piezas", []):
        if p["seccion"] != seccion:
            seccion = p["seccion"]
            partes.append(f'<h2 class="seccion">{escape(seccion)}</h2>')
        partes.append(f'<div class="noticia"><h3>{escape(p["titulo"])}</h3>')
        if p.get("resumen"):
            partes.append(f'<p>{escape(p["resumen"])}</p>')
        partes.append(f'<p class="fuente">Fuente: {escape(p["fuente"])} · '
                      f'<a href="{escape(p["enlace"])}" rel="noopener">{escape(p.get("titulo_original") or p["titulo"])}</a></p>')
        if p.get("analisis"):
            partes.append(f'<blockquote><b>Análisis desde la Línea de Comando.</b> {escape(p["analisis"])}</blockquote>')
        partes.append("</div>")
    if ingles := datos.get("ingles"):
        partes.append(f'<h2 class="seccion">La noticia del día en inglés</h2><blockquote class="ingles" lang="en">'
                      f'<b>{escape(ingles["titulo"])}</b><br>{escape(ingles["resumen"])}<br>'
                      f'<span class="fuente">From {escape(ingles["fuente"])} · '
                      f'<a href="{escape(ingles["enlace"])}" rel="noopener">{escape(ingles.get("titulo_original", ""))}</a></span>'
                      '</blockquote>')
    partes.append('<p class="botones"><a class="boton secundario" href="../archivo.html">← Todos los episodios</a></p>')
    titulo = f'{cfg["titulo"]} · {fecha_larga(dia)}'
    return _pagina(cfg, titulo, descripcion_de(datos) or cfg["descripcion"], "\n".join(partes), "../",
                   f"{base}/blog/{dia}.html" if base else "", f"{base}/portada.png" if base else "")


def _tarjeta(datos: dict, raiz: str = "") -> str:
    dia = datos["dia"]
    analizadas = _analizadas(datos)
    lista = "".join(f"<li>{escape(p['titulo'])}</li>" for p in analizadas)
    cantidad = len(datos.get("piezas", []))
    return (f'<article class="entrada"><span class="fecha">{escape(fecha_larga(dia))} · {cantidad} noticias</span>'
            f'<h3><a href="{raiz}blog/{dia}.html">{escape(titular(datos))}</a></h3>'
            + (f'<ul class="analisis">{lista}</ul>' if lista else "") + "</article>")


def _portada(carpeta: Path, cfg: dict, historial: list[dict], base: str) -> str:
    partes = [f'<p class="lema">{escape(cfg["descripcion"])}</p>']
    if historial:
        ultimo = historial[0]
        partes.append(f'<div class="panel"><span class="fecha">Último episodio · {escape(fecha_larga(ultimo["dia"]))}</span>'
                      f'<h2><a href="blog/{ultimo["dia"]}.html">{escape(titular(ultimo))}</a></h2>'
                      f'{_reproductor(carpeta, ultimo["dia"], "")}</div>')
    partes.append(INSTALAR)
    if len(historial) > 1:
        partes.append("<h2>Episodios anteriores</h2>")
        partes += [_tarjeta(d) for d in historial[1:ENTRADAS_EN_PORTADA]]
        partes.append('<p class="botones"><a class="boton secundario" href="archivo.html">Ver el archivo completo</a></p>')
    return _pagina(cfg, f'{cfg["titulo"]} · Tecnología, ciberdefensa y poder', cfg["descripcion"], "\n".join(partes),
                   "", f"{base}/" if base else "", f"{base}/portada.png" if base else "")


def _archivo(cfg: dict, historial: list[dict]) -> str:
    partes = ["<h1>Archivo</h1>", f"<p class='lema'>Todos los episodios de {escape(cfg['titulo'])}, del más nuevo al más viejo.</p>"]
    mes = None
    for datos in historial:
        actual = datos["dia"][:7]
        if actual != mes:
            mes = actual
            partes.append(f'<h2 class="seccion">{MESES[int(mes[5:]) - 1].capitalize()} de {mes[:4]}</h2>')
        partes.append(_tarjeta(datos))
    return _pagina(cfg, f'Archivo · {cfg["titulo"]}', f'Todos los episodios de {cfg["titulo"]}.', "\n".join(partes))


def escribir(carpeta: Path, cfg: dict, base_url: str = "") -> None:
    """Rehace todo el blog a partir de contenido/*.json."""
    base = base_url.rstrip("/")
    rellenar_desde_notas(carpeta)
    historial = cargar_historial(carpeta)
    (carpeta / "blog").mkdir(parents=True, exist_ok=True)
    (carpeta / "estilo.css").write_text(ESTILO, encoding="utf-8")
    for datos in historial:
        (carpeta / f"blog/{datos['dia']}.html").write_text(_entrada(carpeta, cfg, datos, base), encoding="utf-8")
    (carpeta / "index.html").write_text(_portada(carpeta, cfg, historial, base), encoding="utf-8")
    (carpeta / "archivo.html").write_text(_archivo(cfg, historial), encoding="utf-8")

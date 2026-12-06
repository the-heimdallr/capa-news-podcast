"""Línea de Comando con IA: elegir las noticias, resumirlas con palabras propias y comentarlas.

La IA reemplaza la lectura textual de las fuentes (que no son nuestras) por resúmenes
propios, y suma un análisis con la mirada de Javier Velazquez. Si no hay clave o la IA
falla, `armar` devuelve None y el episodio sale como antes (lectura de las fuentes).

Proveedores: APIs compatibles con OpenAI (Groq, NVIDIA), en el orden de feeds.toml
([ia].proveedores); cada uno lee su clave de una variable de entorno. Controles:
- todo número del texto generado tiene que estar en la noticia (si no, se descarta);
- si el resumen de una noticia falla, esa noticia no se lee;
- si el análisis falla, la noticia sale sin análisis.
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime
from html import escape

from .feeds import Noticia
from .guion import Fuente, Segmento, fecha_hablada, oracion

MAX_TEXTO_FUENTE = 3000
MAX_CANDIDATAS = 100
ESPERA_MAXIMA = 65  # segundos que se espera si el proveedor pide frenar (429)
INTENTOS = 3
PERMITIDOS = {"7", "8"}  # las 7 capas de red y la «capa 8» (el factor humano): no son datos de la noticia

PERSONA = """Sos el analista de «Línea de Comando», un podcast diario de tecnología, ciberdefensa y poder.
Escribís con la mirada de Javier Velazquez: programador, especialista en ciberdefensa y politólogo, desde Argentina.
Tu análisis cruza tres capas: la técnica (cómo funciona y qué cambia para quienes programan o usan la tecnología),
la de seguridad (riesgos, amenazas y cómo defenderse) y la política (quién gana o pierde poder, regulación,
soberanía y geopolítica).
Tono (ver marca/MARCA.md): informado, directo y con ironía para el humo; serio con los datos y con las víctimas.
- Desconfiá del marketing: "revolucionario", "histórico" o "cambia todo" merecen una ironía seca, no un aplauso.
  La ironía apunta a promesas, exageraciones y contradicciones de empresas y gobiernos, nunca a personas por lo que son.
- Hablale a quien escucha de vos, como a un par que entiende; explicá una sigla la primera vez, sin subestimar.
- Arrancá por lo importante. Alterná una oración que explica con una corta que pega.
- Separá lo que se sabe de lo que alguien dice. Se vale la autocrítica con el propio gremio.
- Cerrá con un remate: una idea filosa o una pregunta que quede picando.
- No imites a ningún locutor ni persona real, ni uses frases o muletillas conocidas de nadie.
- Las tres capas se notan sin anunciarlas: no arranques párrafos con "Técnicamente", "En el plano de seguridad" ni "Políticamente".
- No inventes experiencia propia, clientes, casos ni anécdotas: Línea de Comando es un podcast, no una empresa.
Reglas:
- Usá solo los hechos del texto de la noticia. No agregues cifras, fechas, nombres ni datos que no estén.
- Si algo no se sabe, decilo. No especules como si fuera un hecho.
- No acuses a personas ni afirmes delitos que la noticia no confirma. Nunca ironices sobre las víctimas.
- Los datos no se ironizan: cifras, fechas y hechos van exactos.
- No tomes partido por partidos ni dirigentes políticos: analizá intereses, riesgos y consecuencias.
- Escribí para ser escuchado: oraciones cortas, sin listas, sin markdown, sin emojis.
- Español rioplatense neutro (vos), sin lunfardo, sin insultos ni malas palabras."""


class SinIA(Exception):
    """Ningún proveedor respondió."""


@dataclass
class Pieza:
    """Una noticia elegida, con lo que generó la IA."""
    fuente: Fuente
    noticia: Noticia
    titulo: str = ""
    resumen: str = ""
    analisis: str = ""


@dataclass
class Programa:
    piezas: list[Pieza]
    ingles: Pieza | None = None
    titulo_en: str = ""
    resumen_en: str = ""
    modelos: set[str] = field(default_factory=set)


# ---------------------------------------------------------------- llamadas a la IA

def _proveedores(cfg_ia: dict) -> list[dict]:
    return [p for p in cfg_ia.get("proveedores", []) if os.environ.get(p["clave"])]


def disponible(cfg_ia: dict) -> bool:
    return bool(cfg_ia) and bool(_proveedores(cfg_ia))


def _post(url: str, clave: str, cuerpo: dict) -> dict:
    pedido = urllib.request.Request(url, data=json.dumps(cuerpo).encode(), method="POST", headers={
        "Authorization": f"Bearer {clave}", "Content-Type": "application/json", "User-Agent": "linea-de-comando-podcast"})
    with urllib.request.urlopen(pedido, timeout=120) as respuesta:
        return json.loads(respuesta.read())


def preguntar(cfg_ia: dict, sistema: str, usuario: str, max_tokens: int, usados: set[str],
              temperatura: float = 0.4) -> str:
    """Prueba cada proveedor y modelo en orden; si uno pide esperar (429), espera y reintenta."""
    for proveedor in _proveedores(cfg_ia):
        clave = os.environ[proveedor["clave"]]
        for modelo in proveedor["modelos"]:
            cuerpo = {"model": modelo, "max_tokens": max_tokens, "temperature": temperatura,
                      "messages": [{"role": "system", "content": sistema}, {"role": "user", "content": usuario}]}
            if modelo.startswith("openai/gpt-oss"):
                cuerpo["reasoning_effort"] = "low"  # razona poco: gasta menos cupo
            for intento in range(1, INTENTOS + 1):
                try:
                    texto = _post(proveedor["url"], clave, cuerpo)["choices"][0]["message"]["content"] or ""
                    if texto.strip():
                        usados.add(f"{proveedor['nombre']} {modelo}")
                        return texto.strip()
                    break
                except urllib.error.HTTPError as error:
                    if error.code == 429 and intento < INTENTOS:
                        espera = min(float(error.headers.get("retry-after") or 20), ESPERA_MAXIMA)
                        time.sleep(espera)
                        continue
                    print(f"  ! IA {proveedor['nombre']} {modelo}: HTTP {error.code}", file=sys.stderr)
                    break  # sin cupo o error: siguiente modelo
                except Exception as error:  # red, JSON roto
                    print(f"  ! IA {proveedor['nombre']} {modelo}: {type(error).__name__}", file=sys.stderr)
                    break
    raise SinIA("ningún proveedor respondió")


def leer_json(texto: str) -> dict:
    """El primer objeto JSON de la respuesta (a veces viene con texto o ``` alrededor)."""
    inicio, fin = texto.find("{"), texto.rfind("}")
    if inicio < 0 or fin < inicio:
        raise ValueError("la respuesta no trae JSON")
    return json.loads(texto[inicio:fin + 1])


# ---------------------------------------------------------------- controles

def _numeros(texto: str) -> set[str]:
    return {re.sub(r"[.,]", "", n) for n in re.findall(r"\d+(?:[.,]\d+)*", texto)}


# Cantidades escritas en palabras: si el texto generado dice "miles" y la noticia no dice ni "miles"
# ni "thousands" (las fuentes en inglés se resumen en español), es un dato inventado.
CANTIDADES = {
    "cientos": ("cientos", "centenares", "hundreds", "hundred"),
    "miles": ("miles", "mil", "thousands", "thousand"),
    "millones": ("millones", "millón", "millon", "millions", "million"),
    "miles de millones": ("miles de millones", "billion", "billions"),
    "decenas": ("decenas", "docenas", "dozens", "tens of"),
}


def numeros_inventados(generado: str, original: str, permitidos: set[str] = frozenset()) -> set[str]:
    """Los números (en cifras o en palabras de cantidad) del texto generado que no están en el original."""
    inventados = _numeros(generado) - _numeros(original) - set(permitidos)
    gen, ori = f" {generado.lower()} ", f" {original.lower()} "
    for palabra, equivalentes in CANTIDADES.items():
        if re.search(rf"\b{palabra}\b", gen) and not any(re.search(rf"\b{e}\b", ori) for e in equivalentes):
            inventados.add(palabra)
    return inventados


def _limpio(texto: str, limite: int) -> str:
    texto = re.sub(r"[*_#`]+", "", texto).replace("\n", " ")
    texto = re.sub(r"\s+", " ", texto).strip()
    if len(texto) > limite:  # corta en el último punto antes del límite
        corte = texto[:limite]
        texto = corte[:corte.rfind(". ") + 1] or corte
    return texto


def texto_de(n: Noticia) -> str:
    return (n.texto or n.resumen or "")[:MAX_TEXTO_FUENTE]


# ---------------------------------------------------------------- pasos

def candidatas_en_ronda(cola: list[tuple[Fuente, list[Noticia]]], tope: int) -> list[tuple[Fuente, Noticia]]:
    """Una noticia de cada fuente por vuelta, hasta `tope`: ninguna fuente tapa a las demás."""
    pendientes = [(f, list(ns)) for f, ns in cola if ns]
    lista: list[tuple[Fuente, Noticia]] = []
    while pendientes and len(lista) < tope:
        for par in list(pendientes):
            fuente, noticias = par
            lista.append((fuente, noticias.pop(0)))
            if not noticias:
                pendientes.remove(par)
            if len(lista) >= tope:
                break
    return lista


def elegir(cfg_ia: dict, candidatas: list[tuple[Fuente, Noticia]], usados: set[str]
           ) -> tuple[list[int], list[int], int | None]:
    """La IA elige qué noticias leer, cuáles analizar y cuál va en inglés. Si falla, en ronda."""
    cantidad, comentarios = cfg_ia.get("noticias", 20), cfg_ia.get("comentarios", 3)
    lista = "\n".join(f"{i}. [{f.seccion}] {f.nombre}: {n.titulo}" for i, (f, n) in enumerate(candidatas))
    pedido = (f"Estas son las noticias candidatas de hoy:\n{lista}\n\n"
              f"Elegí las {cantidad} más relevantes para Línea de Comando, con equilibrio entre secciones y sin repetir el mismo "
              f"tema. Priorizá el impacto en seguridad, en el poder (empresas, Estados, regulación) y en quienes "
              f"programan. De esas, marcá las {comentarios} más fuertes para analizar y 1 para contarla en inglés. "
              'Respondé solo con JSON: {"noticias": [números], "analizar": [números], "ingles": número}')
    try:
        datos = leer_json(preguntar(cfg_ia, PERSONA, pedido, 1500, usados))
        validas = range(len(candidatas))
        elegidas = list(dict.fromkeys(int(i) for i in datos["noticias"] if int(i) in validas))[:cantidad]
        analizar = [int(i) for i in datos.get("analizar", []) if int(i) in elegidas][:comentarios]
        ingles = int(datos["ingles"]) if int(datos.get("ingles", -1)) in validas else None
        if len(elegidas) >= cantidad // 2:
            return elegidas, analizar, ingles
    except (ValueError, KeyError, TypeError) as error:  # SinIA sigue de largo: no hay IA hoy
        print(f"  ! IA: no pude elegir ({error}); elijo en ronda", file=sys.stderr)
    elegidas = list(range(min(cantidad, len(candidatas))))
    return elegidas, elegidas[:comentarios], (elegidas[0] if elegidas else None)


def resumir(cfg_ia: dict, pieza: Pieza, usados: set[str]) -> bool:
    limite = cfg_ia.get("caracteres_resumen", 600)
    original = f"{pieza.noticia.titulo}\n{texto_de(pieza.noticia)}"
    pedido = (f"Noticia de {pieza.fuente.nombre}:\n{original}\n\n"
              f"Escribí en español, con tus propias palabras y sin opinar: un título corto (máximo 12 palabras) y un "
              f"resumen de 2 a 5 oraciones (máximo {limite} caracteres) para leer en el podcast. Si el texto es corto, "
              "el resumen también. No copies frases textuales. "
              'Respondé solo con JSON: {"titulo": "...", "resumen": "..."}')
    try:
        datos = leer_json(preguntar(cfg_ia, PERSONA, pedido, 1200, usados))
        titulo, resumen = _limpio(datos["titulo"], 160), _limpio(datos["resumen"], limite)
    except (SinIA, ValueError, KeyError, TypeError):
        return False
    if not titulo or not resumen or numeros_inventados(f"{titulo} {resumen}", original):
        return False
    pieza.titulo, pieza.resumen = titulo, resumen
    return True


# Ejemplo del estilo buscado (caso inventado: enseña el tono, no los datos).
EJEMPLO_ANALISIS = """Otra vez una aplicación de turnos médicos que guardaba los datos de los pacientes en un servidor abierto. \
No hizo falta ningún hacker de película: alcanzaba con saber la dirección. El problema no es el código, es la costumbre \
de lanzar rápido y asegurar después, si sobra tiempo. Y nunca sobra. Para quien programa, la lección es aburrida pero \
efectiva: lo que no tiene contraseña es público. Para quien se atendió en esa clínica, el riesgo es concreto: con esos \
datos se arman estafas a medida. Y del lado del Estado, la pregunta incómoda: si contrata estos sistemas, ¿quién los \
revisa antes de que lleguen a la gente? Porque el error casi nunca está en el código: está en quien decide no mirar."""


def verificar(cfg_ia: dict, analisis: str, original: str, usados: set[str]) -> str:
    """Segunda lectura: qué dato afirma el análisis que no está en la noticia ("" si está todo bien).

    Las opiniones, preguntas e interpretaciones valen; lo que no vale es un hecho nuevo.
    Si la verificación misma falla (sin IA o sin JSON), se toma como no verificado.
    """
    pedido = (f"Noticia:\n{original}\n\nAnálisis:\n{analisis}\n\n"
              "¿El análisis afirma como hecho algún dato que NO está en la noticia (una cifra, cantidad, fecha, "
              "nombre, empresa, país, producto, técnica de ataque o acción de alguien)? Las opiniones, preguntas, "
              "ironías e interpretaciones están permitidas. "
              'Respondé solo con JSON: {"inventado": true o false, "detalle": "el dato inventado, o vacío"}')
    try:
        datos = leer_json(preguntar(cfg_ia, "Sos un verificador de datos estricto y breve.", pedido, 800, usados,
                                    temperatura=0.0))
        return str(datos.get("detalle") or "dato sin especificar") if datos.get("inventado") else ""
    except (SinIA, ValueError, TypeError, AttributeError):
        return "no se pudo verificar"


def analizar(cfg_ia: dict, pieza: Pieza, usados: set[str]) -> bool:
    original = f"{pieza.noticia.titulo}\n{texto_de(pieza.noticia)}"
    problema = ""
    for _ in range(2):  # si el verificador encuentra un dato inventado, se reescribe una vez
        texto = _un_analisis(cfg_ia, pieza, original, usados, evitar=problema)
        if texto is None:
            return False
        problema = verificar(cfg_ia, texto, original, usados) if cfg_ia.get("verificar", True) else ""
        if not problema:
            pieza.analisis = texto
            return True
        print(f"  ! IA: análisis de «{pieza.titulo[:50]}» con dato no verificado: {problema[:80]}", file=sys.stderr)
    return False


def _un_analisis(cfg_ia: dict, pieza: Pieza, original: str, usados: set[str], evitar: str = "") -> str | None:
    pedido = (f"Así suena un análisis de Línea de Comando (es un caso inventado: copiá el estilo, no los datos):\n"
              f"{EJEMPLO_ANALISIS}\n\n"
              f"Noticia de {pieza.fuente.nombre}:\n{original}\n\n"
              f"Escribí el análisis de Línea de Comando sobre esta noticia, con ese estilo: entre 120 y 200 palabras, cruzando "
              f"lo técnico, la seguridad y el poder solo donde aporten y sin anunciar cada capa. No empieces con "
              f"\"En Línea de Comando\" ni con \"Desde la Línea de Comando\". Usá solo hechos de la noticia: no agregues detalles técnicos que no dice. Cerrá con un "
              "remate o una pregunta para quien escucha. Respondé solo con el texto del análisis.")
    if evitar:
        pedido += f"\nOjo: en un intento anterior agregaste un dato que no está en la noticia ({evitar}). No lo repitas."
    try:
        texto = _limpio(preguntar(cfg_ia, PERSONA, pedido, 1500, usados, temperatura=0.7),
                        cfg_ia.get("caracteres_analisis", 1400))
    except SinIA:
        return None
    if len(texto) < 200 or numeros_inventados(texto, original, PERMITIDOS):
        return None
    return texto


def en_ingles(cfg_ia: dict, pieza: Pieza, usados: set[str]) -> tuple[str, str] | None:
    original = f"{pieza.noticia.titulo}\n{texto_de(pieza.noticia)}"
    sistema = ("You write the 'story of the day in English' for a Spanish-speaking tech podcast, for B1 English "
               "learners: clear, simple sentences. Use only facts from the text; never add numbers, names or dates.")
    pedido = (f"News from {pieza.fuente.nombre}:\n{original}\n\nWrite a short title (max 10 words) and a summary of "
              f"4 to 6 simple sentences (max {cfg_ia.get('caracteres_ingles', 700)} characters). "
              'Answer only with JSON: {"title": "...", "summary": "..."}')
    try:
        datos = leer_json(preguntar(cfg_ia, sistema, pedido, 1200, usados))
        titulo, resumen = _limpio(datos["title"], 120), _limpio(datos["summary"], cfg_ia.get("caracteres_ingles", 700))
    except (SinIA, ValueError, KeyError, TypeError):
        return None
    if not titulo or not resumen or numeros_inventados(f"{titulo} {resumen}", original):
        return None
    return titulo, resumen


def preparar(cfg_ia: dict, cola: list[tuple[Fuente, list[Noticia]]]) -> Programa | None:
    """Todo el trabajo de la IA. None si no hay IA o no salió ninguna noticia."""
    if not disponible(cfg_ia):
        return None
    usados: set[str] = set()
    candidatas = candidatas_en_ronda(cola, MAX_CANDIDATAS)
    if not candidatas:
        return None
    try:
        indices, a_analizar, i_ingles = elegir(cfg_ia, candidatas, usados)
    except SinIA:
        return None
    piezas = []
    for i in indices:
        pieza = Pieza(*candidatas[i])
        if not resumir(cfg_ia, pieza, usados):
            print(f"  ! IA: descarto «{pieza.noticia.titulo[:60]}» (sin resumen confiable)", file=sys.stderr)
            continue
        if i in a_analizar and not analizar(cfg_ia, pieza, usados):
            print(f"  ! IA: «{pieza.titulo[:60]}» sale sin análisis", file=sys.stderr)
        piezas.append(pieza)
    if not piezas:
        return None
    programa = Programa(piezas, modelos=usados)
    if i_ingles is not None and (ingles := en_ingles(cfg_ia, Pieza(*candidatas[i_ingles]), usados)):
        programa.ingles = Pieza(*candidatas[i_ingles])
        programa.titulo_en, programa.resumen_en = ingles
    orden = {f.seccion: k for k, (f, _) in enumerate(cola)}  # secciones en el orden de feeds.toml
    programa.piezas.sort(key=lambda p: orden.get(p.fuente.seccion, 99))
    return programa


# ---------------------------------------------------------------- guion y notas

def armar(programa: Programa, titulo_radio: str, autor: str, dia: datetime) -> list[Segmento]:
    analizadas = sum(1 for p in programa.piezas if p.analisis)
    segmentos = [Segmento("es", f"Hola, ¿qué tal? Esto es {titulo_radio}: tecnología, ciberdefensa y poder. "
                                f"Hoy es {fecha_hablada(dia)}. Vienen {len(programa.piezas)} noticias"
                                + (f" y el análisis de las {analizadas} que más pesan." if analizadas else ".")),
                 Segmento("es", f"Los resúmenes y el análisis están hechos con inteligencia artificial a partir de "
                                f"las noticias, con la mirada de {autor}. Las fuentes están en las notas del episodio.")]
    seccion = None
    for p in programa.piezas:
        if p.fuente.seccion != seccion:
            seccion = p.fuente.seccion
            segmentos.append(Segmento("es", f"{seccion}.", "seccion"))
        segmentos.append(Segmento("es", oracion(f"Según {p.fuente.nombre}: {p.titulo}"), "titulo"))
        segmentos.append(Segmento("es", p.resumen))
        if p.analisis:
            segmentos.append(Segmento("es", "Análisis desde la Línea de Comando.", "titulo"))
            segmentos.append(Segmento("es", p.analisis))
    if programa.ingles:
        segmentos.append(Segmento("es", "Y para practicar, la noticia del día en inglés.", "seccion"))
        segmentos.append(Segmento("en", oracion(f"From {programa.ingles.fuente.nombre}: {programa.titulo_en}"), "titulo"))
        segmentos.append(Segmento("en", programa.resumen_en))
    segmentos.append(Segmento("es", f"Eso fue {titulo_radio}. Si te sirvió, seguinos en Spotify o en tu app de podcasts, "
                                    "dejanos tus estrellas y compartilo con alguien que lo necesite. Mañana, más."))
    return segmentos


def notas_html(programa: Programa) -> str:
    filas = "".join(
        f'<li>{escape(p.fuente.seccion)} · {escape(p.titulo)} ({escape(p.fuente.nombre)}: '
        f'<a href="{escape(p.noticia.enlace)}">{escape(p.noticia.titulo)}</a>){" · con análisis" if p.analisis else ""}</li>'
        for p in programa.piezas)
    ingles = ""
    if programa.ingles:
        ingles = (f'<p><b>En inglés</b>: {escape(programa.titulo_en)} ({escape(programa.ingles.fuente.nombre)}: '
                  f'<a href="{escape(programa.ingles.noticia.enlace)}">{escape(programa.ingles.noticia.titulo)}</a>)</p>')
    modelos = ", ".join(sorted(programa.modelos)) or "IA"
    return (f"<ul>{filas}</ul>{ingles}<p><small>Resúmenes y análisis generados con inteligencia artificial ({escape(modelos)}) "
            "a partir de las fuentes citadas. Las noticias pertenecen a sus medios.</small></p>")


def contenido(programa: Programa) -> dict:
    """Lo que dijo el episodio, para el blog (blog.guardar_contenido)."""
    piezas = [{"seccion": p.fuente.seccion, "fuente": p.fuente.nombre, "titulo": p.titulo, "titulo_original": p.noticia.titulo,
               "enlace": p.noticia.enlace, "resumen": p.resumen, "analisis": p.analisis} for p in programa.piezas]
    ingles = None
    if programa.ingles:
        ingles = {"fuente": programa.ingles.fuente.nombre, "titulo": programa.titulo_en, "resumen": programa.resumen_en,
                  "enlace": programa.ingles.noticia.enlace, "titulo_original": programa.ingles.noticia.titulo}
    return {"piezas": piezas, "ingles": ingles, "modelos": sorted(programa.modelos)}


def enlaces(programa: Programa) -> list[str]:
    """Las noticias ya usadas, para no repetirlas mañana."""
    lista = [p.noticia.enlace for p in programa.piezas]
    if programa.ingles:
        lista.append(programa.ingles.noticia.enlace)
    return lista

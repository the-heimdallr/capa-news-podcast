"""Offline tests with no network or audio:  python -m unittest discover tests"""
from __future__ import annotations

import json
import tempfile
import unittest
import unittest.mock
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path

from radio import __main__ as principal
from radio import analisis, blog, feeds, guion, podcast, telegram, voz

RSS = b"""<?xml version="1.0"?><rss version="2.0"><channel><title>X</title>
<item><title><![CDATA[Sale Python 3.15]]></title><link>https://a/1</link>
<description>&lt;p&gt;Novedades del &lt;b&gt;int&#233;rprete&lt;/b&gt;. Mas info en https://python.org&lt;/p&gt;</description>
<pubDate>Sat, 21 Nov 2026 08:00:00 GMT</pubDate></item>
<item><title>Sin enlace</title></item>
</channel></rss>"""

ATOM = b"""<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom">
<entry><title>Linux 7.1</title><link rel="alternate" href="https://b/1"/>
<updated>2026-11-21T10:00:00Z</updated><summary>Nuevo kernel.</summary></entry></feed>"""

AHORA = datetime(2026, 11, 21, 12, tzinfo=timezone.utc)


def noticia(titulo: str, enlace: str, horas: float | None = 1, **extra) -> feeds.Noticia:
    fecha = None if horas is None else AHORA - timedelta(hours=horas)
    return feeds.Noticia(titulo, enlace, extra.pop("resumen", ""), fecha, **extra)


class FeedsTest(unittest.TestCase):
    def test_rss(self):
        [n] = feeds.leer(RSS)  # the item without a link is discarded
        self.assertEqual(n.titulo, "Sale Python 3.15")
        self.assertEqual(n.resumen, "Novedades del intérprete. Mas info en")
        self.assertEqual(n.fecha, datetime(2026, 11, 21, 8, tzinfo=timezone.utc))

    def test_atom(self):
        [n] = feeds.leer(ATOM)
        self.assertEqual((n.titulo, n.enlace, n.resumen), ("Linux 7.1", "https://b/1", "Nuevo kernel."))
        self.assertEqual(n.fecha.hour, 10)

    def test_primer_parrafo_con_texto(self):
        self.assertEqual(feeds.texto_plano("<p>corto</p><p>Este es el párrafo que vale la pena.</p><p>otro</p>"),
                         "Este es el párrafo que vale la pena.")


def fuente(nombre: str = "F", idioma: str = "es", seccion: str = "S", **extra) -> guion.Fuente:
    datos = dict(nombre=nombre, url="u", idioma=idioma, seccion=seccion, seccion_en=f"{seccion} EN",
                 maximo=5, horas=36)
    datos.update(extra)
    return guion.Fuente(**datos)


class GuionTest(unittest.TestCase):
    def test_fuentes_de_aplica_valores_por_defecto(self):
        config = {"radio": {"max_por_fuente": 2, "horas": 36},
                  "seccion": [{"nombre": "IA", "nombre_en": "AI", "fuentes": [
                      {"nombre": "A", "url": "u"}, {"nombre": "B", "url": "v", "idioma": "en", "max": 4,
                                                    "horas": 168, "filtro": ["Google"]}]}]}
        a, b = guion.fuentes_de(config)
        self.assertEqual((a.idioma, a.maximo, a.horas, a.seccion_en), ("es", 2, 36, "AI"))
        self.assertEqual((b.idioma, b.maximo, b.horas, b.filtro), ("en", 4, 168, ("google",)))

    def test_candidatas_respeta_topes_fecha_vistos_y_filtro(self):
        f = fuente(maximo=2)
        lista = [noticia("vieja", "e/0", horas=50), noticia("ya leída", "e/1"),
                 noticia("nueva uno", "e/2"), noticia("sin fecha", "e/3", horas=None), noticia("sobra", "e/4")]
        [(_, elegidas)] = guion.candidatas([(f, lista)], {"e/1"}, AHORA)
        self.assertEqual([n.titulo for n in elegidas], ["nueva uno", "sin fecha"])
        filtrada = fuente(filtro=("google",))
        [(_, elegidas)] = guion.candidatas([(filtrada, [noticia("Google lanza algo", "g/1"),
                                                        noticia("Recetas de cocina", "g/2"),
                                                        noticia("googleado", "g/3")])], set(), AHORA)
        self.assertEqual([n.enlace for n in elegidas], ["g/1"])  # whole word, not "googleado"

    def test_candidatas_saca_titulos_repetidos_entre_fuentes(self):
        a = (fuente("A"), [noticia("Llega GPT-9", "a/1")])
        b = (fuente("B"), [noticia("llega gpt 9", "b/1"), noticia("Otra", "b/2")])
        resultado = guion.candidatas([a, b], set(), AHORA)
        self.assertEqual([n.enlace for _, ns in resultado for n in ns], ["a/1", "b/2"])

    def test_elegir_reparte_por_idioma_y_ordena_espanol_primero(self):
        en = fuente("EN", idioma="en", seccion="S1")
        es1 = fuente("ES1", seccion="S1")
        es2 = fuente("ES2", seccion="S2")
        por_fuente = [(en, [noticia(f"en {i}", f"en/{i}", resumen="x" * 70) for i in range(5)]),
                      (es1, [noticia(f"uno {i}", f"es1/{i}", resumen="x" * 70) for i in range(5)]),
                      (es2, [noticia(f"dos {i}", f"es2/{i}", resumen="x" * 70) for i in range(5)])]
        elegidas = guion.elegir(por_fuente, set(), AHORA, caracteres=416, max_caracteres=700)
        titulos = [n.titulo for _, n in elegidas]
        # 104 or 105 characters per story: 2 in Spanish (one per source) and 2 in English
        self.assertEqual(titulos, ["uno 0", "dos 0", "en 0", "en 1"])

    def test_elegir_pasa_lo_que_sobra_al_otro_idioma(self):
        es = fuente("ES")
        en = fuente("EN", idioma="en")
        por_fuente = [(es, [noticia("único", "es/0", resumen="x" * 70)]),
                      (en, [noticia(f"en {i}", f"en/{i}", resumen="x" * 70) for i in range(5)])]
        elegidas = guion.elegir(por_fuente, set(), AHORA, caracteres=416, max_caracteres=700)
        self.assertEqual(sum(1 for f, _ in elegidas if f.idioma == "en"), 3)

    def test_elegir_respeta_proporcion_en_y_pasa_sobrante(self):
        es = fuente("ES", maximo=10)
        en = fuente("EN", idioma="en", maximo=10)
        # Each story weighs about 104 characters (len("en 0") + 70 + 30 = 104). With 1040 chars: 10 stories.
        por_fuente = [
            (es, [noticia(f"es {i}", f"es/{i}", resumen="x" * 70) for i in range(10)]),
            (en, [noticia(f"en {i}", f"en/{i}", resumen="x" * 70) for i in range(10)]),
        ]
        elegidas = guion.elegir(por_fuente, set(), AHORA, caracteres=1040, max_caracteres=700, proporcion_en=0.7)
        cant_es = sum(1 for f, _ in elegidas if f.idioma == "es")
        cant_en = sum(1 for f, _ in elegidas if f.idioma == "en")
        self.assertEqual(cant_es, 3)
        self.assertEqual(cant_en, 7)

        # If English stories are missing, the remainder goes to Spanish
        por_fuente_poco_en = [
            (es, [noticia(f"es {i}", f"es/{i}", resumen="x" * 70) for i in range(10)]),
            (en, [noticia(f"en {i}", f"en/{i}", resumen="x" * 70) for i in range(2)]),
        ]
        elegidas2 = guion.elegir(por_fuente_poco_en, set(), AHORA, caracteres=1040, max_caracteres=700, proporcion_en=0.7)
        self.assertEqual(sum(1 for f, _ in elegidas2 if f.idioma == "en"), 2)
        self.assertEqual(sum(1 for f, _ in elegidas2 if f.idioma == "es"), 8)

    def test_recortar_en_fin_de_oracion(self):
        texto = "Primera oración bastante larga. Segunda oración que no entra en el límite."
        self.assertEqual(guion.recortar(texto, 40), "Primera oración bastante larga.")
        self.assertTrue(guion.recortar("palabra " * 20, 30).endswith("…"))

    def test_cuerpo_usa_el_texto_largo_y_saca_el_titulo_repetido(self):
        n = noticia("Sale Linux 7", "l/1", resumen="corto")
        n.texto = "Sale Linux 7. Trae muchas novedades."
        self.assertEqual(guion.cuerpo(n, fuente(), 700), "Trae muchas novedades.")
        self.assertEqual(guion.cuerpo(n, fuente(repo=True), 700), "corto")
        self.assertEqual(guion.cuerpo(n, fuente(resumen=False), 700), "")

    def test_armar_espanol_primero_y_despues_ingles(self):
        elegidas = [
            (fuente("MuyLinux", seccion="Linux"), noticia("Nuevo Debian", "1", resumen="Sale Debian.")),
            (fuente("Blog", idioma="en", seccion="Linux"), noticia("Big release?", "2", resumen="Details.")),
            (fuente("Trending", idioma="en", seccion="GitHub", repo=True), noticia("dueño/mi-repo_genial", "3", resumen="A tool.")),
            (fuente("HN", idioma="en", seccion="GitHub", resumen=False), noticia("Título HN", "4", resumen="Points: 30")),
        ]
        segs = guion.armar(elegidas, "Radio", AHORA, 200)
        textos = [(s.idioma, s.texto) for s in segs]
        self.assertIn("1 noticias en español y 3 en inglés", segs[0].texto)
        self.assertIn("sábado 21 de noviembre", segs[0].texto)
        self.assertLess(textos.index(("es", "De MuyLinux: Nuevo Debian.")), textos.index(("en", "And now, the news in English.")))
        self.assertIn(("es", "Linux."), textos)
        self.assertIn(("en", "Linux EN."), textos)  # the section is announced in English
        self.assertIn(("en", "From Blog: Big release?"), textos)  # avoid double "?."
        self.assertIn(("en", "Repository mi repo genial, by dueño."), textos)
        self.assertIn(("en", "A tool."), textos)
        self.assertIn(("en", "From HN: Título HN."), textos)
        self.assertNotIn(("en", "Points: 30"), textos)
        self.assertEqual([s.tipo for s in segs if s.texto == "Linux."], ["seccion"])

    def test_armar_sin_noticias(self):
        segs = guion.armar([], "Radio", AHORA, 200)
        self.assertIn("No encontré noticias", segs[-1].texto)


class VozTest(unittest.TestCase):
    def test_limpiar(self):
        self.assertEqual(voz.limpiar("🧠 两小时 Train your LLM."), "Train your LLM.")

    def test_fichas_respetan_el_texto_y_marcan_palabras(self):
        t = voz.Tramo("es", "texto", "Hola, mundo: 3,5 GB.", 1000, 3000,
                      [(1100, "Hola"), (1500, "mundo"), (1900, "tres coma cinco"), (2400, "GB")])
        fichas = voz.fichas(t)
        self.assertEqual("".join(x for _, x in fichas), t.texto)  # text remains unchanged
        self.assertEqual([m for m, x in fichas if m >= 0], [1100, 1500, 2400])  # unmatched text is not highlighted

    def test_duracion(self):
        self.assertEqual(voz.duracion_segundos(1_210_464), 202)


class PodcastTest(unittest.TestCase):
    def test_episodios_feed_y_vistos(self):
        cfg = {"titulo": "Radio & Co", "descripcion": "d", "idioma": "es"}
        with tempfile.TemporaryDirectory() as tmp:
            carpeta = Path(tmp)
            for dia in range(1, 5):
                ep = {"id": f"radio-tecno-2026-11-0{dia}", "titulo": f"Día {dia}", "publicado": f"2026-11-0{dia}T06:00:00-03:00",
                      "archivo": f"episodios/2026-11-0{dia}.mp3", "bytes": 3, "segundos": 61, "notas": "<ul></ul>"}
                episodios = podcast.agregar_episodio(carpeta, b"mp3", ep, guardar=3)
            self.assertEqual([e["id"][-2:] for e in episodios], ["04", "03", "02"])
            self.assertFalse((carpeta / "episodios/2026-11-01.mp3").exists())  # the old one was deleted
            self.assertTrue(podcast.hay_episodio(carpeta, "2026-11-04"))
            self.assertFalse(podcast.hay_episodio(carpeta, "2026-11-01"))

            podcast.escribir_feed(carpeta, episodios, cfg, "https://x.github.io/radio/")
            raiz = ET.parse(carpeta / "feed.xml").getroot()
            items = raiz.findall("channel/item")
            self.assertEqual(len(items), 3)
            self.assertEqual(items[0].find("enclosure").get("url"), "https://x.github.io/radio/episodios/2026-11-04.mp3")
            self.assertEqual(raiz.find("channel/title").text, "Radio & Co")
            podcast.escribir_feed(carpeta, episodios, {**cfg, "titulo_feed": "Radio · Sub"}, "https://x.github.io/radio/")
            self.assertEqual(ET.parse(carpeta / "feed.xml").getroot().find("channel/title").text, "Radio · Sub")
            podcast.escribir_feed(carpeta, episodios, cfg, "https://x.github.io/radio/")
            self.assertIsNone(items[0].find("{https://podcastindex.org/namespace/1.0}transcript"))
            itunes = "{http://www.itunes.com/dtds/podcast-1.0.dtd}"
            self.assertIsNone(raiz.find(f"channel/{itunes}owner"))  # no owner without email
            podcast.escribir_feed(carpeta, episodios, {**cfg, "email": "a@b.c", "portada": "portada.png"},
                                  "https://x.github.io/radio/")
            canal = ET.parse(carpeta / "feed.xml").getroot().find("channel")
            self.assertEqual(canal.find(f"{itunes}owner/{itunes}email").text, "a@b.c")
            self.assertEqual(canal.find(f"{itunes}image").get("href"), "https://x.github.io/radio/portada.png")

            tramo = voz.Tramo("es", "texto", "Hola, mundo.", 0, 1500, [(100, "Hola"), (600, "mundo")])
            podcast.guardar_transcripcion(carpeta, "2026-11-04", [tramo])
            self.assertIn("00:00:00.100 --> 00:00:01.500\nHola, mundo.", (carpeta / "episodios/2026-11-04.vtt").read_text())
            datos = json.loads((carpeta / "episodios/2026-11-04.json").read_text())
            self.assertEqual(datos["tramos"][0]["fichas"], [[100, "Hola"], [-1, ", "], [600, "mundo"], [-1, "."]])
            episodios[0]["vtt"] = "episodios/2026-11-04.vtt"
            podcast.escribir_feed(carpeta, episodios, cfg, "https://x.github.io/radio/")
            item = ET.parse(carpeta / "feed.xml").getroot().find("channel/item")
            self.assertEqual(item.find("{https://podcastindex.org/namespace/1.0}transcript").get("url"),
                             "https://x.github.io/radio/episodios/2026-11-04.vtt")
            podcast.escribir_pagina(carpeta, episodios, cfg)
            self.assertIn("Radio &amp; Co", (carpeta / "escuchar.html").read_text())
            manifiesto = json.loads((carpeta / "manifest.webmanifest").read_text())  # installable app
            self.assertEqual(manifiesto["name"], "Radio & Co")
            self.assertEqual(manifiesto["display"], "standalone")
            for nombre in ("sw.js", "icono-192.png", "icono-512.png"):
                self.assertTrue((carpeta / nombre).stat().st_size > 0, nombre)
            self.assertTrue((carpeta / "icono-512.png").read_bytes().startswith(b"\x89PNG"))
            self.assertIn('rel="manifest"', (carpeta / "index.html").read_text())
            self.assertIn("blog/2026-11-04.html", ET.parse(carpeta / "feed.xml").getroot().find("channel/item/link").text)
            self.assertIn("navigator.share", (carpeta / "escuchar.html").read_text())

            hoy = datetime(2026, 11, 21)
            podcast.guardar_vistos(carpeta, {"viejo": "2026-11-01", "reciente": "2026-11-20"}, ["nuevo"], hoy)
            vistos = json.loads((carpeta / "vistos.json").read_text())
            self.assertEqual(vistos, {"reciente": "2026-11-20", "nuevo": "2026-11-21"})


def fuente_de(nombre: str, seccion: str, idioma: str = "es") -> guion.Fuente:
    return guion.Fuente(nombre, "u", idioma, seccion, seccion, 2, 36)


class AnalisisTest(unittest.TestCase):
    CFG = {"noticias": 2, "comentarios": 1, "caracteres_resumen": 400,
           "proveedores": [{"nombre": "Falsa", "url": "u", "clave": "CLAVE_FALSA", "modelos": ["m"]}]}

    def cola(self):
        return [(fuente_de("Segu-Info", "Ciberdefensa"),
                 [noticia("Filtran 3 millones de datos", "https://a/1", texto="Un ataque expuso 3 millones de registros.")]),
                (fuente_de("The Record", "Ciberdefensa", "en"),
                 [noticia("Agency warns of new malware", "https://b/1", texto="The agency published 2 advisories.")]),
                (fuente_de("El País", "Poder y tecnología"),
                 [noticia("La UE regula la IA", "https://c/1", texto="El reglamento entra en vigor en 2027.")])]

    def respuestas(self, _cfg, sistema, usuario, max_tokens, usados, temperatura=0.4):
        usados.add("Falsa m")
        if "candidatas" in usuario:
            return '```json\n{"noticias": [0, 1], "analizar": [0], "ingles": 1}\n```'
        if "¿El análisis afirma" in usuario:
            return '{"inventado": false, "detalle": ""}'
        if "análisis de Línea de Comando" in usuario:
            return "En Línea de Comando vemos que 3 millones de registros expuestos son un problema político. " * 4
        if "News from" in usuario:
            return '{"title": "A new malware warning", "summary": "The agency published 2 advisories."}'
        if "Filtran" in usuario:
            return '{"titulo": "Filtración masiva", "resumen": "Un ataque expuso 3 millones de registros."}'
        return '{"titulo": "Aviso por malware", "resumen": "La agencia publicó 99 avisos."}'  # 99 is invented

    def test_sin_clave_no_usa_ia(self):
        with unittest.mock.patch.dict("os.environ", {}, clear=True):
            self.assertIsNone(analisis.preparar(self.CFG, self.cola()))

    def test_programa_completo_y_controles(self):
        with unittest.mock.patch.dict("os.environ", {"CLAVE_FALSA": "x"}), \
             unittest.mock.patch.object(analisis, "preguntar", side_effect=self.respuestas):
            programa = analisis.preparar(self.CFG, self.cola())
        # the second story is discarded: its summary contains a number absent from the source
        self.assertEqual([p.titulo for p in programa.piezas], ["Filtración masiva"])
        self.assertIn("3 millones", programa.piezas[0].analisis)
        self.assertEqual(programa.titulo_en, "A new malware warning")
        segmentos = analisis.armar(programa, "Línea de Comando", "Javier Velazquez", AHORA)
        textos = [s.texto for s in segmentos]
        self.assertIn("Según Segu-Info: Filtración masiva.", textos)
        self.assertIn("Análisis desde la Línea de Comando.", textos)
        self.assertTrue(any("inteligencia artificial" in t and "Javier Velazquez" in t for t in textos))
        self.assertEqual([s.idioma for s in segmentos if s.idioma == "en"], ["en", "en"])  # only the final block
        notas = analisis.notas_html(programa)
        self.assertIn("https://a/1", notas)
        self.assertIn("generados con inteligencia artificial", notas)
        self.assertEqual(analisis.enlaces(programa), ["https://a/1", "https://b/1"])

    def test_si_la_ia_no_responde_vuelve_none(self):
        def falla(*_):
            raise analisis.SinIA()
        with unittest.mock.patch.dict("os.environ", {"CLAVE_FALSA": "x"}), \
             unittest.mock.patch.object(analisis, "preguntar", side_effect=falla):
            self.assertIsNone(analisis.preparar(self.CFG, self.cola()))

    def test_cantidades_en_palabras(self):
        self.assertEqual(analisis.numeros_inventados("Afectó a miles de usuarios", "Hit some users"), {"miles"})
        self.assertEqual(analisis.numeros_inventados("Afectó a miles de usuarios", "Thousands of users"), set())
        self.assertEqual(analisis.numeros_inventados("Expuso millones de datos", "Expuso 3 millones"), set())
        self.assertEqual(analisis.numeros_inventados("Una milla", "nada"), set())  # "mil" as a whole word

    def test_verificador_hace_reescribir_y_si_insiste_descarta(self):
        llamadas = []
        def responder(_cfg, sistema, usuario, max_tokens, usados, temperatura=0.4):
            llamadas.append(usuario)
            if "¿El análisis afirma" in usuario:
                return '{"inventado": true, "detalle": "nombra a una empresa que no está"}'
            return "Un análisis largo con ironía y sin cifras raras. " * 6
        pieza = analisis.Pieza(fuente_de("X", "Ciberdefensa"), noticia("Algo pasó", "https://x/1", texto="Pasó algo."))
        pieza.titulo = "Algo pasó"
        with unittest.mock.patch.object(analisis, "preguntar", side_effect=responder):
            self.assertFalse(analisis.analizar({}, pieza, set()))
        self.assertEqual(len(llamadas), 4)  # analysis, verification, rewrite, verification
        self.assertIn("nombra a una empresa que no está", llamadas[2])
        self.assertEqual(pieza.analisis, "")

    def test_numeros_inventados_y_json(self):
        self.assertEqual(analisis.numeros_inventados("Hubo 1.500 casos y 20 %", "hubo 1500 casos"), {"20"})
        self.assertEqual(analisis.numeros_inventados("En Línea de Comando", "nada", analisis.PERMITIDOS), set())
        self.assertEqual(analisis.leer_json('Claro: {"a": 1} listo'), {"a": 1})
        with self.assertRaises(ValueError):
            analisis.leer_json("sin json")


class TitulosYCapitulosTest(unittest.TestCase):
    def test_titulo_con_temas_y_fecha(self):
        self.assertEqual(podcast.titulo_episodio("Línea de Comando", "6/12", []), "Línea de Comando · 6/12")
        self.assertEqual(podcast.titulo_episodio("Línea de Comando", "6/12", ["Hackeo a Mixpanel", "La NSA frena a la IA"]),
                         "Hackeo a Mixpanel, La NSA frena a la IA | Línea de Comando 6/12")
        largo = podcast.titulo_episodio("Línea de Comando", "6/12", ["A" * 60, "B" * 30])
        self.assertNotIn("B", largo)  # stays within the limit

    def test_capitulos_desde_las_secciones(self):
        tramos = [voz.Tramo("es", "texto", "Hola.", 0, 900), voz.Tramo("es", "seccion", "Ciberdefensa.", 65_000, 66_000),
                  voz.Tramo("es", "seccion", "Poder y tecnología.", 3_725_000, 3_726_000)]
        self.assertEqual(podcast.capitulos_html(tramos), "<p><b>Capítulos</b><br>(00:00) Apertura<br>"
                         "(01:05) Ciberdefensa<br>(1:02:05) Poder y tecnología</p>")
        self.assertEqual(podcast.capitulos_html(tramos[:2]), "")  # fewer than three: no chapters


class BlogTest(unittest.TestCase):
    CFG = {"titulo": "Línea de Comando", "descripcion": "Tecnología & poder", "autor": "Javier Velazquez"}

    def test_historial_entradas_archivo_y_portada(self):
        with tempfile.TemporaryDirectory() as tmp:
            carpeta = Path(tmp)
            pieza = {"seccion": "Ciberdefensa", "fuente": "Segu-Info", "titulo": "Filtración <masiva>",
                     "titulo_original": "Filtran datos", "enlace": "https://a/1", "resumen": "Un ataque.",
                     "analisis": "En Línea de Comando vemos un riesgo."}
            blog.guardar_contenido(carpeta, "2026-11-30", {"piezas": [pieza], "ingles": None, "modelos": []})
            blog.guardar_contenido(carpeta, "2026-12-05", {"piezas": [{**pieza, "analisis": ""}], "modelos": [],
                                   "ingles": {"fuente": "The Verge", "titulo": "Story", "resumen": "Simple text.",
                                              "enlace": "https://v/1", "titulo_original": "Orig"}})
            (carpeta / "episodios").mkdir()
            (carpeta / "episodios/2026-12-05.mp3").write_bytes(b"x")  # only the latest one has audio
            # an episode from before the blog: fill it from the titles in its notes
            notas = '<ul><li>Linux · MuyLinux: <a href="https://m/1">Sale el kernel &amp; más</a></li></ul>'
            (carpeta / "episodios.json").write_text(json.dumps([{"archivo": "episodios/2026-11-20.mp3", "notas": notas}]))
            blog.escribir(carpeta, self.CFG, "https://x.github.io/ldc/")

            vieja = (carpeta / "blog/2026-11-30.html").read_text()
            self.assertIn("Filtración &lt;masiva&gt;", vieja)  # escaped
            self.assertIn("Análisis desde la Línea de Comando.", vieja)
            self.assertIn("ya no está disponible", vieja)
            self.assertIn('og:url" content="https://x.github.io/ldc/blog/2026-11-30.html"', vieja)
            nueva = (carpeta / "blog/2026-12-05.html").read_text()
            self.assertIn('src="../episodios/2026-12-05.mp3"', nueva)
            self.assertIn('lang="en"', nueva)
            self.assertIn("Sale el kernel &amp; más", (carpeta / "blog/2026-11-20.html").read_text())
            portada = (carpeta / "index.html").read_text()
            self.assertIn("Último episodio · Sábado 5 de diciembre de 2026", portada)
            self.assertIn("beforeinstallprompt", portada)
            archivo = (carpeta / "archivo.html").read_text()
            self.assertEqual([m for m in ("Diciembre de 2026", "Noviembre de 2026") if m in archivo],
                             ["Diciembre de 2026", "Noviembre de 2026"])
            self.assertEqual(len(blog.cargar_historial(carpeta)), 3)


class TelegramTest(unittest.TestCase):
    CANAL = {"nombre": "Ciberdefensa", "chat": "@canal", "secciones": ["Ciberdefensa"]}
    DATOS = {"piezas": [
        {"seccion": "Linux", "fuente": "MuyLinux", "titulo": "Kernel", "enlace": "https://l/1", "resumen": "r", "analisis": ""},
        {"seccion": "Ciberdefensa", "fuente": "A", "titulo": "Sin análisis", "enlace": "https://a/1", "resumen": "r1", "analisis": ""},
        {"seccion": "Ciberdefensa", "fuente": "B & C", "titulo": "Con <análisis>", "enlace": "https://b/1", "resumen": "r2",
         "analisis": "Ironía."}]}

    def test_mensajes_filtra_ordena_y_escapa(self):
        textos = telegram.mensajes(self.CANAL, self.DATOS, "Línea de Comando", "https://x/blog/2026-12-06.html", "2026-12-06")
        self.assertEqual(len(textos), 1)
        texto = textos[0]
        self.assertNotIn("Kernel", texto)  # another section
        self.assertLess(texto.index("Con &lt;análisis&gt;"), texto.index("Sin análisis"))  # analyzed first
        self.assertIn("Fuente: B &amp; C", texto)
        self.assertIn("&gt;_ <b>Línea de Comando</b> · Ciberdefensa · Domingo 6 de diciembre de 2026", texto)
        self.assertIn("https://x/blog/2026-12-06.html", texto)

    def test_mensajes_largos_se_parten_y_dia_sin_noticias(self):
        muchas = {"piezas": [{"seccion": "Ciberdefensa", "fuente": "F", "titulo": f"T{i}", "enlace": "https://f",
                              "resumen": "x" * 900, "analisis": ""} for i in range(10)]}
        textos = telegram.mensajes(self.CANAL, muchas, "LdC", "https://x", "2026-12-06")
        self.assertGreater(len(textos), 1)
        self.assertTrue(all(len(t) <= 4096 for t in textos))
        vacio = telegram.mensajes(self.CANAL, {"piezas": []}, "LdC", "https://x", "2026-12-06")
        self.assertIn("Hoy no hubo noticias de ciberdefensa", vacio[0])

    def test_publicar_manda_texto_y_audio_y_saltea_canales_vacios(self):
        with tempfile.TemporaryDirectory() as tmp:
            carpeta = Path(tmp)
            blog.guardar_contenido(carpeta, "2026-12-06", self.DATOS)
            (carpeta / "episodios").mkdir()
            (carpeta / "episodios/2026-12-06.mp3").write_bytes(b"mp3")
            cfg_tg = {"canales": [self.CANAL, {"nombre": "Otro", "chat": "", "secciones": ["Linux"]}]}
            with unittest.mock.patch.object(telegram, "llamar") as llamar, \
                 unittest.mock.patch.object(telegram, "esperar_en_linea", return_value=True):
                fallas = telegram.publicar(carpeta, {"titulo": "LdC", "autor": "J"}, cfg_tg, "https://x", "2026-12-06", "T")
        self.assertEqual(fallas, 0)
        self.assertEqual([c.args[1] for c in llamar.call_args_list], ["sendMessage", "sendAudio"])
        self.assertEqual(llamar.call_args_list[1].args[3][2], b"mp3")

    def test_multipart_lleva_campos_y_archivo(self):
        cuerpo, tipo = telegram._multipart({"chat_id": "@c"}, ("audio", "a.mp3", b"DATOS", "audio/mpeg"))
        self.assertIn(b'name="chat_id"', cuerpo)
        self.assertIn(b'filename="a.mp3"', cuerpo)
        self.assertIn(b"DATOS", cuerpo)
        self.assertTrue(tipo.startswith("multipart/form-data; boundary="))


class MainTest(unittest.TestCase):
    def test_ampliar_duplica_horas_y_suma_una_noticia(self):
        fuente = guion.fuentes_de({"radio": {"horas": 36, "max_por_fuente": 2},
                                   "seccion": [{"nombre": "S", "fuentes": [{"nombre": "F", "url": "u", "idioma": "es"}]}]})[0]
        ampliada, = principal.ampliar([(fuente, [])])
        self.assertEqual((ampliada[0].horas, ampliada[0].maximo), (72, 3))
        self.assertEqual((fuente.horas, fuente.maximo), (36, 2))  # the original is unchanged

    def test_solo_sitio_rehace_con_la_direccion_nueva(self):
        with tempfile.TemporaryDirectory() as tmp:
            carpeta = Path(tmp)
            ep = {"id": "radio-tecno-2026-12-05", "titulo": "Línea de Comando", "publicado": "2026-12-05T06:00:00-03:00",
                  "archivo": "episodios/2026-12-05.mp3", "bytes": 3, "segundos": 61, "notas": "<ul></ul>"}
            podcast.agregar_episodio(carpeta, b"mp3", ep, guardar=7)
            self.assertEqual(principal.main(["--salida", tmp, "--solo-sitio", "--base-url", "https://x.github.io/nuevo"]), 0)
            item = ET.parse(carpeta / "feed.xml").getroot().find("channel/item")
            self.assertEqual(item.find("enclosure").get("url"), "https://x.github.io/nuevo/episodios/2026-12-05.mp3")
            self.assertEqual(item.find("guid").text, "radio-tecno-2026-12-05")  # id stays unchanged: no duplicates
            self.assertTrue((carpeta / "index.html").exists())

    def test_avisar_github_escribe_la_salida(self):
        with tempfile.TemporaryDirectory() as tmp:
            salida = Path(tmp, "salida")
            with unittest.mock.patch.dict("os.environ", {"GITHUB_OUTPUT": str(salida)}):
                principal.avisar_github(True)
            self.assertEqual(salida.read_text(), "nuevo=true\n")


if __name__ == "__main__":
    unittest.main()

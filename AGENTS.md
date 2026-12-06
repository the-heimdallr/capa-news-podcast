# AGENTS.md — 19_Radio_Tecno

## Sobre el proyecto

Podcast diario de unos 30 minutos de noticias de tecnología (IA, Google, Microsoft, NVIDIA, programación, Python, Linux, repos de GitHub) leídas con voz de mujer (edge-tts): primero todas en español y después todas en inglés, porque Javier está aprendiendo inglés. Cada episodio tiene transcripción con el tiempo de cada palabra y `escuchar.html` la marca mientras suena y comparte el audio, el texto o el link por WhatsApp u otra app. El sitio se instala como app en el celular (PWA: `radio/app/` con `sw.js` e íconos; el manifiesto lo arma `podcast.py`). El JavaScript se limita a lo que corre en el navegador (`escuchar.html`, `sw.js` y el botón de instalar). Python 3.12, solo librería estándar más `edge-tts`. Desde el 05/12/2026 (T-008) usa IA (`radio/analisis.py`, sección `[ia]` de `feeds.toml`): elige unas 22 noticias, las resume con palabras propias, analiza 3 con la mirada de Javier (programador, ciberdefensa y ciencias políticas) y cierra con la noticia del día en inglés. La marca (tono de voz, logo, portada, colores, tipografía y textos listos) está en `marca/MARCA.md`: leelo antes de escribir textos, prompts o diseños de Línea de Comando. El sitio es el blog de Línea de Comando (`radio/blog.py`): cada episodio deja `contenido/AAAA-MM-DD.json` y una entrada `blog/AAAA-MM-DD.html` que no se borran nunca (historial), con portada, archivo por mes y la app para instalar; el audio se guarda solo 7 días. Sin IA, el blog guarda solo títulos y enlaces. Clave `RADIO_GROQ_API_KEY` (y opcional `RADIO_NVIDIA_API_KEY`) como secreto del repo; propia, no comparte cupo con Jarvis ni con los subagentes. Descarta todo texto con números que no estén en la fuente; sin clave o si la IA falla, el episodio sale con la lectura de las fuentes como antes (`--sin-ia` lo fuerza). La configuración está en `feeds.toml`. Comentarios, docstrings y README en inglés (portfolio); nombres del código, textos del podcast y prompts en español. Se ejecuta con `python -m radio [--dry-run]` y se prueba con `python -m unittest discover tests`. GitHub Actions (`.github/workflows/episodio.yml`) lo arma todos los días a las 05:17 de Argentina, con respaldos a las 08:47 y 12:27 que no hacen nada si ya existe el episodio, y lo publica en la rama `gh-pages` (GitHub Pages, repo público `the-heimdallr/capa-news-podcast`); esa rama se reescribe en cada corrida y guarda solo los últimos 7 episodios. Pedido de Javier del 21/11/2026, desde mi-segundo-cerebro. El nombre público es **Línea de Comando** (desde el 06/12/2026; antes se llamó Capa 8, descartado por haber otros 7 podcasts con ese nombre, ver `marca/COMPETENCIA.md`) (tecnología, ciberdefensa y poder, con Javier Velazquez) y se prepara para Spotify: título, autor, mail y portada en `feeds.toml` y `radio/app/portada.png`; desde el 05/12/2026 el repo se llama `capa-news-podcast` (T-015) y el sitio está en https://the-heimdallr.github.io/capa-news-podcast/; los ids de los episodios siguen empezando con `radio-tecno-` a propósito, para que las apps de podcast no los dupliquen. `python -m radio --solo-sitio` (o el botón del workflow) rehace feed, blog y app sin episodio nuevo.

## Entorno compartido

Antes de proponer herramientas, dependencias o servicios, leé `../_plantilla/ENTORNO.md` (reglas, servicios y sus límites) y `../_plantilla/EQUIPO.md` (hardware y versiones instaladas). Antes de construir algo, buscá en `../_plantilla/RECETAS.md` si ya está resuelto en otro proyecto, y si resolvés algo reutilizable, sumalo ahí. Si no están en esa ruta, avisale a Javier.

Reglas que valen siempre: Python primero; el equipo tiene 4 GB de RAM; solo servicios gratuitos ya listados en `ENTORNO.md`; ningún valor de clave en archivos versionados.

## Protocolo de gestión de tareas

Estas reglas valen para cualquier asistente de IA que trabaje en este proyecto.

1. **Al empezar:** leé `TASKS.md` antes de proponer o modificar algo.
2. **Al terminar cualquier cambio** (función nueva, bug resuelto, bloqueo descubierto): actualizá `TASKS.md` y sumalo al mismo commit que el código. El repositorio tiene un hook que rechaza commits que no incluyen `TASKS.md`.
3. **Formato:** `TASKS.md` es una tabla Markdown que lee un script externo. No cambies las columnas ni su orden. No uses el carácter `|` ni saltos de línea dentro de una celda.
4. **ID:** correlativo (`T-001`, `T-002`...). Nunca se reutiliza ni se renumera.
5. **Responsable:**
   - `IA`: tarea técnica que un asistente puede resolver sin intervención humana.
   - `Javier`: decisiones de arquitectura, credenciales, accesos, compras, pagos o cualquier cosa que requiera acción humana. En Detalle escribí los pasos concretos que tiene que hacer.
6. **Estado:** `pendiente`, `en curso` o `bloqueado`. Si está bloqueado, decí en Detalle qué lo bloquea (con el ID si es otra tarea).
7. **Prioridad:** `alta`, `media` o `baja`.
8. **Fecha:** solo Javier pone fechas. Si no te dio una, dejá `-`. No inventes plazos.
9. **Al completar una tarea:** mové la fila a la tabla "Hechas" con la fecha real de cierre. Dejá solo las últimas 20.
10. **No inventes tareas.** Solo registrá lo que surge del código, de un TODO, de un error real o de un pedido de Javier. Si algo es dudoso, cargalo con responsable `Javier` y detalle "confirmar si corresponde".
11. **Al cerrar la sesión:** resumí en tres líneas qué se hizo, qué queda pendiente y qué depende de Javier.

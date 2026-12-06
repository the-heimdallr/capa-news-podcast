# Tareas — 19_Radio_Tecno

## Activas

| ID | Tarea | Responsable | Estado | Prioridad | Fecha | Detalle |
|----|-------|-------------|--------|-----------|-------|---------|
| T-013 | Aporte a 03_Perfil con el podcast | IA | pendiente | baja | - | Dejar en 03_Perfil/aportes/ el nombre, la bio y el enfoque del podcast (código, ciberdefensa y política) para sumarlo a los perfiles públicos. Nombre y bio ya definidos: Línea de Comando, tecnología, ciberdefensa y poder |
| T-014 | Voz Piper antes de monetizar | IA | pendiente | baja | - | edge-tts no es para uso comercial. Cuando se vaya a cobrar, cambiar una sola vez en voz.py por Piper (voz de mujer es_AR daniela y una voz de mujer en inglés), revisando que la licencia de cada voz permita uso comercial |
| T-017 | Publicar cada episodio en los 3 canales de Telegram | IA | bloqueado | alta | - | Después de publicar, el workflow manda a cada canal sus noticias con el análisis y el audio: Ciberdefensa al canal de ciberdefensa, Poder y tecnología al de ciencias políticas, y Código (IA, programación, Python, Linux, GitHub) al de programación. Bloqueado por T-018 |
| T-018 | Bot de Telegram para los canales | Javier | pendiente | alta | - | 1) En Telegram, @BotFather, /newbot, nombre Línea de Comando. 2) Agregar el bot como administrador con permiso de publicar en los 3 canales. 3) gh secret set CAPA8_TELEGRAM_TOKEN -R the-heimdallr/capa-news-podcast y pegar el token. 4) Pasarle a Claude el @usuario de cada canal (o el link si es privado). Bot nuevo, no el de Jarvis, para no mezclar |
| T-020 | Traducir README, código y comentarios al inglés | IA | pendiente | media | - | Regla de portfolio: README, código, comentarios y commits en inglés. TASKS.md y AGENTS.md siguen en español. Tarea grande y mecánica: va a Copilot CLI (R-39) con revisión de Claude. La persona y los textos del podcast siguen en español |
| T-023 | Revisar si el análisis agrega datos escritos en palabras que no están en la noticia | IA | pendiente | baja | - | El control actual solo atrapa números en cifras. En la prueba del 05/12/2026 apareció 'miles de usuarios' sin estar en la fuente. Opción: una segunda llamada barata que verifique cada afirmación contra el texto |
| T-024 | Sumar el link de Spotify al blog, la app y la guía de marca | IA | bloqueado | media | - | Bloqueado hasta que Javier pase el link del show (open.spotify.com/show/...) que muestra Spotify for Creators cuando el podcast ya aparece |
| T-007 | Probar la app en el celular | Javier | pendiente | media | - | Cuando salga el próximo episodio: abrir https://the-heimdallr.github.io/capa-news-podcast/ en Chrome del celular, tocar Instalar la app, entrar a un episodio y probar los botones Audio, Texto y Link mandándoselos a alguien por WhatsApp. Avisar si algo no anda |
| T-002 | Suscribirse al podcast en el celular | Javier | pendiente | media | - | Si ya estaba suscripto con la dirección vieja (radio-tecno), borrarlo y volver a agregarlo. Instalar AntennaPod, Agregar podcast por dirección RSS: https://the-heimdallr.github.io/capa-news-podcast/feed.xml y dejar apagada la Descarga automática para escucharlo por streaming. Para leer mientras escucha: https://the-heimdallr.github.io/capa-news-podcast/ y Escuchar leyendo el texto |

## Hechas

| ID | Tarea | Responsable | Cerrada |
|----|-------|-------------|---------|
| T-030 | Velocidades de 0.8× a 2× en escuchar leyendo, y la elegida se recuerda entre episodios | IA | 2026-12-06 |
| T-029 | Botón Instalar la app: no hacía nada porque el estilo le pisaba el oculto y Chrome no había avisado. Ahora instala si Chrome está listo y si no muestra los pasos (iPhone, navegador de Telegram o WhatsApp, menú de Chrome) | IA | 2026-12-06 |
| T-028 | Nombre nuevo: Línea de Comando (elegido por Javier). Logo de terminal con el cursor, portada, guía de marca, feed, audio, blog y app actualizados | IA | 2026-12-06 |
| T-026 | Análisis de competencia en marca/COMPETENCIA.md: 7 Capa 8 en Spotify (uno es la marca comercial Capa8® de ciberseguridad), y diarios de ciberseguridad y de geopolítica en español. Nadie cruza código, ciberdefensa y poder a diario | IA | 2026-12-06 |
| T-027 | Títulos de episodio con los temas analizados y capítulos con tiempos en la descripción (Spotify los muestra) | IA | 2026-12-06 |
| T-025 | Nombre distintivo en Spotify (Capa 8 · Tecnología, ciberdefensa y poder) y pedido de seguir y calificar al cierre del episodio, para subir en la búsqueda frente a otros 7 Capa 8 | IA | 2026-12-06 |
| T-012 | Capa 8 dado de alta en Spotify for Creators con el feed propio (Somewhere else) y verificado con el mail de Proton; Spotify avisa que tarda unas horas en aparecer | Javier | 2026-12-06 |
| T-015 | Repo renombrado a capa-news-podcast (elegido por Javier); sitio y feed en la dirección nueva, con --solo-sitio para rehacerlos sin gastar IA | IA | 2026-12-05 |
| T-010 | Clave propia RADIO_GROQ_API_KEY en GitHub y en secrets.env | Javier | 2026-12-05 |
| T-022 | Kit de marca Capa 8 (marca/MARCA.md): tono informado, directo e irónico con el humo (inspirado en la radio tech rioplatense, sin imitar a nadie), límites, voz de mujer al +5 %, logo nuevo de capas, portada, colores, tipografía y textos listos. Tono aplicado a la IA con un ejemplo de estilo | IA | 2026-12-05 |
| T-021 | Blog de Capa 8 en el mismo sitio (sin gastar cupos de Netlify ni Cloudflare): portada con el último episodio y la app, una entrada por día que no se borra, archivo por mes y vista previa al compartir. Reemplaza T-019: pedido de Javier del 05/12/2026 de no subirlo a sus otras páginas | IA | 2026-12-05 |
| T-016 | Contenido de cada episodio en contenido/AAAA-MM-DD.json, fuente única para el blog y para Telegram | IA | 2026-12-05 |
| T-008 | Formato con IA: 22 noticias resumidas con palabras propias, análisis de 3 con la mirada de Javier, noticia del día en inglés al final, control de números inventados y vuelta al formato anterior si falla la IA. Probado con Groq el 05/12/2026: 21 noticias, 3 análisis, unos 19 min | IA | 2026-12-05 |
| T-009 | Secciones Ciberdefensa (Segu-Info, Infobae filtrado, Kaspersky, INCIBE, BleepingComputer, The Record, The Hacker News, Dark Reading, CISA, Krebs) y Poder y tecnología (El País, elDiario.es, Infobae filtrado, EFF, Rest of World), probadas el 05/12/2026 | IA | 2026-12-05 |
| T-011 | Feed listo para Spotify: nombre Capa 8, portada de 3000 px, dueño con mail y categorías Technology y Tech News | IA | 2026-12-05 |
| T-006 | App instalable en el celular (PWA) con tema oscuro y botones para compartir audio, texto y link por WhatsApp | IA | 2026-12-05 |
| T-005 | A prueba de fallas: horario que no sea en punto con dos respaldos, publicar solo si hay episodio nuevo, reintentos de feeds y subida, y búsqueda ampliada en días con pocas noticias | IA | 2026-12-05 |
| T-004 | Proporción de inglés configurable y 70 % en inglés | IA | 2026-11-24 |
| T-003 | Noticias en español primero y después en inglés, unos 30 minutos, más temas (Google, Microsoft, NVIDIA, IA) y texto marcado mientras suena | IA | 2026-11-21 |
| T-001 | Completar la sección "Sobre el proyecto" de AGENTS.md | IA | 2026-11-21 |

# Tareas — 19_Radio_Tecno

## Activas

| ID | Tarea | Responsable | Estado | Prioridad | Fecha | Detalle |
|----|-------|-------------|--------|-----------|-------|---------|
| T-010 | Clave de IA propia para Radio Tecno | Javier | en curso | alta | - | 1) En console.groq.com con la segunda cuenta de Google, la clave ya está creada (quedó en secrets.env como GROQ_SUBAGENTE_API_KEY4, y con ese nombre la usa aider-groq): renombrarla a RADIO_GROQ_API_KEY en ~/.config/javier/secrets.env. 2) En la terminal: gh secret set RADIO_GROQ_API_KEY -R the-heimdallr/radio-tecno y pegar la clave cuando la pida (no queda a la vista ni en archivos). Opcional, como respaldo: lo mismo con una clave de NVIDIA de otra cuenta en RADIO_NVIDIA_API_KEY. Avisar al terminar |
| T-012 | Dar de alta Capa 8 en Spotify for Creators | Javier | bloqueado | media | - | Esperar a T-010 y a T-015 (nombre definitivo del repo, porque cambia la dirección del feed), así lo primero que ve Spotify ya es el formato nuevo con textos propios. Entrar a creators.spotify.com con javiervelazquez9@proton.me, elegir Agregar un podcast existente y pegar https://the-heimdallr.github.io/radio-tecno/feed.xml. Spotify manda un código a ese mail para verificar (se puede hacer con Antigravity paso a paso) |
| T-013 | Aporte a 03_Perfil con el podcast | IA | pendiente | baja | - | Dejar en 03_Perfil/aportes/ el nombre, la bio y el enfoque del podcast (código, ciberdefensa y política) para sumarlo a los perfiles públicos. Nombre y bio ya definidos: Capa 8, tecnología, ciberdefensa y poder |
| T-014 | Voz Piper antes de monetizar | IA | pendiente | baja | - | edge-tts no es para uso comercial. Cuando se vaya a cobrar, cambiar una sola vez en voz.py por Piper (voz de mujer es_AR daniela y una voz de mujer en inglés), revisando que la licencia de cada voz permita uso comercial |
| T-015 | Renombrar el repo con un nombre en inglés para el portfolio, antes de Spotify | IA | pendiente | alta | - | Pedido de Javier del 05/12/2026: que sirva como repositorio de GitHub. Nombre propuesto: ai-news-podcast (el nombre lo decide Javier). Cambia la dirección del feed y de la app (the-heimdallr.github.io/NOMBRE), por eso va antes de T-012. Actualizar base-url, README, AGENTS, ENTORNO y avisar para volver a suscribir AntennaPod |
| T-017 | Publicar cada episodio en los 3 canales de Telegram | IA | bloqueado | alta | - | Después de publicar, el workflow manda a cada canal sus noticias con el análisis y el audio: Ciberdefensa al canal de ciberdefensa, Poder y tecnología al de ciencias políticas, y Código (IA, programación, Python, Linux, GitHub) al de programación. Bloqueado por T-018 |
| T-018 | Bot de Telegram para los canales | Javier | pendiente | alta | - | 1) En Telegram, @BotFather, /newbot, nombre Capa 8. 2) Agregar el bot como administrador con permiso de publicar en los 3 canales. 3) gh secret set CAPA8_TELEGRAM_TOKEN -R the-heimdallr/radio-tecno y pegar el token. 4) Pasarle a Claude el @usuario de cada canal (o el link si es privado). Bot nuevo, no el de Jarvis, para no mezclar |
| T-020 | Traducir README, código y comentarios al inglés | IA | pendiente | media | - | Regla de portfolio: README, código, comentarios y commits en inglés. TASKS.md y AGENTS.md siguen en español. Tarea grande y mecánica: va a Copilot CLI (R-39) con revisión de Claude. La persona y los textos del podcast siguen en español |
| T-007 | Probar la app en el celular | Javier | pendiente | media | - | Cuando salga el próximo episodio: abrir https://the-heimdallr.github.io/radio-tecno/ en Chrome del celular, tocar Instalar la app, entrar a un episodio y probar los botones Audio, Texto y Link mandándoselos a alguien por WhatsApp. Avisar si algo no anda |
| T-002 | Suscribirse al podcast en el celular | Javier | pendiente | media | - | Instalar AntennaPod, Agregar podcast por dirección RSS: https://the-heimdallr.github.io/radio-tecno/feed.xml y dejar apagada la Descarga automática para escucharlo por streaming. Para leer mientras escucha: https://the-heimdallr.github.io/radio-tecno/ y Escuchar leyendo el texto |

## Hechas

| ID | Tarea | Responsable | Cerrada |
|----|-------|-------------|---------|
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

# Kit de marca · Línea de Comando

Guía para cualquier persona o IA que escriba, diseñe o grabe algo de Línea de Comando: el podcast,
el blog, la app, los canales de Telegram y los perfiles. Si algo no está acá, se decide
con Javier y se suma.

## 1. Qué es

**Línea de Comando · Tecnología, ciberdefensa y poder.** Un podcast diario, con blog y app, que
cuenta las noticias de tecnología y las analiza desde tres capas a la vez:

| Capa | Pregunta que se hace | De dónde viene |
|---|---|---|
| Técnica | ¿Cómo funciona y qué cambia para quien programa o usa esto? | Javier programador |
| Seguridad | ¿Qué riesgo abre, quién puede atacar y cómo se defiende? | Javier en ciberdefensa |
| Poder | ¿Quién gana y quién pierde poder? ¿Qué regula o desregula el Estado? | Javier politólogo |

**El nombre.** "Línea de Comando" tiene doble sentido, y los dos son el podcast:
- la **línea de comandos**, la terminal donde se programa y se administran sistemas
  (la capa técnica y la de seguridad);
- la **línea de mando**, la cadena de decisiones de un Estado, unas fuerzas armadas o una
  empresa (la capa del poder).
Elegido por Javier el 06/12/2026, después de descartar "Capa 8": había al menos 7
podcasts con ese nombre y uno es la marca comercial Capa8® de una consultora de
ciberseguridad (ver `marca/COMPETENCIA.md`). La idea de la "capa 8" (el factor humano)
sigue viva en el tono: el problema casi nunca está en el código, sino en quien decide.

**Para quién.** Gente de habla hispana (sobre todo de Argentina y Latinoamérica) que
trabaja o estudia programación, seguridad informática o ciencias sociales, y quiere
entender la tecnología más allá del anuncio de prensa. Escuchan mientras viajan o
trabajan: 15 a 25 minutos, todas las mañanas.

**Firma.** "Línea de Comando, con Javier Velazquez". Los resúmenes y el análisis los escribe una
IA con la mirada de Javier, y eso se dice siempre (en el audio, en el blog y en las
notas). Cuando Javier grabe su propia voz, esa parte se presenta como suya.

## 2. Tono de voz

### En una frase
**Informado, directo y con ironía para el humo; serio con los datos y con las víctimas.**

### Inspiración
El estilo de la radio de tecnología rioplatense irreverente de los 90 y 2000, con
referentes como Mario Pergolini: alguien que sabe del tema, no se deja impresionar por
el marketing, habla rápido y claro, se ríe de la exageración y le habla al oyente como a
un par. Es una **inspiración de actitud**, no una imitación: Línea de Comando no copia frases,
muletillas ni la voz de nadie, y nunca dice ni insinúa ser esa persona. Por eso las
instrucciones de la IA describen los rasgos y no nombran a nadie.

### Los rasgos, para aplicarlos

| Rasgo | Cómo se escribe | Ejemplo |
|---|---|---|
| **Ironía con el humo** | Desconfiar de "revolucionario", "histórico", "cambia todo". La ironía apunta al marketing, a las promesas y a las contradicciones de empresas y gobiernos. | "Otra vez la IA que va a reemplazar a todos los programadores. Ya van como cuatro este año." |
| **Directo** | Arrancar por lo importante. Oraciones cortas. Nada de "en el día de hoy". | "Lo importante: hay un fallo en el sistema de turnos y ya lo están usando." |
| **Par, no profesor** | Hablarle de vos al oyente, como a alguien que entiende. Explicar la sigla la primera vez, sin subestimar. | "VPN, la conexión privada que usás para teletrabajar." |
| **Remate** | Cerrar cada análisis con una idea filosa o una pregunta que quede picando. | "¿Quién audita al que audita?" |
| **Escepticismo con datos** | Separar lo que se sabe de lo que se dice. Si no se sabe, decirlo. | "La empresa dice que no se filtró nada. Por ahora es solo lo que dice la empresa." |
| **Autocrítica** | Se vale reírse del propio gremio (los programadores, los que trabajan en seguridad, los politólogos). | "Sí, el problema era la contraseña admin123. La capa 8 de siempre." |
| **Ritmo** | Alternar una oración larga que explica con una corta que pega. | — |

### Los límites (no se negocian)

- **Los datos no se ironizan.** Cifras, fechas, nombres y hechos van exactos, tal como
  están en la fuente. El código descarta cualquier texto con números que no estén en
  la noticia.
- **Nunca contra las víctimas** de un ataque, una filtración o una estafa.
- **Nunca contra personas por lo que son.** La ironía va contra decisiones, promesas
  y contradicciones, no contra la gente.
- **Sin partidismo.** Se analizan intereses, riesgos y consecuencias. No se apoya ni se
  ataca a partidos ni a dirigentes.
- **Sin acusar.** No se afirma un delito que la noticia no confirma.
- **Sin insultos ni malas palabras**, ni lunfardo cerrado. Español rioplatense neutro,
  con vos.
- **Sin imitar a nadie.** Ni frases conocidas de locutores ni voces de personas reales.

### Dónde va cada tono

| Pieza | Tono |
|---|---|
| Resúmenes de noticias | Neutros y claros. Sin opinión ni ironía: son los hechos. |
| "Análisis desde la Línea de Comando" | Acá va todo el estilo: ironía con el humo, las tres capas y el remate. |
| Apertura y cierre | Cortos, con energía, de entrada directa. |
| Noticia del día en inglés | Inglés simple, nivel B1, neutro: es para practicar. |
| Telegram | Una línea con gancho, el análisis y el link. Sin emojis de más (uno o dos como máximo). |
| Blog | El mismo texto del episodio. Los títulos sin clickbait. |

## 3. La voz (texto a voz)

**Siempre voz de mujer.** Es una regla de todos los proyectos de Javier.

| Parte | Voz | Velocidad | Por qué |
|---|---|---|---|
| Español | `es-AR-ElenaNeural` (argentina) | `+5%` | Un poco más ágil, para acompañar el estilo directo. |
| Inglés | `en-US-AriaNeural` | `-10%` | Más lenta, para practicar. |

Se configuran en `feeds.toml` (`voz_es`, `velocidad_es`, `voz_en`, `velocidad_en`). La
voz de texto a voz no sabe hacer ironía con la entonación: el estilo tiene que estar en
el texto (frases cortas, preguntas, remates). Antes de cobrar, la voz pasa a Piper con
una voz de mujer de licencia comercial (T-014).

## 4. Logo

| Archivo | Uso |
|---|---|
| `marca/logo.svg` | Original en vectores. De acá salen todas las versiones. |
| `marca/logo-1024.png` | Perfiles: Telegram, Spotify, GitHub, redes. |
| `radio/app/icono-192.png`, `icono-512.png` | La app y el ícono del sitio. |

**Idea.** Una ventana de terminal con el cursor `>_` en amarillo: el lugar donde se dan
las órdenes. Es la línea de comandos y, a la vez, la línea de mando.

**Reglas.** Siempre sobre el fondo oscuro de la marca, con margen libre alrededor de al
menos la altura de la barra de la ventana. No se estira, no se rota, no se cambian los
colores y no se le agregan sombras ni efectos. En tamaños de menos de 32 px se usa solo
el `>_` amarillo sobre el fondo.

## 5. Portada

`marca/portada-3000.png` (la publica el sitio como `portada.png`): 3000 × 3000 px, para
Spotify y el feed. Una terminal con tres comandos (`> tecnología`, `> ciberdefensa`,
`> poder_`), "LÍNEA DE COMANDO" en amarillo, el lema y "con Javier Velazquez". Se rehace con `marca/generar.py` (logo, íconos y portada; instrucciones adentro) si
cambia el lema o la firma.

## 6. Colores

| Nombre | Color | Uso |
|---|---|---|
| Fondo | `#111827` | Fondo de todo: sitio, app, portada y logo. La marca es oscura. |
| Panel | `#1F2937` | Tarjetas y recuadros del blog. |
| Línea de Comando (amarillo) | `#FFD54A` | El acento: logo, títulos de sección, botones y la capa humana. Usarlo poco. |
| Texto | `#E5E7EB` | Texto principal. |
| Gris suave | `#9CA3AF` | Fechas, fuentes y textos secundarios. |
| Azul enlace | `#60A5FA` | Links y todo lo que está en inglés. |
| Capas técnicas | `#4B5563`, `#374151`, `#2B3442` | Las capas grises del logo. |

El amarillo sobre el fondo tiene un contraste de más de 12 a 1: se lee bien hasta en
pantallas viejas y con sol.

## 7. Tipografía

| Uso | Fuente | Por qué |
|---|---|---|
| Logo, "CAPA 8" y números | DejaVu Sans Mono Bold (o cualquier monoespaciada en negrita) | Es letra de código: la parte técnica. |
| Títulos y texto del sitio | La del sistema (`system-ui`) | Carga al instante, sin fuentes externas, y se lee bien en cualquier celular. |
| Lema y firma de la portada | DejaVu Sans Bold | Limpia y con buena lectura en tamaño chico. |

## 8. Textos listos

**Lema:** Tecnología, ciberdefensa y poder.

**Descripción corta (perfiles, 160 caracteres):** Noticias de tecnología con tres
miradas: código, ciberdefensa y poder. Todas las mañanas, en 20 minutos. Con Javier
Velazquez.

**Descripción larga:** la de `feeds.toml` (`descripcion`).

**Apertura del episodio:** "Hola, ¿qué tal? Esto es Línea de Comando: tecnología, ciberdefensa y
poder. Hoy es (día). Vienen (N) noticias y el análisis de las (K) que más pesan."

**Nombre en Spotify y apps de podcast:** "Línea de Comando · Tecnología, ciberdefensa y
poder" (`titulo_feed`): el subtítulo suma palabras que la gente busca. En el audio, el
blog y la app se dice "Línea de Comando" a secas.

**Cierre:** "Eso fue Línea de Comando. Si te sirvió, seguinos en Spotify o en tu app de podcasts,
dejanos tus estrellas y compartilo con alguien que lo necesite. Mañana, más."

**Aviso de IA (siempre):** "Los resúmenes y el análisis están hechos con inteligencia
artificial a partir de las noticias, con la mirada de Javier Velazquez."

**Formato para Telegram (T-017):**

```
>_ Línea de Comando · (sección) · (fecha)
(Título del análisis)

(Análisis)

Fuente: (medio) · (link)
🎧 Episodio completo: (link a la entrada del blog)
```

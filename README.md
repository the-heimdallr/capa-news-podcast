# Línea de Comando · AI news podcast

**A daily Spanish-language tech news podcast that produces itself.** Every morning a GitHub
Actions job reads ~50 RSS feeds, has an LLM pick and summarize the most relevant stories in its
own words, writes an opinionated analysis of the top three, turns everything into audio with a
female neural voice, and publishes it as a podcast (Spotify, RSS), a blog with a permanent
archive, and an installable phone app that highlights each word as it is spoken.

The show's angle is **technology, cyber defense and power**: every story is read through three
lenses at once: the code, the security risk, and who gains or loses power.

🎧 **Listen / install the app:** [the-heimdallr.github.io/capa-news-podcast](https://the-heimdallr.github.io/capa-news-podcast/) ·
📡 **RSS:** [feed.xml](https://the-heimdallr.github.io/capa-news-podcast/feed.xml)

## Highlights

- **Zero-cost pipeline.** Python standard library + [edge-tts](https://github.com/rany2/edge-tts),
  GitHub Actions as the scheduler and GitHub Pages as the host. No servers, no paid services.
- **LLM with guardrails.** The model (Groq, with fallback providers) selects, summarizes and
  analyzes, but generated text is thrown away if it contains any number or quantity word that
  is not in the source, and a second model pass checks each analysis against the article for
  invented facts (one rewrite, then it is dropped). If the AI is unavailable the episode is
  still built, in a plain "read the sources" format.
- **Word-level sync.** Audio is synthesized per segment and stitched together while keeping each
  word's timestamp, which feeds a WebVTT transcript, Spotify chapters and a "listen while
  reading" page that highlights the current word (0.8× to 2×, resumes where you left off).
- **Installable PWA.** Manifest, service worker (network-first, offline text) and native share
  sheet: send the MP3, the full transcript or the link to WhatsApp or any app.
- **Blog with history.** Each episode leaves a JSON file with its content, which is the single
  source for the blog entry, the archive page and the Telegram posts. Text stays forever; audio
  is kept for the last 7 days.
- **Resilient scheduling.** Off-the-hour cron plus two backup runs that no-op if today's episode
  exists, retries for feeds, TTS and the Pages push, and a wider search on slow news days.
- **Learning feature.** The episode ends with "the story of the day in English", in simple
  B1-level English read more slowly.

## How it works

```mermaid
flowchart LR
    A[RSS feeds<br/>feeds.toml] --> B[feeds.py<br/>download + parse]
    B --> C[analisis.py<br/>LLM: pick, summarize,<br/>analyze, verify]
    C -- AI unavailable --> D[guion.py<br/>plain script]
    C --> E[voz.py<br/>edge-tts + word timings]
    D --> E
    E --> F[podcast.py<br/>MP3, VTT, RSS feed]
    F --> G[blog.py<br/>blog + archive]
    G --> H[(gh-pages)]
    H --> I[Spotify / podcast apps]
    H --> J[PWA + blog]
    H --> K[telegram.py<br/>3 topic channels]
```

| File | Role |
|---|---|
| `feeds.toml` | All configuration: sources by section, voices, AI providers, Telegram channels |
| `radio/feeds.py` | Downloads and parses RSS 2.0 and Atom with `urllib` and `xml.etree` |
| `radio/analisis.py` | LLM step: selection, own-words summaries, persona-driven analysis, fact checks |
| `radio/guion.py` | Fallback script without AI (titles and source text, by language and section) |
| `radio/voz.py` | Text to MP3 with edge-tts (`asyncio`), keeping each word's timestamp |
| `radio/podcast.py` | Episode files, transcript (JSON + VTT), chapters, RSS feed, PWA files |
| `radio/blog.py` | Blog home, one page per day, monthly archive, Open Graph previews |
| `radio/telegram.py` | Posts each day's stories to three Telegram channels by topic |
| `radio/escuchar.html` | "Listen while reading" page with word highlighting and sharing (the only sizable JavaScript, because it runs in the browser) |
| `marca/` | Brand kit: tone of voice, logo, cover art and the script that draws them |
| `.github/workflows/episodio.yml` | Daily build and publish to the `gh-pages` branch |

## Run it locally

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m radio --dry-run          # print today's script, no audio
.venv/bin/python -m radio                    # build publico/episodios/YYYY-MM-DD.mp3 and the site
.venv/bin/python -m radio --sin-ia           # force the plain format without AI
.venv/bin/python -m radio --solo-sitio       # rebuild feed, blog and app without a new episode
.venv/bin/python -m radio.telegram --dry-run # show the Telegram posts without sending them
.venv/bin/python -m http.server -d publico   # http://localhost:8000
.venv/bin/python -m unittest discover tests
```

The AI step needs `RADIO_GROQ_API_KEY` (optionally `RADIO_NVIDIA_API_KEY`) in the environment;
without it the episode falls back to the plain format. In GitHub they are repository secrets,
as is `LINEA_TELEGRAM_TOKEN` for the channels.

## Notes

- The code identifiers and the podcast content are in Spanish because the show is in Spanish;
  comments and documentation are in English.
- Summaries are written in the model's own words and always credit and link the original
  outlet; without AI, the blog stores only titles and links, never the outlets' text.
- The voice is always a female voice (`es-AR-ElenaNeural`, `en-US-AriaNeural`).

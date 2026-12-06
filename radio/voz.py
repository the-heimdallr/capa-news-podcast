"""Text → MP3 with edge-tts (no key or quota; text goes to the Microsoft Edge service).

edge-tts returns 24 kHz, 48 kbit/s mono MP3 for every voice, so Spanish and English
segments can be joined without converting either one. It also reports when each word
starts (WordBoundary), which builds the transcript highlighted while the audio plays.
"""
from __future__ import annotations

import asyncio
import unicodedata
from dataclasses import dataclass, field

from .guion import Segmento

BYTES_POR_SEGUNDO = 48_000 // 8
INTENTOS = 3
TICKS_POR_MS = 10_000  # edge-tts measures time in 100-nanosecond units


@dataclass
class Tramo:
    """A synthesized segment: where it starts in the episode and when each word occurs."""
    idioma: str
    tipo: str
    texto: str
    inicio_ms: int
    fin_ms: int
    palabras: list[tuple[int, str]] = field(default_factory=list)  # (ms from episode start, word)


def limpiar(texto: str) -> str:
    """Removes emojis, symbols and Asian scripts that the Spanish and English voices cannot read."""
    t = "".join(c for c in texto if unicodedata.category(c) not in ("So", "Cs") and ord(c) < 0x2E80)
    return " ".join(t.split()).strip(" ,;:")


async def _sintetizar(texto: str, voz: str, velocidad: str) -> tuple[bytes, list[tuple[int, str]]]:
    import edge_tts  # imported here so --dry-run and tests do not need it

    partes: list[bytes] = []
    palabras: list[tuple[int, str]] = []
    async for trozo in edge_tts.Communicate(texto, voz, rate=velocidad, boundary="WordBoundary").stream():
        if trozo.get("type") == "audio":
            partes.append(trozo["data"])
        elif trozo.get("type") == "WordBoundary":
            palabras.append((trozo["offset"] // TICKS_POR_MS, trozo["text"]))
    return b"".join(partes), palabras


async def _todo(segmentos: list[Segmento], voces: dict[str, str], velocidades: dict[str, str]
                ) -> tuple[bytes, list[Tramo]]:
    audio: list[bytes] = []
    tramos: list[Tramo] = []
    total_bytes = 0
    for seg in segmentos:
        texto = limpiar(seg.texto)
        if not texto:
            continue
        for intento in range(1, INTENTOS + 1):
            try:
                pedazo, palabras = await asyncio.wait_for(
                    _sintetizar(texto, voces[seg.idioma], velocidades.get(seg.idioma, "+0%")), timeout=90)
                break
            except Exception:
                if intento == INTENTOS:
                    raise
                await asyncio.sleep(3 * intento)
        inicio = duracion_ms(total_bytes)
        total_bytes += len(pedazo)
        tramos.append(Tramo(seg.idioma, seg.tipo, texto, inicio, duracion_ms(total_bytes),
                            [(inicio + ms, palabra) for ms, palabra in palabras]))
        audio.append(pedazo)
    return b"".join(audio), tramos


def sintetizar(segmentos: list[Segmento], voces: dict[str, str],
               velocidades: dict[str, str] | None = None) -> tuple[bytes, list[Tramo]]:
    audio, tramos = asyncio.run(_todo(segmentos, voces, velocidades or {}))
    if not audio:
        raise RuntimeError("edge-tts no devolvió audio")
    return audio, tramos


def duracion_ms(cantidad_bytes: int) -> int:
    return cantidad_bytes * 1000 // BYTES_POR_SEGUNDO


def duracion_segundos(cantidad_bytes: int) -> int:
    return round(cantidad_bytes / BYTES_POR_SEGUNDO)


def fichas(tramo: Tramo) -> list[list]:
    """Splits the segment text into [ms, text] entries: timed words and, between them,
    spaces and punctuation with ms = -1. This shows the original text and highlights each word."""
    resultado: list[list] = []
    cursor = 0
    for ms, palabra in tramo.palabras:
        pos = tramo.texto.find(palabra, cursor)
        if pos < 0:  # the voice read something differently (for example, a number): do not highlight it
            continue
        if pos > cursor:
            resultado.append([-1, tramo.texto[cursor:pos]])
        resultado.append([ms, palabra])
        cursor = pos + len(palabra)
    if cursor < len(tramo.texto):
        resultado.append([-1, tramo.texto[cursor:]])
    return resultado

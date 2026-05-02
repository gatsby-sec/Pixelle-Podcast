"""edge-tts wrapper. Synthesize one mp3 per dialog line."""
from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Iterable

import edge_tts

from pixelle_podcast.script_writer import DialogLine


async def _synth_one(text: str, voice: str, out_path: Path) -> None:
    communicate = edge_tts.Communicate(text=text, voice=voice)
    await communicate.save(str(out_path))


async def _synth_all_async(
    lines: Iterable[DialogLine],
    voice_a: str,
    voice_b: str,
    out_dir: Path,
) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    tasks = []
    for idx, line in enumerate(lines):
        voice = voice_a if line.speaker == "A" else voice_b
        out_path = out_dir / f"line_{idx:04d}_{line.speaker}.mp3"
        paths.append(out_path)
        tasks.append(_synth_one(line.text, voice, out_path))
    # Run sequentially-with-bounded-concurrency to be polite to edge endpoint
    sem = asyncio.Semaphore(4)

    async def bounded(coro):
        async with sem:
            await coro

    await asyncio.gather(*(bounded(t) for t in tasks))
    return paths


def synthesize_lines(
    lines: list[DialogLine],
    voice_a: str,
    voice_b: str,
    out_dir: Path,
) -> list[Path]:
    """Synchronous entry point for callers (Streamlit, CLI)."""
    return asyncio.run(_synth_all_async(lines, voice_a, voice_b, out_dir))


async def list_voices(language_prefix: str | None = None) -> list[dict]:
    """Return all available edge-tts voices, optionally filtered by language."""
    voices = await edge_tts.list_voices()
    if language_prefix:
        voices = [v for v in voices if v.get("Locale", "").startswith(language_prefix)]
    return voices

"""ffmpeg-based concatenation and BGM mixing."""
from __future__ import annotations

import random
import subprocess
import tempfile
from pathlib import Path

import ffmpeg


def _make_silence(duration_sec: float, out_path: Path) -> Path:
    """Generate a silent mp3 of given duration."""
    (
        ffmpeg
        .input(f"anullsrc=channel_layout=stereo:sample_rate=44100", f="lavfi", t=duration_sec)
        .output(str(out_path), acodec="libmp3lame", audio_bitrate="128k")
        .overwrite_output()
        .run(quiet=True)
    )
    return out_path


def _concat_mp3s(clips: list[Path], out_path: Path) -> Path:
    """Concatenate mp3 files via ffmpeg concat demuxer."""
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
        for c in clips:
            # ffmpeg concat needs single-quoted, escaped paths
            safe = str(c).replace("'", r"'\''")
            f.write(f"file '{safe}'\n")
        list_path = f.name
    try:
        (
            ffmpeg
            .input(list_path, format="concat", safe=0)
            .output(str(out_path), acodec="libmp3lame", audio_bitrate="160k")
            .overwrite_output()
            .run(quiet=True)
        )
    finally:
        Path(list_path).unlink(missing_ok=True)
    return out_path


def _probe_duration(path: Path) -> float:
    info = ffmpeg.probe(str(path))
    return float(info["format"]["duration"])


def _pick_bgm(bgm_dir: Path) -> Path | None:
    if not bgm_dir.exists():
        return None
    candidates = list(bgm_dir.glob("*.mp3")) + list(bgm_dir.glob("*.wav"))
    if not candidates:
        return None
    return random.choice(candidates)


def _mix_with_bgm(voice_path: Path, bgm_path: Path, out_path: Path, bgm_gain_db: float = -20.0) -> Path:
    """Loop BGM to match voice length, mix with -20dB gain."""
    voice_dur = _probe_duration(voice_path)
    voice = ffmpeg.input(str(voice_path))
    bgm = (
        ffmpeg
        .input(str(bgm_path), stream_loop=-1)
        .filter("atrim", duration=voice_dur)
        .filter("volume", f"{bgm_gain_db}dB")
    )
    mixed = ffmpeg.filter([voice, bgm], "amix", inputs=2, duration="first", dropout_transition=2)
    (
        mixed
        .output(str(out_path), acodec="libmp3lame", audio_bitrate="160k")
        .overwrite_output()
        .run(quiet=True)
    )
    return out_path


def assemble_podcast(
    line_clips: list[Path],
    out_dir: Path,
    silence_sec: float = 0.3,
    bgm_dir: Path | None = None,
    bgm_gain_db: float = -20.0,
) -> Path:
    """Concat all line clips with silence in between; optionally mix BGM. Return final mp3 path."""
    out_dir.mkdir(parents=True, exist_ok=True)

    # Build interleaved list: clip, silence, clip, silence, ..., clip
    silence_path = out_dir / "_silence.mp3"
    _make_silence(silence_sec, silence_path)

    interleaved: list[Path] = []
    for i, clip in enumerate(line_clips):
        interleaved.append(clip)
        if i != len(line_clips) - 1:
            interleaved.append(silence_path)

    voice_only = out_dir / "_voice_only.mp3"
    _concat_mp3s(interleaved, voice_only)

    final_path = out_dir / "final.mp3"

    bgm = _pick_bgm(bgm_dir) if bgm_dir else None
    if bgm:
        _mix_with_bgm(voice_only, bgm, final_path, bgm_gain_db=bgm_gain_db)
    else:
        # No BGM, voice_only is already the final
        voice_only.replace(final_path)

    # Cleanup
    silence_path.unlink(missing_ok=True)
    if (out_dir / "_voice_only.mp3").exists():
        (out_dir / "_voice_only.mp3").unlink()

    return final_path


def ensure_ffmpeg_available() -> None:
    """Sanity check: raise if ffmpeg binary not on PATH."""
    try:
        subprocess.run(["ffmpeg", "-version"], capture_output=True, check=True)
    except (FileNotFoundError, subprocess.CalledProcessError) as e:
        raise RuntimeError(
            "ffmpeg not found on PATH. Install via `brew install ffmpeg` (macOS) "
            "or `apt install ffmpeg` (Ubuntu)."
        ) from e

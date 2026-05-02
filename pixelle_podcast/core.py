"""Top-level orchestrator: topic -> final.mp3."""
from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path

from pixelle_podcast.config import SETTINGS
from pixelle_podcast.mixer import assemble_podcast, ensure_ffmpeg_available
from pixelle_podcast.script_writer import generate_script, script_to_text
from pixelle_podcast.tts import synthesize_lines


def run_pipeline(
    topic: str,
    host_a_name: str = "阿哲",
    host_b_name: str = "小鱼",
    target_duration_minutes: float = 5.0,
    language: str = "zh",
    voice_a: str | None = None,
    voice_b: str | None = None,
    use_bgm: bool = True,
    progress_cb=None,
) -> dict:
    """Run the full pipeline. Return dict of output paths."""
    ensure_ffmpeg_available()

    voice_a = voice_a or SETTINGS.host_a_voice
    voice_b = voice_b or SETTINGS.host_b_voice

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_dir = SETTINGS.output_dir / timestamp
    out_dir.mkdir(parents=True, exist_ok=True)
    clips_dir = out_dir / "clips"

    def _step(msg: str) -> None:
        if progress_cb:
            progress_cb(msg)

    _step("Generating dialog script via LLM...")
    script = generate_script(
        topic=topic,
        host_a_name=host_a_name,
        host_b_name=host_b_name,
        target_duration_minutes=target_duration_minutes,
        language=language,
    )

    script_json_path = out_dir / "script.json"
    script_json_path.write_text(
        json.dumps(
            {
                "topic": topic,
                "title": script.title,
                "host_a_name": host_a_name,
                "host_b_name": host_b_name,
                "language": language,
                "lines": [line.model_dump() for line in script.lines],
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    script_txt_path = out_dir / "script.txt"
    script_txt_path.write_text(
        script_to_text(script, host_a_name, host_b_name),
        encoding="utf-8",
    )

    _step(f"Synthesizing {len(script.lines)} lines via edge-tts...")
    clip_paths = synthesize_lines(
        lines=script.lines,
        voice_a=voice_a,
        voice_b=voice_b,
        out_dir=clips_dir,
    )

    _step("Assembling podcast (concat + optional BGM)...")
    final_mp3 = assemble_podcast(
        line_clips=clip_paths,
        out_dir=out_dir,
        silence_sec=SETTINGS.silence_between_lines_sec,
        bgm_dir=SETTINGS.bgm_dir if use_bgm else None,
        bgm_gain_db=SETTINGS.bgm_gain_db,
    )

    _step("Done.")
    return {
        "mp3": final_mp3,
        "script_json": script_json_path,
        "script_txt": script_txt_path,
        "out_dir": out_dir,
        "title": script.title,
    }


def cli_main() -> None:
    parser = argparse.ArgumentParser(description="Generate an AI two-host podcast.")
    parser.add_argument("--topic", required=True)
    parser.add_argument("--host-a", default="阿哲")
    parser.add_argument("--host-b", default="小鱼")
    parser.add_argument("--minutes", type=float, default=5.0)
    parser.add_argument("--language", default="zh")
    parser.add_argument("--voice-a", default=None)
    parser.add_argument("--voice-b", default=None)
    parser.add_argument("--no-bgm", action="store_true")
    args = parser.parse_args()

    paths = run_pipeline(
        topic=args.topic,
        host_a_name=args.host_a,
        host_b_name=args.host_b,
        target_duration_minutes=args.minutes,
        language=args.language,
        voice_a=args.voice_a,
        voice_b=args.voice_b,
        use_bgm=not args.no_bgm,
        progress_cb=lambda m: print(f"[pixelle-podcast] {m}"),
    )
    for k, v in paths.items():
        print(f"{k}: {v}")


if __name__ == "__main__":
    cli_main()

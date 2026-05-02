"""Centralized configuration loaded from environment / .env file."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    openai_api_key: str | None
    openai_base_url: str
    llm_model: str

    host_a_voice: str
    host_b_voice: str

    output_dir: Path
    bgm_dir: Path

    silence_between_lines_sec: float = 0.3
    bgm_gain_db: float = -20.0


def load_settings() -> Settings:
    api_key = os.getenv("OPENAI_API_KEY") or os.getenv("OPENROUTER_API_KEY")
    base_url = os.getenv("OPENAI_BASE_URL", "https://openrouter.ai/api/v1")
    model = os.getenv("LLM_MODEL", "anthropic/claude-sonnet-4-6")

    host_a = os.getenv("HOST_A_VOICE", "zh-CN-YunxiNeural")
    host_b = os.getenv("HOST_B_VOICE", "zh-CN-XiaoxiaoNeural")

    output_dir = Path(os.getenv("OUTPUT_DIR", "./output")).resolve()
    bgm_dir = Path(os.getenv("BGM_DIR", "./bgm")).resolve()

    output_dir.mkdir(parents=True, exist_ok=True)
    bgm_dir.mkdir(parents=True, exist_ok=True)

    return Settings(
        openai_api_key=api_key,
        openai_base_url=base_url,
        llm_model=model,
        host_a_voice=host_a,
        host_b_voice=host_b,
        output_dir=output_dir,
        bgm_dir=bgm_dir,
    )


SETTINGS = load_settings()

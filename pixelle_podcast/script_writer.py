"""Generate a two-host podcast dialog script via LLM."""
from __future__ import annotations

import json
import re
from typing import Literal

from pydantic import BaseModel, Field, ValidationError

from pixelle_podcast.llm import chat


class DialogLine(BaseModel):
    speaker: Literal["A", "B"]
    text: str = Field(min_length=1)


class DialogScript(BaseModel):
    title: str
    lines: list[DialogLine]


SYSTEM_PROMPT = """你是一个资深播客编辑，擅长把任何主题写成两个朋友轻松聊天的对话稿。
要求：
- 口语化，像两个熟人在咖啡馆瞎聊，可以有"嗯""对""哈哈""你说的这个我之前也想过"之类的口头禅
- 偶尔有附和、追问、轻微打断、举例子
- 不要念稿感，不要结构化标题、不要"接下来我们讨论"这种主持人腔
- 结尾自然收束，不要"今天的节目就到这里，记得点赞订阅"
"""

USER_TEMPLATE = """请围绕主题《{topic}》写一段双人播客对话脚本。

- 主播 A 名字：{host_a_name}（标签 "A"）
- 主播 B 名字：{host_b_name}（标签 "B"）
- 目标时长：约 {duration} 分钟（中文按每分钟约 220 字估算，英文按每分钟 150 词估算）
- 语言：{language}

严格输出 JSON，结构如下，不要包含任何额外说明文字：

{{
  "title": "本期播客的简短标题",
  "lines": [
    {{"speaker": "A", "text": "..."}},
    {{"speaker": "B", "text": "..."}}
  ]
}}

A 和 B 必须交替出现，开头由 A 起话头。每条 text 控制在 1~3 句话，避免单条过长。
"""


def _strip_code_fence(s: str) -> str:
    s = s.strip()
    if s.startswith("```"):
        s = re.sub(r"^```[a-zA-Z]*\n", "", s)
        s = re.sub(r"\n```$", "", s)
    return s.strip()


def _estimate_words(duration_min: float, language: str) -> int:
    if language.lower().startswith("zh"):
        return int(duration_min * 220)
    return int(duration_min * 150)


def generate_script(
    topic: str,
    host_a_name: str = "阿哲",
    host_b_name: str = "小鱼",
    target_duration_minutes: float = 5.0,
    language: str = "zh",
) -> DialogScript:
    """Ask the LLM for a structured dialog script and validate it."""
    prompt = USER_TEMPLATE.format(
        topic=topic,
        host_a_name=host_a_name,
        host_b_name=host_b_name,
        duration=target_duration_minutes,
        language=language,
    )
    raw = chat(prompt, system=SYSTEM_PROMPT, json_mode=True)
    raw = _strip_code_fence(raw)

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        raise RuntimeError(f"LLM returned invalid JSON: {e}\n---\n{raw[:500]}")

    try:
        script = DialogScript.model_validate(data)
    except ValidationError as e:
        raise RuntimeError(f"Script schema invalid: {e}")

    if not script.lines:
        raise RuntimeError("LLM returned empty dialog.")

    return script


def script_to_text(
    script: DialogScript,
    host_a_name: str,
    host_b_name: str,
) -> str:
    """Render a human-readable transcript."""
    out = [f"# {script.title}", ""]
    for line in script.lines:
        name = host_a_name if line.speaker == "A" else host_b_name
        out.append(f"{name}: {line.text}")
    return "\n".join(out)

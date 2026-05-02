# Pixelle-Podcast

Generate a two-host podcast episode in under 5 minutes. Give it a topic; it writes a dialog with an LLM, voices each line with edge-tts, stitches the clips with ffmpeg, optionally mixes in BGM, and hands you back an MP3.

## Features

- Structured two-host dialog from any LLM (OpenAI-compatible)
- Free TTS via Microsoft edge-tts, distinct voices per host
- ffmpeg concatenation with 0.3s breathing pauses between lines
- Optional background music auto-mixed at -20dB
- Streamlit web UI plus a Python API
- Fully local rendering; only the LLM call leaves your machine

## Install

Requires Python 3.11+ and ffmpeg.

```bash
git clone <this-repo>
cd Pixelle-Podcast
uv sync
cp .env.example .env
# edit .env with your API key
```

## Usage

```bash
chmod +x start_web.sh
./start_web.sh
```

Then open http://localhost:8501 in your browser.

Python API:

```python
from pixelle_podcast.core import run_pipeline

paths = run_pipeline(
    topic="Why cats parkour at 3am",
    host_a_name="Alex",
    host_b_name="Sam",
    target_duration_minutes=5,
    language="en",
)
print(paths["mp3"])
```

## Configuration

See `.env.example`. Key variables:

- `OPENAI_API_KEY` or `OPENROUTER_API_KEY`
- `OPENAI_BASE_URL` (defaults to OpenRouter)
- `LLM_MODEL` (defaults to `anthropic/claude-sonnet-4-6`)
- `HOST_A_VOICE` / `HOST_B_VOICE` (any edge-tts voice id)
- `OUTPUT_DIR`, `BGM_DIR`

## How it works

1. Prompt the LLM with topic, host names, target duration. It returns `[{speaker, text}, ...]`.
2. Iterate the lines, pick the voice per speaker, run edge-tts async.
3. ffmpeg-python concatenates clips with 0.3s silence between.
4. If `bgm/` has any mp3, pick one, loop/trim to length, mix at -20dB.

Output: `final.mp3`, `script.json`, `script.txt` under `output/<timestamp>/`.

## License

[Apache-2.0](LICENSE) © 2026 Pixelle.AI

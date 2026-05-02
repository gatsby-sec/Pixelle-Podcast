# Pixelle-Podcast

一个能让你 5 分钟做出一期"双人聊天向"播客的小工具。给个主题，剩下的就交给它：LLM 写脚本、edge-tts 配两个声音、ffmpeg 拼好顺便加个背景乐，最后吐出来一个 MP3。

## 简介

Pixelle-Podcast 不追求"专业广播效果"，目标是让你在通勤路上、做饭时、写代码摸鱼时，能快速听到一段聊起来还挺自然的双人对话音频。适合：

- 把一篇论文/博客转成"两个人讨论"的版本，方便边走边听
- 给自己的小项目做个介绍音频
- 做语言学习材料（中英都行，换个 voice 就成）

## 特性

- 双人对话脚本：LLM 直接产出结构化 JSON，host A / host B 自然轮替
- 多声线 TTS：用微软 edge-tts 免费跑，男女各一条
- 自动拼接：每句之间留 0.3s 呼吸感，避免一刀切的机械感
- 可选 BGM：把 mp3 丢进 `bgm/` 目录，自动 -20dB 混入背景
- Streamlit Web UI：浏览器里点几下就出片
- 全程本地：除了调 LLM，其它都在本机跑，不用上传音频

## 安装

依赖：Python 3.11+，ffmpeg（macOS `brew install ffmpeg`，Ubuntu `apt install ffmpeg`）。

推荐用 [uv](https://github.com/astral-sh/uv)：

```bash
git clone <this-repo>
cd Pixelle-Podcast
uv sync
cp .env.example .env
# 编辑 .env 填入你的 API key
```

## 使用

启动 Web UI：

```bash
chmod +x start_web.sh   # 第一次需要给个执行权限
./start_web.sh
```

然后浏览器打开 http://localhost:8501，输入主题、调一下时长，点"生成"，等几十秒到几分钟（看时长），就能在 `output/<时间戳>/` 里拿到 `final.mp3`。

也可以直接在 Python 里调：

```python
from pixelle_podcast.core import run_pipeline

paths = run_pipeline(
    topic="为什么猫总是凌晨三点跑酷",
    host_a_name="阿哲",
    host_b_name="小鱼",
    target_duration_minutes=5,
    language="zh",
)
print(paths["mp3"])
```

## 配置

所有可调项都在 `.env`：

| 变量 | 说明 |
| --- | --- |
| `OPENAI_API_KEY` / `OPENROUTER_API_KEY` | LLM key，二选一 |
| `OPENAI_BASE_URL` | 默认 OpenRouter，可改成 OpenAI 官方或自建 |
| `LLM_MODEL` | 默认 `anthropic/claude-sonnet-4-6`，换其它 OpenAI 兼容模型也行 |
| `HOST_A_VOICE` | 主播 A 的 edge-tts 声音，默认男声 `zh-CN-YunxiNeural` |
| `HOST_B_VOICE` | 主播 B 的 edge-tts 声音，默认女声 `zh-CN-XiaoxiaoNeural` |
| `OUTPUT_DIR` | 输出根目录，默认 `./output` |
| `BGM_DIR` | 背景音乐目录，默认 `./bgm`，留空则不混 BGM |

想换语言？把 voice 换成对应语言的 edge-tts 声音就行，例如英文用 `en-US-GuyNeural` / `en-US-JennyNeural`。

## 工作原理

整个流水线就 4 步，没什么黑魔法：

1. **写脚本**：把主题 + 主播名字 + 目标时长喂给 LLM，要求它返回 JSON 数组 `[{speaker, text}, ...]`，并强调对话感（口头禅、附和、偶尔打断）
2. **配音**：遍历每一句，按 speaker 选对应 voice，调 edge-tts 异步合成，落盘成一堆小 mp3
3. **拼接**：用 ffmpeg-python 把所有片段串起来，句间塞 0.3s 静音
4. **混 BGM**（可选）：如果 `bgm/` 里有 mp3，随机挑一条，循环裁剪到正片长度，按 -20dB 混进去

最后输出三个文件：`final.mp3`、`script.json`（结构化脚本）、`script.txt`（人读版本）。

## 许可证

[Apache-2.0](LICENSE) © 2026 Pixelle.AI

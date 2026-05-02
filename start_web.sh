#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

# 启动 Streamlit Web UI
exec uv run streamlit run web/app.py "$@"

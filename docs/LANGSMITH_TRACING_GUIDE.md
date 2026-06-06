# LangSmith Observability Guide

This guide explains how to trace the College Advisor LangGraph application with [LangSmith](https://smith.langchain.com).

## Overview

LangSmith records traces for:

- LangGraph workflow runs (`generate_college_plan`)
- Parallel agent nodes (course, activity, milestone, synthesizer)
- LLM calls (model, tokens, latency)
- Tool invocations

Tracing is enabled via environment variables **before** LangChain/LangGraph imports in [`backend/main.py`](../backend/main.py).

## Setup

### 1. Install dependencies

```bash
cd backend
source .venv/bin/activate
pip install -r requirements.txt
```

Key package: `langsmith>=0.1.0`

### 2. Get an API key

1. Sign up at [smith.langchain.com](https://smith.langchain.com)
2. Open **Settings** → **API Keys**
3. Create a key (format `lsv2_pt_...`)

### 3. Configure environment

Copy and edit `backend/.env`:

```bash
LANGSMITH_API_KEY=lsv2_pt_your_key_here
LANGSMITH_PROJECT=college-advisor
```

Optional:

```bash
# Self-hosted LangSmith only
LANGSMITH_ENDPOINT=https://your-langsmith-host/api
```

When the server starts with `LANGSMITH_API_KEY` set, it sets `LANGSMITH_TRACING=true` automatically.

### 4. Run the API

```bash
cd backend
uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

Confirm tracing is on:

```bash
curl http://127.0.0.1:8000/health
# "tracing": "langsmith"
```

### 5. Generate a trace

Use the UI at `http://127.0.0.1:8000/` or:

```bash
curl -X POST http://127.0.0.1:8000/api/generate-roadmap \
  -H "Content-Type: application/json" \
  -d '{
    "grade_level": 9,
    "intended_major": "Computer Science",
    "academic_interests": ["math", "programming"],
    "extracurricular_interests": ["robotics"]
  }'
```

### 6. View traces

1. Open [smith.langchain.com](https://smith.langchain.com)
2. Select project **college-advisor** (or your `LANGSMITH_PROJECT`)
3. Open the latest run named `generate_college_plan`
4. Inspect nested spans for each agent and LLM call

## Run metadata

Each roadmap request passes RunnableConfig metadata from `generate_plan`:

- **run_name:** `generate_college_plan`
- **tags:** `college-advisor`
- **metadata:** `grade_level`, `intended_major`

## Test script

```bash
python "test scripts/test_langsmith_tracing.py"
```

Requires the API running and valid `OPENAI_API_KEY` (or OpenRouter) plus `LANGSMITH_API_KEY`.

## Deployment

Set these in Docker Compose, Render, or your host:

- `LANGSMITH_API_KEY`
- `LANGSMITH_PROJECT` (optional, default `college-advisor`)

See [`docker-compose.yml`](../docker-compose.yml) and [`render.yaml`](../render.yaml).

## Troubleshooting

| Issue | Fix |
|-------|-----|
| `"tracing": "disabled"` in `/health` | Add `LANGSMITH_API_KEY` to `backend/.env` and restart |
| No runs in LangSmith | Ensure server was restarted after adding the key; trigger `/api/generate-roadmap` |
| Wrong project | Set `LANGSMITH_PROJECT` to match the project name in Smith UI |

## Resources

- [LangSmith docs](https://docs.smith.langchain.com/)
- [LangGraph tracing](https://docs.smith.langchain.com/observability/how_to_guides/trace_with_langgraph)

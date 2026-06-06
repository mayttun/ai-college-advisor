# LangGraph Multi-Agent Project

Built using the LangGraph + FastAPI deployment pattern.

## Quick Start

### 1. Setup Environment

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure API Keys

Edit `backend/.env`:
```bash
OPENAI_API_KEY=your_key_here
# OR
OPENROUTER_API_KEY=your_key_here
OPENROUTER_MODEL=openai/gpt-4o-mini
```

### 3. Run Locally

```bash
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Visit: http://localhost:8000

### 4. Test API

```bash
# Health check
curl http://localhost:8000/health

# Test endpoint (customize based on your implementation)
curl -X POST http://localhost:8000/process \
  -H "Content-Type: application/json" \
  -d '{"query": "test"}'
```

## Deployment Options

### Docker
```bash
docker-compose up --build
```

### Render.com
1. Push to GitHub
2. Connect repository on Render
3. Add environment variables
4. Deploy

## Project Structure

```
.
├── backend/
│   ├── main.py           # LangGraph + FastAPI application
│   ├── requirements.txt  # Python dependencies
│   ├── Dockerfile        # Docker configuration
│   └── .env             # Environment variables (not in git)
├── docker-compose.yml   # Docker Compose config
├── render.yaml          # Render deployment config
└── README.md           # This file
```

## Customize

1. **State Schema**: Update `YourState` TypedDict
2. **Tools**: Replace example tools with your own
3. **Agents**: Implement your business logic
4. **Graph**: Design your workflow (parallel, sequential, conditional)
5. **API**: Update request/response models

## Documentation

Check the `docs/` folder (if copied) for:
- Complete replication guide
- Quick start checklist
- Arize observability setup

## Resources

- [LangGraph Docs](https://langchain-ai.github.io/langgraph/)
- [FastAPI Docs](https://fastapi.tiangolo.com/)

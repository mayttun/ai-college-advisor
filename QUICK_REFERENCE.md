# AI College Advisor - Quick Reference Guide

## Overview
- **Type**: Multi-agent AI application (college planning)
- **Language**: Python 3.11
- **Framework**: FastAPI + Uvicorn
- **Agents**: 6 specialized agents in a chain
- **Observability**: Arize AX (partially integrated)

## Key Files at a Glance

| File | Purpose | Key Classes/Functions |
|------|---------|----------------------|
| `/backend/main.py` | API Server & Tracing Setup | `app`, `generate_roadmap()`, `setup_arize_tracing()` |
| `/backend/agents/base_agent.py` | Base Agent Class | `BaseAgent`, `_call_llm()` |
| `/backend/agents/course_agent.py` | Course Planning | `CoursePlanningAgent` |
| `/backend/agents/activity_agent.py` | Extracurriculars | `ActivityPlanningAgent` |
| `/backend/agents/testing_agent.py` | Test Schedules | `TestingScheduleAgent` |
| `/backend/agents/milestone_agent.py` | Milestones | `MilestonePlanningAgent` |
| `/backend/agents/validation_agent.py` | Validation | `ValidationAgent` |
| `/backend/workflows/simple_workflow.py` | Orchestration | `create_simple_roadmap()` |
| `/backend/requirements.txt` | Dependencies | LangChain, LiteLLM, FastAPI, Arize |

## Agent Flow
```
StudentProfile
     ↓
CoursePlanningAgent → Years with courses
     ↓
ActivityPlanningAgent → Add activities to semesters
     ↓
TestingScheduleAgent → Add testing schedule
     ↓
MilestonePlanningAgent → Add milestones
     ↓
ValidationAgent → Validate & return result
     ↓
RoadmapResponse (FastAPI returns)
```

## API Endpoints
```
POST   /api/generate-roadmap  ← Main endpoint (StudentProfile input)
GET    /api/roadmap/{id}      ← Retrieve saved roadmap
PUT    /api/roadmap/{id}      ← Update roadmap
GET    /health                ← Health check
GET    /api/status            ← API status
```

## Frameworks & Libraries

### LLM Stack
- **LangChain 0.3.7+** - LLM interface (SystemMessage, HumanMessage)
- **LiteLLM** - Multi-provider abstraction (OpenAI, OpenRouter)
- **LangGraph 0.2.55+** - Workflow graph (StateGraph, nodes, edges)

### Observability
- **Arize OTel 0.8.1+** - Main observability provider
- **OpenTelemetry SDK** - Tracing infrastructure
- **OpenInference Instrumentation** - Auto-instrumentation for LLM & LangChain

### Web Framework
- **FastAPI 0.104.1+** - REST API framework
- **Uvicorn 0.24.0+** - ASGI server
- **Pydantic 2.5.0+** - Data validation

## Dependencies Summary
```
Core: FastAPI, Uvicorn, Pydantic
AI: LangChain, LiteLLM, LangGraph
Observability: arize-otel, opentelemetry-sdk, openinference-*
Utilities: python-dotenv, requests, pandas, aiohttp
```

## Environment Variables (Critical)
```bash
OPENAI_API_KEY=sk-...                    # LLM provider key
ARIZE_SPACE_ID=...                       # Arize space ID
ARIZE_API_KEY=...                        # Arize API key
# Optional but recommended for Arize:
ARIZE_ENVIRONMENT=production              # Environment label
```

## Data Flow Through Agents

### Input: StudentProfile
```json
{
  "grade_level": 9,
  "intended_major": "Computer Science",
  "academic_interests": ["Math", "Physics"],
  "extracurricular_interests": ["STEM", "Robotics"],
  "optional_data": {
    "current_gpa": 3.8,
    "target_college_tier": "Top 20"
  }
}
```

### Output: RoadmapResponse
```json
{
  "roadmap_id": "uuid",
  "student_profile": {...},
  "generated_at": "2024-10-21T...",
  "years": [
    {
      "grade": 9,
      "semesters": [
        {
          "semester": "Fall",
          "courses": [...],
          "extracurriculars": [...],
          "testing": [...],
          "summer_plans": [...]
        },
        {
          "semester": "Spring",
          ...
        }
      ],
      "key_milestones": [...]
    },
    ...
  ]
}
```

## Current Arize Integration

### What's Active
- ✅ `arize.otel.register()` - Connected to Arize backend
- ✅ `LangChainInstrumentor` - Auto-traces LangChain calls
- ✅ `LiteLLMInstrumentor` - Auto-traces LiteLLM calls
- ✅ OpenInference span attributes for LLM/Agent spans

### What's Missing (Enhancement Opportunities)
- ❌ Custom agent execution spans
- ❌ Workflow-level tracing
- ❌ Per-agent performance metrics
- ❌ Error/fallback tracking
- ❌ Student profile attributes in traces

## Files for Arize AX Enhancement

### Primary Integration Points
1. **`/backend/main.py`** - Lines 15-62, 120-150
   - Arize initialization
   - API endpoint tracing

2. **`/backend/agents/base_agent.py`** - Lines 21-59
   - LLM call wrapping
   - Error handling integration

3. **`/backend/workflows/simple_workflow.py`** - Lines 8-78
   - Workflow orchestration
   - State transitions

## Quick Deployment

### Local
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
# Visit http://localhost:8000/docs
```

### Docker
```bash
docker-compose up --build
# http://localhost:8000
```

## Testing

### Health Check
```bash
curl http://localhost:8000/health
```

### Generate Roadmap
```bash
curl -X POST http://localhost:8000/api/generate-roadmap \
  -H "Content-Type: application/json" \
  -d '{
    "grade_level": 9,
    "intended_major": "Computer Science",
    "academic_interests": ["Math"],
    "extracurricular_interests": ["STEM"]
  }'
```

### Arize Tracing Test
```bash
python "test scripts/test_arize_tracing.py"
```

## Key Statistics

- **Agents**: 6 (Course, Activity, Testing, Milestone, Validation + base)
- **API Endpoints**: 6 (main endpoints + docs)
- **Workflows**: 2 (simple sequential, LangGraph)
- **Fallback Mechanisms**: 1 per agent (JSON parsing, LLM errors)
- **Lines of Code**: ~1,200 (backend logic)
- **Dependencies**: 20+ direct dependencies

## Common Issues & Solutions

| Issue | Solution |
|-------|----------|
| LLM rate limit | Fallback mechanism activates automatically |
| JSON parse error | Agent returns error, validation catches it |
| Arize not tracing | Check ARIZE_SPACE_ID and ARIZE_API_KEY in .env |
| Agent timeout | Default 2000 token limit in base_agent.py |

## Next Steps for Arize Integration

1. **Immediate**: Enable environment variables (ARIZE_SPACE_ID, ARIZE_API_KEY)
2. **Short-term**: Add custom spans for workflow execution
3. **Medium-term**: Implement dataset logging for model evaluation
4. **Long-term**: Set up automated monitoring and alerts

---

**All absolute file paths reference `/Users/maytun/Documents/GitHub/ai-college-advisor/` base directory**

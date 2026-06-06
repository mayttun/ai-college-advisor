# AI College Advisor - Codebase Analysis & Arize AX Integration Guide

## Executive Summary

The AI College Advisor is a **Python-based FastAPI application** that generates personalized 4-year academic and extracurricular roadmaps for high school students. It uses **LangChain, LiteLLM, and LangGraph** for agent orchestration and LLM interactions, with **Arize OTel observability** already partially integrated.

### Key Highlights
- **Language**: Python 3.11+
- **Framework**: FastAPI + Uvicorn
- **AI Frameworks**: LangChain, LiteLLM, LangGraph
- **LLM Providers**: OpenAI (primary), OpenRouter (alternative)
- **Observability**: Arize OTel (partially implemented)
- **Deployment**: Docker, Docker Compose, Render.com ready

---

## 1. Codebase Structure

```
/Users/maytun/Documents/GitHub/ai-college-advisor/
├── backend/
│   ├── main.py                      # FastAPI application entry point
│   ├── requirements.txt              # Python dependencies
│   ├── pyproject.toml               # Project metadata
│   ├── Dockerfile                   # Container configuration
│   ├── env_example.txt              # Environment variables template
│   ├── .env                         # Active environment variables
│   ├── agents/                      # Agent implementations
│   │   ├── base_agent.py           # Base agent class (ABC pattern)
│   │   ├── course_agent.py         # Course planning agent
│   │   ├── activity_agent.py       # Extracurricular planning agent
│   │   ├── testing_agent.py        # Testing schedule agent
│   │   ├── milestone_agent.py      # Milestone planning agent
│   │   ├── validation_agent.py     # Result validation agent
│   │   └── __init__.py
│   ├── workflows/                   # Workflow orchestration
│   │   ├── simple_workflow.py      # Sequential agent workflow
│   │   ├── roadmap_workflow.py     # LangGraph-based workflow
│   │   └── __init__.py
│   ├── prompts/                     # Agent system prompts
│   │   ├── course_prompts.py
│   │   ├── activity_prompts.py
│   │   ├── testing_prompts.py
│   │   ├── milestone_prompts.py
│   │   └── __init__.py
│   └── .venv/                       # Python virtual environment
├── frontend/
│   └── index.html                   # Web UI (HTML/CSS/JS)
├── test scripts/
│   ├── test_api.py                 # API integration tests
│   ├── test_arize_tracing.py       # Arize tracing verification
│   ├── quick_test.py               # Quick smoke tests
│   ├── synthetic_data_gen.py       # Load testing
│   ├── generate_itineraries.py     # Comprehensive testing
│   └── diverse_queries.py          # Edge case testing
├── docker-compose.yml              # Multi-container orchestration
├── render.yaml                     # Cloud deployment config
├── start.sh                        # Startup script
├── README.md                       # Project documentation
└── PRD.md                         # Product requirements document
```

---

## 2. AI/LLM Frameworks Used

### Core LLM Framework Stack
1. **LangChain** (v0.3.7+)
   - LLM integration and prompting
   - Message composition (SystemMessage, HumanMessage)
   - Base abstraction layer

2. **LiteLLM** (latest)
   - Multi-provider LLM abstraction
   - Provider fallback mechanism
   - Cost tracking and monitoring

3. **LangGraph** (v0.2.55+)
   - Multi-agent workflow orchestration
   - StateGraph for defining agent workflows
   - State management and transitions

4. **OpenInference Instrumentation** (v0.1.x)
   - **openinference-instrumentation-langchain** (v0.1.19+)
   - **openinference-instrumentation-litellm** (v0.1.0+)
   - **openinference-instrumentation** (v0.1.12+)
   - Automatic tracing of LLM calls, tools, and agents

### LLM Providers
- **OpenAI** (Primary)
  - Model: `gpt-4` (configurable in base_agent.py)
  - Temperature: 0.7
  - Max tokens: 2000

- **OpenRouter** (Alternative)
  - Fallback provider
  - Environment: `OPENROUTER_API_KEY`, `OPENROUTER_MODEL`

---

## 3. Configuration Files

### requirements.txt Location
`/Users/maytun/Documents/GitHub/ai-college-advisor/backend/requirements.txt`

### Key Dependencies

```
# Web Framework
fastapi>=0.104.1
uvicorn[standard]>=0.24.0

# Data Validation
pydantic>=2.5.0
python-multipart>=0.0.6

# Observability & Tracing
arize-otel>=0.8.1
aiohttp>=3.9.0
opentelemetry-sdk>=1.21.0
opentelemetry-exporter-otlp-proto-grpc>=1.21.0
openinference-instrumentation-langchain>=0.1.19
openinference-instrumentation-litellm>=0.1.0
openinference-instrumentation>=0.1.12

# AI Frameworks
langgraph>=0.2.55
langchain>=0.3.7
langchain-openai>=0.2.10
langchain-community>=0.3.5
litellm

# Utilities
python-dotenv>=1.0.0
requests>=2.31.0
pandas>=2.0.0
```

### Environment Variables Template
`/Users/maytun/Documents/GitHub/ai-college-advisor/backend/env_example.txt`

```bash
# LLM Provider Configuration
OPENAI_API_KEY=your_openai_api_key_here
OPENROUTER_API_KEY=your_openrouter_api_key_here
OPENROUTER_MODEL=openai/gpt-4o-mini

# Application Configuration
MY_APP_API_KEY=your_app_api_key_here
MY_APP_DATABASE_URL=your_database_url_here
MY_APP_SECRET_KEY=your_secret_key_here

# Arize AX Observability Configuration
ARIZE_SPACE_ID=your_arize_space_id_here
ARIZE_API_KEY=your_arize_api_key_here
ARIZE_PROJECT_NAME=college-planner          # Optional
ARIZE_ENVIRONMENT=production                # Optional

# Optional: External Service Integrations
EXTERNAL_API_KEY=your_external_api_key_here
DATABASE_URL=your_database_url_here
```

---

## 4. Main Application Entry Point

### File: `/Users/maytun/Documents/GitHub/ai-college-advisor/backend/main.py`

**Key Functions:**
- `setup_arize_tracing()` - Initializes Arize OTel tracing
- `generate_roadmap(profile: StudentProfile)` - Main API endpoint
- `get_roadmap(roadmap_id: str)` - Retrieve saved roadmap
- `update_roadmap(roadmap_id: str, updated_roadmap: RoadmapResponse)` - Modify roadmap
- `health()` - Health check endpoint
- `api_status()` - API status and features

**API Endpoints:**
```
GET     /                          Frontend interface
GET     /health                    Health check
GET     /api/status               API status and features
POST    /api/generate-roadmap     Generate personalized 4-year roadmap
GET     /api/roadmap/{roadmap_id} Retrieve saved roadmap
PUT     /api/roadmap/{roadmap_id} Update existing roadmap
GET     /docs                     Interactive API documentation (SwaggerUI)
```

**Tracing Setup:**
```python
# Lines 15-62: Conditional Arize imports with fallback
# Lines 120-150: setup_arize_tracing() function
# Line 150: _TRACER_PROVIDER initialization at startup
```

---

## 5. Agent Implementation Files

### Base Agent Class
**File**: `/Users/maytun/Documents/GitHub/ai-college-advisor/backend/agents/base_agent.py`

```python
class BaseAgent(ABC):
    def __init__(self, model_name: str = "gpt-4"):
        self.llm = ChatOpenAI(
            model=model_name,
            temperature=0.7,
            max_tokens=2000,
            api_key=os.getenv("OPENAI_API_KEY")
        )
    
    @abstractmethod
    def generate(self, profile: Dict[str, Any]) -> Dict[str, Any]:
        pass
    
    def _call_llm(self, system_prompt: str, user_prompt: str) -> Dict[str, Any]:
        # LLM invocation with error handling and JSON parsing
```

### Agent Classes (Inherit from BaseAgent)

1. **CoursePlanningAgent** (`course_agent.py`)
   - Generates 4-year course plans
   - Input: Student profile with grade, major, interests
   - Output: Year-by-year semester course recommendations
   - Fallback: Static course suggestions if LLM fails

2. **ActivityPlanningAgent** (`activity_agent.py`)
   - Recommends extracurricular activities
   - Input: Student profile + course plans
   - Output: Activity suggestions by semester with leadership progression
   - Fallback: Generic activity recommendations

3. **TestingScheduleAgent** (`testing_agent.py`)
   - Creates standardized testing timeline
   - Input: Student profile + target college tier
   - Output: Semester-by-semester testing schedule
   - Fallback: Grade-based test recommendations

4. **MilestonePlanningAgent** (`milestone_agent.py`)
   - Defines grade-level milestones and goals
   - Input: Student profile + major
   - Output: Key achievements per grade
   - Fallback: Generic milestone templates

5. **ValidationAgent** (`validation_agent.py`)
   - Validates entire roadmap structure
   - Input: Complete roadmap data
   - Output: Errors, warnings, and validated roadmap
   - Checks: Course load balance, activity commitment, progression logic

---

## 6. Workflow Orchestration

### Simple Sequential Workflow
**File**: `/Users/maytun/Documents/GitHub/ai-college-advisor/backend/workflows/simple_workflow.py`

```python
def create_simple_roadmap(profile: Dict[str, Any]) -> Dict[str, Any]:
    """Sequential execution of all agents"""
    # Step 1: Course Planning
    # Step 2: Activity Planning (merge with courses)
    # Step 3: Testing Planning (merge with courses/activities)
    # Step 4: Milestone Planning (merge milestones)
    # Step 5: Validation (final validation)
    # Return: {"years": [], "errors": [], "warnings": [], "is_valid": bool}
```

### LangGraph Workflow (Alternative)
**File**: `/Users/maytun/Documents/GitHub/ai-college-advisor/backend/workflows/roadmap_workflow.py`

```python
def create_roadmap_workflow():
    """LangGraph-based workflow with state management"""
    # State: RoadmapState (TypedDict)
    # Nodes: course_planning, activity_planning, testing_planning, 
    #        milestone_planning, validation
    # Flow: course_planning -> activity_planning -> testing_planning -> 
    #       milestone_planning -> validation -> END
```

**Current Implementation**: Using `simple_workflow.py` (see main.py line 181)

---

## 7. Data Models

### Pydantic Models (from main.py)

```python
class Course(BaseModel):
    name: str
    level: str                    # "Regular", "Honors", "AP", "IB"
    description: Optional[str]
    prerequisites: Optional[List[str]]

class Activity(BaseModel):
    name: str
    category: str                 # "Sports", "Arts", "Leadership", etc.
    description: Optional[str]
    time_commitment: Optional[str]

class TestEvent(BaseModel):
    test_name: str               # "SAT", "ACT", "AP Biology", etc.
    recommended_date: str
    description: Optional[str]

class SemesterPlan(BaseModel):
    semester: str                # "Fall", "Spring"
    courses: List[Course]
    extracurriculars: List[Activity]
    testing: List[TestEvent]
    summer_plans: Optional[List[str]]

class YearPlan(BaseModel):
    grade: int
    semesters: List[SemesterPlan]
    key_milestones: List[str]

class StudentProfile(BaseModel):
    grade_level: int            # 9-12
    intended_major: str
    academic_interests: List[str]
    extracurricular_interests: List[str]
    optional_data: Optional[Dict[str, Any]]

class RoadmapResponse(BaseModel):
    roadmap_id: str
    student_profile: StudentProfile
    generated_at: str
    years: List[YearPlan]
    success: bool
```

---

## 8. Existing Arize AX Integration

### Current Implementation
- **File**: `main.py` (lines 15-62, 120-150)
- **Status**: Partial integration with fallback mechanisms
- **Instrumentors Active**: LangChain, LiteLLM
- **Key Functions**:
  - `arize.otel.register()` - Registers with Arize backend
  - `LangChainInstrumentor()` - Auto-instruments LangChain calls
  - `LiteLLMInstrumentor()` - Auto-instruments LiteLLM calls

### Current Span Attributes
- Using OpenInference semconv for span attributes
- Environment variables: `ARIZE_SPACE_ID`, `ARIZE_API_KEY`
- Project name: "college-planner"

---

## 9. Testing & Verification

### Test Files
1. **test_api.py** - Basic API integration tests
2. **test_arize_tracing.py** - Arize tracing verification suite
3. **quick_test.py** - Smoke tests
4. **synthetic_data_gen.py** - Load testing
5. **generate_itineraries.py** - Comprehensive test scenarios
6. **diverse_queries.py** - Edge case testing

### Running Tests
```bash
cd /Users/maytun/Documents/GitHub/ai-college-advisor
python "test scripts/test_api.py"
python "test scripts/test_arize_tracing.py"
```

---

## 10. Deployment Configuration

### Docker
**Dockerfile**: `/Users/maytun/Documents/GitHub/ai-college-advisor/backend/Dockerfile`
- Base image: `python:3.11-slim`
- Port: 8000
- Command: `uvicorn main:app --host 0.0.0.0 --port 8000`

### Docker Compose
**File**: `/Users/maytun/Documents/GitHub/ai-college-advisor/docker-compose.yml`
- Single service: backend
- Volume mounts for live reload
- Network: my-new-app (bridge)
- Environment variables passed from `.env`

### Cloud Deployment
**Render.com**: `render.yaml` configuration included

---

## 11. Key Integration Points for Arize AX

### Where to Add Enhanced Observability

1. **Agent Execution Spans**
   - Wrap `BaseAgent._call_llm()` calls
   - Add agent name, parameters, results as span attributes

2. **Workflow Orchestration**
   - Trace workflow entry/exit in `create_simple_roadmap()`
   - Add state transitions as span events

3. **API Endpoint Tracing**
   - `/api/generate-roadmap` - Primary operation span
   - Include student profile as metadata

4. **Tool Integration**
   - Future: Database queries
   - Future: External API calls

5. **Error Tracking**
   - Fallback mechanism activation
   - JSON parsing errors
   - LLM timeout/failure scenarios

### Tracing Context Managers Available
```python
using_prompt_template(**kwargs)      # Capture prompt templates
using_attributes(**kwargs)           # Custom span attributes
using_metadata(**kwargs)             # Operation metadata
using_tags(**kwargs)                 # Span tags
get_attributes_from_context()        # Retrieve context attributes
```

### Span Types for Roadmap Generation
- **AGENT**: Workflow, Agent execution, Tool calls
- **LLM**: OpenAI API calls (auto-instrumented)
- **RETRIEVER**: (if database integration added)

---

## 12. File Paths Reference

### Core Application Files
- Entry point: `/Users/maytun/Documents/GitHub/ai-college-advisor/backend/main.py`
- Configuration: `/Users/maytun/Documents/GitHub/ai-college-advisor/backend/env_example.txt`
- Dependencies: `/Users/maytun/Documents/GitHub/ai-college-advisor/backend/requirements.txt`
- Project config: `/Users/maytun/Documents/GitHub/ai-college-advisor/backend/pyproject.toml`

### Agent Files
- Base: `/Users/maytun/Documents/GitHub/ai-college-advisor/backend/agents/base_agent.py`
- Course: `/Users/maytun/Documents/GitHub/ai-college-advisor/backend/agents/course_agent.py`
- Activity: `/Users/maytun/Documents/GitHub/ai-college-advisor/backend/agents/activity_agent.py`
- Testing: `/Users/maytun/Documents/GitHub/ai-college-advisor/backend/agents/testing_agent.py`
- Milestone: `/Users/maytun/Documents/GitHub/ai-college-advisor/backend/agents/milestone_agent.py`
- Validation: `/Users/maytun/Documents/GitHub/ai-college-advisor/backend/agents/validation_agent.py`

### Workflow Files
- Simple: `/Users/maytun/Documents/GitHub/ai-college-advisor/backend/workflows/simple_workflow.py`
- LangGraph: `/Users/maytun/Documents/GitHub/ai-college-advisor/backend/workflows/roadmap_workflow.py`

### Prompt Files
- Base directory: `/Users/maytun/Documents/GitHub/ai-college-advisor/backend/prompts/`
- Course: `course_prompts.py`
- Activity: `activity_prompts.py`
- Testing: `testing_prompts.py`
- Milestone: `milestone_prompts.py`

### Test Files
- Base directory: `/Users/maytun/Documents/GitHub/ai-college-advisor/test scripts/`

### Deployment Files
- Docker: `/Users/maytun/Documents/GitHub/ai-college-advisor/backend/Dockerfile`
- Compose: `/Users/maytun/Documents/GitHub/ai-college-advisor/docker-compose.yml`
- Render: `/Users/maytun/Documents/GitHub/ai-college-advisor/render.yaml`

---

## 13. Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                   FastAPI Application (main.py)             │
│                                                              │
│  ┌─────────────────────────────────────────────────────┐    │
│  │          API Endpoints                              │    │
│  │  POST /api/generate-roadmap                         │    │
│  │  GET  /api/roadmap/{id}                             │    │
│  │  PUT  /api/roadmap/{id}                             │    │
│  └─────────────────────────────────────────────────────┘    │
│                          │                                   │
│                          ▼                                   │
│  ┌─────────────────────────────────────────────────────┐    │
│  │        Workflow Orchestration                       │    │
│  │  (simple_workflow.py / roadmap_workflow.py)         │    │
│  └─────────────────────────────────────────────────────┘    │
│     │    │    │    │    │                                    │
│     ▼    ▼    ▼    ▼    ▼                                    │
│  ┌──────────────────────────────────────────────────┐       │
│  │           Agent Chain (BaseAgent)                │       │
│  │ ┌──────────┬──────────┬───────────┬──────────┬──────┐    │
│  │ │ Course   │ Activity │ Testing   │Milestone │Valid.│    │
│  │ │ Agent    │ Agent    │ Agent     │ Agent    │Agent │    │
│  │ └──────────┴──────────┴───────────┴──────────┴──────┘    │
│  └──────────────────────────────────────────────────┘       │
│                          │                                   │
│                          ▼                                   │
│  ┌─────────────────────────────────────────────────────┐    │
│  │        LLM Integration Layer                        │    │
│  │  (LangChain + LiteLLM)                              │    │
│  │                                                     │    │
│  │  ┌─────────────────────────────────────────────┐   │    │
│  │  │  OpenAI (Primary)                           │   │    │
│  │  │  OpenRouter (Fallback)                      │   │    │
│  │  └─────────────────────────────────────────────┘   │    │
│  └─────────────────────────────────────────────────────┘    │
│                          │                                   │
│                          ▼                                   │
│  ┌─────────────────────────────────────────────────────┐    │
│  │        Arize AX Observability                       │    │
│  │  (OpenTelemetry Instrumentation)                    │    │
│  │                                                     │    │
│  │  Instrumentors:                                     │    │
│  │  - LangChainInstrumentor                            │    │
│  │  - LiteLLMInstrumentor                              │    │
│  └─────────────────────────────────────────────────────┘    │
│                          │                                   │
│                          ▼                                   │
│  ┌─────────────────────────────────────────────────────┐    │
│  │        Arize Backend (app.arize.com)                │    │
│  └─────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
```

---

## 14. Recommendations for Enhanced Arize AX Integration

### Immediate Improvements
1. Add custom span attributes to workflow execution
2. Add trace context propagation through agent chain
3. Add error span annotations
4. Add performance metrics (latency per agent)

### Advanced Features
1. Implement dataset logging to Arize
2. Add LLM evaluation metrics
3. Track token usage per agent
4. Implement custom metrics for roadmap quality

### Production Checklist
- [ ] Configure ARIZE_SPACE_ID and ARIZE_API_KEY in production
- [ ] Set ARIZE_ENVIRONMENT=production
- [ ] Enable trace sampling for cost optimization
- [ ] Set up Arize alerts for errors/latency
- [ ] Configure Arize datasets for evaluation

---

## Summary

The **AI College Advisor** is a well-structured multi-agent AI application with:
- **Clean architecture** using abstract base classes and composition
- **Existing Arize observability** foundation via OpenInference
- **Multiple LLM providers** for reliability
- **Comprehensive error handling** with fallback mechanisms
- **Production-ready deployment** infrastructure (Docker, Render)
- **Sequential workflow** currently in use (can upgrade to LangGraph)

All key integration points are documented above for adding enhanced Arize AX observability.


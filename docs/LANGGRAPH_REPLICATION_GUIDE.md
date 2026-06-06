# LangGraph Deployment Pattern - Replication Guide

This guide explains how to replicate the LangGraph multi-agent deployment pattern from this AI Trip Planner to your own project.

## Overview

This project uses **LangGraph as a library** (not LangGraph Cloud) deployed within a FastAPI application. The pattern features:
- Multi-agent parallel execution
- Stateless design (fresh graph per request)
- REST API deployment
- Optional Arize observability
- Multiple deployment options (Render, Docker, local)

## 1. Core Components to Copy

### Required Files

#### A. Main Application File (`backend/main.py`)
**What it contains:**
- LangGraph graph definition (`build_graph()` at line 665)
- Agent functions (research, budget, local, itinerary)
- Tool definitions using `@tool` decorator
- State schema (`TripState` TypedDict)
- FastAPI integration
- Arize tracing setup (optional)

**Key sections:**
```python
# State definition
class TripState(TypedDict):
    messages: Annotated[List[BaseMessage], operator.add]
    # Your custom state fields here

# Graph building
def build_graph():
    g = StateGraph(YourState)
    g.add_node("node1", agent_function1)
    g.add_node("node2", agent_function2)
    g.add_edge(START, "node1")
    g.add_edge("node1", "node2")
    g.add_edge("node2", END)
    return g.compile()

# FastAPI endpoint
@app.post("/your-endpoint")
def your_endpoint(req: YourRequest):
    graph = build_graph()  # Fresh graph per request
    state = {"messages": [], ...}
    out = graph.invoke(state)
    return YourResponse(result=out.get("final", ""))
```

#### B. Dependencies (`requirements.txt`)
Core LangGraph stack:
```txt
fastapi>=0.104.1
uvicorn[standard]>=0.24.0
pydantic>=2.5.0
langgraph>=0.2.55
langchain>=0.3.7
langchain-openai>=0.2.10
langchain-community>=0.3.5
python-dotenv>=1.0.0

# Optional: Observability
langsmith>=0.1.0
```

#### C. Deployment Configuration

**For Render.com (`render.yaml`):**
```yaml
services:
  - type: web
    name: your-service-name
    env: python
    plan: free
    rootDir: backend
    buildCommand: |
      python -m venv .venv
      . .venv/bin/activate
      pip install -U pip
      pip install -r requirements.txt
    startCommand: .venv/bin/uvicorn main:app --host 0.0.0.0 --port $PORT
    autoDeploy: true
    envVars:
      - key: PYTHON_VERSION
        value: 3.11.9
      - key: OPENAI_API_KEY
        sync: false
```

**For Docker (`Dockerfile`):**
```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Docker Compose (`docker-compose.yml`):**
```yaml
version: '3.8'

services:
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    ports:
      - "8000:8000"
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
    command: uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

#### D. Environment Configuration (`.env`)
```bash
# LLM Provider (choose one)
OPENAI_API_KEY=your_key_here
# OR
OPENROUTER_API_KEY=your_key_here
OPENROUTER_MODEL=openai/gpt-4o-mini

# Optional: LangSmith Observability
LANGSMITH_API_KEY=your_langsmith_api_key
LANGSMITH_PROJECT=your-project-name
```

## 2. Step-by-Step Replication

### Step 1: Set Up Project Structure
```bash
your-project/
├── backend/
│   ├── main.py              # Main application
│   ├── requirements.txt     # Dependencies
│   ├── Dockerfile          # Docker config
│   └── .env                # Environment variables
├── docker-compose.yml      # Docker Compose
└── render.yaml             # Render deployment (optional)
```

### Step 2: Define Your State Schema
```python
from typing_extensions import TypedDict, Annotated
from typing import List, Dict, Any, Optional
from langchain_core.messages import BaseMessage
import operator

class YourState(TypedDict):
    messages: Annotated[List[BaseMessage], operator.add]
    # Add your custom fields
    input_data: Dict[str, Any]
    agent1_output: Optional[str]
    agent2_output: Optional[str]
    final_result: Optional[str]
```

### Step 3: Create Your Tools
```python
from langchain_core.tools import tool

@tool
def your_tool(param: str) -> str:
    """Description of what this tool does."""
    # Your tool logic
    return f"Result for {param}"
```

### Step 4: Define Your Agents
```python
from langchain_core.messages import SystemMessage
from langgraph.prebuilt import ToolNode

def your_agent(state: YourState) -> YourState:
    """Your agent description"""
    data = state["input_data"]

    # Create prompt
    prompt = f"You are an agent. Process: {data['field']}"
    messages = [SystemMessage(content=prompt)]

    # Bind tools to LLM
    tools = [your_tool]
    agent = llm.bind_tools(tools)

    # Invoke LLM
    res = agent.invoke(messages)

    # Handle tool calls if any
    if getattr(res, "tool_calls", None):
        tool_node = ToolNode(tools)
        tool_results = tool_node.invoke({"messages": [res]})

        # Synthesize results
        messages.append(res)
        messages.extend(tool_results["messages"])
        messages.append(SystemMessage(content="Summarize the results."))
        final_res = llm.invoke(messages)
        output = final_res.content
    else:
        output = res.content

    return {"messages": [SystemMessage(content=output)], "agent1_output": output}
```

### Step 5: Build Your Graph
```python
from langgraph.graph import StateGraph, START, END

def build_graph():
    g = StateGraph(YourState)

    # Add nodes
    g.add_node("agent1", your_agent)
    g.add_node("agent2", your_agent2)
    g.add_node("synthesizer", synthesis_agent)

    # Define flow
    # Parallel execution:
    g.add_edge(START, "agent1")
    g.add_edge(START, "agent2")

    # Converge to synthesizer:
    g.add_edge("agent1", "synthesizer")
    g.add_edge("agent2", "synthesizer")

    g.add_edge("synthesizer", END)

    # Compile (no checkpointer = stateless)
    return g.compile()
```

### Step 6: Create FastAPI Integration
```python
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(title="Your API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class YourRequest(BaseModel):
    field1: str
    field2: str

class YourResponse(BaseModel):
    result: str

@app.post("/process", response_model=YourResponse)
def process(req: YourRequest):
    try:
        graph = build_graph()
        state = {
            "messages": [],
            "input_data": req.model_dump(),
        }
        out = graph.invoke(state)
        return YourResponse(result=out.get("final_result", ""))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
def health():
    return {"status": "healthy"}
```

### Step 7: Initialize LLM
```python
import os
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv

load_dotenv()

def init_llm():
    if os.getenv("OPENAI_API_KEY"):
        return ChatOpenAI(model="gpt-3.5-turbo", temperature=0.7)
    elif os.getenv("OPENROUTER_API_KEY"):
        return ChatOpenAI(
            api_key=os.getenv("OPENROUTER_API_KEY"),
            base_url="https://openrouter.ai/api/v1",
            model=os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini"),
        )
    else:
        raise ValueError("Set OPENAI_API_KEY or OPENROUTER_API_KEY")

llm = init_llm()
```

## 3. Optional: Add LangSmith Observability

Call **before** importing LangChain/LangGraph:

```python
def init_langsmith_tracing() -> bool:
    api_key = os.getenv("LANGSMITH_API_KEY")
    if not api_key:
        return False

    os.environ["LANGSMITH_TRACING"] = "true"
    os.environ["LANGSMITH_API_KEY"] = api_key
    os.environ["LANGSMITH_PROJECT"] = os.getenv("LANGSMITH_PROJECT", "your-project-name")
    return True

init_langsmith_tracing()

# Then import langgraph, langchain, etc.
```

Pass run metadata when invoking the graph:

```python
result = graph.invoke(
    state,
    config={
        "run_name": "your_workflow_name",
        "tags": ["your-app"],
        "metadata": {"key": "value"},
    },
)
```

See `docs/LANGSMITH_TRACING_GUIDE.md` for full setup.

### Custom spans (optional)
```python
from langsmith import traceable

@traceable(name="your_agent")
def your_agent(state: YourState) -> YourState:
    result = process_data()
    return {"agent1_output": result}
```

## 4. Deployment Options

### Option A: Local Development
```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### Option B: Docker
```bash
docker-compose up --build
```

### Option C: Render.com
1. Push code to GitHub
2. Create new Web Service on Render.com
3. Connect GitHub repository
4. Render will auto-detect `render.yaml`
5. Add environment variables in Render dashboard
6. Deploy

### Option D: Other Platforms
**Railway, Fly.io, Heroku:**
- Use the Dockerfile
- Set environment variables
- Deploy from GitHub

## 5. Key Architecture Patterns

### Pattern 1: Parallel Agent Execution
```python
# Run multiple agents in parallel
g.add_edge(START, "agent1")
g.add_edge(START, "agent2")
g.add_edge(START, "agent3")

# All converge to synthesizer
g.add_edge("agent1", "synthesizer")
g.add_edge("agent2", "synthesizer")
g.add_edge("agent3", "synthesizer")
```

### Pattern 2: Sequential Agent Flow
```python
# Linear flow
g.add_edge(START, "agent1")
g.add_edge("agent1", "agent2")
g.add_edge("agent2", "agent3")
g.add_edge("agent3", END)
```

### Pattern 3: Conditional Routing
```python
def router(state: YourState) -> str:
    if state["needs_processing"]:
        return "process_agent"
    else:
        return "skip_agent"

g.add_conditional_edges(
    "decision_node",
    router,
    {
        "process_agent": "process_agent",
        "skip_agent": END
    }
)
```

### Pattern 4: Stateless vs Stateful

**Stateless (this project's approach):**
```python
def build_graph():
    g = StateGraph(YourState)
    # ... add nodes and edges
    return g.compile()  # No checkpointer

# Fresh graph per request
@app.post("/endpoint")
def endpoint(req):
    graph = build_graph()
    return graph.invoke(state)
```

**Stateful (with memory):**
```python
from langgraph.checkpoint.memory import MemorySaver

def build_graph():
    g = StateGraph(YourState)
    # ... add nodes and edges
    return g.compile(checkpointer=MemorySaver())

# Persistent conversation
@app.post("/endpoint")
def endpoint(req):
    graph = build_graph()
    config = {"configurable": {"thread_id": req.session_id}}
    return graph.invoke(state, config=config)
```

## 6. Customization Checklist

When adapting to your project:

- [ ] Define custom `State` schema with your fields
- [ ] Create domain-specific tools using `@tool`
- [ ] Implement agent functions for your use case
- [ ] Design graph flow (parallel, sequential, conditional)
- [ ] Update Pydantic models (`Request`, `Response`)
- [ ] Modify API endpoint paths and names
- [ ] Configure LLM provider and models
- [ ] Set up environment variables
- [ ] Choose deployment platform
- [ ] (Optional) Configure Arize tracing
- [ ] Update project name and descriptions
- [ ] Test with sample inputs

## 7. Common Patterns from This Project

### Multi-Agent Synthesis Pattern
```python
# 1. Parallel specialized agents
research_agent -> research output
budget_agent -> budget output
local_agent -> local output

# 2. Single synthesis agent
itinerary_agent:
  - Takes all outputs as input
  - Creates unified final result
```

### Tool Result Synthesis Pattern
```python
# 1. Agent calls tools
res = agent.invoke(messages)

# 2. Execute tools
if res.tool_calls:
    tool_results = tool_node.invoke({"messages": [res]})

    # 3. Ask LLM to synthesize
    messages.append(res)
    messages.extend(tool_results)
    messages.append(SystemMessage(content="Summarize results"))

    # 4. Get synthesis
    final = llm.invoke(messages)
```

## 8. Performance Considerations

**This pattern achieves:**
- ~22% performance improvement with parallel execution
- ~6.6 second response time (from 8.5s sequential)
- Handles ~10-15 concurrent requests

**Optimization tips:**
1. Use parallel execution where agents are independent
2. Keep state minimal (only essential fields)
3. Truncate large inputs when passing between agents
4. Use stateless design for scalability
5. Consider async/await for I/O operations

## 9. Testing

### Basic Test
```python
def test_graph():
    graph = build_graph()
    state = {
        "messages": [],
        "input_data": {"test": "data"}
    }
    result = graph.invoke(state)
    assert result.get("final_result") is not None
```

### Test Individual Agents
```python
def test_agent():
    state = {"input_data": {"field": "value"}}
    result = your_agent(state)
    assert "agent1_output" in result
```

## 10. Troubleshooting

**Issue: Graph not executing in parallel**
- Ensure nodes don't have sequential dependencies
- Check edges connect from START, not from each other

**Issue: State conflicts**
- Use `Annotated[List, operator.add]` for accumulating lists
- Avoid overwriting shared state fields

**Issue: Tool calls not working**
- Verify tools are bound to LLM: `llm.bind_tools(tools)`
- Check tool has proper `@tool` decorator
- Ensure tool returns string

**Issue: Import errors**
- Run: `pip install -r requirements.txt`
- Check Python version >= 3.11

## 11. Next Steps

1. Copy this guide and relevant files to your project
2. Customize the components for your use case
3. Test locally with `uvicorn`
4. Set up environment variables
5. Deploy to your chosen platform
6. Monitor with LangSmith (optional)

## Resources

- [LangGraph Documentation](https://langchain-ai.github.io/langgraph/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [LangSmith Documentation](https://docs.smith.langchain.com/)
- [Original Project](https://github.com/your-repo/ai-trip-planner)

---

**Summary:** This pattern uses LangGraph as a library within FastAPI, not LangGraph Cloud. It's self-hosted, stateless, and deploys like any standard Python web service. Perfect for projects needing multi-agent orchestration without platform lock-in.

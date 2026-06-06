# Quick Start: Copy LangGraph Deployment to New Project

Use this checklist to quickly replicate the LangGraph deployment pattern to your own project.

## Phase 1: Setup (5 minutes)

### 1. Create Project Structure
```bash
mkdir my-langgraph-project
cd my-langgraph-project
mkdir backend
```

### 2. Copy Core Files

Copy these files from this project to yours:

- [ ] `TEMPLATE_MINIMAL.py` → `backend/main.py` (starting template)
- [ ] `backend/requirements.txt` → `backend/requirements.txt`
- [ ] `backend/Dockerfile` → `backend/Dockerfile`
- [ ] `docker-compose.yml` → `docker-compose.yml`
- [ ] `backend/env_example.txt` → `backend/.env` (rename and fill in)

**OR** start from the minimal template:

```bash
# Just copy the template
cp TEMPLATE_MINIMAL.py your-project/backend/main.py
```

### 3. Create Requirements File
```bash
cat > backend/requirements.txt << EOF
fastapi>=0.104.1
uvicorn[standard]>=0.24.0
pydantic>=2.5.0
langgraph>=0.2.55
langchain>=0.3.7
langchain-openai>=0.2.10
langchain-community>=0.3.5
python-dotenv>=1.0.0
EOF
```

### 4. Create Environment File
```bash
cat > backend/.env << EOF
OPENAI_API_KEY=your_key_here
# OR
OPENROUTER_API_KEY=your_key_here
OPENROUTER_MODEL=openai/gpt-4o-mini
EOF
```

## Phase 2: Customize (30-60 minutes)

### 5. Define Your State Schema

In `backend/main.py`, replace `MyState`:

```python
class YourState(TypedDict):
    messages: Annotated[List[BaseMessage], operator.add]
    # Your fields:
    user_input: Dict[str, Any]
    analysis_result: Optional[str]
    final_output: Optional[str]
```

- [ ] Define state fields for your use case
- [ ] Keep `messages` field for LangChain compatibility

### 6. Define API Models

Replace `MyRequest` and `MyResponse`:

```python
class YourRequest(BaseModel):
    # Your input fields
    field1: str
    field2: Optional[str] = None

class YourResponse(BaseModel):
    # Your output fields
    result: str
    confidence: float
```

- [ ] Define request model with input fields
- [ ] Define response model with output fields

### 7. Create Your Tools

Replace example tools with real ones:

```python
@tool
def your_actual_tool(param: str) -> str:
    """Your tool description"""
    # Your logic here
    result = process_something(param)
    return result
```

- [ ] Define tools your agents will use
- [ ] Use `@tool` decorator
- [ ] Return strings from tools
- [ ] Add descriptive docstrings

### 8. Implement Your Agents

Replace `agent1`, `agent2`, `synthesizer`:

```python
def your_agent(state: YourState) -> YourState:
    """Your agent logic"""
    # 1. Extract data from state
    data = state["user_input"]

    # 2. Create prompt
    prompt = f"You are... Process: {data}"

    # 3. Bind tools and invoke LLM
    tools = [your_tool]
    agent = llm.bind_tools(tools)
    res = agent.invoke([SystemMessage(content=prompt)])

    # 4. Handle tool calls
    if getattr(res, "tool_calls", None):
        # Execute tools and synthesize
        pass

    # 5. Return updated state
    return {"analysis_result": res.content}
```

- [ ] Implement agent logic
- [ ] Bind appropriate tools
- [ ] Handle tool execution
- [ ] Update state with outputs

### 9. Design Your Graph Flow

Choose your flow pattern:

**Option A: Parallel Execution** (like this project)
```python
g.add_edge(START, "agent1")
g.add_edge(START, "agent2")
g.add_edge("agent1", "synthesizer")
g.add_edge("agent2", "synthesizer")
```

**Option B: Sequential Flow**
```python
g.add_edge(START, "agent1")
g.add_edge("agent1", "agent2")
g.add_edge("agent2", END)
```

**Option C: Conditional Flow**
```python
def router(state):
    return "path_a" if condition else "path_b"

g.add_conditional_edges("decision", router, {...})
```

- [ ] Choose flow pattern
- [ ] Update `build_graph()` function
- [ ] Test graph structure

### 10. Update API Endpoint

Customize the endpoint:

```python
@app.post("/your-endpoint", response_model=YourResponse)
def your_endpoint(req: YourRequest):
    graph = build_graph()
    state = {"user_input": req.model_dump()}
    result = graph.invoke(state)
    return YourResponse(result=result["final_output"])
```

- [ ] Rename endpoint
- [ ] Update request/response models
- [ ] Map state to response

## Phase 3: Test Locally (10 minutes)

### 11. Install Dependencies

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

- [ ] Create virtual environment
- [ ] Install dependencies
- [ ] Verify no errors

### 12. Run Server

```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

- [ ] Server starts without errors
- [ ] Visit http://localhost:8000/health
- [ ] Check logs for warnings

### 13. Test Endpoint

```bash
# Test health endpoint
curl http://localhost:8000/health

# Test main endpoint
curl -X POST http://localhost:8000/your-endpoint \
  -H "Content-Type: application/json" \
  -d '{"field1": "test value"}'
```

- [ ] Health check returns 200
- [ ] Main endpoint processes request
- [ ] Response matches expected format
- [ ] Check logs for agent execution

## Phase 4: Deploy (15-30 minutes)

### Option A: Deploy to Render.com

1. Create `render.yaml`:
```yaml
services:
  - type: web
    name: my-service
    env: python
    rootDir: backend
    buildCommand: |
      python -m venv .venv
      . .venv/bin/activate
      pip install -r requirements.txt
    startCommand: .venv/bin/uvicorn main:app --host 0.0.0.0 --port $PORT
    envVars:
      - key: OPENAI_API_KEY
        sync: false
```

- [ ] Create render.yaml
- [ ] Push to GitHub
- [ ] Connect to Render
- [ ] Add environment variables
- [ ] Deploy

### Option B: Deploy with Docker

```bash
docker-compose up --build
```

- [ ] Build succeeds
- [ ] Container runs
- [ ] Test endpoint on http://localhost:8000

### Option C: Deploy to Other Platforms

**Railway:**
- [ ] Install Railway CLI
- [ ] `railway init`
- [ ] `railway up`
- [ ] Add environment variables

**Fly.io:**
- [ ] Install Fly CLI
- [ ] `fly launch`
- [ ] `fly deploy`

## Phase 5: Optional Enhancements

### Add Observability (LangSmith)

Reference `backend/main.py` (`init_langsmith_tracing`) and `docs/LANGSMITH_TRACING_GUIDE.md`:

- [ ] Sign up at https://smith.langchain.com
- [ ] Create LANGSMITH_API_KEY
- [ ] Set LANGSMITH_PROJECT (e.g. college-advisor) in backend/.env
- [ ] Add `langsmith` to requirements.txt
- [ ] Run `test scripts/test_langsmith_tracing.py` and confirm traces in Smith UI

### Add Advanced Features

- [ ] Add request validation
- [ ] Add rate limiting
- [ ] Add authentication
- [ ] Add caching
- [ ] Add async endpoints
- [ ] Add streaming responses
- [ ] Add batch processing

## Validation Checklist

Before considering deployment complete:

- [ ] All agents execute successfully
- [ ] Tools are called correctly
- [ ] State flows properly through graph
- [ ] API returns expected responses
- [ ] Error handling works
- [ ] Environment variables are secure
- [ ] Deployment is accessible
- [ ] Health check passes
- [ ] Logs show no errors
- [ ] Performance is acceptable

## Common Issues & Solutions

**Issue: LLM not responding**
- [ ] Check API key is set correctly
- [ ] Verify key has credits/quota
- [ ] Check network connectivity

**Issue: Tools not being called**
- [ ] Verify `@tool` decorator is used
- [ ] Check tools are bound: `llm.bind_tools(tools)`
- [ ] Ensure tool descriptions are clear

**Issue: Graph not executing**
- [ ] Check all edges are defined
- [ ] Verify START and END are connected
- [ ] Look for orphaned nodes

**Issue: State not updating**
- [ ] Return dict from agent functions
- [ ] Use `Annotated[List, operator.add]` for lists
- [ ] Check field names match state schema

**Issue: Deployment fails**
- [ ] Check Python version (>=3.11)
- [ ] Verify all dependencies in requirements.txt
- [ ] Check environment variables are set
- [ ] Review deployment logs

## Next Steps

Once deployed:

1. **Monitor**: Check logs for errors and performance
2. **Iterate**: Refine agents based on results
3. **Scale**: Add more agents or tools as needed
4. **Optimize**: Profile and optimize slow agents
5. **Document**: Add API documentation

## Resources

- Full guide: `LANGGRAPH_REPLICATION_GUIDE.md`
- Minimal template: `TEMPLATE_MINIMAL.py`
- Original project: This repository
- LangGraph docs: https://langchain-ai.github.io/langgraph/

---

**Estimated Total Time**: 1-2 hours for basic replication

**Difficulty**: Intermediate (requires Python and API knowledge)

**Support**: Review the full `LANGGRAPH_REPLICATION_GUIDE.md` for detailed explanations

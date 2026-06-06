# Arize AX Implementation Guide for AI College Advisor

## Overview
This guide provides code examples and step-by-step instructions for enhancing Arize AX observability in the AI College Advisor application.

## Current State

### What's Already Implemented
```python
# main.py lines 15-62: Conditional Arize imports
from arize.otel import register
from openinference.instrumentation.langchain import LangChainInstrumentor
from openinference.instrumentation.litellm import LiteLLMInstrumentor
from openinference.instrumentation import using_prompt_template, using_attributes, using_metadata

# main.py lines 120-150: Arize registration
def setup_arize_tracing():
    """Set up Arize tracing if credentials are available"""
    tracer_provider = register(
        space_id=os.getenv("ARIZE_SPACE_ID"),
        api_key=os.getenv("ARIZE_API_KEY"),
        project_name="college-planner"
    )
    return tracer_provider

_TRACER_PROVIDER = setup_arize_tracing()
```

### Active Instrumentors
- LangChainInstrumentor: Auto-traces all LangChain calls
- LiteLLMInstrumentor: Auto-traces multi-provider LLM calls
- OpenTelemetry SDK: Underlying tracing infrastructure

---

## Enhancement 1: Add Workflow-Level Tracing

### Modify: `/backend/workflows/simple_workflow.py`

```python
from opentelemetry import trace as trace_api
from openinference.instrumentation import using_attributes, using_metadata
import json

# Get the global tracer
tracer = trace_api.get_tracer(__name__)

def create_simple_roadmap(profile: Dict[str, Any]) -> Dict[str, Any]:
    """Create a roadmap using a simple sequential approach without LangGraph"""
    
    # Create workflow span
    with tracer.start_as_current_span("workflow_create_roadmap") as span:
        # Add profile attributes
        span.set_attribute("workflow.profile.grade_level", profile.get("grade_level", 0))
        span.set_attribute("workflow.profile.intended_major", profile.get("intended_major", ""))
        span.set_attribute("workflow.profile.academic_interests_count", 
                          len(profile.get("academic_interests", [])))
        span.set_attribute("workflow.profile.extracurricular_interests_count",
                          len(profile.get("extracurricular_interests", [])))
        
        try:
            # Initialize agents
            course_agent = CoursePlanningAgent()
            activity_agent = ActivityPlanningAgent()
            testing_agent = TestingScheduleAgent()
            milestone_agent = MilestonePlanningAgent()
            validation_agent = ValidationAgent()
            
            # Step 1: Course Planning
            with tracer.start_as_current_span("step_course_planning") as step_span:
                print("Step 1: Course Planning")
                course_result = course_agent.generate(profile)
                
                if course_result is None or "error" in course_result:
                    step_span.set_attribute("step.status", "failed")
                    step_span.set_attribute("step.error", 
                                          str(course_result.get('error', 'No result')))
                    return {"error": f"Course planning failed"}
                
                step_span.set_attribute("step.status", "success")
                step_span.set_attribute("step.years_generated", len(course_result.get("years", [])))
            
            years = course_result.get("years", [])
            
            # Step 2: Activity Planning
            with tracer.start_as_current_span("step_activity_planning") as step_span:
                print("Step 2: Activity Planning")
                activity_result = activity_agent.generate(profile, years)
                
                if activity_result is None or "error" in activity_result:
                    step_span.set_attribute("step.status", "fallback")
                else:
                    step_span.set_attribute("step.status", "success")
                    # Merge activities...
                    for year_idx, year_data in enumerate(activity_result.get("years", [])):
                        if year_idx < len(years):
                            for semester_idx, semester_data in enumerate(year_data.get("semesters", [])):
                                if semester_idx < len(years[year_idx].get("semesters", [])):
                                    years[year_idx]["semesters"][semester_idx]["extracurriculars"] = \
                                        semester_data.get("activities", [])
            
            # Step 3: Testing Planning
            with tracer.start_as_current_span("step_testing_planning") as step_span:
                print("Step 3: Testing Planning")
                testing_result = testing_agent.generate(profile, years)
                
                if testing_result is None or "error" in testing_result:
                    step_span.set_attribute("step.status", "fallback")
                else:
                    step_span.set_attribute("step.status", "success")
                    for year_idx, year_data in enumerate(testing_result.get("years", [])):
                        if year_idx < len(years):
                            for semester_idx, semester_data in enumerate(year_data.get("semesters", [])):
                                if semester_idx < len(years[year_idx].get("semesters", [])):
                                    years[year_idx]["semesters"][semester_idx]["testing"] = \
                                        semester_data.get("testing", [])
            
            # Step 4: Milestone Planning
            with tracer.start_as_current_span("step_milestone_planning") as step_span:
                print("Step 4: Milestone Planning")
                milestone_result = milestone_agent.generate(profile, years)
                
                if milestone_result is None or "error" in milestone_result:
                    step_span.set_attribute("step.status", "fallback")
                else:
                    step_span.set_attribute("step.status", "success")
                    for year_idx, year_data in enumerate(milestone_result.get("years", [])):
                        if year_idx < len(years):
                            years[year_idx]["key_milestones"] = year_data.get("key_milestones", [])
            
            # Step 5: Validation
            with tracer.start_as_current_span("step_validation") as step_span:
                print("Step 5: Validation")
                validation_result = validation_agent.validate(years)
                
                step_span.set_attribute("step.status", "success")
                step_span.set_attribute("step.is_valid", validation_result.get("is_valid", True))
                step_span.set_attribute("step.errors_count", len(validation_result.get("errors", [])))
                step_span.set_attribute("step.warnings_count", len(validation_result.get("warnings", [])))
            
            # Success
            span.set_attribute("workflow.status", "completed")
            span.set_attribute("workflow.total_years", len(years))
            
            return {
                "years": validation_result.get("years", years),
                "errors": validation_result.get("errors", []),
                "warnings": validation_result.get("warnings", []),
                "is_valid": validation_result.get("is_valid", True)
            }
            
        except Exception as e:
            span.set_attribute("workflow.status", "error")
            span.set_attribute("workflow.error", str(e))
            print(f"Simple workflow error: {e}")
            return {"error": str(e)}
```

---

## Enhancement 2: Add Agent-Level Tracing

### Modify: `/backend/agents/base_agent.py`

```python
from abc import ABC, abstractmethod
from typing import Dict, Any, List
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from opentelemetry import trace as trace_api
from opentelemetry.trace import Status, StatusCode
import json
import os

# Get tracer for this module
tracer = trace_api.get_tracer(__name__)

class BaseAgent(ABC):
    def __init__(self, model_name: str = "gpt-4"):
        self.llm = ChatOpenAI(
            model=model_name,
            temperature=0.7,
            max_tokens=2000,
            api_key=os.getenv("OPENAI_API_KEY")
        )
        self.agent_name = self.__class__.__name__  # e.g., "CoursePlanningAgent"
    
    @abstractmethod
    def generate(self, profile: Dict[str, Any]) -> Dict[str, Any]:
        pass
    
    def _call_llm(self, system_prompt: str, user_prompt: str) -> Dict[str, Any]:
        """Call the LLM with system and user prompts"""
        
        # Create a span for this LLM call
        with tracer.start_as_current_span(f"agent_call_{self.agent_name}") as span:
            try:
                # Add span attributes
                span.set_attribute("agent.name", self.agent_name)
                span.set_attribute("agent.model", "gpt-4")
                span.set_attribute("agent.temperature", 0.7)
                span.set_attribute("agent.max_tokens", 2000)
                span.set_attribute("llm.system_prompt_length", len(system_prompt))
                span.set_attribute("llm.user_prompt_length", len(user_prompt))
                
                messages = [
                    SystemMessage(content=system_prompt),
                    HumanMessage(content=user_prompt)
                ]
                
                # LLM call (auto-instrumented by LiteLLMInstrumentor + LangChainInstrumentor)
                response = self.llm.invoke(messages)
                
                span.set_attribute("llm.response_length", len(response.content))
                
                # Try to parse JSON
                try:
                    result = json.loads(response.content)
                    span.set_attribute("agent.parsing_status", "success")
                    span.set_attribute("agent.output_type", type(result).__name__)
                    return result
                    
                except json.JSONDecodeError as e:
                    span.set_attribute("agent.parsing_status", "json_error")
                    span.set_attribute("agent.json_error", str(e))
                    print(f"JSON decode error: {e}")
                    
                    # Try to extract and fix JSON
                    import re
                    json_match = re.search(r'\{.*\}', response.content, re.DOTALL)
                    if json_match:
                        json_str = json_match.group()
                        try:
                            return json.loads(json_str)
                        except json.JSONDecodeError:
                            # Try to fix common JSON issues
                            try:
                                fixed_json = re.sub(r',\s*}', '}', json_str)
                                fixed_json = re.sub(r',\s*]', ']', fixed_json)
                                result = json.loads(fixed_json)
                                span.set_attribute("agent.parsing_status", "fixed_json")
                                return result
                            except json.JSONDecodeError:
                                pass
                    
                    # If all else fails
                    span.set_attribute("agent.parsing_status", "failure")
                    return {
                        "error": "Failed to parse LLM response",
                        "raw_response": response.content[:500]
                    }
                    
            except Exception as e:
                span.set_attribute("agent.status", "error")
                span.set_attribute("agent.error_type", type(e).__name__)
                span.set_attribute("agent.error_message", str(e))
                span.set_status(Status(StatusCode.ERROR, str(e)))
                
                print(f"LLM call error: {e}")
                return {"error": str(e)}
```

---

## Enhancement 3: Add API Endpoint Tracing

### Modify: `/backend/main.py`

```python
from opentelemetry import trace as trace_api
import uuid

tracer = trace_api.get_tracer(__name__)

@app.post("/api/generate-roadmap", response_model=RoadmapResponse)
def generate_roadmap(profile: StudentProfile):
    """Generate a personalized 4-year college roadmap using agent workflow"""
    
    # Create trace context for entire operation
    request_id = str(uuid.uuid4())
    
    with tracer.start_as_current_span("api_generate_roadmap") as span:
        try:
            # Add request attributes
            span.set_attribute("request.id", request_id)
            span.set_attribute("student.grade_level", profile.grade_level)
            span.set_attribute("student.intended_major", profile.intended_major)
            span.set_attribute("student.academic_interests_count", 
                             len(profile.academic_interests))
            span.set_attribute("student.extracurricular_interests_count",
                             len(profile.extracurricular_interests))
            
            # Generate unique roadmap ID
            roadmap_id = str(uuid.uuid4())
            span.set_attribute("roadmap.id", roadmap_id)
            
            # Initialize and run workflow
            with tracer.start_as_current_span("workflow_execution") as workflow_span:
                from workflows.simple_workflow import create_simple_roadmap
                result = create_simple_roadmap(profile.dict())
                
                if "error" in result:
                    workflow_span.set_attribute("workflow.status", "failed")
                    raise Exception(result["error"])
                
                workflow_span.set_attribute("workflow.status", "success")
                workflow_span.set_attribute("workflow.years_generated", 
                                          len(result.get("years", [])))
            
            # Convert results to response format
            with tracer.start_as_current_span("response_formatting") as fmt_span:
                years = []
                for year_data in result["years"]:
                    year_plan = YearPlan(
                        grade=year_data["grade"],
                        semesters=[
                            SemesterPlan(
                                semester=sem["semester"],
                                courses=[
                                    Course(
                                        name=course["name"],
                                        level=course["level"],
                                        description=course.get("description"),
                                        prerequisites=course.get("prerequisites", [])
                                    ) for course in sem.get("courses", [])
                                ],
                                extracurriculars=[
                                    Activity(
                                        name=activity["name"],
                                        category=activity["category"],
                                        description=activity.get("description"),
                                        time_commitment=activity.get("time_commitment")
                                    ) for activity in sem.get("extracurriculars", [])
                                ],
                                testing=[
                                    TestEvent(
                                        test_name=test["test_name"],
                                        recommended_date=test["recommended_date"],
                                        description=test.get("description")
                                    ) for test in sem.get("testing", [])
                                ],
                                summer_plans=sem.get("summer_plans")
                            ) for sem in year_data.get("semesters", [])
                        ],
                        key_milestones=year_data.get("key_milestones", [])
                    )
                    years.append(year_plan)
                
                fmt_span.set_attribute("response.years_processed", len(years))
            
            # Create response
            response = RoadmapResponse(
                roadmap_id=roadmap_id,
                student_profile=profile,
                generated_at=datetime.now().isoformat(),
                years=years,
                success=True
            )
            
            # Store in memory
            roadmaps_storage[roadmap_id] = response
            
            # Log any errors or warnings
            if result.get("errors"):
                span.set_attribute("roadmap.errors", json.dumps(result['errors'][:3]))
            if result.get("warnings"):
                span.set_attribute("roadmap.warnings", json.dumps(result['warnings'][:3]))
            
            span.set_attribute("api.status", "success")
            return response
            
        except Exception as e:
            span.set_attribute("api.status", "error")
            span.set_attribute("api.error", str(e))
            
            print(f"Roadmap generation error: {e}")
            # Fallback logic...
            raise HTTPException(status_code=500, detail=f"Roadmap generation failed: {str(e)}")
```

---

## Enhancement 4: Add Custom Attributes Middleware

### Create: `/backend/middleware/tracing_middleware.py`

```python
from starlette.middleware.base import BaseHTTPMiddleware
from opentelemetry import trace as trace_api
from datetime import datetime
import time
import uuid

tracer = trace_api.get_tracer(__name__)

class TracingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        # Create unique request ID
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        
        with tracer.start_as_current_span("http_request") as span:
            start_time = time.time()
            
            # Add request attributes
            span.set_attribute("http.method", request.method)
            span.set_attribute("http.url", str(request.url))
            span.set_attribute("http.path", request.url.path)
            span.set_attribute("request.id", request_id)
            
            try:
                response = await call_next(request)
                
                # Add response attributes
                duration = time.time() - start_time
                span.set_attribute("http.status_code", response.status_code)
                span.set_attribute("http.duration_ms", duration * 1000)
                
                # Add response headers
                response.headers["X-Request-ID"] = request_id
                
                return response
                
            except Exception as e:
                span.set_attribute("http.error", str(e))
                raise
```

### Modify `main.py` to add middleware:

```python
from middleware.tracing_middleware import TracingMiddleware

# Add after CORS middleware setup
app.add_middleware(TracingMiddleware)
```

---

## Enhancement 5: Environment Configuration

### Update: `/backend/env_example.txt`

```bash
# ... existing variables ...

# Arize AX Observability Configuration
ARIZE_SPACE_ID=your_arize_space_id_here
ARIZE_API_KEY=your_arize_api_key_here
ARIZE_PROJECT_NAME=college-planner
ARIZE_ENVIRONMENT=production

# Optional: Tracing Configuration
OTEL_EXPORTER_OTLP_HEADERS=authorization=Bearer ${ARIZE_API_KEY}
OTEL_TRACES_EXPORTER=otlp
OTEL_EXPORTER_OTLP_PROTOCOL=grpc
```

---

## Testing the Enhanced Observability

### Create: `/test scripts/test_observability.py`

```python
#!/usr/bin/env python3
"""Test script to verify enhanced Arize observability"""

import requests
import json
import os
from datetime import datetime

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")

def test_roadmap_generation():
    """Test roadmap generation and verify tracing"""
    
    print("Testing Roadmap Generation with Arize Observability")
    print("=" * 60)
    
    # Test payload
    profile = {
        "grade_level": 10,
        "intended_major": "Computer Science",
        "academic_interests": ["Mathematics", "Physics", "Programming"],
        "extracurricular_interests": ["STEM", "Robotics", "Hackathons"],
        "optional_data": {
            "current_gpa": 3.9,
            "target_college_tier": "Top 10"
        }
    }
    
    try:
        print(f"\nSending request to {API_BASE_URL}/api/generate-roadmap")
        print(f"Profile: Grade {profile['grade_level']}, Major: {profile['intended_major']}")
        
        response = requests.post(
            f"{API_BASE_URL}/api/generate-roadmap",
            json=profile,
            headers={"X-Request-ID": "test-observability-001"},
            timeout=60
        )
        
        if response.status_code == 200:
            data = response.json()
            
            print("\nResponse received successfully!")
            print(f"Roadmap ID: {data['roadmap_id']}")
            print(f"Generated at: {data['generated_at']}")
            print(f"Years generated: {len(data['years'])}")
            print(f"Success: {data['success']}")
            
            # Verify roadmap structure
            for year_idx, year in enumerate(data['years']):
                print(f"\n  Grade {year['grade']}:")
                for semester in year['semesters']:
                    print(f"    {semester['semester']}: {len(semester['courses'])} courses, "
                          f"{len(semester['extracurriculars'])} activities, "
                          f"{len(semester['testing'])} tests")
            
            print("\nTraces should now be visible in Arize:")
            print("1. Navigate to https://app.arize.com")
            print("2. Go to your space")
            print("3. Look for project: 'college-planner'")
            print("4. Filter by request ID: 'test-observability-001'")
            print("5. Verify spans:")
            print("   - http_request")
            print("   - api_generate_roadmap")
            print("   - workflow_execution")
            print("   - step_course_planning, step_activity_planning, etc.")
            print("   - agent_call_* (LLM calls)")
            
            return True
        else:
            print(f"\nError: HTTP {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"\nError: {str(e)}")
        return False

def main():
    print(f"API Base URL: {API_BASE_URL}")
    print(f"Time: {datetime.now().isoformat()}\n")
    
    success = test_roadmap_generation()
    
    if success:
        print("\n✅ Observability test completed successfully!")
    else:
        print("\n❌ Observability test failed!")

if __name__ == "__main__":
    main()
```

---

## Deployment Checklist

- [ ] Set `ARIZE_SPACE_ID` and `ARIZE_API_KEY` in `.env`
- [ ] Run `pip install -r requirements.txt` (dependencies already included)
- [ ] Apply enhancements from sections 1-4 above
- [ ] Run local test: `python "test scripts/test_observability.py"`
- [ ] Verify traces appear in Arize dashboard
- [ ] Deploy to production
- [ ] Monitor Arize dashboard for traces

---

## Key Metrics to Track in Arize

### Workflow Metrics
- Total workflow duration
- Success/failure rate
- Errors and fallbacks

### Per-Agent Metrics
- Course planning agent duration
- Activity planning agent duration
- Testing schedule agent duration
- Milestone planning agent duration
- Validation agent duration

### Quality Metrics
- JSON parsing errors
- LLM timeout events
- Fallback activation rate
- Validation warnings/errors

### Performance Metrics
- API endpoint latency (p50, p95, p99)
- LLM token usage per agent
- Response size

---

## Arize Dashboard Setup

### Create Views for:
1. **Workflow Health** - Success rate, errors over time
2. **Agent Performance** - Duration per agent, latency trends
3. **Error Tracking** - Failed requests, parsing errors
4. **Quality Metrics** - Validation warnings/errors
5. **User Profiles** - Grade levels, majors with most requests

---

## Next Steps

1. Implement enhancements from this guide
2. Test locally with test_observability.py
3. Set up Arize alerts for:
   - High error rates (>5%)
   - Slow workflows (>30s)
   - Fallback activation (>10%)
4. Create Arize dashboards for monitoring
5. Set up evaluation datasets for roadmap quality

---

## Resources

- Arize Documentation: https://docs.arize.com
- OpenInference Standards: https://github.com/Arize-ai/openinference
- OpenTelemetry Python: https://opentelemetry.io/docs/instrumentation/python/
- LangChain Tracing: https://python.langchain.com/docs/modules/callbacks/

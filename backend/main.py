"""
Minimal LangGraph + FastAPI Template
Copy this file to start your own multi-agent LangGraph project
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import os
from dotenv import load_dotenv
import json
import re

load_dotenv()

# Import prompts
from prompts.course_prompts import COURSE_SYSTEM_PROMPT
from prompts.activity_prompts import ACTIVITY_SYSTEM_PROMPT
from prompts.milestone_prompts import MILESTONE_SYSTEM_PROMPT

from evaluation.validators import validate_roadmap, major_divergence_score
from evaluation.langsmith_dataset import log_roadmap_to_dataset, PROMPT_VERSION
from evaluation.feasibility import score_catalog_feasibility
from evaluation.school_models import FeasibilityRequest, SchoolCatalog
from evaluation.rubric import weighted_overall_score, validate_rubric_scores, RUBRIC_CRITERIA

# ============================================================================
# LANGSMITH TRACING SETUP (must run before LangChain/LangGraph imports)
# ============================================================================

_LANGSMITH_TRACING_ENABLED = False


def init_langsmith_tracing() -> bool:
    """Enable LangSmith tracing via environment variables."""
    global _LANGSMITH_TRACING_ENABLED

    api_key = os.getenv("LANGSMITH_API_KEY")
    if not api_key:
        print("⚠️ LANGSMITH_API_KEY not found in .env - tracing disabled")
        return False

    project = os.getenv("LANGSMITH_PROJECT", "college-advisor")
    os.environ["LANGSMITH_TRACING"] = "true"
    os.environ["LANGSMITH_API_KEY"] = api_key
    os.environ["LANGSMITH_PROJECT"] = project

    endpoint = os.getenv("LANGSMITH_ENDPOINT")
    if endpoint:
        os.environ["LANGSMITH_ENDPOINT"] = endpoint

    _LANGSMITH_TRACING_ENABLED = True
    print("✅ LangSmith tracing initialized successfully")
    print(f"📊 Project: {project}")
    print("🌐 View traces at: https://smith.langchain.com/")
    return True


init_langsmith_tracing()

# LangGraph + LangChain imports
from langgraph.graph import StateGraph, END, START
from langgraph.prebuilt import ToolNode
from typing_extensions import TypedDict, Annotated
import operator
from langchain_core.messages import BaseMessage, SystemMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI


# ============================================================================
# 1. CONFIGURATION
# ============================================================================

def init_llm():
    """Initialize LLM - customize with your provider"""
    if os.getenv("OPENAI_API_KEY"):
        return ChatOpenAI(model="gpt-4o-mini", temperature=0.7, max_tokens=4000)
    elif os.getenv("OPENROUTER_API_KEY"):
        return ChatOpenAI(
            api_key=os.getenv("OPENROUTER_API_KEY"),
            base_url="https://openrouter.ai/api/v1",
            model=os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini"),
            temperature=0.7,
            max_tokens=4000
        )
    else:
        raise ValueError("Set OPENAI_API_KEY or OPENROUTER_API_KEY in .env")


llm = init_llm()


# ============================================================================
# 2. PYDANTIC MODELS (API Request/Response)
# ============================================================================

# TEMPLATE MODELS (commented out)
# class MyRequest(BaseModel):
#     """Customize with your input fields"""
#     query: str
#     context: Optional[str] = None
#
# class MyResponse(BaseModel):
#     """Customize with your output fields"""
#     result: str
#     metadata: Dict[str, Any] = {}

class StudentProfile(BaseModel):
    """Student profile input"""
    grade_level: int
    intended_major: str
    academic_interests: List[str]
    extracurricular_interests: List[str]
    optional_data: Optional[Dict[str, Any]] = None


class CollegePlanResponse(BaseModel):
    """Comprehensive 4-year college plan output"""
    plan: Dict[str, Any]
    metadata: Dict[str, Any] = {}


class EvaluateRoadmapRequest(BaseModel):
    years: List[Dict[str, Any]]
    intended_major: Optional[str] = None
    start_grade: int = 9


class MajorDivergenceRequest(BaseModel):
    roadmap_a: Dict[str, Any]
    roadmap_b: Dict[str, Any]


class RubricScoreSubmit(BaseModel):
    roadmap_id: str
    reviewer_id: str
    scores: Dict[str, float]
    notes: Optional[str] = None


# ============================================================================
# 3. STATE DEFINITION
# ============================================================================

# TEMPLATE STATE (commented out)
# class MyState(TypedDict):
#     """Define your graph state schema"""
#     messages: Annotated[List[BaseMessage], operator.add]
#     input_data: Dict[str, Any]
#     agent1_output: Optional[str]
#     agent2_output: Optional[str]
#     final_output: Optional[str]

class CollegeAdvisorState(TypedDict):
    """State schema for the college advisor multi-agent graph"""
    messages: Annotated[List[BaseMessage], operator.add]
    profile: Dict[str, Any]
    course_output: Optional[Dict[str, Any]]
    activity_output: Optional[Dict[str, Any]]
    milestone_output: Optional[Dict[str, Any]]
    final_plan: Optional[Dict[str, Any]]


# ============================================================================
# 4. TOOLS
# ============================================================================

# TEMPLATE TOOLS (commented out)
# @tool
# def example_tool(query: str) -> str:
#     """Example tool - replace with your actual tools"""
#     return f"Tool result for: {query}"
#
# @tool
# def another_tool(data: str) -> str:
#     """Another example tool"""
#     return f"Processed: {data}"

@tool
def validate_course_prerequisites(courses: str) -> str:
    """Validate course prerequisites are properly sequenced"""
    return f"Validated prerequisites for courses"


@tool
def calculate_time_commitment(activities: str) -> str:
    """Calculate total time commitment for activities"""
    return f"Total time commitment calculated"


# ============================================================================
# 4b. GRADE RANGE HELPERS
# ============================================================================

def subsequent_grades(start_grade: int) -> List[int]:
    """Return grades from start_grade through 12 (inclusive)."""
    grade = max(9, min(12, int(start_grade)))
    return list(range(grade, 13))


def grade_range_prompt(start_grade: int) -> str:
    """Instruction block for agents: only plan from current grade onward."""
    grades = subsequent_grades(start_grade)
    grade_list = ", ".join(str(g) for g in grades)
    return f"""
    ⚠️ GRADE RANGE (REQUIRED): The student is currently in grade {start_grade}.
    ONLY include grades {grade_list} in the "years" array.
    Do NOT include any grade below {start_grade}.
    Each year object must use "grade": 9, 10, 11, or 12 matching only the grades listed above.
    """


def filter_years_from_grade(years: List[Dict[str, Any]], start_grade: int) -> List[Dict[str, Any]]:
    """Keep only year entries at or after the student's current grade."""
    return sorted(
        [y for y in years if y.get("grade", 0) >= start_grade],
        key=lambda y: y.get("grade", 0),
    )


# ============================================================================
# 5. AGENTS
# ============================================================================

# TEMPLATE AGENTS (commented out)
# def agent1(state: MyState) -> MyState:
#     """First agent - customize with your logic"""
#     data = state["input_data"]
#     query = data.get("query", "")
#
#     # Create prompt
#     prompt = f"You are Agent 1. Process this query: {query}"
#     messages = [SystemMessage(content=prompt)]
#
#     # Bind tools to LLM
#     tools = [example_tool]
#     agent = llm.bind_tools(tools)
#
#     # Invoke LLM
#     res = agent.invoke(messages)
#
#     # Handle tool calls if any
#     if getattr(res, "tool_calls", None):
#         tool_node = ToolNode(tools)
#         tool_results = tool_node.invoke({"messages": [res]})
#
#         # Ask LLM to synthesize tool results
#         messages.append(res)
#         messages.extend(tool_results["messages"])
#         messages.append(SystemMessage(content="Summarize the tool results."))
#
#         final_res = llm.invoke(messages)
#         output = final_res.content
#     else:
#         output = res.content
#
#     return {
#         "messages": [SystemMessage(content=output)],
#         "agent1_output": output
#     }
#
#
# def agent2(state: MyState) -> MyState:
#     """Second agent - runs in parallel with agent1"""
#     data = state["input_data"]
#     query = data.get("query", "")
#
#     prompt = f"You are Agent 2. Analyze this from a different angle: {query}"
#     messages = [SystemMessage(content=prompt)]
#
#     tools = [another_tool]
#     agent = llm.bind_tools(tools)
#     res = agent.invoke(messages)
#
#     if getattr(res, "tool_calls", None):
#         tool_node = ToolNode(tools)
#         tool_results = tool_node.invoke({"messages": [res]})
#
#         messages.append(res)
#         messages.extend(tool_results["messages"])
#         messages.append(SystemMessage(content="Provide your analysis."))
#
#         final_res = llm.invoke(messages)
#         output = final_res.content
#     else:
#         output = res.content
#
#     return {
#         "messages": [SystemMessage(content=output)],
#         "agent2_output": output
#     }
#
#
# def synthesizer(state: MyState) -> MyState:
#     """Final agent - synthesizes outputs from agent1 and agent2"""
#     agent1_out = state.get("agent1_output", "")
#     agent2_out = state.get("agent2_output", "")
#
#     prompt = f"""You are a synthesizer. Combine these outputs into a final result:
#
# Agent 1 Output:
# {agent1_out}
#
# Agent 2 Output:
# {agent2_out}
#
# Create a comprehensive final response."""
#
#     res = llm.invoke([SystemMessage(content=prompt)])
#
#     return {
#         "messages": [SystemMessage(content=res.content)],
#         "final_output": res.content
#     }


# COLLEGE ADVISOR AGENTS

def course_planning_agent(state: CollegeAdvisorState) -> CollegeAdvisorState:
    """Generate comprehensive 4-year course plan"""
    profile = state["profile"]

    # Build user prompt
    optional_data = profile.get('optional_data') or {}
    current_gpa = optional_data.get('current_gpa', 'Not specified')
    target_tier = optional_data.get('target_college_tier', 'Not specified')

    start_grade = profile['grade_level']
    user_prompt = f"""
    Student Profile:
    - Grade Level: {start_grade}
    - Intended Major: {profile['intended_major']} ⚠️ THIS IS CRITICAL - CUSTOMIZE EVERYTHING FOR THIS MAJOR
    - Academic Interests: {', '.join(profile['academic_interests'])}
    - Current GPA: {current_gpa}
    - Target College Tier: {target_tier}
    {grade_range_prompt(start_grade)}

    ⚠️ CRITICAL REQUIREMENT: This course plan MUST be SPECIFICALLY tailored for a {profile['intended_major']} major.

    Generate a course plan from grade {start_grade} through grade 12 that:
    1. Prioritizes courses that directly prepare for {profile['intended_major']}
    2. Includes major-specific electives and advanced courses
    3. Front-loads prerequisites needed for this major
    4. Would be OBVIOUSLY DIFFERENT from plans for other majors

    For example:
    - If CS major: Heavy AP Comp Sci, Calculus BC, advanced math/physics
    - If Pre-Med: AP Bio, AP Chem, AP Physics, Anatomy & Physiology
    - If Business: AP Economics, AP Statistics, entrepreneurship courses
    - If Humanities: Multiple AP History, AP English Lang/Lit, foreign languages
    """

    messages = [
        SystemMessage(content=COURSE_SYSTEM_PROMPT),
        SystemMessage(content=user_prompt)
    ]

    # Invoke LLM
    print("📚 CoursePlanningAgent: Generating course plan...")
    res = llm.invoke(messages)
    output = res.content

    # Parse JSON output
    try:
        course_data = json.loads(output)
    except json.JSONDecodeError:
        # Try to extract JSON from response
        json_match = re.search(r'\{.*\}', output, re.DOTALL)
        if json_match:
            try:
                course_data = json.loads(json_match.group())
            except:
                course_data = {"error": "Failed to parse course plan", "raw": output[:200]}
        else:
            course_data = {"error": "No JSON found in response", "raw": output[:200]}

    if "years" in course_data:
        course_data["years"] = filter_years_from_grade(course_data["years"], start_grade)

    print(f"✅ CoursePlanningAgent: Generated plan for {len(course_data.get('years', []))} years")

    return {
        "messages": [SystemMessage(content=str(course_data))],
        "course_output": course_data
    }


def activity_planning_agent(state: CollegeAdvisorState) -> CollegeAdvisorState:
    """Generate extracurricular activities plan"""
    profile = state["profile"]

    start_grade = profile['grade_level']
    user_prompt = f"""
    Student Profile:
    - Grade Level: {start_grade}
    - Intended Major: {profile['intended_major']} ⚠️ CUSTOMIZE ALL ACTIVITIES FOR THIS MAJOR
    - Extracurricular Interests: {', '.join(profile['extracurricular_interests'])}
    - Academic Interests: {', '.join(profile['academic_interests'])}
    {grade_range_prompt(start_grade)}

    ⚠️ CRITICAL: Activities MUST be SPECIFICALLY chosen for {profile['intended_major']} major.

    Generate activities from grade {start_grade} through grade 12 that would be OBVIOUSLY DIFFERENT for different majors:
    - Computer Science: Hackathons, coding competitions, app development, robotics
    - Pre-Med: Hospital volunteering, HOSA, research labs, EMT certification
    - Business: DECA/FBLA, stock market club, entrepreneurship competitions
    - Engineering: Engineering competitions, maker projects, robotics team
    - Arts: Performances, exhibitions, portfolio development, competitions

    Requirements:
    1. 2-4 activities per semester that STRONGLY align with {profile['intended_major']}
    2. Show leadership progression (member → officer → president)
    3. Include at least one major-specific "spike" activity
    4. Make it obvious this is for {profile['intended_major']}, not generic activities
    """

    messages = [
        SystemMessage(content=ACTIVITY_SYSTEM_PROMPT),
        SystemMessage(content=user_prompt)
    ]

    print("🎯 ActivityPlanningAgent: Generating activities...")
    res = llm.invoke(messages)
    output = res.content

    # Parse JSON output
    try:
        activity_data = json.loads(output)
    except json.JSONDecodeError:
        json_match = re.search(r'\{.*\}', output, re.DOTALL)
        if json_match:
            try:
                activity_data = json.loads(json_match.group())
            except:
                activity_data = {"error": "Failed to parse activity plan", "raw": output[:200]}
        else:
            activity_data = {"error": "No JSON found in response", "raw": output[:200]}

    if "years" in activity_data:
        activity_data["years"] = filter_years_from_grade(activity_data["years"], start_grade)

    print(f"✅ ActivityPlanningAgent: Generated plan for {len(activity_data.get('years', []))} years")

    return {
        "messages": [SystemMessage(content=str(activity_data))],
        "activity_output": activity_data
    }


def milestone_planning_agent(state: CollegeAdvisorState) -> CollegeAdvisorState:
    """Generate key milestones and goals"""
    profile = state["profile"]

    optional_data = profile.get('optional_data') or {}
    target_tier = optional_data.get('target_college_tier', 'Not specified')

    start_grade = profile['grade_level']
    user_prompt = f"""
    Student Profile:
    - Grade Level: {start_grade}
    - Intended Major: {profile['intended_major']} ⚠️ MAJOR-SPECIFIC MILESTONES REQUIRED
    - Academic Interests: {', '.join(profile['academic_interests'])}
    - Extracurricular Interests: {', '.join(profile['extracurricular_interests'])}
    - Target College Tier: {target_tier}
    {grade_range_prompt(start_grade)}

    ⚠️ CRITICAL: Milestones MUST be highly specific to {profile['intended_major']} major.

    Generate milestones from grade {start_grade} through grade 12 that would be OBVIOUSLY DIFFERENT for different majors:
    - Computer Science: "Build 3 apps", "Win local hackathon", "Complete CS internship", "Contribute to open source"
    - Pre-Med: "Complete 100 clinical hours", "Shadow 3 specialists", "Biology research publication", "EMT certification"
    - Business: "Launch small business", "DECA state competition", "Complete finance internship", "Manage $1000 investment portfolio"
    - Engineering: "Build working robot", "Win engineering competition", "Complete CAD certification", "Patent application"

    Requirements:
    1. Each milestone must be CONCRETE and MEASURABLE
    2. Milestones must CLEARLY support {profile['intended_major']} major
    3. Show progression toward becoming an expert in this field
    4. Include major-specific achievements, not generic goals
    """

    messages = [
        SystemMessage(content=MILESTONE_SYSTEM_PROMPT),
        SystemMessage(content=user_prompt)
    ]

    print("🎓 MilestonePlanningAgent: Generating milestones...")
    res = llm.invoke(messages)
    output = res.content

    # Parse JSON output
    try:
        milestone_data = json.loads(output)
    except json.JSONDecodeError:
        json_match = re.search(r'\{.*\}', output, re.DOTALL)
        if json_match:
            try:
                milestone_data = json.loads(json_match.group())
            except:
                milestone_data = {"error": "Failed to parse milestone plan", "raw": output[:200]}
        else:
            milestone_data = {"error": "No JSON found in response", "raw": output[:200]}

    if "years" in milestone_data:
        milestone_data["years"] = filter_years_from_grade(milestone_data["years"], start_grade)

    print(f"✅ MilestonePlanningAgent: Generated plan for {len(milestone_data.get('years', []))} years")

    return {
        "messages": [SystemMessage(content=str(milestone_data))],
        "milestone_output": milestone_data
    }


def synthesizer_agent(state: CollegeAdvisorState) -> CollegeAdvisorState:
    """Synthesize all agent outputs into final comprehensive plan"""
    course_output = state.get("course_output", {})
    activity_output = state.get("activity_output", {})
    milestone_output = state.get("milestone_output", {})

    print("🔄 SynthesizerAgent: Combining all outputs...")

    start_grade = state["profile"]["grade_level"]

    # Merge all outputs by year
    final_plan = {"years": []}

    # Get all years from course output as base (current grade through 12 only)
    course_years = filter_years_from_grade(course_output.get("years", []), start_grade)
    activity_years_dict = {y["grade"]: y for y in activity_output.get("years", [])}
    milestone_years_dict = {y["grade"]: y for y in milestone_output.get("years", [])}

    for course_year in course_years:
        grade = course_year["grade"]

        # Start with course data
        merged_year = {
            "grade": grade,
            "semesters": []
        }

        # Merge semesters with courses and activities
        for course_semester in course_year.get("semesters", []):
            semester_name = course_semester["semester"]

            merged_semester = {
                "semester": semester_name,
                "courses": course_semester.get("courses", []),
                "extracurriculars": [],  # Frontend expects "extracurriculars"
                "testing": [],  # Frontend expects "testing"
                "summer_plans": course_semester.get("summer_plans", [])
            }

            # Add activities from activity agent (map to "extracurriculars")
            if grade in activity_years_dict:
                activity_year = activity_years_dict[grade]
                for activity_semester in activity_year.get("semesters", []):
                    if activity_semester["semester"] == semester_name:
                        merged_semester["extracurriculars"] = activity_semester.get("activities", [])

            merged_year["semesters"].append(merged_semester)

        # Add milestones - ensure they are strings
        milestones = []
        if grade in milestone_years_dict:
            raw_milestones = milestone_years_dict[grade].get("key_milestones", [])
        else:
            raw_milestones = course_year.get("key_milestones", [])

        # Convert milestones to strings (handle both string and object formats)
        for milestone in raw_milestones:
            if isinstance(milestone, str):
                milestones.append(milestone)
            elif isinstance(milestone, dict):
                # If it's a dict, try to extract a meaningful string
                milestones.append(milestone.get("milestone", milestone.get("description", str(milestone))))
            else:
                milestones.append(str(milestone))

        merged_year["key_milestones"] = milestones

        final_plan["years"].append(merged_year)

    print(f"✅ SynthesizerAgent: Final plan created for {len(final_plan['years'])} years")

    return {
        "messages": [SystemMessage(content=str(final_plan))],
        "final_plan": final_plan
    }


# ============================================================================
# 6. GRAPH DEFINITION
# ============================================================================

def build_graph():
    """Build the LangGraph multi-agent workflow for college planning"""
    g = StateGraph(CollegeAdvisorState)

    # Add agent nodes
    g.add_node("course_agent", course_planning_agent)
    g.add_node("activity_agent", activity_planning_agent)
    g.add_node("milestone_agent", milestone_planning_agent)
    g.add_node("synthesizer", synthesizer_agent)

    # Define edges for parallel execution of planning agents
    g.add_edge(START, "course_agent")
    g.add_edge(START, "activity_agent")
    g.add_edge(START, "milestone_agent")

    # All three agents feed into synthesizer
    g.add_edge("course_agent", "synthesizer")
    g.add_edge("activity_agent", "synthesizer")
    g.add_edge("milestone_agent", "synthesizer")

    # Synthesizer outputs final result
    g.add_edge("synthesizer", END)

    # Compile (no checkpointer = stateless, fresh graph per request)
    print("🔧 Compiling college advisor graph...")
    return g.compile()


# ============================================================================
# 7. FASTAPI APPLICATION
# ============================================================================

app = FastAPI(title="College Advisor LangGraph API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", response_class=HTMLResponse)
async def root():
    """Serve the frontend HTML"""
    frontend_path = os.path.join(os.path.dirname(__file__), "../frontend/index.html")
    try:
        with open(frontend_path, "r") as f:
            return f.read()
    except FileNotFoundError:
        return {"message": "College Advisor LangGraph API is running"}


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "college-advisor-api",
        "tracing": "langsmith" if _LANGSMITH_TRACING_ENABLED else "disabled",
    }


@app.post("/generate-plan")
@app.post("/api/generate-roadmap")
def generate_plan(profile: StudentProfile):
    """Generate comprehensive 4-year college plan for student"""
    try:
        print("\n" + "="*60)
        print("🚀 Starting LangGraph College Advisor")
        print("="*60 + "\n")

        # Build fresh graph for this request (stateless)
        graph = build_graph()

        # Initialize state
        state = {
            "messages": [],
            "profile": profile.model_dump(),
        }

        # Execute graph (agents run in parallel)
        result = graph.invoke(
            state,
            config={
                "run_name": "generate_college_plan",
                "tags": ["college-advisor"],
                "metadata": {
                    "grade_level": profile.grade_level,
                    "intended_major": profile.intended_major,
                },
            },
        )

        print("\n" + "="*60)
        print("✅ College Plan Generation Complete")
        print("="*60 + "\n")

        final_plan = result.get("final_plan", {})

        from datetime import datetime
        import uuid

        roadmap_id = str(uuid.uuid4())
        generated_at = datetime.now().isoformat()
        years = filter_years_from_grade(
            final_plan.get("years", []),
            profile.grade_level,
        )

        validation = validate_roadmap(
            {"years": years},
            intended_major=profile.intended_major,
            start_grade=profile.grade_level,
        )

        response_payload = {
            "roadmap_id": roadmap_id,
            "generated_at": generated_at,
            "years": years,
            "validation": validation,
            "metadata": {
                "course_agent_executed": bool(result.get("course_output")),
                "activity_agent_executed": bool(result.get("activity_output")),
                "milestone_agent_executed": bool(result.get("milestone_output")),
                "years_generated": len(years),
                "prompt_version": PROMPT_VERSION,
            },
        }

        dataset_example_id = log_roadmap_to_dataset(
            profile.model_dump(),
            response_payload,
            metadata={
                "validation_passed": validation["passed"],
                "error_count": validation["error_count"],
            },
        )
        if dataset_example_id:
            response_payload["metadata"]["langsmith_dataset_example_id"] = dataset_example_id

        return response_payload

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)}")


@app.post("/api/evaluate-roadmap")
def evaluate_roadmap_endpoint(body: EvaluateRoadmapRequest):
    """Run rule-based validators on a roadmap."""
    report = validate_roadmap(
        {"years": body.years},
        intended_major=body.intended_major,
        start_grade=body.start_grade,
    )
    return report


@app.post("/api/evaluate-feasibility")
def evaluate_feasibility_endpoint(body: FeasibilityRequest):
    """Score % of recommendations schedulable at a given school."""
    return score_catalog_feasibility(body.roadmap, body.catalog).model_dump()


@app.post("/api/evaluate-major-divergence")
def evaluate_major_divergence_endpoint(body: MajorDivergenceRequest):
    """Jaccard distance between two roadmaps (counterfactual major test)."""
    score = major_divergence_score(body.roadmap_a, body.roadmap_b)
    return {
        "divergence_score": score,
        "interpretation": "higher is more different; target >= 0.3 for distinct majors",
        "passes_threshold": score >= 0.3,
    }


@app.post("/api/eval/rubric-score")
def submit_rubric_score(body: RubricScoreSubmit):
    """Accept counselor rubric scores (persist to JSON file until DB exists)."""
    errors = validate_rubric_scores(body.scores)
    if errors:
        raise HTTPException(status_code=400, detail=errors)
    from datetime import datetime
    import uuid

    record = {
        "eval_id": str(uuid.uuid4()),
        "roadmap_id": body.roadmap_id,
        "reviewer_id": body.reviewer_id,
        "scores": body.scores,
        "weighted_overall": weighted_overall_score(body.scores),
        "notes": body.notes,
        "recorded_at": datetime.now().isoformat(),
    }
    scores_dir = os.path.join(os.path.dirname(__file__), "../evaluation/scores")
    os.makedirs(scores_dir, exist_ok=True)
    scores_file = os.path.join(scores_dir, "submitted_scores.jsonl")
    with open(scores_file, "a") as f:
        f.write(json.dumps(record) + "\n")
    return record


@app.get("/api/eval/rubric-criteria")
def get_rubric_criteria():
    """Return rubric criteria for counselor scoring UI."""
    return {"criteria": RUBRIC_CRITERIA, "scale": "1-5", "doc": "docs/COUNSELOR_EVAL_RUBRIC.md"}


# ============================================================================
# 8. RUN SERVER
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)


# ============================================================================
# USAGE INSTRUCTIONS
# ============================================================================
"""
1. Install dependencies:
   pip install fastapi uvicorn langgraph langchain langchain-openai python-dotenv

2. Create .env file:
   OPENAI_API_KEY=your_key_here

3. Run server:
   python TEMPLATE_MINIMAL.py
   # OR
   uvicorn TEMPLATE_MINIMAL:app --reload

4. Test endpoint:
   curl -X POST http://localhost:8000/process \
     -H "Content-Type: application/json" \
     -d '{"query": "test query", "context": "optional context"}'

5. Customize:
   - Replace MyRequest/MyResponse with your models
   - Replace MyState with your state schema
   - Replace tools with your actual tools
   - Replace agents with your business logic
   - Modify graph structure as needed

6. Deploy:
   - Use Dockerfile from main project
   - Deploy to Render, Railway, Fly.io, etc.
   - See LANGGRAPH_REPLICATION_GUIDE.md for full deployment options
"""

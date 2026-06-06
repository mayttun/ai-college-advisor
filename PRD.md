# College Planner App - Product Requirements Document

## 1. Product Overview

### 1.1 Product Vision
A personalized college planning platform that generates comprehensive 4-year academic and extracurricular roadmaps for high school students (grades 9-12), helping them strategically prepare for college admissions.

### 1.2 Target Users
- **Primary**: High school students (grades 9-12) planning for college
- **Secondary**: School counselors and advisors managing multiple student profiles

### 1.3 Core Value Proposition
Transform college planning from overwhelming to actionable by providing AI-generated, personalized roadmaps that adapt to each student's grade level, intended major, and interests.

## 2. Functional Requirements

### 2.1 Input Variables
**Required Inputs:**
- Current grade level (9th, 10th, 11th, or 12th)
- Intended major/field of study (with option for "Undecided")
- Academic interests (multiple selection with custom additions)
- Extracurricular interests (sports, arts, community service, leadership, STEM activities, etc.)

**Optional Inputs:**
- Current GPA/academic performance level
- Standardized test scores (if available)
- Geographic constraints or preferences
- Target college tier (reach, match, safety)
- Special circumstances or constraints

### 2.2 Roadmap Output

**Academic Track (per year/semester):**
- Recommended course load and difficulty level (Honors, AP, IB)
- Specific course recommendations aligned with intended major
- Suggested timeline for standardized testing (SAT/ACT, AP exams, SAT Subject Tests if applicable)
- GPA targets and academic milestones

**Extracurricular Track (per year/semester):**
- Activity recommendations aligned with interests and major
- Leadership progression pathway
- Summer program suggestions
- Volunteer/community service opportunities
- Competition and award opportunities
- Timeline for developing "spike" activities

**Key Milestones:**
- Grade 9: Foundation building, exploration
- Grade 10: Skill development, initial leadership roles
- Grade 11: Leadership positions, testing cycle, college research
- Grade 12: Applications, continued excellence, college decisions

### 2.3 User Interface Requirements

**Student View:**
- Clean dashboard showing current grade and progress
- Interactive timeline visualization (9th-12th grade)
- Semester-by-semester breakdown with actionable tasks
- Progress tracking and completion checkboxes
- Export/print functionality (PDF roadmap)
- Mobile-responsive design

**Counselor View:**
- Multi-student dashboard
- Bulk roadmap generation
- Student comparison and cohort analysis
- Customizable templates and recommendations
- Notes and annotation capabilities

## 3. Technical Requirements

### 3.1 AI/LLM Integration Approach

**LLM Architecture:**
- Use OpenAI GPT-4 or Claude as primary reasoning engine
- Implement structured prompt engineering with few-shot examples
- Context-aware generation based on successful college admission patterns

**Prompt Structure:**
```
System: You are an expert college admissions counselor...
User Context: Grade level, intended major, interests
Task: Generate personalized 4-year roadmap
Output Format: Structured JSON with academic and extracurricular recommendations
```

**Knowledge Base Integration:**
- College-specific major requirements (pre-med, engineering, liberal arts, etc.)
- AP/IB course sequences and prerequisites
- Typical extracurricular profiles for successful admits
- Standardized testing timelines and strategies

**Quality Assurance:**
- Validation layer to ensure realistic course sequences
- Grade-appropriate recommendations (no AP courses in 9th grade unless justified)
- Consistency checks across all four years
- Fallback logic for edge cases

### 3.2 API Endpoints

**POST /api/generate-roadmap**
- Input: Student profile (grade, major, interests)
- Output: Complete 4-year roadmap JSON
- Processing: LLM generation + validation

**GET /api/roadmap/{roadmap_id}**
- Retrieve saved roadmap

**PUT /api/roadmap/{roadmap_id}**
- Update/customize existing roadmap

**POST /api/export-roadmap**
- Generate PDF export

### 3.3 Data Models

**StudentProfile:**
- grade_level: int (9-12)
- intended_major: str
- academic_interests: List[str]
- extracurricular_interests: List[str]
- optional_data: Dict

**Roadmap:**
- student_profile_id: str
- generated_at: datetime
- years: List[YearPlan]

**YearPlan:**
- grade: int
- semesters: List[SemesterPlan]
- key_milestones: List[str]

**SemesterPlan:**
- courses: List[Course]
- extracurriculars: List[Activity]
- testing: List[TestEvent]
- summer_plans: Optional[List[str]]

### 3.4 Tech Stack (Building on Existing Codebase)

**Backend:** FastAPI (existing structure in `backend/main.py`)
**LLM Integration:** OpenAI API / Anthropic Claude
**Database:** PostgreSQL for storing roadmaps and profiles
**Tracing:** Arize for LLM observability and quality monitoring
**Frontend:** Modern HTML/CSS/JS (expand `frontend/index.html`)

## 4. Non-Functional Requirements

### 4.1 Performance
- Roadmap generation: < 10 seconds for complete 4-year plan
- API response time: < 2 seconds for retrieval
- Support 100+ concurrent users

### 4.2 Reliability
- 99.5% uptime for core roadmap generation
- Graceful degradation if LLM API unavailable
- Cached fallback recommendations

### 4.3 Security & Privacy
- Student data encrypted at rest and in transit
- FERPA compliance for educational records
- Role-based access control (student vs. counselor)
- No sharing of personal data with third parties

### 4.4 Scalability
- Horizontal scaling for increased demand
- Rate limiting to manage LLM API costs
- Caching for common major/interest combinations

## 5. User Stories

### 5.1 Student Stories
- As a 9th grader, I want to input my interest in computer science and receive a 4-year plan so I can start preparing early
- As an 11th grader, I want to see what courses I should take senior year to strengthen my biology major application
- As an undecided student, I want recommendations that keep my options open while building a strong profile

### 5.2 Counselor Stories
- As a school counselor, I want to generate roadmaps for all my 9th grade students to guide our initial meetings
- As an advisor, I want to adjust AI recommendations based on school-specific course availability
- As a counselor, I want to track which students are on-track vs. need intervention

## 6. Success Metrics

### 6.1 Product Metrics
- Roadmaps generated per month
- User retention rate (students returning to update/check roadmap)
- Counselor adoption rate
- Export/share rate

### 6.2 Quality Metrics
- User satisfaction score (1-5 rating on roadmap quality)
- Roadmap edit rate (% of AI recommendations modified)
- Completion rate (% of roadmap milestones achieved)

### 6.3 AI/LLM Metrics (via Arize)
- LLM response quality scores
- Hallucination detection (unrealistic recommendations)
- Prompt effectiveness tracking
- Cost per roadmap generation

## 7. Implementation Phases

### Phase 1: MVP (Weeks 1-4)
- Basic input form (grade, major, interests)
- AI roadmap generation for single user
- Simple timeline visualization
- Core API endpoints

### Phase 2: Enhanced Features (Weeks 5-8)
- PDF export functionality
- User authentication and saved roadmaps
- Progress tracking features
- Mobile responsiveness

### Phase 3: Counselor Features (Weeks 9-12)
- Multi-student dashboard
- Bulk generation
- Customization tools
- Admin analytics

### Phase 4: Advanced AI (Weeks 13-16)
- Personalization improvements based on feedback
- College-specific recommendations
- Dynamic roadmap adjustments
- Competitive analysis features

## 8. Future Enhancements

- Integration with Common App for automatic profile import
- College match recommendations based on roadmap
- Peer comparison (anonymized) to see typical profiles
- Scholarship opportunity matching
- College essay topic suggestions aligned with activities
- Parent/guardian view with progress notifications

## 9. Implementation Notes

The existing FastAPI structure in `backend/main.py` provides a solid foundation. Key modifications needed:

1. Replace `MyRequest/MyResponse` models with `StudentProfile` and `RoadmapResponse`
2. Implement LLM integration in main endpoint (replacing current placeholder logic)
3. Add database models for persistence (PostgreSQL recommended)
4. Enhance `frontend/index.html` with interactive form and timeline visualization
5. Utilize existing Arize tracing for LLM monitoring

The current infrastructure (Docker, Render deployment, test scripts) can be reused directly.


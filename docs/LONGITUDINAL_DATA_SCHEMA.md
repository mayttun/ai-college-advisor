# Longitudinal Outcome Data Schema

FERPA-aware data model for linking AI roadmaps to real-world academic and admission outcomes.

## Legal and consent requirements

- **FERPA:** Transcripts, test scores tied to student ID, and application outcomes are educational records.
- **Parental consent** required for students under 18 in most US school contexts.
- Store only data covered by active `ConsentRecord` entries (see `backend/evaluation/longitudinal_models.py`).
- Use de-identified `cohort_id` for aggregate research exports; never publish raw PII.

## Entity relationship

```mermaid
erDiagram
    Student ||--o{ ConsentRecord : has
    Student ||--o{ Roadmap : receives
    Student ||--o{ SemesterTranscript : earns
    Student ||--o{ TestScore : takes
    Student ||--o{ ActivityRecord : participates
    Student ||--o{ ApplicationOutcome : applies
    Roadmap ||--o{ RoadmapAdherenceEvent : tracked_by
    Roadmap ||--o{ EvalScore : scored_by
    Student ||--o| LongitudinalCohortMember : enrolled_in
```

## Core tables (PostgreSQL-oriented)

| Table | Primary key | Purpose |
|-------|-------------|---------|
| `students` | `student_id` | Internal ID; no legal name in research exports |
| `consent_records` | `consent_id` | Granular consent by type and expiry |
| `roadmaps` | `roadmap_id` | Snapshot of generated plan + `prompt_version` |
| `roadmap_adherence_events` | `event_id` | Planned vs actual per item |
| `semester_transcripts` | `transcript_id` | Term GPA and course list |
| `test_scores` | `score_id` | SAT/ACT/AP with dates |
| `activity_records` | `activity_id` | Roles, hours, awards |
| `application_outcomes` | `outcome_id` | Admit/deny/enroll by college |
| `eval_scores` | `eval_id` | Counselor rubric scores |
| `cohort_members` | `member_id` | Links student to research cohort |

## Suggested SQL DDL (excerpt)

```sql
CREATE TABLE consent_records (
    consent_id UUID PRIMARY KEY,
    student_id UUID NOT NULL,
    consent_type TEXT NOT NULL,
    granted BOOLEAN NOT NULL,
    granted_by TEXT NOT NULL,
    recorded_at TIMESTAMPTZ NOT NULL,
    expires_at TIMESTAMPTZ,
    school_id TEXT,
    irb_protocol_id TEXT
);

CREATE TABLE semester_transcripts (
    transcript_id UUID PRIMARY KEY,
    student_id UUID NOT NULL,
    grade_level INT NOT NULL,
    term TEXT NOT NULL,
    gpa_unweighted NUMERIC(3,2),
    gpa_weighted NUMERIC(3,2),
    courses JSONB NOT NULL,
    collected_at TIMESTAMPTZ NOT NULL,
    source TEXT NOT NULL
);

CREATE TABLE application_outcomes (
    outcome_id UUID PRIMARY KEY,
    student_id UUID NOT NULL,
    college_name TEXT NOT NULL,
    tier TEXT,
    status TEXT NOT NULL,
    intended_major_at_apply TEXT,
    decision_date DATE,
    collected_at TIMESTAMPTZ NOT NULL
);
```

## Tier 2–4 metrics derivable from this schema

| Metric | Formula |
|--------|---------|
| Course adherence | `matched_transcript_courses / planned_courses` |
| Rigor delta | `actual_ap_count - planned_ap_count` by senior year |
| Milestone completion | `adherence events with status=completed` |
| Admit rate by tier | `admitted / applied` grouped by `tier` |
| Roadmap quality vs outcome | Correlate `eval_scores.weighted_overall` with GPA trajectory |

## Retention policy (recommended)

- Raw PII: delete or anonymize 2 years after graduation unless renewed consent.
- De-identified cohort aggregates: retain for prompt regression testing.
- Audit log all counselor/researcher access to transcript tables.

## Implementation

Pydantic models live in [`backend/evaluation/longitudinal_models.py`](../backend/evaluation/longitudinal_models.py). Wire to PostgreSQL when adding persistence in Phase 2+.

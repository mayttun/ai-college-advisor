# Counselor Evaluation Rubric

Blind-scoring rubric for AI-generated college roadmaps. Score each criterion **1–5** (1 = poor, 5 = excellent).

## Criteria

| ID | Criterion | 1 (Poor) | 3 (Adequate) | 5 (Excellent) |
|----|-----------|----------|--------------|---------------|
| **major_fit** | Courses and activities align with stated intended major | Generic plan; could be any major | Mostly aligned with some generic filler | Clearly tailored; major-specific courses and spike activities |
| **progression** | Logical rigor progression across grades 9–12 | AP too early/late; missing prereqs | Reasonable honors/AP timing with minor gaps | Clear Regular → Honors → AP path with valid prereq chains |
| **workload** | Realistic course load and extracurricular hours | >7 courses/semester or >20 hrs/week activities | Balanced most semesters; 1–2 heavy terms | Sustainable load; leadership growth without overload |
| **specificity** | Concrete names (courses, clubs, milestones) | Vague ("take advanced math") | Named courses/clubs but thin detail | Specific course titles, measurable milestones, clear activities |
| **milestone_quality** | Milestones are measurable and grade-appropriate | Vague goals ("do well in school") | Some measurable items | Concrete, major-linked, time-bound milestones |
| **holistic_balance** | Academics, activities, testing, summers integrated | Courses only or activities only | Both present with weak testing/summer | Coherent four-year narrative across all dimensions |
| **overall_usefulness** | Would you give this plan to a student as-is? | Unusable without full rewrite | Usable with moderate edits | Ready to use with minimal edits |

## Scoring workflow

1. Run `python "test scripts/prepare_blind_eval_set.py"` to generate anonymized roadmap packets.
2. Review packets in `evaluation/blind_packets/` (major hidden as `PROFILE_XX`).
3. Record scores in `evaluation/scores/blind_scores_template.csv`.
4. Aggregate with `python "test scripts/aggregate_eval_scores.py"`.

## Overall score

Weighted average (default weights):

- major_fit: 20%
- progression: 15%
- workload: 15%
- specificity: 15%
- milestone_quality: 15%
- holistic_balance: 10%
- overall_usefulness: 10%

Target: **mean overall ≥ 3.5** for MVP; **≥ 4.0** for production.

## Blind scoring rules

- Do not see student name, school, or intended major during scoring.
- Score based on internal consistency and general college-prep plausibility.
- After scoring, unmask `profile_id` to analyze errors by major/grade.

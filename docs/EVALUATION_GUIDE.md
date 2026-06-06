# Roadmap Evaluation Guide

Operational guide for the evaluation framework implemented in `backend/evaluation/`.

## Tier 1: Immediate quality

### Counselor rubric (blind scoring)

- Rubric: [`COUNSELOR_EVAL_RUBRIC.md`](COUNSELOR_EVAL_RUBRIC.md)
- 30 sample profiles: [`backend/evaluation/sample_profiles.json`](../backend/evaluation/sample_profiles.json)
- Score sheet: [`evaluation/scores/blind_scores_template.csv`](../evaluation/scores/blind_scores_template.csv)

```bash
# Requires API running; generates ~30 roadmaps (slow, uses OpenAI)
python "test scripts/prepare_blind_eval_set.py"

# After filling CSV scores
python "test scripts/aggregate_eval_scores.py"
```

Submit scores via API:

```bash
curl -X POST http://127.0.0.1:8000/api/eval/rubric-score \
  -H "Content-Type: application/json" \
  -d '{"roadmap_id":"...", "reviewer_id":"counselor_1", "scores":{"major_fit":4,"progression":3,"workload":4,"specificity":4,"milestone_quality":3,"holistic_balance":4,"overall_usefulness":4}}'
```

### Rule-based validators

Every `POST /api/generate-roadmap` response includes a `validation` object.

Standalone check:

```bash
curl -X POST http://127.0.0.1:8000/api/evaluate-roadmap \
  -H "Content-Type: application/json" \
  -d '{"years": [...], "intended_major": "Computer Science", "start_grade": 9}'
```

Counterfactual major test:

```bash
python "test scripts/run_counterfactual_eval.py"
```

## LangSmith dataset logging

Each generation logs to dataset `college-advisor-roadmaps` (override with `LANGSMITH_EVAL_DATASET`).

Metadata includes `prompt_version` (env `PROMPT_VERSION`, default `v1.0`).

View in LangSmith: **Datasets** tab.

## School feasibility

Example catalog: [`backend/evaluation/example_school_catalog.json`](../backend/evaluation/example_school_catalog.json)

```bash
curl -X POST http://127.0.0.1:8000/api/evaluate-feasibility \
  -H "Content-Type: application/json" \
  -d '{"roadmap": {"years": [...]}, "catalog": {...}}'
```

Returns `schedulable_course_rate`, `schedulable_activity_rate`, `overall_feasibility`.

## Longitudinal outcomes (Tier 3–4)

Schema and FERPA notes: [`LONGITUDINAL_DATA_SCHEMA.md`](LONGITUDINAL_DATA_SCHEMA.md)

Pydantic models: [`backend/evaluation/longitudinal_models.py`](../backend/evaluation/longitudinal_models.py)

## API summary

| Endpoint | Purpose |
|----------|---------|
| `POST /api/evaluate-roadmap` | Rule validators |
| `POST /api/evaluate-feasibility` | Catalog match rate |
| `POST /api/evaluate-major-divergence` | Counterfactual divergence |
| `POST /api/eval/rubric-score` | Store counselor scores |
| `GET /api/eval/rubric-criteria` | Rubric criteria list |

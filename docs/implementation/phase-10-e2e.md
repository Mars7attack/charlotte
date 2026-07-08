# Phase 10 E2E Validation

Use this flow after applying migrations and starting the orchestrator/dashboard.

1. Create or select a run where required goals are validated and the core V1 artifacts exist:
   - `01_project_brief`
   - `02_prd`
   - `03_tech_spec`
   - `04_marketing_plan`
   - `05_backlog`
   - `06_risk_review`
2. Ensure a current run metrics snapshot exists:
   - `POST /runs/{run_id}/metrics/snapshots/recalculate`
3. Inspect readiness:
   - `GET /runs/{run_id}/validation/readiness`
   - Expected finalizable states: `ready` or `ready_with_gaps`.
4. Run finalization:
   - `POST /runs/{run_id}/finalize`
5. Confirm final outputs:
   - run status is `completed`;
   - run stop reason is `finalized`;
   - `07_final_report.md` exists as the current final report artifact;
   - finalization events are visible in the timeline;
   - metrics include `finalization_metrics.latest_status=finalized`;
   - artifact bundle, metrics CSV, and run JSON exports are available.

The dashboard run detail page exposes the same checks in the Phase 10 validation panel.

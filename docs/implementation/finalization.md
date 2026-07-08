# Charlotte Finalization Pipeline

Phase 10 adds a final gate on top of the existing LangGraph control loop.

The trigger remains control-plane native: when all required goals are validated, the Goal Engine emits the finalization path and the dispatcher runs a `run_finalization` workflow action. The internal API can also request the same action through `POST /runs/{run_id}/finalize`; it does not bypass the dispatcher.

The pipeline is:

1. Validation Manager evaluates required goals, core V1 artifacts, current metrics, core exports, pending Second Brain candidates, reviews, arbitrations, blockers, and source refs.
2. If readiness is not finalizable, the run keeps a pause-oriented stop reason such as `required_goals_not_validated`, `missing_required_metrics`, `missing_required_exports`, `final_review_required`, or `arbitration_required`.
3. If readiness is finalizable, Final Report Service builds `07_final_report.md` from persisted Charlotte sources only.
4. Artifact Manager stores the final report as a V1 artifact with source refs, source hash, contract validation, markdown rendering, and idempotent source signature reuse.
5. Metrics Collector materializes a final current snapshot after the finalization action is completed, so `finalization_metrics` reflects the final action state.
6. The run ends as `completed` with `stop_reason=finalized`.

Primary API surfaces:

- `GET /runs/{run_id}/validation/readiness`
- `GET /runs/{run_id}/validation/checks`
- `POST /runs/{run_id}/finalize`
- `GET /runs/{run_id}/final-report`
- `GET /runs/{run_id}/exports/artifact-bundle`
- `GET /runs/{run_id}/exports/metrics-csv`
- `GET /runs/{run_id}/exports/run-json`

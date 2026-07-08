# Charlotte V1 Acceptance

A Charlotte V1 run is acceptable when the finalization gate can prove all of the following from persisted runtime state.

- Required goals are validated and have meaningful validation criteria.
- No critical blocker, required review, or arbitration remains open.
- Core V1 artifacts are present and have current versions.
- A current run metrics snapshot exists.
- Core exports are available: metrics report, timeline, decision log, Second Brain candidates, artifact bundle manifest, artifact bundle, metrics CSV, and run JSON.
- Pending Second Brain candidates are either processed or explicitly called out as a readiness warning.
- `07_final_report.md` is generated from source-bound evidence and validated against the Phase 10 final report contract.
- The run finishes with `status=completed` and `stop_reason=finalized`.
- Dashboard and API observability show finalization events, finalization metrics, export links, and final report access.

If any item is not true, the run should pause with an explicit stop reason rather than being marked clean.

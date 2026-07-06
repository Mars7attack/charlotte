from __future__ import annotations

from sqlalchemy import select

from charlotte.persistence.models import (
    Agent,
    AgentSession,
    AgentSessionStatus,
    Artifact,
    ArtifactContentFormat,
    ArtifactStatus,
    ArtifactType,
    ArtifactVersion,
    Discussion,
    DiscussionRound,
    Goal,
    GoalPriority,
    GoalStatus,
    Run,
    RunStatus,
    ValidationStatus,
    WorkSession,
    WorkSessionStatus,
)


def test_post_runs_creates_goal_control_plane_run_and_enqueues_job(client, monkeypatch) -> None:
    enqueued: list[str] = []
    monkeypatch.setattr("charlotte.api.routes_runs.start_run.send", lambda run_id: enqueued.append(run_id))

    response = client.post(
        "/runs",
        json={
          "title": "Smoke Charlotte",
          "initial_prompt": "Creer un mini-SaaS pour transformer des cours en fiches de revision.",
        },
    )

    assert response.status_code == 202
    payload = response.json()
    assert payload["status"] == "created"
    assert enqueued == [payload["run_id"]]

    detail = client.get(f"/runs/{payload['run_id']}")
    assert detail.status_code == 200
    body = detail.json()
    assert body["run"]["title"] == "Smoke Charlotte"
    assert body["run"]["mode"] == "goal_control_plane"
    assert body["trigger_count"] == 0


def test_artifact_routes_return_artifacts_and_versions(client, db_session) -> None:
    owner = Agent(slug="project_director", label="Project Director", role="project_director", is_active=True, config={})
    db_session.add(owner)
    db_session.flush()
    run = Run(
        title="Artifact API Smoke",
        initial_prompt="Creer un mini-SaaS pour transformer des cours.",
        mode="goal_control_plane",
        status=RunStatus.COMPLETED,
        global_goal="Artifact API smoke",
        config={"phase": "04"},
    )
    db_session.add(run)
    db_session.flush()
    goal = Goal(
        run_id=run.id,
        title="Artifact goal",
        description="Goal",
        status=GoalStatus.VALIDATED,
        priority=GoalPriority.REQUIRED,
        owner_agent_id=owner.id,
        participants=["project_director"],
        validation_criteria={},
        blockers=[],
        created_by="test",
    )
    db_session.add(goal)
    db_session.flush()
    artifact = Artifact(
        run_id=run.id,
        goal_id=goal.id,
        workflow_action_id=None,
        name="01 Project Brief",
        artifact_key="01_project_brief",
        artifact_type=ArtifactType.PROJECT_BRIEF,
        status=ArtifactStatus.REVIEWED,
        owner_agent_id=owner.id,
        current_version_id=None,
        metadata_payload={"artifact_key": "01_project_brief"},
    )
    db_session.add(artifact)
    db_session.flush()
    version = ArtifactVersion(
        artifact_id=artifact.id,
        version_number=1,
        title="01 Project Brief",
        content="# 01 Project Brief\n\nSummary\n",
        content_format=ArtifactContentFormat.MARKDOWN,
        content_hash="hash-1",
        dedupe_key="dedupe-1",
        source_hash="source-1",
        contract_version="1.0",
        summary="Summary",
        source_refs=[],
        structured_payload={"artifact_type": "project_brief"},
        validation_payload={"artifact_type": "project_brief"},
        validation_status=None,
        validation_errors=[],
        created_by_agent_id=owner.id,
        source_workflow_action_id=None,
        source_work_session_id=None,
        source_agent_session_id=None,
        source_context_pack_id=None,
        source_model_call_id=None,
    )
    db_session.add(version)
    db_session.flush()
    artifact.current_version_id = version.id
    db_session.commit()

    response = client.get(f"/runs/{run.id}/artifacts")
    assert response.status_code == 200
    artifacts = response.json()["artifacts"]
    assert len(artifacts) == 1
    assert artifacts[0]["artifact_key"] == "01_project_brief"
    assert artifacts[0]["current_version"]["version_number"] == 1

    detail = client.get(f"/runs/{run.id}/artifacts/{artifact.id}")
    assert detail.status_code == 200
    assert detail.json()["artifact"]["name"] == "01 Project Brief"
    assert len(detail.json()["versions"]) == 1

    versions = client.get(f"/runs/{run.id}/artifacts/{artifact.id}/versions")
    assert versions.status_code == 200
    assert versions.json()["versions"][0]["version_number"] == 1

    version_detail = client.get(f"/runs/{run.id}/artifacts/{artifact.id}/versions/{version.id}")
    assert version_detail.status_code == 200
    assert version_detail.json()["version"]["title"] == "01 Project Brief"


def test_artifact_request_rejects_unknown_artifact_key(client, db_session) -> None:
    owner = Agent(slug="project_director", label="Project Director", role="project_director", is_active=True, config={})
    db_session.add(owner)
    db_session.flush()
    run = Run(
        title="Artifact Request Validation",
        initial_prompt="Creer un mini-SaaS pour transformer des cours.",
        mode="goal_control_plane",
        status=RunStatus.RUNNING,
        global_goal="Artifact request validation",
        config={"phase": "04"},
    )
    db_session.add(run)
    db_session.commit()

    response = client.post(
        f"/runs/{run.id}/artifacts/request",
        json={"artifact_key": "does_not_exist"},
    )

    assert response.status_code == 422


def test_phase05_routes_return_reviews_discussions_arbitrations_and_revisions(client, db_session) -> None:
    owner = Agent(slug="project_director", label="Project Director", role="project_director", is_active=True, config={})
    reviewer = Agent(slug="review_supervisor", label="Review Supervisor", role="review_supervisor", is_active=True, config={})
    db_session.add_all([owner, reviewer])
    db_session.flush()

    run = Run(
        title="Phase 05 API Smoke",
        initial_prompt="Creer un mini-SaaS pour transformer des cours.",
        mode="goal_control_plane",
        status=RunStatus.COMPLETED,
        global_goal="Phase 05 API smoke",
        config={"phase": "05"},
    )
    db_session.add(run)
    db_session.flush()

    goal = Goal(
        run_id=run.id,
        title="Phase 05 goal",
        description="Goal",
        status=GoalStatus.NEEDS_REVIEW,
        priority=GoalPriority.REQUIRED,
        owner_agent_id=owner.id,
        participants=["project_director", "review_supervisor"],
        validation_criteria={},
        blockers=[],
        created_by="test",
    )
    db_session.add(goal)
    db_session.flush()

    artifact = Artifact(
        run_id=run.id,
        goal_id=goal.id,
        workflow_action_id=None,
        name="01 Project Brief",
        artifact_key="01_project_brief",
        artifact_type=ArtifactType.PROJECT_BRIEF,
        status=ArtifactStatus.NEEDS_REVISION,
        owner_agent_id=owner.id,
        current_version_id=None,
        metadata_payload={},
    )
    db_session.add(artifact)
    db_session.flush()

    version_1 = ArtifactVersion(
        artifact_id=artifact.id,
        version_number=1,
        title="01 Project Brief",
        content="# 01 Project Brief\n\nVersion 1\n",
        content_format=ArtifactContentFormat.MARKDOWN,
        content_hash="hash-v1",
        dedupe_key="dedupe-v1",
        source_hash="source-v1",
        contract_version="1.0",
        summary="Version 1",
        source_refs=[],
        structured_payload={"artifact_type": "project_brief"},
        validation_payload={"artifact_type": "project_brief"},
        validation_status=ValidationStatus.VALID,
        validation_errors=[],
        created_by_agent_id=owner.id,
        source_workflow_action_id=None,
        source_work_session_id=None,
        source_agent_session_id=None,
        source_context_pack_id=None,
        source_model_call_id=None,
        revised_from_version_id=None,
        revision_request=None,
        revision_reason=None,
    )
    db_session.add(version_1)
    db_session.flush()

    version_2 = ArtifactVersion(
        artifact_id=artifact.id,
        version_number=2,
        title="01 Project Brief",
        content="# 01 Project Brief\n\nVersion 2\n",
        content_format=ArtifactContentFormat.MARKDOWN,
        content_hash="hash-v2",
        dedupe_key="dedupe-v2",
        source_hash="source-v2",
        contract_version="1.0",
        summary="Version 2",
        source_refs=[],
        structured_payload={"artifact_type": "project_brief"},
        validation_payload={"artifact_type": "project_brief"},
        validation_status=ValidationStatus.VALID,
        validation_errors=[],
        created_by_agent_id=owner.id,
        source_workflow_action_id=None,
        source_work_session_id=None,
        source_agent_session_id=None,
        source_context_pack_id=None,
        source_model_call_id=None,
        revised_from_version_id=version_1.id,
        revision_request={"artifact_revision_requests": []},
        revision_reason="Review requested an update.",
    )
    db_session.add(version_2)
    db_session.flush()
    artifact.current_version_id = version_2.id

    review_session = AgentSession(
        run_id=run.id,
        agent_id=reviewer.id,
        work_session_id=None,
        workflow_action_id=None,
        context_pack_id=None,
        status=AgentSessionStatus.COMPLETED,
        started_at=None,
        completed_at=None,
        summary="Needs revision.",
        output_contract="review_report",
        review_kind="artifact_quality_review",
        quality_signal="needs_revision",
        reviewed_artifact_id=artifact.id,
        reviewed_artifact_version_id=version_1.id,
        source_hash="review-source",
        dedupe_key="review-dedupe",
        output_payload={
            "schema_name": "review_report",
            "schema_version": "phase05.v1",
            "contract_version": "2.0",
            "review_kind": "artifact_quality_review",
            "reviewed_sources": [],
            "contradictions": [],
            "risks": [],
            "missing_elements": ["Clarify the MVP summary."],
            "quality_signals": [],
            "dimensions": [],
            "overall_signal": "needs_revision",
            "rationale": "The artifact is internally consistent but missing one key clarification.",
            "recommended_iterations": ["Clarify the MVP summary."],
            "needs_discussion": False,
            "needs_arbitration": False,
            "artifact_revision_requests": [],
            "decision_questions": [],
            "final_recommendation": "Revise the artifact and rerun the review.",
        },
        validation_status=ValidationStatus.VALID,
        validation_errors=[],
        repair_attempts=0,
    )
    arbitration_session = AgentSession(
        run_id=run.id,
        agent_id=owner.id,
        work_session_id=None,
        workflow_action_id=None,
        context_pack_id=None,
        status=AgentSessionStatus.COMPLETED,
        started_at=None,
        completed_at=None,
        summary="Selected option A.",
        output_contract="arbitration_result",
        review_kind=None,
        quality_signal=None,
        reviewed_artifact_id=None,
        reviewed_artifact_version_id=None,
        source_hash="arbitration-source",
        dedupe_key="arbitration-dedupe",
        output_payload={
            "schema_name": "arbitration_result",
            "schema_version": "phase05.v1",
            "contract_version": "1.0",
            "decision_question": "Should the MVP summary become more explicit?",
            "context_sources": [],
            "selected_option": "yes",
            "rationale": "The review pointed to a concrete gap and the update is low risk.",
            "alternatives_considered": [],
            "risks": [],
            "decision_updates": [],
            "goal_updates_requested": [],
            "artifact_revision_requests": [],
            "requires_user_input": False,
        },
        validation_status=ValidationStatus.VALID,
        validation_errors=[],
        repair_attempts=0,
    )
    db_session.add_all([review_session, arbitration_session])
    db_session.flush()

    discussion = Discussion(
        run_id=run.id,
        goal_id=goal.id,
        trigger_id=None,
        workflow_action_id=None,
        title="Discussion",
        objective="Clarify whether the MVP summary needs revision.",
        status="completed",
        participants=["review_supervisor", "project_director"],
        budget_tokens=800,
        max_rounds=4,
        rounds_completed=2,
        summary={
            "schema_name": "discussion_summary",
            "schema_version": "phase05.v1",
            "contract_version": "1.0",
            "objective": "Clarify whether the MVP summary needs revision.",
            "participants": ["review_supervisor", "project_director"],
            "rounds_completed": 2,
            "positions": {"review_supervisor": "revise", "project_director": "revise"},
            "agreements": ["The artifact needs one bounded clarification."],
            "disagreements": [],
            "open_questions": [],
            "decisions_recommended": ["Revise the project brief."],
            "arbitration_required": False,
            "artifact_revision_recommended": True,
            "artifact_revision_requests": [],
            "source_refs": [],
        },
        decision_output={"decisions_recommended": ["Revise the project brief."]},
        source_refs=[],
        dedupe_key="discussion-dedupe",
        started_at=None,
        ended_at=None,
    )
    db_session.add(discussion)
    db_session.flush()

    db_session.add(
        DiscussionRound(
            discussion_id=discussion.id,
            round_number=1,
            round_type="position",
            status="completed",
            facilitator_role="project_director",
            payload={"round_type": "position"},
            messages=[],
            summary="Both participants want a bounded revision.",
            source_agent_session_ids=[],
            source_model_call_ids=[],
            source_refs=[],
            started_at=None,
            completed_at=None,
        )
    )
    db_session.commit()

    reviews = client.get(f"/runs/{run.id}/reviews")
    assert reviews.status_code == 200
    assert reviews.json()["reviews"][0]["review_kind"] == "artifact_quality_review"

    review_detail = client.get(f"/runs/{run.id}/reviews/{review_session.id}")
    assert review_detail.status_code == 200
    assert review_detail.json()["review"]["quality_signal"] == "needs_revision"

    discussions = client.get(f"/runs/{run.id}/discussions")
    assert discussions.status_code == 200
    assert discussions.json()["discussions"][0]["round_count"] == 1

    rounds = client.get(f"/runs/{run.id}/discussions/{discussion.id}/rounds")
    assert rounds.status_code == 200
    assert rounds.json()["rounds"][0]["round_type"] == "position"

    arbitrations = client.get(f"/runs/{run.id}/arbitrations")
    assert arbitrations.status_code == 200
    assert arbitrations.json()["arbitrations"][0]["arbitration_id"] == arbitration_session.id

    revisions = client.get(f"/runs/{run.id}/artifact-revisions")
    assert revisions.status_code == 200
    assert revisions.json()["artifact_revisions"][0]["revised_from_version"]["id"] == version_1.id


def test_phase06_routes_return_marketing_v1_readiness_and_decision_log(client, db_session) -> None:
    owner = Agent(slug="project_director", label="Project Director", role="project_director", is_active=True, config={})
    marketing = Agent(slug="marketing_supervisor", label="Marketing Supervisor", role="marketing_supervisor", is_active=True, config={})
    db_session.add_all([owner, marketing])
    db_session.flush()

    run = Run(
        title="Phase 06 API Smoke",
        initial_prompt="Creer un mini-SaaS pour transformer des cours.",
        mode="goal_control_plane",
        status=RunStatus.COMPLETED,
        global_goal="Phase 06 API smoke",
        config={"phase": "06"},
    )
    db_session.add(run)
    db_session.flush()

    goal = Goal(
        run_id=run.id,
        title="Phase 06 goal",
        description="Goal",
        status=GoalStatus.VALIDATED,
        priority=GoalPriority.REQUIRED,
        owner_agent_id=owner.id,
        participants=["project_director", "marketing_supervisor"],
        validation_criteria={},
        blockers=[],
        created_by="test",
    )
    db_session.add(goal)
    db_session.flush()

    marketing_session = WorkSession(
        run_id=run.id,
        workflow_action_id=None,
        owner_agent_id=marketing.id,
        goal_id=goal.id,
        title="Marketing positioning plan",
        status=WorkSessionStatus.COMPLETED,
        session_type="marketing_positioning_plan",
        domain="marketing",
        input_context_pack_id=None,
        summary="Marketing rollup",
        started_at=None,
        ended_at=None,
        rollup_report={"synthesis": "Focus on study clarity and habit-building."},
        source_refs=[{"source_type": "goal", "source_id": goal.id}],
        dedupe_key="marketing-v1",
    )
    db_session.add(marketing_session)
    db_session.flush()

    prd = Artifact(
        run_id=run.id,
        goal_id=goal.id,
        workflow_action_id=None,
        name="02 PRD",
        artifact_key="02_prd",
        artifact_type=ArtifactType.PRD,
        canonical_key="prd",
        artifact_family="v1",
        status=ArtifactStatus.READY_FOR_FINALIZATION,
        owner_agent_id=owner.id,
        current_version_id=None,
        metadata_payload={},
    )
    decision_log = Artifact(
        run_id=run.id,
        goal_id=goal.id,
        workflow_action_id=None,
        name="05 Decision Log",
        artifact_key="05_decision_log",
        artifact_type=ArtifactType.DECISION_LOG,
        canonical_key="decision_log",
        artifact_family="supporting",
        status=ArtifactStatus.REVIEWED,
        owner_agent_id=owner.id,
        current_version_id=None,
        metadata_payload={},
    )
    final_readiness = Artifact(
        run_id=run.id,
        goal_id=goal.id,
        workflow_action_id=None,
        name="Final Report Readiness",
        artifact_key="final_report_readiness",
        artifact_type=ArtifactType.FINAL_REPORT_READINESS,
        canonical_key="final_report_readiness",
        artifact_family="supporting",
        status=ArtifactStatus.BLOCKED,
        owner_agent_id=owner.id,
        current_version_id=None,
        metadata_payload={},
    )
    db_session.add_all([prd, decision_log, final_readiness])
    db_session.flush()

    prd_version = ArtifactVersion(
        artifact_id=prd.id,
        version_number=1,
        title="02 PRD",
        content="# 02 PRD\n",
        content_format=ArtifactContentFormat.MARKDOWN,
        content_hash="prd-hash",
        dedupe_key="prd-dedupe",
        source_hash="prd-source",
        contract_version="1.0",
        summary="PRD",
        source_refs=[],
        structured_payload={"artifact_type": "prd", "readiness_status": "ready_for_finalization"},
        validation_payload={"artifact_type": "prd"},
        validation_status=ValidationStatus.VALID,
        validation_errors=[],
        readiness_payload={"artifact_key": "02_prd", "readiness_status": "ready_for_finalization"},
        gap_payload=None,
        created_by_agent_id=owner.id,
        source_workflow_action_id=None,
        source_work_session_id=None,
        source_agent_session_id=None,
        source_context_pack_id=None,
        source_model_call_id=None,
    )
    decision_log_version = ArtifactVersion(
        artifact_id=decision_log.id,
        version_number=1,
        title="05 Decision Log",
        content="# 05 Decision Log\n",
        content_format=ArtifactContentFormat.MARKDOWN,
        content_hash="decision-hash",
        dedupe_key="decision-dedupe",
        source_hash="decision-source",
        contract_version="1.0",
        summary="Decision log",
        source_refs=[],
        structured_payload={"artifact_type": "decision_log"},
        validation_payload={"artifact_type": "decision_log"},
        validation_status=ValidationStatus.VALID,
        validation_errors=[],
        readiness_payload=None,
        gap_payload=None,
        created_by_agent_id=owner.id,
        source_workflow_action_id=None,
        source_work_session_id=None,
        source_agent_session_id=None,
        source_context_pack_id=None,
        source_model_call_id=None,
    )
    readiness_version = ArtifactVersion(
        artifact_id=final_readiness.id,
        version_number=1,
        title="Final Report Readiness",
        content="# Final Report Readiness\n",
        content_format=ArtifactContentFormat.MARKDOWN,
        content_hash="readiness-hash",
        dedupe_key="readiness-dedupe",
        source_hash="readiness-source",
        contract_version="1.0",
        summary="Readiness",
        source_refs=[],
        structured_payload={"artifact_type": "final_report_readiness", "readiness_status": "blocked"},
        validation_payload={"artifact_type": "final_report_readiness"},
        validation_status=ValidationStatus.VALID,
        validation_errors=[],
        readiness_payload={"artifact_key": "final_report_readiness", "readiness_status": "blocked"},
        gap_payload={"known_gaps": ["Missing risk review"]},
        created_by_agent_id=owner.id,
        source_workflow_action_id=None,
        source_work_session_id=None,
        source_agent_session_id=None,
        source_context_pack_id=None,
        source_model_call_id=None,
    )
    db_session.add_all([prd_version, decision_log_version, readiness_version])
    db_session.flush()
    prd.current_version_id = prd_version.id
    decision_log.current_version_id = decision_log_version.id
    final_readiness.current_version_id = readiness_version.id
    db_session.commit()

    marketing_response = client.get(f"/runs/{run.id}/marketing")
    assert marketing_response.status_code == 200
    assert marketing_response.json()["marketing_work_sessions"][0]["session_type"] == "marketing_positioning_plan"

    v1_response = client.get(f"/runs/{run.id}/v1-artifacts")
    assert v1_response.status_code == 200
    assert v1_response.json()["artifacts"][0]["artifact_key"] == "02_prd"

    readiness_response = client.get(f"/runs/{run.id}/v1-artifacts/readiness")
    assert readiness_response.status_code == 200
    assert readiness_response.json()["readiness"][0]["readiness_payload"]["readiness_status"] == "ready_for_finalization"

    gaps_response = client.get(f"/runs/{run.id}/v1-artifacts/gaps")
    assert gaps_response.status_code == 200
    assert gaps_response.json()["gaps"][0]["artifact_key"] == "02_prd"

    decision_log_response = client.get(f"/runs/{run.id}/decision-log")
    assert decision_log_response.status_code == 200
    assert decision_log_response.json()["artifact"]["artifact_key"] == "05_decision_log"

    final_readiness_response = client.get(f"/runs/{run.id}/final-report-readiness")
    assert final_readiness_response.status_code == 200
    assert final_readiness_response.json()["artifact"]["artifact_key"] == "final_report_readiness"

from __future__ import annotations

from pathlib import Path

from sqlalchemy import select

from charlotte.config.settings import get_settings
from charlotte.persistence.models import (
    Agent,
    AgentSession,
    AgentSessionStatus,
    Artifact,
    ArtifactContentFormat,
    ArtifactStatus,
    ArtifactType,
    ArtifactVersion,
    CapabilityGrant,
    CapabilityGrantStatus,
    Discussion,
    DiscussionRound,
    Goal,
    GoalPriority,
    GoalStatus,
    RepoTask,
    Run,
    RunStatus,
    SandboxArtifact,
    SandboxCommand,
    SandboxCommandStatus,
    SandboxSession,
    SandboxSessionStatus,
    SecondBrainLink,
    SecondBrainNote,
    SecondBrainUpdate,
    SecondBrainUpdateStatus,
    StateDigest,
    ToolCall,
    ToolCallStatus,
    ValidationStatus,
    WorkflowAction,
    WorkflowActionStatus,
    WorkflowActionType,
    WorkSession,
    WorkSessionStatus,
)
from charlotte.second_brain.store import SecondBrainStore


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
    assert body["run"]["config"]["phase"] == "08"
    assert body["run"]["config"]["sandbox_provider"] == "local"
    assert body["run"]["config"]["network_access"] == "none"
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


def test_phase07_routes_expose_second_brain_and_context_views(client, db_session) -> None:
    owner = Agent(slug="project_director", label="Project Director", role="project_director", is_active=True, config={})
    db_session.add(owner)
    db_session.flush()
    run = Run(
        title="Phase 07 API Smoke",
        initial_prompt="Creer un mini-SaaS pour transformer des cours.",
        mode="goal_control_plane",
        status=RunStatus.COMPLETED,
        global_goal="Phase 07 API smoke",
        config={"phase": "07"},
    )
    db_session.add(run)
    db_session.flush()
    goal = Goal(
        run_id=run.id,
        title="Phase 07 goal",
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
    workflow_action = WorkflowAction(
        run_id=run.id,
        trigger_id=None,
        dedupe_key="phase07-context-compression",
        action_type=WorkflowActionType.CONTEXT_COMPRESSION,
        requested_by="test",
        assigned_to="project_director",
        status=WorkflowActionStatus.COMPLETED,
        reason="Compress state digest.",
        input_payload={"mode": "state_digest"},
        output_payload={"state_digest_id": "digest-1"},
        started_at=None,
        ended_at=None,
    )
    db_session.add(workflow_action)
    db_session.flush()
    note = SecondBrainNote(
        run_id=run.id,
        note_key="decision-prisma-remains-canonical",
        note_type="decision",
        status="active",
        write_status="indexed",
        title="Prisma remains canonical",
        file_path="notes/decisions/decision-prisma-remains-canonical.md",
        frontmatter={},
        content_markdown="Prisma remains canonical for schema evolution.",
        summary="Prisma remains canonical for schema evolution.",
        tags=["architecture"],
        source_atom_ids=[],
        source_refs=[],
        linked_moc_keys=[],
        content_hash="hash-note-1",
    )
    db_session.add(note)
    db_session.flush()
    link = SecondBrainLink(
        run_id=run.id,
        source_note_id=note.id,
        target_note_id=None,
        target_note_key="moc-product-decisions",
        link_type="related_to",
        source_refs=[],
    )
    update = SecondBrainUpdate(
        run_id=run.id,
        workflow_action_id=workflow_action.id,
        trigger_id=None,
        context_pack_id=None,
        status=SecondBrainUpdateStatus.CREATED,
        update_kind="update",
        dedupe_key="phase07-update",
        source_hash="phase07-source",
        input_atoms=[],
        ras_result={},
        dedupe_report={},
        write_report={},
        created_notes=[note.file_path],
        updated_notes=[],
        created_links=["decision-prisma-remains-canonical->moc-product-decisions"],
        updated_mocs=["mocs/product-decisions.md"],
        skipped_duplicates=[],
        warnings=[],
        started_at=None,
        ended_at=None,
    )
    digest = StateDigest(
        run_id=run.id,
        workflow_action_id=workflow_action.id,
        trigger_id=None,
        goal_id=goal.id,
        digest_type="run_state",
        summary="Current goal: Phase 07 goal | validated decisions: 1 | blockers: 0",
        content={"current_goal": {"id": goal.id, "title": goal.title}, "source_refs": []},
        source_refs=[],
        source_hash="digest-hash",
        contract_version="phase07.v1",
        is_current=True,
        supersedes_digest_id=None,
        superseded_at=None,
    )
    db_session.add_all([link, update, digest])
    db_session.commit()

    assert client.get(f"/runs/{run.id}/second-brain").status_code == 200
    assert client.get(f"/runs/{run.id}/second-brain/atoms").status_code == 200
    assert client.get(f"/runs/{run.id}/second-brain/updates").status_code == 200
    notes_response = client.get(f"/runs/{run.id}/second-brain/notes")
    assert notes_response.status_code == 200
    assert notes_response.json()["second_brain_notes"][0]["note_key"] == "decision-prisma-remains-canonical"
    note_detail = client.get(f"/runs/{run.id}/second-brain/notes/{note.id}")
    assert note_detail.status_code == 200
    digest_response = client.get(f"/runs/{run.id}/context/state-digest")
    assert digest_response.status_code == 200
    assert digest_response.json()["current_state_digest"]["source_hash"] == "digest-hash"
    compressions_response = client.get(f"/runs/{run.id}/context/compressions")
    assert compressions_response.status_code == 200
    assert compressions_response.json()["context_compressions"][0]["action_type"] == "context_compression"
    summaries_response = client.get(f"/runs/{run.id}/context/summaries")
    assert summaries_response.status_code == 200


def test_phase08_routes_expose_sandbox_tool_and_repo_task_cockpit(client, db_session) -> None:
    owner = Agent(slug="project_director", label="Project Director", role="project_director", is_active=True, config={})
    db_session.add(owner)
    db_session.flush()
    run = Run(
        title="Phase 08 API Smoke",
        initial_prompt="Creer un mini-SaaS pour transformer des cours.",
        mode="goal_control_plane",
        status=RunStatus.COMPLETED,
        global_goal="Phase 08 API smoke",
        config={"phase": "08", "sandbox_provider": "local", "network_access": "none"},
    )
    db_session.add(run)
    db_session.flush()
    goal = Goal(
        run_id=run.id,
        title="Phase 08 goal",
        description="Goal",
        status=GoalStatus.VALIDATED,
        priority=GoalPriority.REQUIRED,
        owner_agent_id=owner.id,
        participants=["project_director"],
        validation_criteria={"phase08_prototype": True},
        blockers=[],
        created_by="test",
    )
    db_session.add(goal)
    db_session.flush()
    workflow_action = WorkflowAction(
        run_id=run.id,
        trigger_id=None,
        dedupe_key="phase08-prototype",
        action_type=WorkflowActionType.PROTOTYPE_TASK,
        requested_by="test",
        assigned_to="tech_expert",
        status=WorkflowActionStatus.COMPLETED,
        reason="Run bounded prototype.",
        input_payload={"objective": "prototype"},
        output_payload={"sandbox_session_id": "sandbox-pending"},
    )
    db_session.add(workflow_action)
    db_session.flush()
    sandbox = SandboxSession(
        run_id=run.id,
        workflow_action_id=workflow_action.id,
        goal_id=goal.id,
        agent_session_id=None,
        provider="local",
        status=SandboxSessionStatus.COMPLETED,
        capabilities=["write_workspace", "read_artifacts", "run_tests"],
        workspace_path=".charlotte/sandboxes/session/workspace",
        artifacts_path=".charlotte/sandboxes/session/artifacts",
        snapshot_path=".charlotte/sandboxes/session/snapshots/workspace.tar.gz",
        status_reason=None,
        config={"provider": "local"},
    )
    grant = CapabilityGrant(
        run_id=run.id,
        agent_session_id=None,
        workflow_action_id=workflow_action.id,
        requested_capabilities=["write_workspace", "read_artifacts", "run_tests"],
        granted_capabilities=["write_workspace", "read_artifacts", "run_tests"],
        denied_capabilities=[],
        preset="prototype",
        policy_version="phase08.v1",
        reason="test grant",
        status=CapabilityGrantStatus.GRANTED,
    )
    repo_task = RepoTask(
        run_id=run.id,
        workflow_action_id=workflow_action.id,
        agent_session_id=None,
        target_type="local_repo",
        target_ref="apps/orchestrator",
        status="completed",
        input_payload={"target": "apps/orchestrator"},
        report_payload={"summary": "repo explored"},
        files_inspected=[{"path": "apps/orchestrator/charlotte/sandbox/manager.py"}],
        diff_summary={"changed_files": 1},
        github_pr_url=None,
    )
    db_session.add_all([sandbox, grant, repo_task])
    db_session.flush()
    tool_call = ToolCall(
        run_id=run.id,
        workflow_action_id=workflow_action.id,
        agent_session_id=None,
        capability_grant_id=grant.id,
        sandbox_session_id=sandbox.id,
        parent_tool_call_id=None,
        tool_name="prototype.run",
        input_summary="keys=objective",
        input_payload={"objective": "prototype"},
        output_summary="prototype task completed",
        output_payload={"sandbox_session_id": sandbox.id},
        status=ToolCallStatus.COMPLETED,
    )
    db_session.add(tool_call)
    db_session.flush()
    command = SandboxCommand(
        sandbox_session_id=sandbox.id,
        tool_call_id=tool_call.id,
        command="python3 prototype_task.py",
        cwd=".",
        timeout_ms=30_000,
        env_summary={"keys": ["HOME", "PATH"], "home_redirected": True},
        status=SandboxCommandStatus.COMPLETED,
        exit_code=0,
        stdout_preview="prototype-ok\n",
        stderr_preview="",
        files_changed=["prototype_task.py"],
        artifacts_created=["result.txt"],
        duration_ms=12,
    )
    db_session.add(command)
    db_session.flush()
    artifact = SandboxArtifact(
        run_id=run.id,
        sandbox_session_id=sandbox.id,
        sandbox_command_id=command.id,
        artifact_type="prototype",
        relative_path="result.txt",
        size_bytes=12,
        content_hash="hash-result",
        summary="prototype-ok",
    )
    db_session.add(artifact)
    db_session.commit()

    detail_response = client.get(f"/runs/{run.id}")
    assert detail_response.status_code == 200
    assert detail_response.json()["sandbox_session_count"] == 1
    assert detail_response.json()["sandbox_artifact_count"] == 1
    assert detail_response.json()["repo_task_count"] == 1
    assert detail_response.json()["tool_call_count"] == 1

    sandboxes_response = client.get(f"/runs/{run.id}/sandboxes")
    assert sandboxes_response.status_code == 200
    sandboxes_payload = sandboxes_response.json()["sandbox_sessions"]
    assert sandboxes_payload[0]["commands"][0]["command"] == "python3 prototype_task.py"
    assert sandboxes_payload[0]["artifacts"][0]["relative_path"] == "result.txt"
    assert sandboxes_payload[0]["tool_call_ids"] == [tool_call.id]

    commands_response = client.get(f"/runs/{run.id}/sandboxes/{sandbox.id}/commands")
    assert commands_response.status_code == 200
    assert commands_response.json()["commands"][0]["stdout_preview"] == "prototype-ok\n"

    artifacts_response = client.get(f"/runs/{run.id}/sandboxes/{sandbox.id}/artifacts")
    assert artifacts_response.status_code == 200
    assert artifacts_response.json()["artifacts"][0]["summary"] == "prototype-ok"

    tool_calls_response = client.get(f"/runs/{run.id}/tool-calls")
    assert tool_calls_response.status_code == 200
    assert tool_calls_response.json()["tool_calls"][0]["sandbox_session_id"] == sandbox.id

    grants_response = client.get(f"/runs/{run.id}/capability-grants")
    assert grants_response.status_code == 200
    assert grants_response.json()["capability_grants"][0]["policy_version"] == "phase08.v1"

    repo_tasks_response = client.get(f"/runs/{run.id}/repo-tasks")
    assert repo_tasks_response.status_code == 200
    assert repo_tasks_response.json()["repo_tasks"][0]["target_ref"] == "apps/orchestrator"


def test_phase07_second_brain_search_is_run_scoped_by_default(client, db_session) -> None:
    settings = get_settings()
    store = SecondBrainStore(settings.second_brain_path)
    store.boot()
    owner = Agent(slug="project_director", label="Project Director", role="project_director", is_active=True, config={})
    db_session.add(owner)
    db_session.flush()

    run_a = Run(
        title="Phase 07 Search A",
        initial_prompt="Run A",
        mode="goal_control_plane",
        status=RunStatus.COMPLETED,
        global_goal="Search A",
        config={"phase": "07"},
    )
    run_b = Run(
        title="Phase 07 Search B",
        initial_prompt="Run B",
        mode="goal_control_plane",
        status=RunStatus.COMPLETED,
        global_goal="Search B",
        config={"phase": "07"},
    )
    db_session.add_all([run_a, run_b])
    db_session.flush()

    note_a = SecondBrainNote(
        run_id=run_a.id,
        note_key="decision-run-a-prisma",
        note_type="decision",
        status="active",
        write_status="indexed",
        title="Prisma for run A",
        file_path="notes/decisions/decision-run-a-prisma.md",
        frontmatter={},
        content_markdown="Prisma decision for run A.",
        summary="Prisma decision for run A.",
        tags=["architecture"],
        source_atom_ids=[],
        source_refs=[],
        linked_moc_keys=[],
        content_hash="hash-run-a-prisma",
    )
    note_b = SecondBrainNote(
        run_id=run_b.id,
        note_key="decision-run-b-prisma",
        note_type="decision",
        status="active",
        write_status="indexed",
        title="Prisma for run B",
        file_path="notes/decisions/decision-run-b-prisma.md",
        frontmatter={},
        content_markdown="Prisma decision for run B.",
        summary="Prisma decision for run B.",
        tags=["architecture"],
        source_atom_ids=[],
        source_refs=[],
        linked_moc_keys=[],
        content_hash="hash-run-b-prisma",
    )
    db_session.add_all([note_a, note_b])
    db_session.commit()

    decisions_root = Path(settings.second_brain_path) / "notes" / "decisions"
    decisions_root.mkdir(parents=True, exist_ok=True)
    (decisions_root / "decision-run-a-prisma.md").write_text("# Prisma for run A\n\nPrisma decision for run A.\n", encoding="utf-8")
    (decisions_root / "decision-run-b-prisma.md").write_text("# Prisma for run B\n\nPrisma decision for run B.\n", encoding="utf-8")
    store.rebuild_index()

    scoped = client.get(f"/runs/{run_a.id}/second-brain/search", params={"q": "Prisma"})
    assert scoped.status_code == 200
    assert scoped.json()["scope"] == "run"
    assert [item["note_key"] for item in scoped.json()["results"]] == ["decision-run-a-prisma"]

    global_search = client.get(f"/runs/{run_a.id}/second-brain/search", params={"q": "Prisma", "scope": "global"})
    assert global_search.status_code == 200
    assert {item["note_key"] for item in global_search.json()["results"]} >= {
        "decision-run-a-prisma",
        "decision-run-b-prisma",
    }

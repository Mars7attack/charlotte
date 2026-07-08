from __future__ import annotations

from sqlalchemy import select

from charlotte.config.settings import get_settings
from charlotte.context.compressor import ContextCompressor
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import (
    Artifact,
    ArtifactContentFormat,
    ArtifactStatus,
    ArtifactType,
    ArtifactVersion,
    Event,
    EventType,
    Run,
    RunStatus,
    WorkflowAction,
    WorkflowActionStatus,
    WorkflowActionType,
)
from charlotte.second_brain.store import SecondBrainStore


def test_artifact_summary_compression_truncates_long_readiness(db_session) -> None:
    settings = get_settings()
    event_store = EventStore(db_session)
    compressor = ContextCompressor(
        session=db_session,
        event_store=event_store,
        store=SecondBrainStore(settings.second_brain_path),
    )

    run = Run(
        title="Context Compression Artifact Summary",
        initial_prompt="Create a bounded artifact summary.",
        mode="goal_control_plane",
        status=RunStatus.RUNNING,
        global_goal="Compress artifact context safely.",
        config={"phase": "10"},
    )
    db_session.add(run)
    db_session.flush()

    artifact = Artifact(
        run_id=run.id,
        goal_id=None,
        workflow_action_id=None,
        name="02 PRD",
        artifact_key="02_prd",
        artifact_type=ArtifactType.PRD,
        canonical_key="prd",
        artifact_family="v1",
        status=ArtifactStatus.READY_FOR_FINALIZATION,
        owner_agent_id=None,
        current_version_id=None,
        metadata_payload={"artifact_key": "02_prd"},
    )
    db_session.add(artifact)
    db_session.flush()

    version = ArtifactVersion(
        artifact_id=artifact.id,
        version_number=1,
        title="02 PRD",
        content="# 02 PRD\n",
        content_format=ArtifactContentFormat.MARKDOWN,
        content_hash="hash-prd",
        dedupe_key="dedupe-prd",
        source_hash="source-prd",
        contract_version="phase10.v1",
        summary="Short artifact summary.",
        source_refs=[],
        structured_payload={"summary": "Short artifact summary."},
        validation_payload={"summary": "Short artifact summary."},
        validation_status=None,
        validation_errors=[],
        readiness_payload={"summary": "R" * 420},
        gap_payload={"gaps": []},
        created_by_agent_id=None,
        source_workflow_action_id=None,
        source_work_session_id=None,
        source_agent_session_id=None,
        source_context_pack_id=None,
        source_model_call_id=None,
    )
    db_session.add(version)
    db_session.flush()
    artifact.current_version_id = version.id

    action = WorkflowAction(
        run_id=run.id,
        trigger_id=None,
        dedupe_key="context-compression-artifact-summary",
        action_type=WorkflowActionType.CONTEXT_COMPRESSION,
        requested_by="test",
        assigned_to="project_director",
        status=WorkflowActionStatus.PENDING,
        reason="Compress the current artifact summary.",
        input_payload={"mode": "artifact_summary", "artifact_version_id": version.id},
    )
    db_session.add(action)
    db_session.commit()

    report = compressor.execute(action)
    db_session.commit()

    assert report["status"] == "created"

    summary_event = db_session.scalar(
        select(Event)
        .where(Event.run_id == run.id, Event.event_type == EventType.ARTIFACT_SUMMARY_CREATED)
        .order_by(Event.created_at.desc())
    )
    assert summary_event is not None
    assert len(summary_event.payload["readiness"]) <= 240
    assert summary_event.payload["readiness"].startswith("R" * 20)

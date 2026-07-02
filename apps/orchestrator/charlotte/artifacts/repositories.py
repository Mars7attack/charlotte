from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from charlotte.persistence.models import Artifact, ArtifactVersion


class ArtifactRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get(self, artifact_id: str) -> Artifact | None:
        return self.session.get(Artifact, artifact_id)

    def get_required(self, artifact_id: str) -> Artifact:
        artifact = self.get(artifact_id)
        if artifact is None:
            raise RuntimeError(f"Artifact {artifact_id} not found.")
        return artifact

    def find_by_run_and_key(self, run_id: str, artifact_key: str) -> Artifact | None:
        return self.session.scalar(select(Artifact).where(Artifact.run_id == run_id, Artifact.artifact_key == artifact_key))

    def list_by_run(self, run_id: str) -> list[Artifact]:
        stmt = select(Artifact).where(Artifact.run_id == run_id).order_by(Artifact.created_at.asc())
        return list(self.session.scalars(stmt).all())


class ArtifactVersionRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get(self, version_id: str) -> ArtifactVersion | None:
        return self.session.get(ArtifactVersion, version_id)

    def get_required(self, version_id: str) -> ArtifactVersion:
        version = self.get(version_id)
        if version is None:
            raise RuntimeError(f"Artifact version {version_id} not found.")
        return version

    def list_for_artifact(self, artifact_id: str) -> list[ArtifactVersion]:
        stmt = (
            select(ArtifactVersion)
            .where(ArtifactVersion.artifact_id == artifact_id)
            .order_by(ArtifactVersion.version_number.asc(), ArtifactVersion.created_at.asc())
        )
        return list(self.session.scalars(stmt).all())

    def find_by_dedupe_key(self, artifact_id: str, dedupe_key: str) -> ArtifactVersion | None:
        return self.session.scalar(
            select(ArtifactVersion).where(
                ArtifactVersion.artifact_id == artifact_id,
                ArtifactVersion.dedupe_key == dedupe_key,
            )
        )

    def find_by_source_signature(
        self,
        artifact_id: str,
        *,
        source_hash: str,
        contract_version: str,
    ) -> ArtifactVersion | None:
        return self.session.scalar(
            select(ArtifactVersion)
            .where(
                ArtifactVersion.artifact_id == artifact_id,
                ArtifactVersion.source_hash == source_hash,
                ArtifactVersion.contract_version == contract_version,
            )
            .order_by(ArtifactVersion.created_at.desc(), ArtifactVersion.version_number.desc())
        )

    def next_version_number(self, artifact_id: str) -> int:
        current = self.session.scalar(
            select(func.max(ArtifactVersion.version_number)).where(ArtifactVersion.artifact_id == artifact_id)
        )
        return int(current or 0) + 1

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from charlotte.persistence.models import Discussion, DiscussionRound


class DiscussionRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get(self, discussion_id: str) -> Discussion | None:
        return self.session.get(Discussion, discussion_id)

    def get_required(self, discussion_id: str) -> Discussion:
        discussion = self.get(discussion_id)
        if discussion is None:
            raise RuntimeError(f"Discussion {discussion_id} not found.")
        return discussion

    def list_by_run(self, run_id: str) -> list[Discussion]:
        stmt = select(Discussion).where(Discussion.run_id == run_id).order_by(Discussion.created_at.asc())
        return list(self.session.scalars(stmt).all())

    def find_equivalent(self, *, workflow_action_id: str | None, dedupe_key: str) -> Discussion | None:
        return self.session.scalar(
            select(Discussion).where(Discussion.workflow_action_id == workflow_action_id, Discussion.dedupe_key == dedupe_key)
        )


class DiscussionRoundRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def list_for_discussion(self, discussion_id: str) -> list[DiscussionRound]:
        stmt = (
            select(DiscussionRound)
            .where(DiscussionRound.discussion_id == discussion_id)
            .order_by(DiscussionRound.round_number.asc(), DiscussionRound.created_at.asc())
        )
        return list(self.session.scalars(stmt).all())

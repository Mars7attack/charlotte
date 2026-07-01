from __future__ import annotations

from charlotte.persistence.db import Base, engine
from charlotte.persistence.schema_contract import diff_against_database, diff_against_sqlalchemy_metadata


def test_schema_alignment_contract_matches_sqlalchemy_metadata() -> None:
    failures = diff_against_sqlalchemy_metadata(Base.metadata)
    assert failures == []


def test_schema_alignment_contract_matches_database() -> None:
    Base.metadata.create_all(bind=engine)
    failures = diff_against_database(engine)
    assert failures == []

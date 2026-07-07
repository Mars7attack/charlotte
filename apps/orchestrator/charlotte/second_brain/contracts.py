from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _clean_strings(values: list[str]) -> list[str]:
    return [value.strip() for value in values if value and value.strip()]


class SourceRef(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    source_type: str = Field(min_length=2, max_length=80)
    source_id: str = Field(min_length=1, max_length=255)
    title: str | None = Field(default=None, max_length=255)
    status: str | None = Field(default=None, max_length=80)
    version: str | None = Field(default=None, max_length=80)
    content_hash: str | None = Field(default=None, max_length=128)
    priority: int | None = Field(default=None, ge=0, le=10)


class SecondBrainNoteRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    schema_name: Literal["second_brain_note"] = "second_brain_note"
    schema_version: str = "phase07.v1"
    contract_version: str = "phase07.v1"
    note_key: str = Field(min_length=3, max_length=180)
    note_type: str = Field(min_length=3, max_length=80)
    title: str = Field(min_length=3, max_length=180)
    status: str = Field(default="active", min_length=3, max_length=80)
    file_path: str = Field(min_length=3, max_length=255)
    frontmatter: dict[str, Any] = Field(default_factory=dict)
    content_markdown: str = Field(min_length=8)
    summary: str = Field(min_length=8, max_length=3000)
    tags: list[str] = Field(default_factory=list, max_length=16)
    source_atom_ids: list[str] = Field(default_factory=list, max_length=32)
    source_refs: list[SourceRef] = Field(default_factory=list, max_length=32)
    content_hash: str = Field(min_length=12, max_length=128)
    linked_moc_keys: list[str] = Field(default_factory=list, max_length=16)

    @field_validator("tags", "source_atom_ids", "linked_moc_keys")
    @classmethod
    def normalize_lists(cls, value: list[str]) -> list[str]:
        return _clean_strings(value)


class SecondBrainLinkRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    schema_name: Literal["second_brain_link"] = "second_brain_link"
    schema_version: str = "phase07.v1"
    contract_version: str = "phase07.v1"
    source_note_key: str = Field(min_length=3, max_length=180)
    target_note_key: str = Field(min_length=3, max_length=180)
    link_type: str = Field(min_length=3, max_length=80)
    source_refs: list[SourceRef] = Field(default_factory=list, max_length=32)


class SecondBrainSearchResult(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    schema_name: Literal["second_brain_search_result"] = "second_brain_search_result"
    schema_version: str = "phase07.v1"
    contract_version: str = "phase07.v1"
    note_key: str = Field(min_length=3, max_length=180)
    note_type: str = Field(min_length=3, max_length=80)
    title: str = Field(min_length=3, max_length=180)
    summary: str = Field(min_length=8, max_length=3000)
    status: str = Field(min_length=3, max_length=80)
    file_path: str = Field(min_length=3, max_length=255)
    tags: list[str] = Field(default_factory=list, max_length=16)
    score: float = Field(ge=0.0)
    content_hash: str = Field(min_length=12, max_length=128)
    source_refs: list[SourceRef] = Field(default_factory=list, max_length=32)
    linked_note_keys: list[str] = Field(default_factory=list, max_length=16)

    @field_validator("tags", "linked_note_keys")
    @classmethod
    def normalize_value_lists(cls, value: list[str]) -> list[str]:
        return _clean_strings(value)


class SecondBrainBootContext(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    schema_name: Literal["second_brain_boot_context"] = "second_brain_boot_context"
    schema_version: str = "phase07.v1"
    contract_version: str = "phase07.v1"
    conventions: str = Field(min_length=3)
    state_of_the_union: str = Field(min_length=3)
    briefing: str = Field(min_length=3)
    invariants: str = Field(min_length=3)
    handoffs: list[str] = Field(default_factory=list, max_length=6)
    note_refs: list[str] = Field(default_factory=list, max_length=16)
    warnings: list[str] = Field(default_factory=list, max_length=8)

    @field_validator("handoffs", "note_refs", "warnings")
    @classmethod
    def normalize_boot_lists(cls, value: list[str]) -> list[str]:
        return _clean_strings(value)


class ReflectPattern(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: str = Field(min_length=3, max_length=180)
    detail: str = Field(min_length=8, max_length=2000)
    evidence: list[str] = Field(default_factory=list, max_length=12)

    @field_validator("evidence")
    @classmethod
    def normalize_evidence(cls, value: list[str]) -> list[str]:
        return _clean_strings(value)


class SecondBrainReflectReport(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    schema_name: Literal["second_brain_reflect_report"] = "second_brain_reflect_report"
    schema_version: str = "phase07.v1"
    contract_version: str = "phase07.v1"
    notes_count: int = Field(ge=0)
    links_count: int = Field(ge=0)
    stale_handoffs: list[str] = Field(default_factory=list, max_length=16)
    orphan_notes: list[str] = Field(default_factory=list, max_length=32)
    stale_notes: list[str] = Field(default_factory=list, max_length=32)
    patterns: list[ReflectPattern] = Field(default_factory=list, max_length=16)
    proposed_actions: list[str] = Field(default_factory=list, max_length=16)

    @field_validator("stale_handoffs", "orphan_notes", "stale_notes", "proposed_actions")
    @classmethod
    def normalize_reflect_lists(cls, value: list[str]) -> list[str]:
        return _clean_strings(value)


class SecondBrainUpdateReport(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    schema_name: Literal["second_brain_update_report"] = "second_brain_update_report"
    schema_version: str = "phase07.v1"
    contract_version: str = "phase07.v1"
    run_id: str = Field(min_length=8, max_length=80)
    update_kind: str = Field(min_length=3, max_length=80)
    status: str = Field(min_length=3, max_length=80)
    dedupe_key: str | None = Field(default=None, max_length=128)
    source_hash: str | None = Field(default=None, max_length=128)
    accepted_atoms: list[str] = Field(default_factory=list, max_length=32)
    skipped_atoms: list[str] = Field(default_factory=list, max_length=32)
    created_notes: list[str] = Field(default_factory=list, max_length=32)
    updated_notes: list[str] = Field(default_factory=list, max_length=32)
    created_links: list[str] = Field(default_factory=list, max_length=64)
    updated_mocs: list[str] = Field(default_factory=list, max_length=16)
    warnings: list[str] = Field(default_factory=list, max_length=16)
    source_refs: list[SourceRef] = Field(default_factory=list, max_length=32)

    @field_validator(
        "accepted_atoms",
        "skipped_atoms",
        "created_notes",
        "updated_notes",
        "created_links",
        "updated_mocs",
        "warnings",
    )
    @classmethod
    def normalize_report_lists(cls, value: list[str]) -> list[str]:
        return _clean_strings(value)

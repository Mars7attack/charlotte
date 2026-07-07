from __future__ import annotations

from charlotte.config.settings import get_settings
from charlotte.second_brain.store import SecondBrainStore


def test_second_brain_boot_search_and_update() -> None:
    settings = get_settings()
    store = SecondBrainStore(settings.second_brain_path)

    boot = store.boot()
    result = store.update(
        title="RUN Smoke Charlotte",
        summary="Observable run completed.",
        tags=["phase-01"],
        handoff_lines=["# RUN Smoke Charlotte", "", "- Observable run completed."],
    )
    search = store.search("Observable", limit=1)

    assert "notes_index" in boot
    assert result.status == "created"
    assert search[0]["title"] == "RUN Smoke Charlotte"


def test_second_brain_ras_gate_skips_empty_summary() -> None:
    settings = get_settings()
    store = SecondBrainStore(settings.second_brain_path)
    result = store.update(title="RUN Empty", summary="", tags=[], handoff_lines=["# empty"])

    assert result.status == "skipped"


def test_second_brain_boot_creates_phase07_structure_and_verifies_store() -> None:
    settings = get_settings()
    store = SecondBrainStore(settings.second_brain_path)

    boot = store.boot()
    verification = store.verify_store()

    assert boot["state_of_the_union"].endswith("system/state-of-the-union.md")
    assert verification["ok"] is True
    assert verification["notes_count"] >= 4


def test_second_brain_reflect_reports_patterns() -> None:
    settings = get_settings()
    store = SecondBrainStore(settings.second_brain_path)
    store.boot()
    store.write_note(
        {
            "note_key": "pattern-test-one",
            "note_type": "pattern",
            "title": "Pattern Test One",
            "status": "active",
            "file_path": "",
            "frontmatter": {},
            "content_markdown": "Shared integration pattern for repeated flows.",
            "summary": "Shared integration pattern for repeated flows.",
            "tags": ["pattern"],
            "source_atom_ids": [],
            "source_refs": [],
            "content_hash": "hash-pattern-one",
            "linked_moc_keys": [],
        }
    )
    store.write_note(
        {
            "note_key": "pattern-test-two",
            "note_type": "pattern",
            "title": "Pattern Test Two",
            "status": "active",
            "file_path": "",
            "frontmatter": {},
            "content_markdown": "Another repeated integration pattern worth keeping.",
            "summary": "Another repeated integration pattern worth keeping.",
            "tags": ["pattern"],
            "source_atom_ids": [],
            "source_refs": [],
            "content_hash": "hash-pattern-two",
            "linked_moc_keys": [],
        }
    )
    store.write_note(
        {
            "note_key": "pattern-test-three",
            "note_type": "pattern",
            "title": "Pattern Test Three",
            "status": "active",
            "file_path": "",
            "frontmatter": {},
            "content_markdown": "Third repeated integration pattern to trigger reflect.",
            "summary": "Third repeated integration pattern to trigger reflect.",
            "tags": ["pattern"],
            "source_atom_ids": [],
            "source_refs": [],
            "content_hash": "hash-pattern-three",
            "linked_moc_keys": [],
        }
    )

    report = store.reflect()

    assert report["notes_count"] >= 3
    assert report["patterns"]

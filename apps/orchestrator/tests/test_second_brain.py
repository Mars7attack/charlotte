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

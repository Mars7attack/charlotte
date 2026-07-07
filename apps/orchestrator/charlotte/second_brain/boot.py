from __future__ import annotations

from pathlib import Path

from charlotte.second_brain.contracts import SecondBrainBootContext


def build_boot_context(
    *,
    conventions_path: Path,
    state_of_the_union_path: Path,
    briefing_path: Path,
    invariants_path: Path,
    handoff_paths: list[Path],
    note_refs: list[str],
    warnings: list[str] | None = None,
) -> dict[str, object]:
    return SecondBrainBootContext(
        conventions=conventions_path.read_text(encoding="utf-8").strip(),
        state_of_the_union=state_of_the_union_path.read_text(encoding="utf-8").strip(),
        briefing=briefing_path.read_text(encoding="utf-8").strip(),
        invariants=invariants_path.read_text(encoding="utf-8").strip(),
        handoffs=[path.read_text(encoding="utf-8").strip() for path in handoff_paths],
        note_refs=note_refs,
        warnings=warnings or [],
    ).model_dump(mode="json")

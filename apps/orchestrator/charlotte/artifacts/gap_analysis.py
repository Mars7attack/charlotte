from __future__ import annotations


def summarize_missing_sources(
    *,
    required_labels: list[str],
    available_labels: list[str],
) -> list[str]:
    available = {label.strip() for label in available_labels if label and label.strip()}
    missing: list[str] = []
    for label in required_labels:
        normalized = label.strip()
        if not normalized or normalized in available:
            continue
        missing.append(normalized)
    return missing

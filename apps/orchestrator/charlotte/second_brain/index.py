from __future__ import annotations

from typing import Any

from charlotte.second_brain.store import SecondBrainStore


def rebuild_store_index(store: SecondBrainStore) -> dict[str, int]:
    return store.rebuild_index()


def verify_store_index(store: SecondBrainStore) -> dict[str, Any]:
    return store.verify_store()

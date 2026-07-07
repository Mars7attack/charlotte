from __future__ import annotations

from typing import Any

from charlotte.second_brain.store import SecondBrainStore


class SecondBrainAdapter:
    def __init__(self, store: SecondBrainStore) -> None:
        self.store = store

    def boot(self) -> dict[str, str]:
        return self.store.boot()

    def build_boot_context(self, *, max_handoffs: int = 3) -> dict[str, object]:
        return self.store.build_boot_context(max_handoffs=max_handoffs)

    def search(self, query: str, *, limit: int = 3) -> list[dict[str, Any]]:
        return self.store.search(query, limit=limit, link_depth=1)

    def verify_store(self) -> dict[str, Any]:
        return self.store.verify_store()

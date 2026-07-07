from __future__ import annotations

import fnmatch
from dataclasses import dataclass
from pathlib import Path


DEFAULT_IGNORE = {
    ".git",
    ".charlotte",
    "node_modules",
    ".next",
    ".venv",
    "__pycache__",
    "*.pyc",
}


@dataclass(slots=True)
class InspectedFile:
    path: str
    size_bytes: int
    preview: str
    binary: bool


class RepoExplorer:
    def __init__(self, repo_root: Path, *, max_file_bytes: int = 200_000, preview_bytes: int = 8_000) -> None:
        self.repo_root = repo_root.resolve()
        self.max_file_bytes = max_file_bytes
        self.preview_bytes = preview_bytes

    def inspect_tree(self, target: str = ".", *, limit: int = 200) -> list[str]:
        root = self._safe_path(target)
        paths: list[str] = []
        for path in sorted(root.rglob("*") if root.is_dir() else [root]):
            if self._ignored(path):
                continue
            paths.append(str(path.relative_to(self.repo_root)))
            if len(paths) >= limit:
                break
        return paths

    def list_files(self, target: str = ".", *, limit: int = 200) -> list[str]:
        root = self._safe_path(target)
        files: list[str] = []
        for path in sorted(root.rglob("*") if root.is_dir() else [root]):
            if self._ignored(path) or not path.is_file():
                continue
            files.append(str(path.relative_to(self.repo_root)))
            if len(files) >= limit:
                break
        return files

    def read_file(self, path: str) -> InspectedFile:
        file_path = self._safe_path(path)
        if not file_path.is_file() or file_path.is_symlink():
            raise RuntimeError("Repo read expects a regular file inside the repo.")
        raw = file_path.read_bytes()
        binary = b"\0" in raw[:1024]
        if len(raw) > self.max_file_bytes:
            preview_raw = raw[: self.preview_bytes]
        else:
            preview_raw = raw[: self.preview_bytes]
        return InspectedFile(
            path=str(file_path.relative_to(self.repo_root)),
            size_bytes=len(raw),
            preview="" if binary else preview_raw.decode("utf-8", errors="replace"),
            binary=binary,
        )

    def search_text(self, query: str, target: str = ".", *, limit: int = 50) -> list[dict[str, object]]:
        results: list[dict[str, object]] = []
        for relative_path in self.list_files(target, limit=500):
            if len(results) >= limit:
                break
            file_info = self.read_file(relative_path)
            if file_info.binary:
                continue
            for line_number, line in enumerate(file_info.preview.splitlines(), start=1):
                if query.lower() not in line.lower():
                    continue
                results.append({"path": relative_path, "line": line_number, "preview": line[:500]})
                if len(results) >= limit:
                    break
        return results

    def summarize_conventions(self, files: list[InspectedFile]) -> dict[str, object]:
        names = {Path(item.path).name for item in files}
        languages = sorted({Path(item.path).suffix.lstrip(".") for item in files if Path(item.path).suffix})
        return {
            "files_sampled": [item.path for item in files],
            "languages": languages,
            "has_prisma": "schema.prisma" in names,
            "has_pyproject": "pyproject.toml" in names,
            "has_package_json": "package.json" in names,
        }

    def _safe_path(self, target: str) -> Path:
        raw = Path(target)
        if raw.is_absolute():
            raise RuntimeError("Absolute repo paths are refused.")
        candidate = (self.repo_root / raw).resolve()
        if self.repo_root not in candidate.parents and candidate != self.repo_root:
            raise RuntimeError("Repo path escape detected.")
        return candidate

    def _ignored(self, path: Path) -> bool:
        parts = set(path.relative_to(self.repo_root).parts)
        if parts.intersection({".git", ".charlotte", "node_modules", ".next", ".venv", "__pycache__"}):
            return True
        return any(fnmatch.fnmatch(path.name, pattern) for pattern in DEFAULT_IGNORE)

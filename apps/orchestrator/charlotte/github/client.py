from __future__ import annotations

import base64
from dataclasses import dataclass
from typing import Any

import httpx

from charlotte.github.policy import validate_github_write


@dataclass(slots=True)
class GitHubClient:
    token: str | None = None
    base_url: str = "https://api.github.com"

    def _headers(self) -> dict[str, str]:
        headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def read_repo(self, owner: str, repo: str) -> dict[str, Any]:
        return self._request("GET", f"/repos/{owner}/{repo}")

    def read_pull_request(self, owner: str, repo: str, number: int) -> dict[str, Any]:
        return self._request("GET", f"/repos/{owner}/{repo}/pulls/{number}")

    def read_pull_files(self, owner: str, repo: str, number: int) -> dict[str, Any]:
        return self._request("GET", f"/repos/{owner}/{repo}/pulls/{number}/files")

    def create_branch(self, owner: str, repo: str, branch_name: str, sha: str) -> dict[str, Any]:
        validate_github_write(branch_name=branch_name)
        return self._request("POST", f"/repos/{owner}/{repo}/git/refs", json={"ref": f"refs/heads/{branch_name}", "sha": sha})

    def commit_files(
        self,
        owner: str,
        repo: str,
        *,
        branch_name: str,
        message: str,
        files: list[dict[str, Any]],
    ) -> dict[str, Any]:
        validate_github_write(branch_name=branch_name)
        committed: list[dict[str, Any]] = []
        for file_payload in files:
            path = str(file_payload.get("path") or "").strip().lstrip("/")
            content = str(file_payload.get("content") or "")
            if not path:
                raise RuntimeError("GitHub commit file path is required.")
            response = self._request(
                "PUT",
                f"/repos/{owner}/{repo}/contents/{path}",
                json={
                    "message": message,
                    "content": base64.b64encode(content.encode("utf-8")).decode("ascii"),
                    "branch": branch_name,
                    **({"sha": str(file_payload["sha"])} if file_payload.get("sha") else {}),
                },
            )
            committed.append({"path": path, "operation": response})
        return {"status": "completed" if self.token else "dry_run", "files": committed}

    def comment_pr(self, owner: str, repo: str, number: int, body: str) -> dict[str, Any]:
        return self._request("POST", f"/repos/{owner}/{repo}/issues/{number}/comments", json={"body": body})

    def open_or_update_pr(self, owner: str, repo: str, *, branch_name: str, base: str, title: str, body: str) -> dict[str, Any]:
        validate_github_write(branch_name=branch_name)
        return self._request(
            "POST",
            f"/repos/{owner}/{repo}/pulls",
            json={"head": branch_name, "base": base, "title": title, "body": body},
        )

    def _request(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        if not self.token:
            return {"status": "dry_run", "reason": "GITHUB_TOKEN is not configured.", "method": method, "path": path}
        with httpx.Client(base_url=self.base_url, headers=self._headers(), timeout=20) as client:
            response = client.request(method, path, **kwargs)
            response.raise_for_status()
            return {"status": "completed", "payload": response.json() if response.content else {}}

from __future__ import annotations


def test_post_runs_creates_goal_control_plane_run_and_enqueues_job(client, monkeypatch) -> None:
    enqueued: list[str] = []
    monkeypatch.setattr("charlotte.api.routes_runs.start_run.send", lambda run_id: enqueued.append(run_id))

    response = client.post(
        "/runs",
        json={
          "title": "Smoke Charlotte",
          "initial_prompt": "Creer un mini-SaaS pour transformer des cours en fiches de revision.",
        },
    )

    assert response.status_code == 202
    payload = response.json()
    assert payload["status"] == "created"
    assert enqueued == [payload["run_id"]]

    detail = client.get(f"/runs/{payload['run_id']}")
    assert detail.status_code == 200
    body = detail.json()
    assert body["run"]["title"] == "Smoke Charlotte"
    assert body["run"]["mode"] == "goal_control_plane"
    assert body["trigger_count"] == 0

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from charlotte.config.settings import Settings
from charlotte.llm.model_router import ModelRouter, RoutedChatResult
from charlotte.persistence.models import Agent


PROJECT_DIRECTOR_SLUG = "project_director"


def ensure_project_director_agent(session: Session, settings: Settings) -> Agent:
    agent = session.scalar(select(Agent).where(Agent.slug == PROJECT_DIRECTOR_SLUG))
    if agent:
        return agent

    config = settings.agents_config["agents"][PROJECT_DIRECTOR_SLUG]
    agent = Agent(
        slug=PROJECT_DIRECTOR_SLUG,
        label=config["label"],
        role=config["role"],
        is_active=bool(config.get("enabled", True)),
        config=config,
    )
    session.add(agent)
    session.flush()
    return agent


@dataclass(slots=True)
class ProjectDirectorResult:
    model_call_id: str
    content: str
    model: str
    input_tokens: int | None
    output_tokens: int | None
    latency_ms: int


class ProjectDirectorAgent:
    def __init__(self, *, settings: Settings, model_router: ModelRouter) -> None:
        self.settings = settings
        self.model_router = model_router

    def run(
        self,
        *,
        run_id: str,
        goal_id: str,
        agent_id: str,
        agent_session_id: str,
        context_pack_id: str,
        initial_prompt: str,
        context_pack: str,
    ) -> ProjectDirectorResult:
        prompt_path = self.settings.repo_root / str(
            self.settings.agents_config["agents"][PROJECT_DIRECTOR_SLUG]["prompt_path"]
        )
        system_prompt = prompt_path.read_text(encoding="utf-8")
        response: RoutedChatResult = self.model_router.chat_for_agent(
            run_id=run_id,
            goal_id=goal_id,
            context_pack_id=context_pack_id,
            agent_id=agent_id,
            agent_session_id=agent_session_id,
            role=PROJECT_DIRECTOR_SLUG,
            messages=[
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": f"Initial prompt:\n{initial_prompt}\n\nContext Pack:\n{context_pack}",
                },
            ],
        )
        return ProjectDirectorResult(
            model_call_id=response.model_call_id,
            content=response.content,
            model=response.model,
            input_tokens=response.input_tokens,
            output_tokens=response.output_tokens,
            latency_ms=response.latency_ms,
        )

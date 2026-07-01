from __future__ import annotations

import logging

import dramatiq

from charlotte.config.settings import get_settings
from charlotte.graph.bootstrap_observable_run import build_bootstrap_observable_run_graph
from charlotte.graph.nodes import BootstrapObservableNodes
from charlotte.persistence.db import SessionLocal
from charlotte.persistence.models import Run, RunStatus
from charlotte.workers.broker import broker

logger = logging.getLogger(__name__)
settings = get_settings()


@dramatiq.actor(broker=broker, queue_name="runs", max_retries=0)
def start_run(run_id: str) -> None:
    logger.info("start_run.begin", extra={"run_id": run_id})
    with SessionLocal() as session:
        nodes = BootstrapObservableNodes(session=session, settings=settings)
        graph = build_bootstrap_observable_run_graph(nodes)
        try:
            graph.invoke({"run_id": run_id})
        except Exception as exc:
            logger.exception("start_run.error", extra={"run_id": run_id})
            run = session.get(Run, run_id)
            if not run or run.status != RunStatus.FAILED:
                nodes.fail_run(
                    run_id=run_id,
                    goal_id=None,
                    reason="worker_error",
                    error_payload={"message": str(exc)},
                )
            return
    logger.info("start_run.success", extra={"run_id": run_id})

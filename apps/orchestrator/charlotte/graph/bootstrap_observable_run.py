from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from charlotte.graph.nodes import BootstrapObservableNodes
from charlotte.graph.state import RunGraphState


def build_bootstrap_observable_run_graph(nodes: BootstrapObservableNodes):
    graph = StateGraph(RunGraphState)
    node_order = [
        ("load_run", nodes.load_run, "mark_goal_in_progress"),
        ("mark_goal_in_progress", nodes.mark_goal_in_progress, "create_context_pack"),
        ("create_context_pack", nodes.create_context_pack, "call_project_director"),
        ("call_project_director", nodes.call_project_director, "run_sandbox_smoke"),
        ("run_sandbox_smoke", nodes.run_sandbox_smoke, "write_second_brain_run_atom"),
        ("write_second_brain_run_atom", nodes.write_second_brain_run_atom, "persist_metrics"),
        ("persist_metrics", nodes.persist_metrics, "finish_run"),
        ("finish_run", nodes.finish_run, None),
    ]
    for node_name, handler, next_node_name in node_order:
        graph.add_node(
            node_name,
            nodes.checkpoints.wrap_node(
                graph_name="bootstrap_observable_run",
                node_name=node_name,
                next_node_name=next_node_name,
                handler=handler,
            ),
        )

    node_names = {node_name for node_name, _, _ in node_order}
    graph.add_conditional_edges(
        START,
        nodes.checkpoints.resume_router(default_node_name="load_run", node_names=node_names),
        {node_name: node_name for node_name in node_names},
    )
    graph.add_edge("load_run", "mark_goal_in_progress")
    graph.add_edge("mark_goal_in_progress", "create_context_pack")
    graph.add_edge("create_context_pack", "call_project_director")
    graph.add_edge("call_project_director", "run_sandbox_smoke")
    graph.add_edge("run_sandbox_smoke", "write_second_brain_run_atom")
    graph.add_edge("write_second_brain_run_atom", "persist_metrics")
    graph.add_edge("persist_metrics", "finish_run")
    graph.add_edge("finish_run", END)

    return graph.compile()

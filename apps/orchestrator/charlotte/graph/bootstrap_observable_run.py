from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from charlotte.graph.nodes import BootstrapObservableNodes
from charlotte.graph.state import RunGraphState


def build_bootstrap_observable_run_graph(nodes: BootstrapObservableNodes):
    graph = StateGraph(RunGraphState)
    graph.add_node("load_run", nodes.load_run)
    graph.add_node("mark_goal_in_progress", nodes.mark_goal_in_progress)
    graph.add_node("create_context_pack", nodes.create_context_pack)
    graph.add_node("call_project_director", nodes.call_project_director)
    graph.add_node("run_sandbox_smoke", nodes.run_sandbox_smoke)
    graph.add_node("write_second_brain_run_atom", nodes.write_second_brain_run_atom)
    graph.add_node("persist_metrics", nodes.persist_metrics)
    graph.add_node("finish_run", nodes.finish_run)

    graph.add_edge(START, "load_run")
    graph.add_edge("load_run", "mark_goal_in_progress")
    graph.add_edge("mark_goal_in_progress", "create_context_pack")
    graph.add_edge("create_context_pack", "call_project_director")
    graph.add_edge("call_project_director", "run_sandbox_smoke")
    graph.add_edge("run_sandbox_smoke", "write_second_brain_run_atom")
    graph.add_edge("write_second_brain_run_atom", "persist_metrics")
    graph.add_edge("persist_metrics", "finish_run")
    graph.add_edge("finish_run", END)

    return graph.compile()

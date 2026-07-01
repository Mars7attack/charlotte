from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from charlotte.graph.nodes import GoalControlPlaneNodes
from charlotte.graph.state import RunGraphState


def build_goal_control_plane_run_graph(nodes: GoalControlPlaneNodes):
    graph = StateGraph(RunGraphState)
    node_order = [
        ("load_run_state", nodes.load_run_state, "create_or_load_global_goal"),
        ("create_or_load_global_goal", nodes.create_or_load_global_goal, "project_director_decompose_goals"),
        ("project_director_decompose_goals", nodes.project_director_decompose_goals, "persist_child_goals"),
        ("persist_child_goals", nodes.persist_child_goals, "evaluate_goals"),
        ("evaluate_goals", nodes.evaluate_goals, "derive_triggers"),
        ("derive_triggers", nodes.derive_triggers, "coordinate_actions"),
        ("coordinate_actions", nodes.coordinate_actions, "dispatch_next_action"),
        ("dispatch_next_action", nodes.dispatch_next_action, "open_minimal_work_session"),
        ("open_minimal_work_session", nodes.open_minimal_work_session, "propose_minimal_decision"),
        ("propose_minimal_decision", nodes.propose_minimal_decision, "update_role_snapshot"),
        ("update_role_snapshot", nodes.update_role_snapshot, "persist_metrics"),
        ("persist_metrics", nodes.persist_metrics, "finish_or_pause_control_loop"),
        ("finish_or_pause_control_loop", nodes.finish_or_pause_control_loop, None),
    ]
    for node_name, handler, next_node_name in node_order:
        graph.add_node(
            node_name,
            nodes.checkpoints.wrap_node(
                graph_name="goal_control_plane_run",
                node_name=node_name,
                next_node_name=next_node_name,
                handler=handler,
            ),
        )

    node_names = {node_name for node_name, _, _ in node_order}
    graph.add_conditional_edges(
        START,
        nodes.checkpoints.resume_router(default_node_name="load_run_state", node_names=node_names),
        {node_name: node_name for node_name in node_names},
    )
    graph.add_edge("load_run_state", "create_or_load_global_goal")
    graph.add_edge("create_or_load_global_goal", "project_director_decompose_goals")
    graph.add_edge("project_director_decompose_goals", "persist_child_goals")
    graph.add_edge("persist_child_goals", "evaluate_goals")
    graph.add_edge("evaluate_goals", "derive_triggers")
    graph.add_edge("derive_triggers", "coordinate_actions")
    graph.add_edge("coordinate_actions", "dispatch_next_action")
    graph.add_edge("dispatch_next_action", "open_minimal_work_session")
    graph.add_edge("open_minimal_work_session", "propose_minimal_decision")
    graph.add_edge("propose_minimal_decision", "update_role_snapshot")
    graph.add_edge("update_role_snapshot", "persist_metrics")
    graph.add_edge("persist_metrics", "finish_or_pause_control_loop")
    graph.add_edge("finish_or_pause_control_loop", END)

    return graph.compile()

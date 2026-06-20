from langgraph.graph import StateGraph, END

from app.agents.state import AgentState
from app.agents.nodes.profiling import profiling_node
from app.agents.nodes.retrieval import retrieval_node
from app.agents.nodes.planning import planning_node
from app.agents.nodes.audit import audit_node


def should_retry_or_end(state: AgentState) -> str:
    """Conditional edge: decide whether to retry planning or end the workflow."""
    if state.get("status") == "planning":
        return "planning"
    if state.get("status") == "error":
        return END
    if state.get("status") == "complete":
        # Check if user approval needed (interrupt pattern)
        if state.get("approved") is None:
            return "interrupt"
        return END
    return END


def build_workflow() -> StateGraph:
    """Build the travel planning agent workflow.

    Workflow stages:
    profiling -> retrieval -> planning -> audit -> [retry?] -> complete

    Returns:
        A compiled StateGraph ready for invocation with agent state.
    """
    workflow = StateGraph(AgentState)

    # Add nodes
    workflow.add_node("profiling", profiling_node)
    workflow.add_node("retrieval", retrieval_node)
    workflow.add_node("planning", planning_node)
    workflow.add_node("audit", audit_node)

    # Set entry point
    workflow.set_entry_point("profiling")

    # Add edges for the main pipeline
    workflow.add_edge("profiling", "retrieval")
    workflow.add_edge("retrieval", "planning")
    workflow.add_edge("planning", "audit")

    # Conditional edge from audit: retry, end, or interrupt
    workflow.add_conditional_edges(
        "audit",
        should_retry_or_end,
        {
            "planning": "planning",
            END: END,
            "interrupt": END,
        }
    )

    return workflow

"""The workflow of docs/plan.md section 4. Every route is set in code, never by the model."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from pathlib import Path
from uuid import uuid4

from langgraph.graph import END, START, StateGraph

from flagpoint import nodes_model, nodes_tools, paths
from flagpoint.config import V1_BUDGET, AgentBudget, load_settings
from flagpoint.errors import FlagpointError
from flagpoint.fake_llm import ScriptedLLM
from flagpoint.llm import GatewayLLM
from flagpoint.outcome import Outcome
from flagpoint.tools import READ_TOOLS
from flagpoint.trace import TraceWriter
from flagpoint.workflow_state import Context, Model, WorkflowState

AGENT_VERSION = "v1"
# Node name -> (function, the nodes it may route to).
NODES = {
    "scope": (nodes_tools.scope, ["seed", "finish"]),
    "seed": (nodes_tools.seed, ["model", "finish"]),
    "model": (nodes_model.model, ["model", "guard", "validate", "repair", "finish"]),
    "guard": (nodes_tools.guard, ["model", "execute", "finish"]),
    "execute": (nodes_tools.execute, ["model", "finish"]),
    "validate": (nodes_model.validate, ["reachability", "repair", "finish"]),
    "reachability": (nodes_model.reachability, ["repair", "finish"]),
    "repair": (nodes_model.repair, ["model"]),
    "finish": (nodes_model.finish, ["end"]),
}


def build_graph(ctx: Context):
    def tracked(name: str, node: Callable) -> Callable:
        def step(s: WorkflowState) -> dict:
            ctx.latest = s
            s["steps"].append(name)
            s.update(node(ctx, s))
            return dict(s)
        return step

    graph = StateGraph(WorkflowState)
    for name, (node, _) in NODES.items():
        graph.add_node(name, tracked(name, node))
    graph.add_edge(START, "scope")
    for name, (_, destinations) in NODES.items():
        graph.add_conditional_edges(name, lambda s: s["route"],
                                    {d: (END if d == "end" else d) for d in destinations})
    return graph.compile()


def _initial_state(project: str, feature: str, hint: str | None, mode: str,
                   disabled: list[str]) -> WorkflowState:
    return WorkflowState(
        run_id=uuid4().hex, project=project, feature=feature, hint=hint, mode=mode,
        agent_version=AGENT_VERSION, messages=[], evidence_ledger={}, model_turns=0, tool_calls=0,
        draft=None, validation_errors=[], status="running", halt_reason=None, approval=None,
        steps=[], action=None, route="scope", calls={}, model_retry=0, repairs=0,
        empty_replies=0, tools_closed=False, disabled_tools=disabled)


def run_agent(project: str, feature: str, hint: str | None = None, *, mode: str = "offline",
              llm: Model | None = None, budget: AgentBudget = V1_BUDGET,
              trace_dir: Path | None = None, disabled_tools: Sequence[str] = (),
              progress: Callable[[str], None] | None = None) -> Outcome:
    """Investigate one feature of one project. Failures end with a status and a trace.

    Without `llm`, offline mode uses the scripted model and live mode the gateway. The
    gateway settings are read only when a model turn is about to be made. A tool named in
    `disabled_tools` answers that it is unavailable, and lowers the service level.
    """
    if unknown := set(disabled_tools) - set(READ_TOOLS):
        raise ValueError(f"not read tools: {sorted(unknown)}")
    state = _initial_state(project, feature, hint, mode, sorted(disabled_tools))
    trace = TraceWriter((trace_dir or paths.LOGS_DIR) / f"{state['run_id']}.jsonl",
                        state["run_id"], mode, budget, progress)

    def connect() -> Model:
        if llm is not None:
            return llm
        if mode == "offline":
            return ScriptedLLM()
        settings = load_settings()
        if settings.llm_api_key:
            trace.add_secret(settings.llm_api_key.get_secret_value())
        return GatewayLLM(settings)

    ctx = Context(budget, trace, connect)
    try:
        state = build_graph(ctx).invoke(state, config={"recursion_limit": 100})
    except Exception as error:
        state = ctx.latest or state  # with the counters as far as the run got
        reason = str(error) if isinstance(error, FlagpointError) else "Unexpected failure."
        state.update(status="internal_error", draft=None, halt_reason=reason)
        trace.event("finish", "internal_error", state, reason=reason)
    finally:
        trace.close()
    return Outcome(state, trace.path)

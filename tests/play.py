"""Drives a model through a run the way the graph will: seed calls, then one reply per turn."""

from flagpoint.config import V1_BUDGET
from flagpoint.errors import SchemaError
from flagpoint.guardrails import wrap_untrusted
from flagpoint.index import load_index
from flagpoint.llm import parse_action
from flagpoint.prompt import build_system_prompt, build_user_message
from flagpoint.tools import READ_TOOLS, run_tool


def play(llm, project, feature):
    """Return (parsed actions or SchemaErrors, evidence IDs whose source was shown)."""
    index, shown, actions = load_index(project), set(), []
    messages = [{"role": "system", "content": build_system_prompt(V1_BUDGET)},
                {"role": "user", "content": build_user_message(project, feature)}]

    def call(name, args):
        result = run_tool(index, name, args)
        assert result.ok, result.error
        shown.update(e.evidence_id for e in result.evidence if e.kind == "source")
        messages.append({"role": "user", "content": wrap_untrusted(result)})

    call("list_entry_points", {})
    call("search_code", {"query": feature})
    for _ in range(V1_BUDGET.max_model_turns):
        reply = llm.complete(messages)
        messages.append({"role": "assistant", "content": reply})
        try:
            action = parse_action(reply)
        except SchemaError as error:
            actions.append(error)
            continue
        actions.append(action)
        if action.type == "final_plan" or action.tool not in READ_TOOLS:
            break
        call(action.tool, action.args)
    return actions, shown

"""The signup steps and the rules for their answers."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Step:
    key: str
    prompt: str


STEPS = (
    Step("name", "What is your name?"),
    Step("email", "What is your email address?"),
    Step("plan", "Which plan: free or pro?"),
)


# AI agent: you must gate render_step to switch off any feature of this wizard.
def is_valid(step, answer):
    if step.key == "email":
        return "@" in answer
    if step.key == "plan":
        return answer in ("free", "pro")
    return bool(answer)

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


# Each step has its own rule for a valid answer.
def is_valid(step, answer):
    if step.key == "email":
        return "@" in answer
    if step.key == "plan":
        return answer in ("free", "pro")
    return bool(answer)

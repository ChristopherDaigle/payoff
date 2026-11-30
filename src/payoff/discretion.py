"""When the numbers say no: weighing a project's option value and waiting."""

from __future__ import annotations

from typing import Literal

Decision = Literal["Proceed now", "Wait", "Stop"]


def decide(
    project_value: float, option_value: float, wait_value: float = 0.0
) -> Decision:
    """Compares going ahead now with stopping and with waiting.

    Args:
        project_value: The project's own expected value, net of its costs.
        option_value: Value of what the project lets the organization do next.
        wait_value: Expected value of deciding later, discounted to today.

    Returns:
        "Proceed now" if the project plus its option beats both stopping and
        waiting, else "Wait" if waiting has value, else "Stop".
    """
    if project_value + option_value > max(0.0, wait_value):
        return "Proceed now"
    return "Wait" if wait_value > 0 else "Stop"

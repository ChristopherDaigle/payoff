"""payoff: decide whether an AI system is worth using, and how to review it.

Prices every outcome of a system whose output people review in part, finds
the best review threshold within capacity, works out the payback on the
build, shows which inputs to measure first, and turns reviewer measurements
into rates.
"""

from payoff.discretion import decide
from payoff.measure import (
    Range,
    SensitivityRow,
    Simulation,
    beta_posterior_mean,
    cost_of_minutes,
    implied_error_rate,
    seeded_errors_needed,
    sensitivity,
    simulate,
    value_of_information,
    wilson_interval,
)
from payoff.model import (
    Params,
    RoutingPoint,
    advantage,
    best_within_capacity,
    break_even_accuracy_full_automation,
    break_even_accuracy_review_all,
    capacity_value,
    evaluate,
    expected_value_by_hand,
    expected_value_full_automation,
    expected_value_review_all,
    net_value,
    normal_cdf,
    payback_months,
)

__all__ = [
    "Params",
    "Range",
    "RoutingPoint",
    "SensitivityRow",
    "Simulation",
    "advantage",
    "best_within_capacity",
    "beta_posterior_mean",
    "break_even_accuracy_full_automation",
    "break_even_accuracy_review_all",
    "capacity_value",
    "cost_of_minutes",
    "decide",
    "evaluate",
    "expected_value_by_hand",
    "expected_value_full_automation",
    "expected_value_review_all",
    "implied_error_rate",
    "net_value",
    "normal_cdf",
    "payback_months",
    "seeded_errors_needed",
    "sensitivity",
    "simulate",
    "value_of_information",
    "wilson_interval",
]

__version__ = "0.1.1"

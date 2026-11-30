"""Expected value of an AI system whose output people review in part.

A model scores each item for confidence. Items scoring at or above a
threshold go straight through; the rest go to a person, who confirms correct
drafts, fixes the wrong ones they catch, and now and then changes a correct
draft into a wrong one. Every quantity is per item, in whatever money unit the
inputs use.

The confidence score is modeled as normal with unit variance: mean
``separation`` for correct outputs and mean 0 for wrong ones.
"""

from __future__ import annotations

import dataclasses
import math

_RATES = ("accuracy", "catch_rate", "overturn_rate", "capacity")
_HALVINGS = 60  # Bisection steps for the cut-off that fills capacity.


@dataclasses.dataclass(frozen=True)
class Params:
    """Inputs for one system. Money inputs share one unit, such as dollars.

    Attributes:
        value: Value of one correct output.
        error_cost: Cost of an error that reaches the outcome, on top of the
            value lost.
        hand_cost: Cost of a person doing one item from scratch.
        confirm_cost: Cost of a person confirming a correct draft.
        fix_cost: Cost of a person fixing a wrong draft.
        accuracy: Share of outputs that are right, from 0 to 1.
        separation: How well confidence tells right from wrong, in standard
            deviations. Zero means the score carries no information.
        catch_rate: Share of wrong drafts a reviewer catches.
        overturn_rate: Share of correct drafts a reviewer changes to wrong.
        capacity: Share of items people can review.
        run_cost: Cost of running the system, per item.
    """

    value: float
    error_cost: float
    hand_cost: float
    confirm_cost: float
    fix_cost: float
    accuracy: float
    separation: float
    catch_rate: float
    overturn_rate: float = 0.0
    capacity: float = 1.0
    run_cost: float = 0.0

    def __post_init__(self) -> None:
        """Rejects inputs that are not finite, negative, or out of range."""
        for field in dataclasses.fields(self):
            x = getattr(self, field.name)
            if isinstance(x, bool) or not isinstance(x, (int, float)):
                raise TypeError(f"{field.name} must be a number, got {x!r}")
            if not math.isfinite(x) or x < 0:
                raise ValueError(f"{field.name} must be finite and >= 0")
        for name in _RATES:
            if getattr(self, name) > 1:
                raise ValueError(f"{name} must be between 0 and 1")

    def replace(self, **changes: float) -> Params:
        """Returns a copy with some inputs changed."""
        return dataclasses.replace(self, **changes)


@dataclasses.dataclass(frozen=True)
class RoutingPoint:
    """Outcome of routing at one confidence threshold.

    Attributes:
        threshold: Items scoring at or above this go straight through.
        share_reviewed: Share of items sent to a person.
        expected_value: Expected value per item, net of all costs.
        error_share_in_queue: Share of reviewed items whose draft is wrong.
        error_rate: Share of items whose error reaches the outcome.
    """

    threshold: float
    share_reviewed: float
    expected_value: float
    error_share_in_queue: float
    error_rate: float


def normal_cdf(z: float) -> float:
    """Returns the standard normal distribution function at z."""
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def evaluate(params: Params, threshold: float) -> RoutingPoint:
    """Evaluates routing at one threshold.

    Args:
        params: System inputs.
        threshold: Confidence score at or above which items skip review.

    Returns:
        The routing outcome at that threshold.
    """
    p = params
    right_reviewed = p.accuracy * normal_cdf(threshold - p.separation)
    wrong_reviewed = (1 - p.accuracy) * normal_cdf(threshold)
    right_through = p.accuracy - right_reviewed
    wrong_through = (1 - p.accuracy) - wrong_reviewed
    lost = p.error_cost + p.confirm_cost
    value = (
        right_through * p.value
        - wrong_through * p.error_cost
        + right_reviewed
        * (
            (1 - p.overturn_rate) * (p.value - p.confirm_cost)
            - p.overturn_rate * lost
        )
        + wrong_reviewed
        * (p.catch_rate * (p.value - p.fix_cost) - (1 - p.catch_rate) * lost)
        - p.run_cost
    )
    reviewed = right_reviewed + wrong_reviewed
    return RoutingPoint(
        threshold=threshold,
        share_reviewed=reviewed,
        expected_value=value,
        error_share_in_queue=wrong_reviewed / reviewed if reviewed else 0.0,
        error_rate=(
            wrong_through
            + wrong_reviewed * (1 - p.catch_rate)
            + right_reviewed * p.overturn_rate
        ),
    )


def expected_value_by_hand(params: Params) -> float:
    """Returns the expected value per item of the current, manual process."""
    return params.value - params.hand_cost


def expected_value_full_automation(params: Params) -> float:
    """Returns the expected value per item with no review at all."""
    p = params
    return p.accuracy * p.value - (1 - p.accuracy) * p.error_cost - p.run_cost


def expected_value_review_all(params: Params) -> float:
    """Returns the expected value per item when people review every item."""
    return evaluate(params, math.inf).expected_value


def break_even_accuracy_full_automation(params: Params) -> float:
    """Returns the accuracy at which full automation matches the manual process.

    Args:
        params: System inputs; accuracy is ignored.

    Returns:
        The break-even accuracy. Above 1 means no accuracy is enough.
    """
    p = params
    return 1 - (p.hand_cost - p.run_cost) / (p.value + p.error_cost)


def break_even_accuracy_review_all(params: Params) -> float | None:
    """Returns the accuracy at which reviewing everything matches manual work.

    Assumes review catches every error and overturns nothing.

    Args:
        params: System inputs; accuracy, catch and overturn rates are ignored.

    Returns:
        The break-even accuracy, where zero or less means any accuracy pays,
        or None if fixing a draft costs no more than confirming one.
    """
    p = params
    if p.fix_cost <= p.confirm_cost:
        return None
    return 1 - (p.hand_cost - p.run_cost - p.confirm_cost) / (
        p.fix_cost - p.confirm_cost
    )


def _grid(params: Params, steps: int) -> list[RoutingPoint]:
    """Returns routing outcomes at steps + 1 thresholds from -6 to sep + 6."""
    span = params.separation + 12.0
    return [evaluate(params, -6.0 + span * i / steps) for i in range(steps + 1)]


def _on_capacity(params: Params, capacity: float) -> RoutingPoint:
    """Returns the routing point that reviews exactly the given share."""
    low, high = -12.0, params.separation + 12.0
    for _ in range(_HALVINGS):
        mid = (low + high) / 2
        if evaluate(params, mid).share_reviewed > capacity:
            high = mid
        else:
            low = mid
    return evaluate(params, low)


def best_within_capacity(
    params: Params,
    *,
    steps: int = 400,
    exact: bool = True,
    capacity: float | None = None,
) -> RoutingPoint:
    """Finds the threshold with the highest expected value within capacity.

    Args:
        params: System inputs.
        steps: Number of grid intervals between thresholds -6 and sep + 6.
        exact: If True, also tries the threshold that reviews exactly the
            capacity, which the grid can step over. If False, the result
            matches the workbook's grid search.
        capacity: Review capacity to use instead of ``params.capacity``.

    Returns:
        The best routing point found.
    """
    cap = params.capacity if capacity is None else capacity
    best = max(
        (pt for pt in _grid(params, steps) if pt.share_reviewed <= cap + 1e-9),
        key=lambda pt: pt.expected_value,
    )
    if exact and 0 < cap < 1:
        edge = _on_capacity(params, cap)
        if edge.expected_value > best.expected_value:
            best = edge
    return best


def advantage(params: Params, *, steps: int = 400, exact: bool = True) -> float:
    """Returns how much the best design within capacity beats manual work.

    Positive means the system is worth having, per item, before any option
    value.
    """
    best = best_within_capacity(params, steps=steps, exact=exact)
    return best.expected_value - expected_value_by_hand(params)


def capacity_value(params: Params, *, step: float = 0.01) -> float:
    """Returns the value per item of one more unit of review capacity.

    This is the shadow price of the capacity constraint, estimated with a
    forward difference. Multiply by ``step`` for the value of a step.
    """
    here = best_within_capacity(params).expected_value
    more = min(1.0, params.capacity + step)
    there = best_within_capacity(params, capacity=more).expected_value
    return (there - here) / step


def payback_months(build_cost: float, yearly_savings: float) -> float | None:
    """Returns the months after launch until savings cover the build.

    Assumes the savings arrive in full from launch. Add the months to build
    for the time from funding to payback.

    Args:
        build_cost: One-time cost to build and set up the system.
        yearly_savings: Savings per year once running, such as
            ``advantage(params) * volume``.

    Returns:
        Months to pay back the build, or None if the savings are not
        positive.
    """
    if yearly_savings <= 0:
        return None
    return build_cost / (yearly_savings / 12)


def net_value(
    build_cost: float,
    yearly_savings: float,
    years: int,
    discount_rate: float = 0.0,
) -> float:
    """Returns the value of the system over its years of use, after the build.

    Args:
        build_cost: One-time cost to build and set up the system.
        yearly_savings: Savings per year once running.
        years: Years of use to count.
        discount_rate: Annual rate for discounting later years; 0 means none.

    Returns:
        The discounted savings over the years of use, minus the build cost.
    """
    return -build_cost + sum(
        yearly_savings / (1 + discount_rate) ** t for t in range(1, years + 1)
    )

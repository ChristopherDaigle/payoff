"""Turning estimates and measurements into the inputs the model needs.

Covers ranges and which inputs to measure first, and the statistics for
reviewer catch and overturn rates.
"""

from __future__ import annotations

import dataclasses
import math
import random
from collections.abc import Mapping

from payoff import model

FIELDS = tuple(f.name for f in dataclasses.fields(model.Params))


def cost_of_minutes(minutes: float, hourly_cost: float) -> float:
    """Returns the cost of a task from its minutes and a loaded hourly cost."""
    return minutes / 60.0 * hourly_cost


@dataclasses.dataclass(frozen=True)
class Range:
    """A low, likely, and high value for one input.

    Attributes:
        low: Lowest plausible value.
        likely: Most likely value.
        high: Highest plausible value.
    """

    low: float
    likely: float
    high: float

    def __post_init__(self) -> None:
        """Rejects a range that is out of order or not finite."""
        values = (self.low, self.likely, self.high)
        if not all(math.isfinite(v) for v in values):
            raise ValueError("range values must be finite")
        if not self.low <= self.likely <= self.high:
            raise ValueError("range needs low <= likely <= high")

    def sample(self, u: float) -> float:
        """Maps a uniform draw u in [0, 1) through a triangular distribution."""
        lo, mode, hi = self.low, self.likely, self.high
        if hi == lo:
            return lo
        if u < (mode - lo) / (hi - lo):
            return lo + math.sqrt(u * (hi - lo) * (mode - lo))
        return hi - math.sqrt((1 - u) * (hi - lo) * (hi - mode))


@dataclasses.dataclass(frozen=True)
class SensitivityRow:
    """How one input moves the decision across its range.

    Attributes:
        name: Input name, matching a ``Params`` field.
        at_low: Advantage with this input at its low value.
        at_high: Advantage with this input at its high value.
    """

    name: str
    at_low: float
    at_high: float

    @property
    def swing(self) -> float:
        """Returns the distance between the two advantages."""
        return abs(self.at_high - self.at_low)

    @property
    def can_flip(self) -> bool:
        """Returns True if the decision changes sign within the range."""
        return (
            min(self.at_low, self.at_high) < 0 < max(self.at_low, self.at_high)
        )


def _check(ranges: Mapping[str, Range]) -> None:
    """Raises ValueError unless there is exactly one range per input."""
    if set(ranges) != set(FIELDS):
        missing = sorted(set(FIELDS) - set(ranges))
        extra = sorted(set(ranges) - set(FIELDS))
        raise ValueError(f"ranges missing {missing}, unexpected {extra}")


def _params(values: Mapping[str, float]) -> model.Params:
    return model.Params(**{name: values[name] for name in FIELDS})


def sensitivity(
    ranges: Mapping[str, Range], *, steps: int = 400, exact: bool = True
) -> tuple[float, list[SensitivityRow]]:
    """Moves each input from low to high with the others at their likely values.

    Args:
        ranges: One range per ``Params`` field.
        steps: Grid intervals for the routing search.
        exact: Passed to ``model.best_within_capacity``. False matches the
            workbook.

    Returns:
        The advantage at the likely values, and one row per input sorted by
        swing, widest first.
    """
    _check(ranges)
    base = _params({k: r.likely for k, r in ranges.items()})
    rows = [
        SensitivityRow(
            name=name,
            at_low=model.advantage(
                base.replace(**{name: ranges[name].low}),
                steps=steps,
                exact=exact,
            ),
            at_high=model.advantage(
                base.replace(**{name: ranges[name].high}),
                steps=steps,
                exact=exact,
            ),
        )
        for name in FIELDS
    ]
    rows.sort(key=lambda r: r.swing, reverse=True)
    return model.advantage(base, steps=steps, exact=exact), rows


@dataclasses.dataclass(frozen=True)
class Simulation:
    """Advantage under many joint draws of the inputs.

    Attributes:
        draws: Each draw's input values.
        advantages: The advantage for each draw, in the same order.
    """

    draws: list[dict[str, float]]
    advantages: list[float]

    @property
    def share_positive(self) -> float:
        """Returns the share of draws in which the system beats manual work."""
        return sum(a > 0 for a in self.advantages) / len(self.advantages)

    @property
    def mean(self) -> float:
        """Returns the mean advantage across draws."""
        return sum(self.advantages) / len(self.advantages)


def simulate(
    ranges: Mapping[str, Range],
    *,
    draws: int = 2000,
    seed: int = 0,
    steps: int = 150,
) -> Simulation:
    """Draws every input from a triangular distribution over its range.

    Args:
        ranges: One range per ``Params`` field.
        draws: Number of joint draws.
        seed: Random seed, so results repeat.
        steps: Grid intervals for each routing search.

    Returns:
        The draws and their advantages.
    """
    _check(ranges)
    rng = random.Random(seed)  # noqa: S311 - simulation, not security
    samples = [
        {name: ranges[name].sample(rng.random()) for name in FIELDS}
        for _ in range(draws)
    ]
    return Simulation(
        draws=samples,
        advantages=[model.advantage(_params(s), steps=steps) for s in samples],
    )


def value_of_information(
    sim: Simulation, name: str, *, bins: int = 20
) -> float:
    """Estimates what knowing one input exactly is worth, per item.

    This is the expected value of perfect partial information. Draws are
    grouped into equal-count bins of the input, and each bin's mean advantage
    stands in for the advantage given that input. Multiply by volume to
    compare with the cost of measuring.

    Args:
        sim: A simulation from ``simulate``.
        name: The input to value.
        bins: Number of bins.

    Returns:
        The estimated value of knowing the input, never below zero.
    """
    pairs = sorted(
        zip(sim.draws, sim.advantages, strict=True), key=lambda d: d[0][name]
    )
    n = len(pairs)
    informed = 0.0
    for b in range(bins):
        chunk = [a for _, a in pairs[b * n // bins : (b + 1) * n // bins]]
        if chunk:
            informed += max(0.0, sum(chunk) / len(chunk)) * len(chunk) / n
    return max(0.0, informed - max(0.0, sim.mean))


def beta_posterior_mean(
    prior_mean: float, prior_strength: float, successes: int, trials: int
) -> float:
    """Updates a rate stated as a prior mean held as firmly as n observations.

    Args:
        prior_mean: The rate expected before any data.
        prior_strength: How many observations the prior is worth.
        successes: Observed successes, such as seeded errors caught.
        trials: Observed trials, such as seeded errors shown.

    Returns:
        The posterior mean of a Beta prior updated with the data.
    """
    alpha = prior_mean * prior_strength + successes
    beta = (1 - prior_mean) * prior_strength + trials - successes
    return alpha / (alpha + beta)


def wilson_interval(
    successes: int, trials: int, z: float = 1.96
) -> tuple[float, float]:
    """Returns the Wilson score interval for a rate.

    It behaves better than the usual normal interval near 0 and 1 and for
    small samples.

    Raises:
        ValueError: If trials is not positive.
    """
    if trials <= 0:
        raise ValueError("trials must be positive")
    p = successes / trials
    centre = p + z * z / (2 * trials)
    half = z * math.sqrt(p * (1 - p) / trials + z * z / (4 * trials * trials))
    denom = 1 + z * z / trials
    return (centre - half) / denom, (centre + half) / denom


def seeded_errors_needed(
    expected_rate: float, half_width: float, z: float = 1.96
) -> int:
    """Returns how many seeded errors estimate a rate to within +/- half_width.

    Uses the normal approximation, rounded up.
    """
    n = z * z * expected_rate * (1 - expected_rate) / half_width**2
    return math.ceil(round(n, 9))


def implied_error_rate(
    edit_rate: float,
    material_share: float,
    catch_rate: float,
    overturn_rate: float = 0.0,
) -> float | None:
    """Returns the model's error rate implied by how often reviewers edit.

    Material edits are the errors caught plus the correct outputs overturned,
    so the error rate is (material_share * edit_rate - overturn_rate) /
    (catch_rate - overturn_rate).

    Returns:
        The implied error rate, or None if catch_rate <= overturn_rate.
    """
    if catch_rate <= overturn_rate:
        return None
    return (material_share * edit_rate - overturn_rate) / (
        catch_rate - overturn_rate
    )

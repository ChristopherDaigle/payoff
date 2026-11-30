"""Properties of the decision model that should hold for any inputs."""

from __future__ import annotations

import math

import pytest

import payoff

# The refund example from the articles, in dollars per request.
PARAMS = payoff.Params(
    value=10.0,
    error_cost=50.0,
    hand_cost=10.0,
    confirm_cost=2.50,
    fix_cost=5.00,
    accuracy=0.80,
    separation=1.5,
    catch_rate=0.90,
    overturn_rate=0.02,
    capacity=0.40,
    run_cost=0.50,
)


def test_matches_the_articles() -> None:
    # The articles quote these figures for the refund team.
    best = payoff.best_within_capacity(PARAMS)
    yearly = payoff.advantage(PARAMS) * 100_000
    assert best.share_reviewed == pytest.approx(0.40, abs=1e-9)
    assert yearly == pytest.approx(480_911, abs=1)
    assert best.error_rate == pytest.approx(0.0553, abs=1e-4)
    assert payoff.capacity_value(PARAMS) * 0.01 * 100_000 == pytest.approx(
        4_375, abs=1
    )
    assert payoff.break_even_accuracy_full_automation(PARAMS) == pytest.approx(
        0.842, abs=1e-3
    )
    assert payoff.payback_months(200_000, yearly) == pytest.approx(5.0, abs=0.1)


def test_payback_and_net_value() -> None:
    assert payoff.payback_months(120_000, 240_000) == pytest.approx(6.0)
    assert payoff.payback_months(120_000, 0) is None
    assert payoff.net_value(100, 60, 2) == pytest.approx(20)
    assert payoff.net_value(100, 110, 1, 0.10) == pytest.approx(0)


def test_thresholds_at_the_extremes_match_the_simple_designs() -> None:
    assert payoff.evaluate(PARAMS, math.inf).expected_value == pytest.approx(
        payoff.expected_value_review_all(PARAMS)
    )
    assert payoff.evaluate(PARAMS, -math.inf).expected_value == pytest.approx(
        payoff.expected_value_full_automation(PARAMS)
    )


def test_exact_search_never_does_worse_than_the_grid() -> None:
    exact = payoff.best_within_capacity(PARAMS).expected_value
    grid = payoff.best_within_capacity(PARAMS, exact=False).expected_value
    assert exact >= grid


def test_any_accuracy_pays_when_fixing_beats_redoing() -> None:
    needed = payoff.break_even_accuracy_review_all(PARAMS)
    assert needed is not None
    assert needed == pytest.approx(1 - (10 - 0.50 - 2.50) / (5 - 2.50))
    assert needed <= 0


@pytest.mark.parametrize(
    "change",
    [
        {"accuracy": 1.2},
        {"capacity": -0.1},
        {"value": math.nan},
        {"run_cost": True},
    ],
)
def test_rejects_bad_inputs(change: dict[str, float]) -> None:
    with pytest.raises((ValueError, TypeError)):
        PARAMS.replace(**change)

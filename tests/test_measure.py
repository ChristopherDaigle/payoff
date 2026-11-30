"""Measurement helpers: ranges, simulation, and reviewer statistics."""

from __future__ import annotations

import pytest

import payoff

RANGES = {
    "value": payoff.Range(1.0, 1.0, 1.0),
    "error_cost": payoff.Range(1.0, 3.0, 8.0),
    "hand_cost": payoff.Range(0.4, 0.6, 0.8),
    "confirm_cost": payoff.Range(0.08, 0.15, 0.3),
    "fix_cost": payoff.Range(0.25, 0.4, 0.6),
    "accuracy": payoff.Range(0.7, 0.8, 0.88),
    "separation": payoff.Range(1.0, 1.5, 2.2),
    "catch_rate": payoff.Range(0.7, 0.9, 0.97),
    "overturn_rate": payoff.Range(0.0, 0.02, 0.06),
    "capacity": payoff.Range(0.3, 0.4, 0.5),
    "run_cost": payoff.Range(0.02, 0.05, 0.1),
}


def test_sensitivity_finds_the_input_that_can_flip_the_decision() -> None:
    base, rows = payoff.sensitivity(RANGES)
    assert base > 0
    assert [r.name for r in rows if r.can_flip] == ["error_cost"]
    assert rows == sorted(rows, key=lambda r: r.swing, reverse=True)


def test_simulation_repeats_and_values_information_sensibly() -> None:
    first = payoff.simulate(RANGES, draws=400, seed=7)
    again = payoff.simulate(RANGES, draws=400, seed=7)
    assert first.advantages == again.advantages
    assert 0 < first.share_positive < 1
    assert payoff.value_of_information(
        first, "error_cost"
    ) >= payoff.value_of_information(first, "value")


def test_range_rejects_disorder_and_samples_within_bounds() -> None:
    with pytest.raises(ValueError):
        payoff.Range(2.0, 1.0, 3.0)
    r = payoff.Range(1.0, 2.0, 5.0)
    assert [r.sample(u) for u in (0.0, 0.25, 0.999)] == sorted(
        r.sample(u) for u in (0.0, 0.25, 0.999)
    )
    assert 1.0 <= r.sample(0.5) <= 5.0


def test_reviewer_statistics() -> None:
    assert payoff.beta_posterior_mean(0.9, 20, 30, 40) == pytest.approx(0.8)
    low, high = payoff.wilson_interval(30, 40)
    assert (low, high) == pytest.approx((0.5981, 0.8581), abs=1e-4)
    assert payoff.seeded_errors_needed(0.9, 0.05) == 139
    assert payoff.implied_error_rate(0.25, 0.6, 0.8, 0.02) == pytest.approx(
        1 / 6
    )
    assert payoff.implied_error_rate(0.25, 0.6, 0.5, 0.5) is None

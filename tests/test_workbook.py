"""The package must reproduce the workbook's computed values.

``tests/data/payoff-workbook.xlsx`` is the published workbook, saved with
values computed by its own formulas. These tests rebuild each result from the
workbook's inputs with the package and compare.
"""

from __future__ import annotations

import pathlib
from collections.abc import Mapping
from typing import Any

import pytest

openpyxl = pytest.importorskip("openpyxl")

import payoff  # noqa: E402

BOOK = pathlib.Path(__file__).parent / "data" / "payoff-workbook.xlsx"
STEPS = 200  # The workbook's grid of cut-offs.
TOL = 1e-6  # Dollars; the workbook rounds nothing.

# Input keys on the Inputs sheet, top to bottom, starting at row 5.
KEYS = (
    "value", "error_cost", "hourly_cost", "minutes_by_hand",
    "minutes_to_confirm", "minutes_to_fix", "run_cost", "accuracy",
    "separation", "catch_rate", "overturn_rate", "capacity",
)  # fmt: skip


def to_params(inputs: Mapping[str, float]) -> payoff.Params:
    """Converts workbook inputs, with times in minutes, to model inputs."""
    hourly = inputs["hourly_cost"]
    return payoff.Params(
        value=inputs["value"],
        error_cost=inputs["error_cost"],
        hand_cost=payoff.cost_of_minutes(inputs["minutes_by_hand"], hourly),
        confirm_cost=payoff.cost_of_minutes(
            inputs["minutes_to_confirm"], hourly
        ),
        fix_cost=payoff.cost_of_minutes(inputs["minutes_to_fix"], hourly),
        accuracy=inputs["accuracy"],
        separation=inputs["separation"],
        catch_rate=inputs["catch_rate"],
        overturn_rate=inputs["overturn_rate"],
        capacity=inputs["capacity"],
        run_cost=inputs["run_cost"],
    )


@pytest.fixture(scope="module")
def book() -> Any:
    return openpyxl.load_workbook(BOOK, data_only=True)


@pytest.fixture(scope="module")
def ranges(book: Any) -> dict[str, tuple[float, float, float]]:
    sheet = book["Inputs"]
    return {
        key: tuple(sheet.cell(row=5 + i, column=c).value for c in (2, 3, 4))
        for i, key in enumerate(KEYS)
    }


@pytest.fixture(scope="module")
def likely(ranges: dict[str, tuple[float, float, float]]) -> dict[str, float]:
    return {key: r[1] for key, r in ranges.items()}


def results(book: Any) -> dict[str, object]:
    sheet = book["Results"]
    return {sheet[f"A{r}"].value: sheet[f"B{r}"].value for r in range(5, 16)}


def test_answer(book: Any, likely: dict[str, float]) -> None:
    params = to_params(likely)
    best = payoff.best_within_capacity(params, steps=STEPS)
    volume = book["Inputs"]["C18"].value
    got = results(book)
    assert got["Value per item with the best design"] == pytest.approx(
        best.expected_value, abs=TOL
    )
    assert got["Best share of items to check"] == pytest.approx(
        best.share_reviewed, abs=1e-9
    )
    assert got["Errors that get through, best design"] == pytest.approx(
        best.error_rate, abs=1e-9
    )
    assert got["Advantage per year"] == pytest.approx(
        payoff.advantage(params, steps=STEPS) * volume, abs=1e-3
    )
    more = payoff.best_within_capacity(
        params, steps=STEPS, capacity=params.capacity + 0.01
    )
    assert got[
        "Worth of one more point of review capacity, per year"
    ] == pytest.approx(
        (more.expected_value - best.expected_value) * volume, abs=1e-3
    )


def test_payback(book: Any, likely: dict[str, float]) -> None:
    inputs = book["Inputs"]
    volume, build, months, years = (
        inputs[f"C{r}"].value for r in (18, 19, 20, 21)
    )
    yearly = payoff.advantage(to_params(likely), steps=STEPS) * volume
    got = results(book)
    payback = payoff.payback_months(build, yearly)
    assert payback is not None
    assert got["Months to pay back the build, after launch"] == pytest.approx(
        payback
    )
    assert got["Months from funding to payback"] == pytest.approx(
        months + payback
    )
    assert got[
        "Net value over the years of use, after the build"
    ] == pytest.approx(payoff.net_value(build, yearly, years), abs=1e-3)


def test_outcome_table(book: Any, likely: dict[str, float]) -> None:
    params = to_params(likely)
    sheet = book["Results"]
    values = {sheet[f"A{r}"].value: sheet[f"E{r}"].value for r in range(1, 60)}
    assert values["Value per item, checking every item"] == pytest.approx(
        payoff.expected_value_review_all(params), abs=TOL
    )
    assert values["Value per item, no checking at all"] == pytest.approx(
        payoff.expected_value_full_automation(params), abs=TOL
    )
    assert values[
        "Accuracy needed for no checking to beat by hand"
    ] == pytest.approx(
        payoff.break_even_accuracy_full_automation(params), abs=1e-9
    )


def test_sensitivity(
    book: Any,
    ranges: dict[str, tuple[float, float, float]],
    likely: dict[str, float],
) -> None:
    sheet = book["Results"]
    volume = book["Inputs"]["C18"].value
    first = next(r for r in range(1, 80) if sheet[f"A{r}"].value == "Input") + 1
    for i, key in enumerate(KEYS):
        row = first + i
        for column, end in ((2, 0), (3, 2)):
            case = dict(likely, **{key: ranges[key][end]})
            want = payoff.advantage(to_params(case), steps=STEPS) * volume
            got = sheet.cell(row=row, column=column).value
            assert got == pytest.approx(want, abs=1e-3), (key, end)


def test_reviewers(book: Any) -> None:
    s = book["Reviewers"]
    caught, shown = s["B8"].value, s["B7"].value
    assert s["B10"].value == pytest.approx(
        payoff.beta_posterior_mean(s["B5"].value, s["B6"].value, caught, shown)
    )
    assert (s["B11"].value, s["B12"].value) == pytest.approx(
        payoff.wilson_interval(caught, shown)
    )
    assert s["B25"].value == payoff.seeded_errors_needed(
        s["B22"].value, s["B23"].value
    )
    assert s["B33"].value == pytest.approx(
        payoff.implied_error_rate(
            s["B29"].value, s["B30"].value, s["B31"].value, s["B32"].value
        )
    )

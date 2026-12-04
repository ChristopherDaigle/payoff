"""Price a system, find the best review design, and see what to measure first.

Run with: uv run python examples/quickstart.py
"""

import payoff


def usd(x: float) -> str:
    """Formats dollars with the sign in front: -$1,234."""
    return f"-${-x:,.0f}" if x < 0 else f"${x:,.0f}"


# A refund team: 100,000 requests a year, dollars per request.
# Times come from minutes and a loaded hourly cost for the support reps.
hourly = 50.0
params = payoff.Params(
    value=10.0,  # a correct decision is worth what it costs to make today
    error_cost=50.0,
    hand_cost=payoff.cost_of_minutes(12, hourly),
    confirm_cost=payoff.cost_of_minutes(3, hourly),
    fix_cost=payoff.cost_of_minutes(6, hourly),
    accuracy=0.80,
    separation=1.5,
    catch_rate=0.90,
    overturn_rate=0.05,
    capacity=0.50,
    run_cost=0.50,
)
volume = 100_000  # requests per year
build_cost, build_months = 250_000, 6

best = payoff.best_within_capacity(params)
print(f"Check {best.share_reviewed:.0%} of items.")
gain = payoff.advantage(params)
print(f"Advantage over doing it by hand: ${gain:,.2f} per item,")
print(f"  ${gain * volume:,.0f} per year.")
months = payoff.payback_months(build_cost, gain * volume)
if months is not None:
    print(
        f"Pays back the build {months:.1f} months after launch, "
        f"{build_months + months:.1f} after funding."
    )
print(
    f"One more point of capacity is worth "
    f"${payoff.capacity_value(params) * 0.01 * volume:,.0f} per year."
)

ranges = {
    "value": payoff.Range(10, 10, 10),
    "error_cost": payoff.Range(20, 50, 200),
    "hand_cost": payoff.Range(7.50, 10, 12.50),
    "confirm_cost": payoff.Range(1.67, 2.50, 4.17),
    "fix_cost": payoff.Range(3.33, 5, 8.33),
    "accuracy": payoff.Range(0.70, 0.80, 0.85),
    "separation": payoff.Range(1.0, 1.5, 2.0),
    "catch_rate": payoff.Range(0.75, 0.90, 0.95),
    "overturn_rate": payoff.Range(0.02, 0.05, 0.10),
    "capacity": payoff.Range(0.40, 0.50, 0.60),
    "run_cost": payoff.Range(0.25, 0.50, 1.00),
}
_, rows = payoff.sensitivity(ranges)
print("\nWhat to measure first (advantage per year, low to high):")
for row in rows:
    flag = "  <- can change the answer" if row.can_flip else ""
    low, high = usd(row.at_low * volume), usd(row.at_high * volume)
    print(f"  {row.name:<14} {low:>10} to {high:>10}{flag}")

sim = payoff.simulate(ranges, draws=2000)
print(
    f"\nBeats the current process in {sim.share_positive:.0%} of 2,000 draws."
)
for name in ("error_cost", "accuracy", "catch_rate"):
    worth = payoff.value_of_information(sim, name) * volume
    print(f"  Knowing {name} exactly is worth about ${worth:,.0f} per year.")

"""Pure calculation helpers for the India FIRE planner."""

from __future__ import annotations

import random
import math
from typing import Any, Iterable, Mapping, Sequence


def _number(value: Any, default: float = 0.0) -> float:
    if value is None or value == "":
        return default
    try:
        converted = float(value)
        return default if not math.isfinite(converted) else converted
    except (TypeError, ValueError):
        return default


def format_indian_number(value: float | int) -> str:
    """Format a number with Indian comma grouping."""
    rounded = str(int(round(abs(value))))
    if len(rounded) <= 3:
        grouped = rounded
    else:
        last_three = rounded[-3:]
        leading = rounded[:-3]
        groups: list[str] = []
        while leading:
            groups.insert(0, leading[-2:])
            leading = leading[:-2]
        grouped = ",".join(groups + [last_three])
    return f"-{grouped}" if value < 0 else grouped


def format_inr(value: float | int) -> str:
    """Format rupees compactly, retaining Indian digit grouping."""
    amount = abs(float(value))
    sign = "-" if value < 0 else ""
    if amount >= 10_000_000:
        return f"{sign}₹{amount / 10_000_000:.2f} Cr"
    if amount >= 100_000:
        return f"{sign}₹{amount / 100_000:.2f} L"
    return f"{sign}₹{format_indian_number(amount)}"


def annual_expenses(
    monthly_categories: Iterable[float], annual_lifestyle: float = 0.0
) -> float:
    return max(0.0, sum(float(item) for item in monthly_categories) * 12.0) + max(
        0.0, float(annual_lifestyle)
    )


def future_value(value: float, annual_rate: float, years: int) -> float:
    if years < 0:
        raise ValueError("years must be zero or greater")
    if annual_rate <= -1:
        raise ValueError("annual_rate must be greater than -100%")
    return float(value) * (1.0 + annual_rate) ** years


def corpus_from_withdrawal_rate(
    annual_spend: float, withdrawal_rate: float, reserves: float = 0.0
) -> float:
    if withdrawal_rate <= 0 or withdrawal_rate > 1:
        raise ValueError("withdrawal_rate must be greater than 0 and at most 1")
    return max(0.0, annual_spend) / withdrawal_rate + max(0.0, reserves)


def retirement_cashflows(
    *,
    current_age: int,
    retirement_age: int,
    end_age: int,
    monthly_base: float,
    inflation: float,
    age_adjustments: Sequence[Mapping[str, Any]] = (),
    one_offs: Sequence[Mapping[str, Any]] = (),
    part_time_income_monthly: float = 0.0,
) -> list[float]:
    """Return nominal yearly retirement spending, including scheduled one-offs."""
    if current_age < 0 or retirement_age < current_age or end_age <= retirement_age:
        raise ValueError("Ages must satisfy 0 <= current_age <= retirement_age < end_age")
    if inflation <= -1:
        raise ValueError("inflation must be greater than -100%")

    adjustment_rows = [row for row in age_adjustments if row]
    event_rows = [row for row in one_offs if row]
    cashflows: list[float] = []
    for age in range(retirement_age, end_age):
        monthly_spend = max(0.0, float(monthly_base))
        for row in adjustment_rows:
            starts = int(_number(row.get("From age"), current_age))
            ends = int(_number(row.get("Until age"), end_age - 1))
            if starts <= age <= ends:
                delta = max(0.0, _number(row.get("Monthly change")))
                direction = str(row.get("Direction", "More")).strip().lower()
                monthly_spend += delta if direction != "less" else -delta

        monthly_spend = max(0.0, monthly_spend - max(0.0, part_time_income_monthly))
        inflation_years = age - current_age
        annual_spend = monthly_spend * 12.0 * (1.0 + inflation) ** inflation_years

        for row in event_rows:
            start_age_value = row.get("At age")
            amount_value = row.get("Cost today")
            if start_age_value in (None, "") or amount_value in (None, ""):
                continue
            start_age = int(_number(start_age_value))
            interval = int(_number(row.get("Repeat every years"), 0))
            through_age = int(
                _number(row.get("Through age"), end_age - 1 if interval > 0 else start_age)
            )
            if age < start_age or age > through_age:
                continue
            if interval > 0 and (age - start_age) % interval != 0:
                continue
            amount = max(0.0, _number(amount_value))
            annual_spend += amount * (1.0 + inflation) ** inflation_years
        cashflows.append(annual_spend)
    return cashflows


def retirement_reserves(
    *,
    current_age: int,
    retirement_age: int,
    inflation: float,
    health_buffer_today: float = 0.0,
    emergency_buffer_today: float = 0.0,
    liabilities_at_retirement: float = 0.0,
) -> float:
    years = retirement_age - current_age
    buffers = max(0.0, health_buffer_today) + max(0.0, emergency_buffer_today)
    return future_value(buffers, inflation, years) + max(
        0.0, liabilities_at_retirement
    )


def retirement_goal_reserve(
    *,
    current_age: int,
    retirement_age: int,
    end_age: int,
    inflation: float,
    one_offs: Sequence[Mapping[str, Any]] = (),
) -> float:
    """Sum retirement goals in their projected nominal rupees, without discounting."""
    total = 0.0
    for row in one_offs:
        if not row:
            continue
        start_value = row.get("At age")
        amount_value = row.get("Cost today")
        if start_value in (None, "") or amount_value in (None, ""):
            continue
        start_age = int(_number(start_value))
        interval = int(_number(row.get("Repeat every years"), 0))
        through_age = int(
            _number(row.get("Through age"), end_age - 1 if interval > 0 else start_age)
        )
        first_age = max(start_age, retirement_age)
        last_age = min(through_age, end_age - 1)
        if first_age > last_age:
            continue
        for age in range(first_age, last_age + 1):
            if interval > 0 and (age - start_age) % interval != 0:
                continue
            total += max(0.0, _number(amount_value)) * (1.0 + inflation) ** (
                age - current_age
            )
    return total


def pre_retirement_goal_reserve(
    *,
    current_age: int,
    retirement_age: int,
    inflation: float,
    annual_return: float,
    one_offs: Sequence[Mapping[str, Any]] = (),
) -> float:
    """Estimate a retirement-date reserve for goals scheduled before retirement."""
    total = 0.0
    for row in one_offs:
        if not row:
            continue
        start_value = row.get("At age")
        amount_value = row.get("Cost today")
        if start_value in (None, "") or amount_value in (None, ""):
            continue
        start_age = int(_number(start_value))
        interval = int(_number(row.get("Repeat every years"), 0))
        through_age = int(
            _number(row.get("Through age"), retirement_age - 1 if interval > 0 else start_age)
        )
        first_age = max(start_age, current_age)
        last_age = min(through_age, retirement_age - 1)
        if first_age > last_age:
            continue
        for age in range(first_age, last_age + 1):
            if interval > 0 and (age - start_age) % interval != 0:
                continue
            cost_at_age = max(0.0, _number(amount_value)) * (1.0 + inflation) ** (
                age - current_age
            )
            total += cost_at_age * (1.0 + annual_return) ** (retirement_age - age)
    return total


def project_balance(
    initial_corpus: float,
    monthly_sip: float,
    years: int,
    annual_lump_sum: float,
    annual_step_up: float,
    annual_return: float,
) -> float:
    """Project a portfolio with month-end SIPs and year-end lump sums."""
    if years < 0:
        raise ValueError("years must be zero or greater")
    if annual_return <= -1:
        raise ValueError("annual_return must be greater than -100%")
    if annual_step_up <= -1:
        raise ValueError("annual_step_up must be greater than -100%")

    balance = max(0.0, float(initial_corpus))
    monthly_rate = (1.0 + annual_return) ** (1.0 / 12.0) - 1.0
    for year in range(years):
        contribution = max(0.0, float(monthly_sip)) * (1.0 + annual_step_up) ** year
        for _ in range(12):
            balance = balance * (1.0 + monthly_rate) + contribution
        balance += max(0.0, float(annual_lump_sum))
    return balance


def required_monthly_sip(
    *,
    target: float,
    initial_corpus: float,
    years: int,
    annual_lump_sum: float,
    annual_step_up: float,
    annual_return: float,
) -> float:
    if years == 0:
        if initial_corpus >= target:
            return 0.0
        raise ValueError("A monthly SIP cannot close a corpus gap with no accumulation years")
    if project_balance(
        initial_corpus, 0.0, years, annual_lump_sum, annual_step_up, annual_return
    ) >= target:
        return 0.0

    low, high = 0.0, max(1.0, target / max(1, years * 12))
    while project_balance(
        initial_corpus, high, years, annual_lump_sum, annual_step_up, annual_return
    ) < target:
        high *= 2.0
        if high > 1e12:
            raise ValueError("Required SIP exceeds supported calculation range")
    for _ in range(70):
        middle = (low + high) / 2.0
        projected = project_balance(
            initial_corpus,
            middle,
            years,
            annual_lump_sum,
            annual_step_up,
            annual_return,
        )
        if projected >= target:
            high = middle
        else:
            low = middle
    return high


def annual_projection(
    *,
    current_age: int,
    initial_corpus: float,
    monthly_sip: float,
    years: int,
    annual_lump_sum: float,
    annual_step_up: float,
    annual_return: float,
    inflation: float,
    target_at_age: Mapping[int, float],
) -> list[dict[str, float | int]]:
    """Return an annual accumulation table with nominal and real values."""
    balance = max(0.0, float(initial_corpus))
    monthly_rate = (1.0 + annual_return) ** (1.0 / 12.0) - 1.0
    rows: list[dict[str, float | int]] = []
    for year in range(years + 1):
        age = current_age + year
        starting = balance
        if year:
            monthly_contribution = max(0.0, monthly_sip) * (1.0 + annual_step_up) ** (
                year - 1
            )
            for _ in range(12):
                balance = balance * (1.0 + monthly_rate) + monthly_contribution
            balance += max(0.0, annual_lump_sum)
        annual_contribution = (
            0.0
            if year == 0
            else max(0.0, monthly_sip) * 12 * (1.0 + annual_step_up) ** (year - 1)
            + max(0.0, annual_lump_sum)
        )
        growth = balance - starting - annual_contribution
        target = float(target_at_age.get(age, 0.0))
        rows.append(
            {
                "Age": age,
                "Starting balance": starting,
                "Annual contribution": annual_contribution,
                "Estimated growth": growth,
                "Projected wealth": balance,
                "Today's rupees": balance / (1.0 + inflation) ** year,
                "FIRE target": target,
                "Gap": max(0.0, target - balance),
            }
        )
    return rows


def required_corpus_distribution(
    cashflows: Sequence[float],
    annual_return: float,
    volatility: float,
    reserves: float = 0.0,
    simulations: int = 3000,
    seed: int = 42,
) -> list[float]:
    """Estimate the corpus distribution using normal annual return draws."""
    if simulations < 1:
        raise ValueError("simulations must be at least one")
    if volatility < 0:
        raise ValueError("volatility must be zero or greater")
    rng = random.Random(seed)
    needs: list[float] = []
    for _ in range(simulations):
        discount = 1.0
        required = max(0.0, reserves)
        for spend in cashflows:
            draw = max(-0.95, min(1.0, rng.gauss(annual_return, volatility)))
            discount *= 1.0 + draw
            required += max(0.0, spend) / discount
        needs.append(required)
    return needs


def percentile(values: Sequence[float], quantile: float) -> float:
    if not values:
        raise ValueError("values must not be empty")
    if not 0 <= quantile <= 1:
        raise ValueError("quantile must be between 0 and 1")
    ordered = sorted(values)
    position = (len(ordered) - 1) * quantile
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = position - lower
    return ordered[lower] * (1.0 - fraction) + ordered[upper] * fraction


def retirement_success_rate(
    starting_corpus: float,
    cashflows: Sequence[float],
    annual_return: float,
    volatility: float,
    simulations: int = 3000,
    seed: int = 101,
) -> float:
    """Estimate the share of paths that fund every yearly withdrawal."""
    if simulations < 1:
        raise ValueError("simulations must be at least one")
    if volatility < 0:
        raise ValueError("volatility must be zero or greater")
    rng = random.Random(seed)
    successes = 0
    for _ in range(simulations):
        balance = max(0.0, starting_corpus)
        survived = True
        for spend in cashflows:
            draw = max(-0.95, min(1.0, rng.gauss(annual_return, volatility)))
            balance = balance * (1.0 + draw) - max(0.0, spend)
            if balance < 0:
                survived = False
                break
        successes += int(survived)
    return successes / simulations

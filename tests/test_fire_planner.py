import unittest

from fire_planner import (
    annual_expenses,
    annual_projection,
    corpus_from_withdrawal_rate,
    format_inr,
    format_indian_number,
    future_value,
    percentile,
    pre_retirement_goal_reserve,
    project_balance,
    required_corpus_distribution,
    required_monthly_sip,
    retirement_cashflows,
    retirement_goal_reserve,
    retirement_reserves,
    retirement_success_rate,
)


class FirePlannerTests(unittest.TestCase):
    def test_indian_currency_formatting(self):
        self.assertEqual(format_indian_number(12345678), "1,23,45,678")
        self.assertEqual(format_inr(12345678), "₹1.23 Cr")
        self.assertEqual(format_inr(12345), "₹12,345")

    def test_annual_expenses_and_withdrawal_rate_targets(self):
        self.assertEqual(annual_expenses([20_000, 10_000], 60_000), 420_000)
        self.assertEqual(corpus_from_withdrawal_rate(1_000_000, 0.04), 25_000_000)
        self.assertAlmostEqual(
            corpus_from_withdrawal_rate(1_000_000, 0.035, 500_000),
            29_071_428.57142857,
        )

    def test_future_value_rejects_invalid_time_and_rate(self):
        self.assertAlmostEqual(future_value(100, 0.1, 2), 121)
        with self.assertRaises(ValueError):
            future_value(100, 0.1, -1)
        with self.assertRaises(ValueError):
            future_value(100, -1, 1)

    def test_cashflows_include_age_changes_and_recurring_goals(self):
        cashflows = retirement_cashflows(
            current_age=40,
            retirement_age=42,
            end_age=45,
            monthly_base=10_000,
            inflation=0.0,
            age_adjustments=[
                {"From age": 43, "Until age": 44, "Monthly change": 2_000, "Direction": "More"}
            ],
            one_offs=[
                {
                    "At age": 42,
                    "Cost today": 100_000,
                    "Repeat every years": 2,
                    "Through age": 44,
                }
            ],
        )
        self.assertEqual(cashflows, [220_000, 144_000, 244_000])

    def test_part_time_income_cannot_make_spending_negative(self):
        cashflows = retirement_cashflows(
            current_age=40,
            retirement_age=40,
            end_age=41,
            monthly_base=10_000,
            inflation=0.0,
            part_time_income_monthly=20_000,
        )
        self.assertEqual(cashflows, [0.0])

    def test_one_time_goal_with_blank_repeat_settings_is_only_counted_once(self):
        cashflows = retirement_cashflows(
            current_age=40,
            retirement_age=40,
            end_age=44,
            monthly_base=0,
            inflation=0,
            one_offs=[{"At age": 41, "Cost today": 100}],
        )
        self.assertEqual(cashflows, [0.0, 100.0, 0.0, 0.0])

    def test_goal_reserve_and_retirement_buffers_are_inflated(self):
        self.assertEqual(
            retirement_reserves(
                current_age=40,
                retirement_age=42,
                inflation=0.1,
                health_buffer_today=100,
                emergency_buffer_today=100,
                liabilities_at_retirement=50,
            ),
            292.0,
        )
        reserve = retirement_goal_reserve(
            current_age=40,
            retirement_age=42,
            end_age=45,
            inflation=0.1,
            one_offs=[
                {"At age": 42, "Cost today": 100, "Through age": 44, "Repeat every years": 2}
            ],
        )
        self.assertAlmostEqual(reserve, 100 * 1.1**2 + 100 * 1.1**4)
        pre_retirement_reserve = pre_retirement_goal_reserve(
            current_age=40,
            retirement_age=43,
            inflation=0.1,
            annual_return=0.05,
            one_offs=[
                {"At age": 41, "Cost today": 100, "Through age": 42, "Repeat every years": 1}
            ],
        )
        self.assertAlmostEqual(
            pre_retirement_reserve,
            100 * 1.1 * 1.05**2 + 100 * 1.1**2 * 1.05,
        )

    def test_required_sip_reaches_the_target(self):
        sip = required_monthly_sip(
            target=1_000_000,
            initial_corpus=100_000,
            years=10,
            annual_lump_sum=0,
            annual_step_up=0.05,
            annual_return=0.07,
        )
        self.assertGreater(sip, 0)
        self.assertGreaterEqual(
            project_balance(100_000, sip, 10, 0, 0.05, 0.07), 1_000_000
        )
        self.assertLess(project_balance(100_000, sip * 0.999, 10, 0, 0.05, 0.07), 1_000_000)

    def test_required_sip_with_no_accumulation_years(self):
        self.assertEqual(
            required_monthly_sip(
                target=100,
                initial_corpus=100,
                years=0,
                annual_lump_sum=0,
                annual_step_up=0,
                annual_return=0.07,
            ),
            0,
        )
        with self.assertRaises(ValueError):
            required_monthly_sip(
                target=101,
                initial_corpus=100,
                years=0,
                annual_lump_sum=0,
                annual_step_up=0,
                annual_return=0.07,
            )

    def test_annual_projection_tracks_growth_and_inflation_adjusted_value(self):
        rows = annual_projection(
            current_age=40,
            initial_corpus=100_000,
            monthly_sip=1_000,
            years=1,
            annual_lump_sum=0,
            annual_step_up=0,
            annual_return=0,
            inflation=0.1,
            target_at_age={40: 200_000, 41: 300_000},
        )
        self.assertEqual(rows[1]["Projected wealth"], 112_000)
        self.assertAlmostEqual(rows[1]["Today's rupees"], 112_000 / 1.1)
        self.assertEqual(rows[1]["Gap"], 188_000)

    def test_monte_carlo_is_reproducible_and_percentile_is_interpolated(self):
        cashflows = [100_000, 110_000]
        first = required_corpus_distribution(cashflows, 0.05, 0.1, simulations=100, seed=7)
        second = required_corpus_distribution(cashflows, 0.05, 0.1, simulations=100, seed=7)
        self.assertEqual(first, second)
        self.assertAlmostEqual(percentile([0, 10, 20], 0.25), 5)
        rate = retirement_success_rate(
            1_000_000, cashflows, 0.05, 0.1, simulations=100, seed=7
        )
        self.assertGreaterEqual(rate, 0)
        self.assertLessEqual(rate, 1)


if __name__ == "__main__":
    unittest.main()

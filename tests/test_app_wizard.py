import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest


class FirePlannerWizardTests(unittest.TestCase):
    def test_inputs_survive_navigation_and_generate_dashboard(self):
        app_path = Path(__file__).resolve().parents[1] / "app.py"
        app = AppTest.from_file(str(app_path), default_timeout=180).run()

        for key, value in {
            "current_age": 35,
            "retirement_age": 50,
            "life_expectancy": 90,
            "expense_household": 60_000,
            "expense_housing": 30_000,
            "expense_education": 20_000,
            "expense_health": 10_000,
            "expense_parents": 10_000,
            "expense_travel": 120_000,
        }.items():
            app.number_input(key=key).set_value(value)
        app.run()
        app.button(key="continue_1").click().run()

        for key, value in {
            "monthly_income": 250_000,
            "salary_growth": 6,
            "monthly_sip": 30_000,
            "additional_monthly": 20_000,
            "annual_lump_sum": 100_000,
            "sip_step_up": 10,
            "asset_equity_mf": 1_000_000,
            "asset_debt_mf": 200_000,
            "asset_stocks": 0,
            "asset_epf": 500_000,
            "asset_ppf": 200_000,
            "asset_nps": 100_000,
            "asset_fd": 100_000,
            "asset_gold": 0,
            "asset_sgb": 0,
            "asset_property": 0,
            "asset_bank": 100_000,
            "asset_other": 0,
            "asset_esop": 0,
            "liability_home": 0,
            "liability_car": 0,
            "liability_personal": 0,
            "liability_card": 0,
            "liability_other": 0,
            "goals_funded": 0,
        }.items():
            app.number_input(key=key).set_value(value)
        app.run()
        app.button(key="continue_2").click().run()

        app.selectbox(key="risk_profile").select("Balanced")
        app.run()
        app.button(key="generate_dashboard").click().run()

        self.assertFalse(app.exception, [item.message for item in app.exception])
        self.assertFalse(app.error, [item.value for item in app.error])
        self.assertIn("The numbers behind your next chapter", [item.value for item in app.title])
        self.assertGreaterEqual(len(app.metric), 16)


if __name__ == "__main__":
    unittest.main()

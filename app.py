from __future__ import annotations

from datetime import date
from typing import Any

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from fire_planner import (
    annual_expenses,
    annual_projection,
    corpus_from_withdrawal_rate,
    format_inr,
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


st.set_page_config(
    page_title="FIRE Planner India",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed",
)

SIMULATIONS = 3000
INFLATION_SCENARIOS = (0.05, 0.06, 0.08)
ASSET_FIELDS = {
    "Equity mutual funds": "asset_equity_mf",
    "Debt / hybrid mutual funds": "asset_debt_mf",
    "Direct stocks": "asset_stocks",
    "EPF / VPF": "asset_epf",
    "PPF": "asset_ppf",
    "NPS": "asset_nps",
    "FD / RD": "asset_fd",
    "Liquid gold / gold ETFs": "asset_gold",
    "Sovereign Gold Bonds": "asset_sgb",
    "Real estate": "asset_property",
    "Bank savings": "asset_bank",
    "Other accessible investments": "asset_other",
    "Unrealized ESOPs": "asset_esop",
}
LIABILITY_FIELDS = {
    "Home loan": "liability_home",
    "Car loan": "liability_car",
    "Personal loans": "liability_personal",
    "Credit card outstanding": "liability_card",
    "Other liabilities": "liability_other",
}
EXPENSE_FIELDS = {
    "Household and groceries": "expense_household",
    "Housing (rent / EMI)": "expense_housing",
    "Children's education": "expense_education",
    "Healthcare and insurance": "expense_health",
    "Support for parents": "expense_parents",
}


st.markdown(
    """
    <style>
    :root {
        --bg: #080d18;
        --panel: #111a2b;
        --panel-soft: #0e1625;
        --line: #233149;
        --text: #edf3ff;
        --muted: #9aa9c1;
        --blue: #6a8cff;
        --mint: #55dfbd;
    }
    .stApp {
        background:
          radial-gradient(ellipse at 12% 0%, rgba(52, 94, 177, .17), transparent 34%),
          var(--bg);
        color: var(--text);
    }
    .block-container { max-width: 1240px; padding-top: 2rem; padding-bottom: 8rem; }
    h1, h2, h3 { color: var(--text); letter-spacing: -.025em; }
    h1 { font-size: clamp(2.2rem, 5vw, 3.35rem) !important; font-weight: 720 !important; }
    h2 { font-size: 1.65rem !important; }
    h3 { font-size: 1.12rem !important; }
    p, label, li { color: #c7d2e4; }
    [data-testid="stMetric"] {
        background: linear-gradient(145deg, #121d30, #101827);
        border: 1px solid var(--line);
        padding: 1rem 1.1rem;
        border-radius: 14px;
    }
    [data-testid="stMetricLabel"] { color: var(--muted); }
    [data-testid="stMetricValue"] { color: var(--text); }
    [data-testid="stVerticalBlockBorderWrapper"] {
        border-color: var(--line) !important;
        background: rgba(17, 26, 43, .76);
        border-radius: 16px;
    }
    [data-testid="stTextInput"] input, [data-testid="stNumberInput"] input {
        background: #0d1523;
        border-color: #2a3952;
        color: var(--text);
        border-radius: 9px;
    }
    [data-testid="stSelectbox"] [data-baseweb="select"] > div {
        background: #0d1523;
        border-color: #2a3952;
        color: var(--text);
        border-radius: 9px;
    }
    div[data-testid="stDataEditor"] {
        border: 1px solid var(--line);
        border-radius: 10px;
        overflow: hidden;
    }
    div.stButton > button {
        border: 1px solid #2a3952;
        background: #121d30;
        color: var(--text);
        border-radius: 10px;
        min-height: 2.8rem;
        transition: .15s ease;
    }
    div.stButton > button:hover { border-color: var(--blue); color: white; }
    div.stButton > button[kind="primary"] {
        background: linear-gradient(120deg, #4a6ce0, #6284ff);
        border: 0;
        color: white;
        font-weight: 650;
    }
    .eyebrow {
        color: var(--mint); font-weight: 700; font-size: .76rem;
        letter-spacing: .13em; text-transform: uppercase;
    }
    .subtle { color: var(--muted); font-size: .95rem; }
    .hero {
        border: 1px solid var(--line); border-radius: 18px;
        background: linear-gradient(115deg, rgba(20,32,54,.96), rgba(15,24,39,.88));
        padding: 1.35rem 1.55rem; margin: .6rem 0 1.4rem;
    }
    .step-card {
        min-height: 74px; padding: 12px 14px; border-radius: 13px;
        border: 1px solid var(--line); background: rgba(17,26,43,.75);
    }
    .step-active { border-color: var(--blue); box-shadow: inset 0 0 0 1px rgba(106,140,255,.25); }
    .step-done { border-color: rgba(85,223,189,.55); }
    .step-number { color: var(--mint); font-size: .75rem; font-weight: 700; }
    .step-name { color: var(--text); font-weight: 650; margin-top: 3px; }
    .section-note {
        padding: .8rem 1rem; border-left: 3px solid var(--blue);
        background: rgba(43,65,112,.18); border-radius: 0 9px 9px 0;
        color: #c7d2e4; margin: .5rem 0 1rem;
    }
    .tag {
        display: inline-block; border: 1px solid #344565; border-radius: 999px;
        padding: 3px 9px; color: #cbd7ea; font-size: .76rem; margin-right: 5px;
    }
    .sticky-summary {
        position: fixed; z-index: 999; bottom: 12px; left: 50%;
        transform: translateX(-50%); width: min(1120px, calc(100vw - 32px));
        padding: 12px 18px; border-radius: 15px;
        border: 1px solid #35496d;
        background: rgba(13, 21, 35, .97);
        box-shadow: 0 10px 38px rgba(0,0,0,.4);
        display: flex; align-items: center; justify-content: space-between; gap: 12px;
    }
    .sticky-label { color: var(--muted); font-size: .78rem; }
    .sticky-value { color: var(--text); font-weight: 700; }
    .sticky-cta { color: var(--mint); font-size: .84rem; font-weight: 650; }
    .small { font-size: .82rem; color: var(--muted); }
    a { color: #93adff !important; }
    hr { border-color: var(--line); }
    @media (max-width: 680px) {
        .block-container { padding: 1rem .75rem 8rem; }
        .sticky-summary { flex-wrap: wrap; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def _money_input(
    label: str,
    key: str,
    *,
    required: bool = True,
    help_text: str | None = None,
    step: int = 5_000,
) -> float | None:
    help_value = help_text
    if not required:
        note = "Leave blank if unknown or not applicable; blank optional amounts are excluded."
        help_value = f"{help_text} {note}" if help_text else note
    return st.number_input(
        label,
        min_value=0.0,
        value=_input_value(key),
        step=float(step),
        format="%.0f",
        key=key,
        help=help_value,
        placeholder="Enter amount in ₹",
    )


def _percent_input(
    label: str,
    key: str,
    *,
    default: float | None = None,
    min_value: float = 0.0,
    max_value: float = 30.0,
    help_text: str | None = None,
) -> float | None:
    return st.number_input(
        label,
        min_value=float(min_value),
        max_value=float(max_value),
        value=_input_value(key, default),
        step=0.25,
        format="%.2f",
        key=key,
        help=help_text,
        placeholder="%",
    )


def _age_input(
    label: str,
    key: str,
    *,
    default: int | None = None,
    min_value: int = 18,
    max_value: int = 110,
) -> int | None:
    return st.number_input(
        label,
        min_value=min_value,
        max_value=max_value,
        value=_input_value(key, default),
        step=1,
        format="%d",
        key=key,
        placeholder="Years",
    )


def _blank_table(
    key: str,
    columns: dict[str, Any],
    row: dict[str, Any],
    help_text: str,
    saved_rows: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    frame = pd.DataFrame(saved_rows or [row], columns=list(row.keys()))
    st.caption(help_text)
    edited = st.data_editor(
        frame,
        key=key,
        num_rows="dynamic",
        hide_index=True,
        width="stretch",
        column_config=columns,
    )
    return edited.to_dict(orient="records")


def _input_value(key: str, fallback: Any = None) -> Any:
    if key in st.session_state:
        return st.session_state[key]
    return st.session_state.get("planner_draft", {}).get(key, fallback)


def _save_visible_draft(step: int) -> None:
    step_keys = {
        1: [
            "current_age",
            "retirement_age",
            "life_expectancy",
            "city",
            "family",
            *EXPENSE_FIELDS.values(),
            "expense_travel",
            "part_time_income",
            "health_buffer",
            "emergency_buffer",
            "retirement_liabilities",
        ],
        2: [
            "monthly_income",
            "annual_bonus",
            "salary_growth",
            "monthly_sip",
            "additional_monthly",
            "annual_lump_sum",
            "sip_step_up",
            *ASSET_FIELDS.values(),
            *LIABILITY_FIELDS.values(),
            "health_cover",
            "life_cover",
            "goals_funded",
        ],
        3: [
            "return_conservative",
            "return_moderate",
            "return_optimistic",
            "return_volatility",
            "tax_fee_drag",
            "risk_profile",
            "lean_ratio",
            "fat_ratio",
        ],
    }
    draft = dict(st.session_state.get("planner_draft", {}))
    for key in step_keys[step]:
        if key in st.session_state:
            draft[key] = st.session_state[key]
    draft["age_adjustments"] = st.session_state.get(
        "age_adjustments", draft.get("age_adjustments", [])
    )
    draft["goals"] = st.session_state.get("goals", draft.get("goals", []))
    st.session_state["planner_draft"] = draft


def _nonempty_rows(rows: list[dict[str, Any]], required_columns: tuple[str, ...]) -> tuple[list[dict[str, Any]], list[str]]:
    def is_blank(value: Any) -> bool:
        if value is None:
            return True
        try:
            return bool(pd.isna(value)) or value == ""
        except (TypeError, ValueError):
            return False

    valid: list[dict[str, Any]] = []
    errors: list[str] = []
    for index, row in enumerate(rows, start=1):
        populated = any(not is_blank(value) for value in row.values())
        if not populated:
            continue
        missing = [column for column in required_columns if is_blank(row.get(column))]
        if missing:
            errors.append(f"Row {index}: enter {', '.join(missing)}.")
        else:
            valid.append(row)
    return valid, errors


def _required_values(keys: list[str], labels: dict[str, str]) -> list[str]:
    return [labels.get(key, key) for key in keys if _input_value(key) is None]


def _step_header(number: int, title: str, description: str) -> None:
    st.markdown(f'<div class="eyebrow">STEP {number} OF 3</div>', unsafe_allow_html=True)
    st.header(title)
    st.markdown(f'<p class="subtle">{description}</p>', unsafe_allow_html=True)


def _currency_chart_theme(fig: go.Figure) -> go.Figure:
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font_color="#dce6f6",
        margin=dict(l=12, r=12, t=35, b=12),
        legend_title_text="",
    )
    return fig


def _state_number(key: str, fallback: float = 0.0) -> float:
    value = _input_value(key)
    return fallback if value in (None, "") else float(value)


def _show_inputs_step_one() -> None:
    _step_header(
        1,
        "Your life, your spending",
        "Set the ages, today's household spending, and the goals your retirement plan should fund.",
    )

    with st.container(border=True):
        st.subheader("Age and location")
        age_cols = st.columns(3)
        with age_cols[0]:
            _age_input("Your current age", "current_age")
        with age_cols[1]:
            _age_input("Target retirement age", "retirement_age")
        with age_cols[2]:
            _age_input("Plan through age", "life_expectancy", default=90, min_value=50)
        profile_cols = st.columns(2)
        with profile_cols[0]:
            st.text_input(
                "City of residence",
                value=_input_value("city", ""),
                key="city",
                placeholder="e.g. Pune",
            )
        with profile_cols[1]:
            st.text_input(
                "Family / dependents and responsibilities",
                value=_input_value("family", ""),
                key="family",
                placeholder="Add relevant details, or leave blank",
            )

    with st.container(border=True):
        st.subheader("Monthly spending today")
        st.caption("Enter each amount, including ₹0 where a category does not apply. This keeps the estimate grounded in your figures.")
        expense_cols = st.columns(2)
        for index, (label, key) in enumerate(EXPENSE_FIELDS.items()):
            with expense_cols[index % 2]:
                _money_input(label, key)
        _money_input(
            "Annual travel and lifestyle spending",
            "expense_travel",
            help_text="Annual amount in today's rupees; enter 0 if none.",
        )
        _money_input(
            "Expected monthly part-time income after retirement",
            "part_time_income",
            required=False,
            help_text="Used for the Barista FIRE scenario; blank means no income is counted.",
        )

    with st.container(border=True):
        st.subheader("Spending changes by age")
        st.caption("Add recurring changes such as school fees ending, parent support, or higher healthcare costs.")
        adjustments = _blank_table(
            "age_adjustment_table",
            {
                "From age": st.column_config.NumberColumn(min_value=18, max_value=110, step=1),
                "Until age": st.column_config.NumberColumn(min_value=18, max_value=110, step=1),
                "Monthly change": st.column_config.NumberColumn(
                    min_value=0, format="₹%.0f", help="Today's rupees per month."
                ),
                "Direction": st.column_config.SelectboxColumn(
                    options=["More", "Less"], required=False
                ),
            },
            {"From age": None, "Until age": None, "Monthly change": None, "Direction": None},
            "Add rows as needed. Leave a row empty if no age-based change applies.",
            saved_rows=_input_value("age_adjustments"),
        )
        st.session_state["age_adjustments"] = adjustments

    with st.container(border=True):
        st.subheader("One-time or repeating goals")
        st.caption("Add education, home repairs, vehicle replacement, or other major goals. Costs are entered in today's rupees.")
        goals = _blank_table(
            "goal_table",
            {
                "Goal": st.column_config.TextColumn(),
                "Cost today": st.column_config.NumberColumn(
                    min_value=0, format="₹%.0f", help="Cost in today's rupees."
                ),
                "At age": st.column_config.NumberColumn(min_value=18, max_value=110, step=1),
                "Repeat every years": st.column_config.NumberColumn(
                    min_value=1, max_value=50, step=1, help="Leave blank for a one-time goal."
                ),
                "Through age": st.column_config.NumberColumn(
                    min_value=18, max_value=110, step=1, help="Optional final age for a repeating goal."
                ),
            },
            {
                "Goal": "",
                "Cost today": None,
                "At age": None,
                "Repeat every years": None,
                "Through age": None,
            },
            "Add all known goals; blank rows are ignored.",
            saved_rows=_input_value("goals"),
        )
        st.session_state["goals"] = goals

    with st.container(border=True):
        st.subheader("Retirement safety buffers")
        st.caption("These are today's rupee estimates. They are inflated to the retirement date; liabilities are entered as their expected balance at retirement.")
        buffer_cols = st.columns(3)
        with buffer_cols[0]:
            _money_input("Healthcare reserve", "health_buffer", required=False)
        with buffer_cols[1]:
            _money_input("Emergency reserve", "emergency_buffer", required=False)
        with buffer_cols[2]:
            _money_input("Liabilities still due at retirement", "retirement_liabilities", required=False)


def _show_inputs_step_two() -> None:
    _step_header(
        2,
        "Where you stand today",
        "Enter current income, savings capacity, assets, and liabilities. Locked and illiquid assets stay separate from accessible investments.",
    )

    with st.container(border=True):
        st.subheader("Income and savings")
        cols = st.columns(2)
        with cols[0]:
            _money_input("Monthly in-hand income", "monthly_income")
            _money_input("Annual bonus / other income", "annual_bonus", required=False)
            _percent_input("Expected annual salary growth", "salary_growth", min_value=0, max_value=50)
        with cols[1]:
            _money_input("Current monthly SIP", "monthly_sip")
            _money_input("Additional monthly investment capacity", "additional_monthly")
            _money_input("Annual lump-sum investment", "annual_lump_sum")
            _percent_input("Expected annual SIP increase (step-up)", "sip_step_up", min_value=0, max_value=50)

    with st.container(border=True):
        st.subheader("Existing assets and investments")
        st.caption("Use current values. Unrealized ESOPs and property are displayed in net worth but excluded from investable retirement money.")
        for index, (label, key) in enumerate(ASSET_FIELDS.items()):
            if index % 3 == 0:
                asset_cols = st.columns(3)
            with asset_cols[index % 3]:
                _money_input(label, key)
        st.info("EPF/VPF, PPF, NPS and Sovereign Gold Bonds are treated as restricted/locked for the accessible-corpus estimate. Actual access depends on product rules.")

    with st.container(border=True):
        st.subheader("Current liabilities")
        liability_cols = st.columns(3)
        for index, (label, key) in enumerate(LIABILITY_FIELDS.items()):
            with liability_cols[index % 3]:
                _money_input(label, key)

    with st.container(border=True):
        st.subheader("Healthcare coverage")
        healthcare_cols = st.columns(2)
        with healthcare_cols[0]:
            _money_input(
                "Current health insurance cover",
                "health_cover",
                required=False,
                help_text="Total base cover in rupees; optional.",
            )
        with healthcare_cols[1]:
            _money_input(
                "Current life insurance cover",
                "life_cover",
                required=False,
                help_text="Optional; the app does not recommend a policy.",
            )
        _money_input(
            "Accessible assets already earmarked for non-retirement goals",
            "goals_funded",
            required=False,
            help_text="Enter the part of your accessible investments already set aside for goals listed in Step 1.",
        )


def _show_assumptions_step() -> dict[str, Any]:
    _step_header(
        3,
        "Choose assumptions, then see your plan",
        "Edit the illustrative assumptions. The result is a planning range—not a promise or personal investment recommendation.",
    )
    with st.container(border=True):
        st.subheader("Return and risk assumptions")
        st.caption("Annual nominal return assumptions. Use estimates after fees and taxes if you know them; otherwise the dashboard marks results as before individual taxes and fees.")
        return_cols = st.columns(3)
        return_keys = [
            ("Conservative annual return", "return_conservative", 6.0),
            ("Moderate annual return", "return_moderate", 8.0),
            ("Optimistic annual return", "return_optimistic", 10.0),
        ]
        returns: dict[str, float] = {}
        for col, (label, key, default) in zip(return_cols, return_keys):
            with col:
                returns[key.removeprefix("return_")] = _percent_input(
                    label,
                    key,
                    default=default,
                    min_value=-5,
                    max_value=30,
                    help_text="Illustrative annual return; not guaranteed.",
                ) or 0.0
        risk_cols = st.columns(3)
        with risk_cols[0]:
            volatility = _percent_input(
                "Annual return volatility",
                "return_volatility",
                default=15.0,
                min_value=0,
                max_value=60,
                help_text="A simplified annual standard deviation used in the Monte Carlo illustration.",
            )
        with risk_cols[1]:
            tax_drag = _percent_input(
                "Estimated annual tax / fee drag (optional)",
                "tax_fee_drag",
                min_value=0,
                max_value=15,
                help_text="If known, deducted from each return assumption. Blank means not modelled.",
            )
        with risk_cols[2]:
            risk_options = [
                "Choose a profile",
                "Conservative",
                "Balanced",
                "Growth-oriented",
            ]
            selected_risk = _input_value("risk_profile", risk_options[0])
            risk_profile = st.selectbox(
                "Risk profile",
                risk_options,
                index=risk_options.index(selected_risk),
                key="risk_profile",
                help="A broad allocation illustration, not a product recommendation.",
            )

    with st.container(border=True):
        st.subheader("Lifestyle scenario settings")
        lifestyle_cols = st.columns(3)
        with lifestyle_cols[0]:
            lean_ratio = _percent_input(
                "Lean lifestyle (% of current spend)",
                "lean_ratio",
                default=80.0,
                min_value=25,
                max_value=100,
            )
        with lifestyle_cols[1]:
            fat_ratio = _percent_input(
                "Fat lifestyle (% of current spend)",
                "fat_ratio",
                default=150.0,
                min_value=100,
                max_value=300,
            )
        with lifestyle_cols[2]:
            st.markdown(
                '<div class="section-note"><b>Inflation scenarios</b><br>5%, 6%, and 8% are shown side by side. The selected 6% case is the central comparison.</div>',
                unsafe_allow_html=True,
            )

    return {
        "returns": returns,
        "volatility": (volatility or 0.0) / 100,
        "tax_drag": None if tax_drag is None else tax_drag / 100,
        "risk_profile": risk_profile,
        "lean_ratio": (lean_ratio or 80.0) / 100,
        "fat_ratio": (fat_ratio or 150.0) / 100,
    }


def _income_validation() -> list[str]:
    required = [
        "current_age",
        "retirement_age",
        "life_expectancy",
        *EXPENSE_FIELDS.values(),
        "expense_travel",
        "monthly_income",
        "salary_growth",
        "monthly_sip",
        "additional_monthly",
        "annual_lump_sum",
        "sip_step_up",
        *ASSET_FIELDS.values(),
        *LIABILITY_FIELDS.values(),
    ]
    labels = {
        "current_age": "current age",
        "retirement_age": "target retirement age",
        "life_expectancy": "plan-through age",
        "expense_travel": "annual travel and lifestyle spending",
        "monthly_income": "monthly in-hand income",
        "salary_growth": "expected annual salary growth",
        "monthly_sip": "current monthly SIP",
        "additional_monthly": "additional monthly investment capacity",
        "annual_lump_sum": "annual lump-sum investment",
        "sip_step_up": "annual SIP step-up",
    }
    labels.update({key: value for value, key in EXPENSE_FIELDS.items()})
    labels.update({key: value for value, key in ASSET_FIELDS.items()})
    labels.update({key: value for value, key in LIABILITY_FIELDS.items()})
    return _required_values(required, labels)


def _validate_profile() -> list[str]:
    errors = _income_validation()
    current_age = _input_value("current_age")
    retirement_age = _input_value("retirement_age")
    end_age = _input_value("life_expectancy")
    if current_age is not None and retirement_age is not None and retirement_age < current_age:
        errors.append("Retirement age must be at least your current age.")
    if retirement_age is not None and end_age is not None and end_age <= retirement_age:
        errors.append("Plan-through age must be later than retirement age.")
    age_adjustments, adjustment_errors = _nonempty_rows(
        _input_value("age_adjustments", []),
        ("From age", "Until age", "Monthly change", "Direction"),
    )
    goals, goal_errors = _nonempty_rows(
        _input_value("goals", []), ("Cost today", "At age")
    )
    errors.extend(f"Age adjustment {message}" for message in adjustment_errors)
    errors.extend(f"Goal {message}" for message in goal_errors)
    if current_age is not None and retirement_age is not None:
        for row in age_adjustments:
            if row["Until age"] < row["From age"]:
                errors.append("An age-based change has an end age earlier than its start age.")
        for row in goals:
            if int(row["At age"]) < current_age:
                errors.append("A goal age cannot be earlier than your current age.")
            if row.get("Through age") not in (None, "") and int(row["Through age"]) < int(row["At age"]):
                errors.append("A repeating goal's final age must not be earlier than its start age.")
    return errors


def _chart_data_and_compute(assumptions: dict[str, Any]) -> dict[str, Any] | None:
    missing = _income_validation()
    if missing:
        st.error("Complete these required inputs before generating results: " + ", ".join(missing))
        return None

    errors = _validate_profile()
    if errors:
        st.error("Please correct the following inputs: " + " ".join(errors))
        return None
    if assumptions["risk_profile"] == "Choose a profile":
        st.error("Choose a risk profile to view the allocation illustration.")
        return None

    current_age = int(_input_value("current_age"))
    retirement_age = int(_input_value("retirement_age"))
    plan_end_age = int(_input_value("life_expectancy"))
    if plan_end_age < 85:
        st.warning("Your selected plan-through age is below 85; the sustainability panel will still test through ages 85, 90, and 95.")

    monthly_expenses = [_state_number(key) for key in EXPENSE_FIELDS.values()]
    monthly_base = sum(monthly_expenses) + _state_number("expense_travel") / 12
    annual_spend_today = annual_expenses(monthly_expenses, _state_number("expense_travel"))
    monthly_income = _state_number("monthly_income")
    monthly_sip = _state_number("monthly_sip") + _state_number("additional_monthly")
    step_up = _state_number("sip_step_up") / 100
    annual_lump_sum = _state_number("annual_lump_sum")
    assets = {label: _state_number(key) for label, key in ASSET_FIELDS.items()}
    accessible_keys = (
        "Equity mutual funds",
        "Debt / hybrid mutual funds",
        "Direct stocks",
        "FD / RD",
        "Liquid gold / gold ETFs",
        "Bank savings",
        "Other accessible investments",
    )
    locked_keys = (
        "EPF / VPF",
        "PPF",
        "NPS",
        "Sovereign Gold Bonds",
    )
    accessible_asset_total = sum(assets[key] for key in accessible_keys)
    earmarked_goal_assets = _state_number("goals_funded")
    if earmarked_goal_assets > accessible_asset_total:
        st.error("Goal assets earmarked cannot exceed the accessible investments entered above.")
        return None
    accessible_corpus = accessible_asset_total - earmarked_goal_assets
    age_adjustments = _input_value("age_adjustments", [])
    goals, _ = _nonempty_rows(_input_value("goals", []), ("Cost today", "At age"))

    effective_returns = {
        key: value / 100 - (assumptions["tax_drag"] or 0.0)
        for key, value in assumptions["returns"].items()
    }
    if any(value <= -0.95 for value in effective_returns.values()):
        st.error("The estimated tax/fee drag leaves a return assumption at or below -95%. Please review it.")
        return None

    years_to_retirement = retirement_age - current_age
    health_buffer = _state_number("health_buffer")
    emergency_buffer = _state_number("emergency_buffer")
    liabilities_at_retirement = _state_number("retirement_liabilities")
    volatility = assumptions["volatility"]
    moderate_return = effective_returns["moderate"]
    central_inflation = 0.06
    primary_cashflows = retirement_cashflows(
        current_age=current_age,
        retirement_age=retirement_age,
        end_age=plan_end_age,
        monthly_base=monthly_base,
        inflation=central_inflation,
        age_adjustments=age_adjustments,
        one_offs=goals,
    )
    if not primary_cashflows:
        st.error("The plan-through age must leave at least one retirement spending year.")
        return None

    reserve = retirement_reserves(
        current_age=current_age,
        retirement_age=retirement_age,
        inflation=central_inflation,
        health_buffer_today=health_buffer,
        emergency_buffer_today=emergency_buffer,
        liabilities_at_retirement=liabilities_at_retirement,
    )
    goal_reserve = retirement_goal_reserve(
        current_age=current_age,
        retirement_age=retirement_age,
        end_age=plan_end_age,
        inflation=central_inflation,
        one_offs=goals,
    )
    pre_goal_reserve = pre_retirement_goal_reserve(
        current_age=current_age,
        retirement_age=retirement_age,
        inflation=central_inflation,
        annual_return=moderate_return,
        one_offs=goals,
    )
    all_goal_reserve = goal_reserve + pre_goal_reserve
    core_cashflows = retirement_cashflows(
        current_age=current_age,
        retirement_age=retirement_age,
        end_age=plan_end_age,
        monthly_base=monthly_base,
        inflation=central_inflation,
        age_adjustments=age_adjustments,
    )
    first_year_core_spend = core_cashflows[0]
    simple_targets = {
        0.04: corpus_from_withdrawal_rate(first_year_core_spend, 0.04, reserve + all_goal_reserve),
        0.035: corpus_from_withdrawal_rate(first_year_core_spend, 0.035, reserve + all_goal_reserve),
        0.03: corpus_from_withdrawal_rate(first_year_core_spend, 0.03, reserve + all_goal_reserve),
    }

    inflation_rows: list[dict[str, float | int | str]] = []
    distribution_by_inflation: dict[float, list[float]] = {}
    for inflation in INFLATION_SCENARIOS:
        cashflows = retirement_cashflows(
            current_age=current_age,
            retirement_age=retirement_age,
            end_age=plan_end_age,
            monthly_base=monthly_base,
            inflation=inflation,
            age_adjustments=age_adjustments,
            one_offs=goals,
        )
        scenario_reserve = retirement_reserves(
            current_age=current_age,
            retirement_age=retirement_age,
            inflation=inflation,
            health_buffer_today=health_buffer,
            emergency_buffer_today=emergency_buffer,
            liabilities_at_retirement=liabilities_at_retirement,
        )
        scenario_pre_goal_reserve = pre_retirement_goal_reserve(
            current_age=current_age,
            retirement_age=retirement_age,
            inflation=inflation,
            annual_return=moderate_return,
            one_offs=goals,
        )
        needs = required_corpus_distribution(
            cashflows,
            moderate_return,
            volatility,
            reserves=scenario_reserve + scenario_pre_goal_reserve,
            simulations=SIMULATIONS,
            seed=42 + int(inflation * 100),
        )
        distribution_by_inflation[inflation] = needs
        inflation_rows.append(
            {
                "Inflation": f"{inflation:.0%}",
                "First-year spending": cashflows[0],
                "Simple 3.5% target": corpus_from_withdrawal_rate(
                    retirement_cashflows(
                        current_age=current_age,
                        retirement_age=retirement_age,
                        end_age=plan_end_age,
                        monthly_base=monthly_base,
                        inflation=inflation,
                        age_adjustments=age_adjustments,
                    )[0],
                    0.035,
                    scenario_reserve
                    + scenario_pre_goal_reserve
                    + retirement_goal_reserve(
                        current_age=current_age,
                        retirement_age=retirement_age,
                        end_age=plan_end_age,
                        inflation=inflation,
                        one_offs=goals,
                    ),
                ),
                "Median simulation": percentile(needs, 0.5),
                "90th percentile simulation": percentile(needs, 0.9),
            }
        )

    target_distribution = distribution_by_inflation[central_inflation]
    target_median = percentile(target_distribution, 0.5)
    target_p90 = percentile(target_distribution, 0.9)
    if years_to_retirement == 0 and accessible_corpus < target_p90:
        st.error(
            "Your target retirement age is today, but the accessible corpus is below the illustrative target. "
            "A monthly SIP cannot close an immediate gap; choose a later age or review the corpus and goals."
        )
        return None
    sip_scenarios: list[dict[str, float | str]] = []
    projected_by_return: dict[str, float] = {}
    required_by_return: dict[str, float] = {}
    for label, key in (
        ("Conservative", "conservative"),
        ("Moderate", "moderate"),
        ("Optimistic", "optimistic"),
    ):
        annual_return = effective_returns[key]
        required_sip = required_monthly_sip(
            target=target_p90,
            initial_corpus=accessible_corpus,
            years=years_to_retirement,
            annual_lump_sum=annual_lump_sum,
            annual_step_up=step_up,
            annual_return=annual_return,
        )
        projected = project_balance(
            accessible_corpus,
            monthly_sip,
            years_to_retirement,
            annual_lump_sum,
            step_up,
            annual_return,
        )
        required_by_return[key] = required_sip
        projected_by_return[key] = projected
        sip_scenarios.append(
            {
                "Scenario": label,
                "Assumed annual return": annual_return,
                "Required total monthly investment": required_sip,
                "Current + available monthly": monthly_sip,
                "Additional monthly needed": max(0.0, required_sip - monthly_sip),
                "Projected corpus at retirement": projected,
                "Annual investment at today's rate": required_sip * 12 + annual_lump_sum,
            }
        )
    sip_stepup_sensitivity = []
    for stepup_scenario in (0.05, 0.10, 0.15):
        sip_stepup_sensitivity.append(
            {
                "Annual SIP step-up": stepup_scenario,
                "Projected corpus": project_balance(
                    accessible_corpus,
                    monthly_sip,
                    years_to_retirement,
                    annual_lump_sum,
                    stepup_scenario,
                    moderate_return,
                ),
                "Required starting monthly investment": required_monthly_sip(
                    target=target_p90,
                    initial_corpus=accessible_corpus,
                    years=years_to_retirement,
                    annual_lump_sum=annual_lump_sum,
                    annual_step_up=stepup_scenario,
                    annual_return=moderate_return,
                ),
            }
        )

    liabilities = {label: _state_number(key) for label, key in LIABILITY_FIELDS.items()}
    locked_assets = sum(assets[key] for key in locked_keys)
    illiquid_assets = assets["Real estate"] + assets["Unrealized ESOPs"]
    total_assets = sum(assets.values())
    current_liabilities = sum(liabilities.values())
    net_worth = total_assets - current_liabilities
    st.session_state["accessible_corpus"] = accessible_corpus
    projected_moderate = projected_by_return["moderate"]

    target_curve: dict[int, float] = {}
    for age in range(current_age, retirement_age + 1):
        core = retirement_cashflows(
            current_age=current_age,
            retirement_age=age,
            end_age=max(age + 1, plan_end_age),
            monthly_base=monthly_base,
            inflation=central_inflation,
            age_adjustments=age_adjustments,
        )
        age_reserve = retirement_reserves(
            current_age=current_age,
            retirement_age=age,
            inflation=central_inflation,
            health_buffer_today=health_buffer,
            emergency_buffer_today=emergency_buffer,
            liabilities_at_retirement=liabilities_at_retirement,
        )
        age_goal_reserve = retirement_goal_reserve(
            current_age=current_age,
            retirement_age=age,
            end_age=max(age + 1, plan_end_age),
            inflation=central_inflation,
            one_offs=goals,
        )
        age_pre_goal_reserve = pre_retirement_goal_reserve(
            current_age=current_age,
            retirement_age=age,
            inflation=central_inflation,
            annual_return=moderate_return,
            one_offs=goals,
        )
        target_curve[age] = corpus_from_withdrawal_rate(
            core[0] if core else annual_spend_today,
            0.035,
            age_reserve + age_goal_reserve + age_pre_goal_reserve,
        )

    projection = annual_projection(
        current_age=current_age,
        initial_corpus=accessible_corpus,
        monthly_sip=monthly_sip,
        years=years_to_retirement,
        annual_lump_sum=annual_lump_sum,
        annual_step_up=step_up,
        annual_return=moderate_return,
        inflation=central_inflation,
        target_at_age=target_curve,
    )
    fi_age = next(
        (int(row["Age"]) for row in projection if row["Projected wealth"] >= row["FIRE target"]),
        None,
    )

    lifestyle_targets: dict[str, float] = {}
    for label, factor, part_time in (
        ("Lean FIRE", assumptions["lean_ratio"], 0.0),
        ("Regular FIRE", 1.0, 0.0),
        ("Fat FIRE", assumptions["fat_ratio"], 0.0),
        ("Barista FIRE", 1.0, _state_number("part_time_income")),
    ):
        category_cashflows = retirement_cashflows(
            current_age=current_age,
            retirement_age=retirement_age,
            end_age=plan_end_age,
            monthly_base=monthly_base * factor,
            inflation=central_inflation,
            age_adjustments=age_adjustments,
            one_offs=goals,
            part_time_income_monthly=part_time,
        )
        category_needs = required_corpus_distribution(
            category_cashflows,
            moderate_return,
            volatility,
            reserves=reserve + pre_goal_reserve,
            simulations=SIMULATIONS,
            seed=925 + len(label),
        )
        lifestyle_targets[label] = percentile(category_needs, 0.9)

    selected_equity, selected_gold = {
        "Conservative": (40.0, 10.0),
        "Balanced": (60.0, 10.0),
        "Growth-oriented": (75.0, 5.0),
    }[assumptions["risk_profile"]]
    if years_to_retirement < 10:
        selected_equity = max(30.0, selected_equity - (10 - years_to_retirement) * 1.5)
    selected_debt = max(0.0, 100.0 - selected_equity - selected_gold)

    age_success: dict[int, float | None] = {}
    for age in (85, 90, 95):
        if retirement_age > age:
            age_success[age] = None
            continue
        age_cashflows = retirement_cashflows(
            current_age=current_age,
            retirement_age=retirement_age,
            end_age=max(age + 1, retirement_age + 1),
            monthly_base=monthly_base,
            inflation=central_inflation,
            age_adjustments=age_adjustments,
            one_offs=goals,
        )
        age_success[age] = retirement_success_rate(
            projected_moderate,
            age_cashflows,
            moderate_return,
            volatility,
            simulations=SIMULATIONS,
            seed=100 + age,
        )
    stress_success: dict[str, float | None] = {
        "25% equity correction at retirement": None,
        "8% inflation": None,
        "Conservative return": None,
    }
    if retirement_age <= 90:
        central_to_90 = retirement_cashflows(
            current_age=current_age,
            retirement_age=retirement_age,
            end_age=91,
            monthly_base=monthly_base,
            inflation=central_inflation,
            age_adjustments=age_adjustments,
            one_offs=goals,
        )
        high_inflation_to_90 = retirement_cashflows(
            current_age=current_age,
            retirement_age=retirement_age,
            end_age=91,
            monthly_base=monthly_base,
            inflation=0.08,
            age_adjustments=age_adjustments,
            one_offs=goals,
        )
        stress_success["25% equity correction at retirement"] = retirement_success_rate(
            projected_moderate * (1 - selected_equity / 100 * 0.25),
            central_to_90,
            moderate_return,
            volatility,
            simulations=SIMULATIONS,
            seed=250,
        )
        stress_success["8% inflation"] = retirement_success_rate(
            projected_moderate,
            high_inflation_to_90,
            moderate_return,
            volatility,
            simulations=SIMULATIONS,
            seed=280,
        )
        stress_success["Conservative return"] = retirement_success_rate(
            projected_moderate,
            central_to_90,
            effective_returns["conservative"],
            volatility,
            simulations=SIMULATIONS,
            seed=290,
        )

    plan_rows: list[dict[str, float | int | str]] = []
    for plan_name, plan_age in (("Plan A · Early", 45), ("Plan B · Balanced", 50), ("Plan C · Flexible", 55)):
        if plan_age <= current_age or plan_age >= plan_end_age:
            continue
        plan_cashflows = retirement_cashflows(
            current_age=current_age,
            retirement_age=plan_age,
            end_age=plan_end_age,
            monthly_base=monthly_base,
            inflation=central_inflation,
            age_adjustments=age_adjustments,
            one_offs=goals,
        )
        plan_reserve = retirement_reserves(
            current_age=current_age,
            retirement_age=plan_age,
            inflation=central_inflation,
            health_buffer_today=health_buffer,
            emergency_buffer_today=emergency_buffer,
            liabilities_at_retirement=liabilities_at_retirement,
        )
        plan_pre_goal_reserve = pre_retirement_goal_reserve(
            current_age=current_age,
            retirement_age=plan_age,
            inflation=central_inflation,
            annual_return=moderate_return,
            one_offs=goals,
        )
        plan_needs = required_corpus_distribution(
            plan_cashflows,
            moderate_return,
            volatility,
            reserves=plan_reserve + plan_pre_goal_reserve,
            simulations=SIMULATIONS,
            seed=plan_age,
        )
        plan_target = percentile(plan_needs, 0.9)
        plan_sip = required_monthly_sip(
            target=plan_target,
            initial_corpus=accessible_corpus,
            years=plan_age - current_age,
            annual_lump_sum=annual_lump_sum,
            annual_step_up=step_up,
            annual_return=moderate_return,
        )
        plan_rows.append(
            {
                "Plan": plan_name,
                "Retire at age": plan_age,
                "Expected retirement year": date.today().year + plan_age - current_age,
                "P90 illustrative corpus": plan_target,
                "Required monthly investment": plan_sip,
                "Annual investment at today's rate": plan_sip * 12 + annual_lump_sum,
                "Investment years remaining": plan_age - current_age,
            }
        )

    coast_target_today = target_p90 / (1 + moderate_return) ** max(0, years_to_retirement)
    financial_allocation = {
        "Equity funds / stocks": assets["Equity mutual funds"] + assets["Direct stocks"],
        "Debt funds / deposits": assets["Debt / hybrid mutual funds"] + assets["FD / RD"],
        "Retirement accounts": sum(assets[key] for key in locked_keys[:3]),
        "Gold": assets["Liquid gold / gold ETFs"] + assets["Sovereign Gold Bonds"],
        "Cash / other": assets["Bank savings"] + assets["Other accessible investments"],
    }

    return {
        "current_age": current_age,
        "current_year": date.today().year,
        "retirement_age": retirement_age,
        "plan_end_age": plan_end_age,
        "years_to_retirement": years_to_retirement,
        "monthly_expenses": monthly_expenses,
        "monthly_base": monthly_base,
        "annual_spend_today": annual_spend_today,
        "monthly_income": monthly_income,
        "projected_monthly_income": monthly_income
        * (1 + _state_number("salary_growth") / 100) ** years_to_retirement,
        "annual_bonus": _state_number("annual_bonus"),
        "monthly_sip": monthly_sip,
        "step_up": step_up,
        "annual_lump_sum": annual_lump_sum,
        "effective_returns": effective_returns,
        "volatility": volatility,
        "tax_drag": assumptions["tax_drag"],
        "inflation_rows": inflation_rows,
        "simple_targets": simple_targets,
        "target_median": target_median,
        "target_p90": target_p90,
        "primary_cashflows": primary_cashflows,
        "reserve": reserve,
        "goal_reserve": all_goal_reserve,
        "sip_scenarios": sip_scenarios,
        "sip_stepup_sensitivity": sip_stepup_sensitivity,
        "required_by_return": required_by_return,
        "projected_by_return": projected_by_return,
        "projected_moderate": projected_moderate,
        "assets": assets,
        "liabilities": liabilities,
        "accessible_corpus": accessible_corpus,
        "accessible_asset_total": accessible_asset_total,
        "earmarked_goal_assets": earmarked_goal_assets,
        "locked_assets": locked_assets,
        "illiquid_assets": illiquid_assets,
        "total_assets": total_assets,
        "current_liabilities": current_liabilities,
        "net_worth": net_worth,
        "projection": projection,
        "fi_age": fi_age,
        "lifestyle_targets": lifestyle_targets,
        "age_success": age_success,
        "stress_success": stress_success,
        "plans": plan_rows,
        "coast_target_today": coast_target_today,
        "risk_profile": assumptions["risk_profile"],
        "allocation": {
            "Equity": selected_equity,
            "Debt / fixed income": selected_debt,
            "Gold": selected_gold,
        },
        "financial_allocation": financial_allocation,
        "lean_ratio": assumptions["lean_ratio"],
        "fat_ratio": assumptions["fat_ratio"],
        "first_year_core_spend": first_year_core_spend,
    }


def _render_results(result: dict[str, Any]) -> None:
    st.markdown("---")
    st.markdown('<div class="eyebrow">YOUR FINANCIAL INDEPENDENCE DASHBOARD</div>', unsafe_allow_html=True)
    st.title("The numbers behind your next chapter")
    tax_status = (
        "Tax/fee drag included in your return assumptions."
        if result["tax_drag"] is not None
        else "Before individual taxes and fees; tax treatment is not calculated account by account."
    )
    st.markdown(
        f'<div class="section-note">{tax_status} All amounts are illustrative, in nominal rupees unless marked “today’s rupees”.</div>',
        unsafe_allow_html=True,
    )

    if result["fi_age"] is None:
        fi_timeline = f"Not reached by age {result['retirement_age']} under the selected moderate scenario"
    else:
        fi_year = result["current_year"] + result["fi_age"] - result["current_age"]
        fi_timeline = f"Around age {result['fi_age']} · {fi_year} in the moderate projection"
    metric_cols = st.columns(4)
    metric_cols[0].metric("Accessible corpus today", format_inr(result["accessible_corpus"]))
    metric_cols[1].metric("P90 retirement target · 6% inflation", format_inr(result["target_p90"]))
    metric_cols[2].metric("Projected at retirement · moderate", format_inr(result["projected_moderate"]))
    metric_cols[3].metric("Indicative FI milestone", fi_timeline)

    with st.container(border=True):
        st.subheader("Your financial snapshot")
        snapshot_cols = st.columns(4)
        snapshot_cols[0].metric("Current net worth", format_inr(result["net_worth"]))
        snapshot_cols[1].metric("Current annual spending", format_inr(result["annual_spend_today"]))
        monthly_surplus = result["monthly_income"] - result["monthly_base"]
        snapshot_cols[2].metric("Monthly income less spending", format_inr(monthly_surplus))
        savings_rate = (
            max(0.0, monthly_surplus) / result["monthly_income"]
            if result["monthly_income"] > 0
            else 0.0
        )
        snapshot_cols[3].metric("Savings rate", f"{savings_rate:.1%}")
        st.caption(
            f"Profile: age {result['current_age']} today → target retirement at age "
            f"{result['retirement_age']} (around {date.today().year + result['years_to_retirement']}); "
            f"plan through age {result['plan_end_age']}. City: "
            f"{_input_value('city', '') or 'not provided'}. Family / dependents: "
            f"{_input_value('family', '') or 'not provided'}."
        )
        st.caption(
            f"Current assets: {format_inr(result['total_assets'])} · Current liabilities: "
            f"{format_inr(result['current_liabilities'])} · Locked retirement assets: "
            f"{format_inr(result['locked_assets'])} · Property + unrealized ESOPs: "
            f"{format_inr(result['illiquid_assets'])}."
        )
        st.caption(
            "Accessible corpus excludes property, EPF/VPF, PPF, NPS, Sovereign Gold Bonds and unrealized ESOPs. "
            f"It also excludes {format_inr(result['earmarked_goal_assets'])} earmarked for other goals. "
            "It is not reduced by current liabilities; expected debt at retirement is included separately in the target."
        )

    with st.container(border=True):
        st.subheader("How your FIRE number is built")
        st.markdown(
            f"At age **{result['retirement_age']}**, your core first-year spending estimate is "
            f"**{format_inr(result['first_year_core_spend'])}**. The target includes a healthcare/emergency "
            f"buffer of **{format_inr(result['reserve'])}** and planned retirement goals of "
            f"**{format_inr(result['goal_reserve'])}**."
        )
        st.caption(
            "Future annual spending = today's annual spending × (1 + inflation) ^ years to retirement. "
            "Age-based changes and one-off goals are layered on top."
        )
        rate_cols = st.columns(3)
        for col, (rate, target) in zip(
            rate_cols,
            (
                (4.0, result["simple_targets"][0.04]),
                (3.5, result["simple_targets"][0.035]),
                (3.0, result["simple_targets"][0.03]),
            ),
        ):
            col.metric(f"{rate:.1f}% withdrawal rule", format_inr(target))
        st.caption(
            "Simple targets = first-year core spending ÷ withdrawal rate + buffers and planned goals. "
            "The 4% rule comes from a different historical market and retirement-duration context; "
            "a long Indian retirement, taxes, asset allocation, inflation and poor early returns can make it inadequate."
        )
        inflation_frame = pd.DataFrame(result["inflation_rows"])
        for column in inflation_frame.columns[1:]:
            inflation_frame[column] = inflation_frame[column].map(format_inr)
        st.dataframe(inflation_frame, hide_index=True, width="stretch")
        st.caption(
            "The 90th-percentile simulated corpus is a conservative illustration from 3,000 simplified return paths, "
            "not a guarantee or a 90% probability of success. Pre-retirement goal costs are conservatively ring-fenced "
            "in the target rather than modeled as date-specific withdrawals; separately earmarked assets are excluded "
            "from the accessible corpus. If a goal is already funded, enter that amount in Step 2 to avoid counting it twice."
        )

    with st.container(border=True):
        st.subheader("Monthly investment required")
        sip_frame = pd.DataFrame(result["sip_scenarios"])
        display_sip = sip_frame.copy()
        for column in (
            "Required total monthly investment",
            "Current + available monthly",
            "Additional monthly needed",
            "Projected corpus at retirement",
            "Annual investment at today's rate",
        ):
            display_sip[column] = display_sip[column].map(format_inr)
        display_sip["Assumed annual return"] = display_sip["Assumed annual return"].map(
            lambda value: f"{value:.1%}"
        )
        st.dataframe(display_sip, hide_index=True, width="stretch")
        stepup_display = pd.DataFrame(result["sip_stepup_sensitivity"])
        stepup_display["Annual SIP step-up"] = stepup_display["Annual SIP step-up"].map(
            lambda value: f"{value:.0%}"
        )
        for column in ("Projected corpus", "Required starting monthly investment"):
            stepup_display[column] = stepup_display[column].map(format_inr)
        st.markdown("**What a faster annual SIP increase could change**")
        st.dataframe(stepup_display, hide_index=True, width="stretch")
        moderate_needed = result["required_by_return"]["moderate"]
        current_monthly = result["monthly_sip"]
        if moderate_needed > current_monthly:
            st.markdown(
                f"At the moderate assumption, the estimated total monthly investment needed is "
                f"**{format_inr(moderate_needed)}**. That is about **{format_inr(moderate_needed-current_monthly)}** "
                "more than your current SIP plus stated additional capacity."
            )
        else:
            st.success("Your stated monthly investment capacity meets the estimated moderate-scenario SIP requirement; keep reviewing assumptions and goals.")
        st.caption("Required SIP is solved against the P90 target, with your accessible corpus and annual lump sum included. The step-up comparison shows how a 5%, 10%, or 15% yearly increase changes the projection.")

    with st.container(border=True):
        st.subheader("FIRE lifestyle categories")
        lifestyle_frame = pd.DataFrame(
            [
                {"Category": label, "Illustrative P90 target": value}
                for label, value in result["lifestyle_targets"].items()
            ]
        )
        lifestyle_frame["Illustrative P90 target"] = lifestyle_frame["Illustrative P90 target"].map(format_inr)
        st.dataframe(lifestyle_frame, hide_index=True, width="stretch")
        if result["accessible_corpus"] >= result["coast_target_today"]:
            st.markdown(
                f"**Coast FIRE screen:** accessible assets ({format_inr(result['accessible_corpus'])}) are at or above "
                f"the illustrative amount that could grow to the regular target without further contributions "
                f"({format_inr(result['coast_target_today'])}). This assumes the selected moderate return persists."
            )
        else:
            st.markdown(
                f"**Coast FIRE screen:** today's accessible assets are below the illustrative coast amount "
                f"({format_inr(result['coast_target_today'])}); the gap is {format_inr(result['coast_target_today']-result['accessible_corpus'])}."
            )
        st.caption("Lean/Fat percentages are your editable scenario settings. Barista FIRE subtracts your entered part-time income from annual spending, floored at ₹0.")

    with st.container(border=True):
        st.subheader("Your wealth path")
        projection_frame = pd.DataFrame(result["projection"])
        chart_cols = st.columns(2)
        with chart_cols[0]:
            chart = go.Figure()
            chart.add_trace(
                go.Scatter(
                    x=projection_frame["Age"],
                    y=projection_frame["Projected wealth"],
                    mode="lines",
                    name="Projected wealth",
                    line=dict(color="#6a8cff", width=3),
                )
            )
            chart.add_trace(
                go.Scatter(
                    x=projection_frame["Age"],
                    y=projection_frame["FIRE target"],
                    mode="lines",
                    name="Age-based 3.5% target",
                    line=dict(color="#55dfbd", dash="dash"),
                )
            )
            chart.update_layout(title="Projected wealth vs age-based FIRE target", xaxis_title="Age", yaxis_title="₹")
            _currency_chart_theme(chart)
            st.plotly_chart(chart, width="stretch")
        with chart_cols[1]:
            latest = result["projection"][-1]
            compare = pd.DataFrame(
                [
                    {"Measure": "P90 target", "Amount": result["target_p90"]},
                    {"Measure": "Projected wealth", "Amount": result["projected_moderate"]},
                ]
            )
            chart = px.bar(
                compare,
                x="Measure",
                y="Amount",
                color="Measure",
                color_discrete_sequence=["#55dfbd", "#6a8cff"],
                title="At your target retirement age",
            )
            chart.update_layout(yaxis_title="₹", showlegend=False)
            _currency_chart_theme(chart)
            st.plotly_chart(chart, width="stretch")
            real_at_retirement = float(latest["Today's rupees"])
            st.caption(
                f"At target retirement, projected wealth in today's rupees is "
                f"{format_inr(real_at_retirement)}."
            )

        threshold = result["target_p90"]
        milestones = []
        for share in (0.25, 0.5, 0.75, 1.0):
            milestone_age = next(
                (
                    int(row["Age"])
                    for row in result["projection"]
                    if float(row["Projected wealth"]) >= threshold * share
                ),
                None,
            )
            milestones.append(
                {"Milestone": f"{share:.0%}", "Age": milestone_age if milestone_age else None}
            )
        milestone_frame = pd.DataFrame(milestones)
        st.markdown("**P90 corpus milestones**")
        st.dataframe(milestone_frame, hide_index=True, width="stretch")
        timeline = milestone_frame.dropna(subset=["Age"])
        if not timeline.empty:
            timeline_chart = px.scatter(
                timeline,
                x="Age",
                y="Milestone",
                color="Milestone",
                title="Age when each corpus milestone is reached",
                color_discrete_sequence=["#55dfbd", "#6a8cff", "#f0bf68", "#ff8e8e"],
            )
            timeline_chart.update_traces(marker=dict(size=14))
            timeline_chart.update_layout(xaxis_title="Age", yaxis_title="")
            _currency_chart_theme(timeline_chart)
            st.plotly_chart(timeline_chart, width="stretch")
        else:
            st.info("The projection does not reach these P90 corpus milestones by the target retirement age.")
        st.caption(
            "The projection applies the moderate return assumption to month-end contributions. "
            "Today's-rupee wealth adjusts nominal projection for 6% inflation."
        )
        details = projection_frame.copy()
        for column in (
            "Starting balance",
            "Annual contribution",
            "Estimated growth",
            "Projected wealth",
            "Today's rupees",
            "FIRE target",
            "Gap",
        ):
            details[column] = details[column].map(format_inr)
        with st.expander("Open the year-wise wealth projection"):
            st.dataframe(details, hide_index=True, width="stretch")

    with st.container(border=True):
        st.subheader("Net worth and monthly cash flow")
        chart_cols = st.columns(2)
        with chart_cols[0]:
            asset_data = [
                {"Asset": name, "Value": value}
                for name, value in result["assets"].items()
                if value > 0
            ]
            if asset_data:
                chart = px.pie(
                    pd.DataFrame(asset_data),
                    names="Asset",
                    values="Value",
                    hole=0.58,
                    title="Current assets (liabilities shown separately)",
                    color_discrete_sequence=px.colors.qualitative.Safe,
                )
                _currency_chart_theme(chart)
                st.plotly_chart(chart, width="stretch")
            else:
                st.info("No positive asset values were entered.")
        with chart_cols[1]:
            flow = pd.DataFrame(
                [
                    {"Monthly flow": "In-hand income", "Amount": result["monthly_income"]},
                    {"Monthly flow": "Household spending", "Amount": result["monthly_base"]},
                    {"Monthly flow": "SIP + additional capacity", "Amount": result["monthly_sip"]},
                ]
            )
            chart = px.bar(
                flow,
                x="Monthly flow",
                y="Amount",
                color="Monthly flow",
                color_discrete_sequence=["#55dfbd", "#ff8e8e", "#6a8cff"],
                title="Monthly income, spending and investments",
            )
            chart.update_layout(yaxis_title="₹", showlegend=False)
            _currency_chart_theme(chart)
            st.plotly_chart(chart, width="stretch")

    with st.container(border=True):
        st.subheader("Investment allocation illustration")
        allocation_cols = st.columns([1, 1.35])
        with allocation_cols[0]:
            allocation_frame = pd.DataFrame(
                [{"Asset class": key, "Suggested share": value} for key, value in result["allocation"].items()]
            )
            chart = px.pie(
                allocation_frame,
                names="Asset class",
                values="Suggested share",
                hole=0.55,
                title=f"{result['risk_profile']} profile · illustrative",
                color_discrete_sequence=["#6a8cff", "#55dfbd", "#f0bf68"],
            )
            chart.update_traces(textinfo="label+percent")
            _currency_chart_theme(chart)
            st.plotly_chart(chart, width="stretch")
        with allocation_cols[1]:
            st.markdown(
                f"**Illustrative allocation:** equity {result['allocation']['Equity']:.0f}%, "
                f"debt/fixed income {result['allocation']['Debt / fixed income']:.0f}%, "
                f"gold {result['allocation']['Gold']:.0f}%. The equity weight is moderated when retirement is within ten years."
            )
            st.markdown(
                """
                | Category | Why it may fit | Illustrative long-run return range | Broad allocation range (illustrative) | Risk / liquidity / tax notes |
                |---|---|---:|---:|---|
                | Broad-market equity index / diversified funds | Long-horizon growth, diversified exposure | 8–12% nominal | 30–75% | High volatility; market-linked; gains tax depends on current rules and holding period. |
                | EPF, PPF, government securities, deposits | Stability and retirement cash-flow matching | 5–7% nominal | 20–60% | Product-specific lock-ins, rates and tax rules; deposit protection limits apply. |
                | NPS | Retirement-focused diversified investing | 7–10% nominal | 0–30% of financial assets | Underlying mix varies; withdrawal/annuity restrictions and tax treatment depend on current regulations. |
                | Gold ETF / SGB | Potential diversification, not a core income source | 4–7% nominal | 5–10% | Price risk; SGB liquidity/exit terms differ from ETFs; tax depends on instrument and rules. |
                | REITs / InvITs | Optional income-oriented diversification | 6–10% total-return illustration | 0–10% | Market and distribution risk; tax treatment varies; not equivalent to a bank deposit. |
                """
            )
            st.caption("Return ranges are broad illustrative assumptions only. They are neither forecasts nor guaranteed product returns.")

    with st.container(border=True):
        st.subheader("Retirement withdrawal and sequence-risk check")
        success_cols = st.columns(3)
        for col, age in zip(success_cols, (85, 90, 95)):
            success = result["age_success"][age]
            col.metric(
                f"Simulated success through age {age}",
                "Not applicable" if success is None else f"{success:.0%}",
                help="Share of simplified return paths that funded the modeled withdrawals.",
            )
        st.caption(
            "Sequence risk means weak returns early in retirement can hurt more when withdrawals continue. "
            "These simulations are sensitive to your editable return, volatility and inflation assumptions."
        )
        stress_cols = st.columns(3)
        for col, (stress_name, stress_rate) in zip(stress_cols, result["stress_success"].items()):
            col.metric(
                stress_name,
                "Not applicable" if stress_rate is None else f"{stress_rate:.0%}",
                help="Simulated share funding withdrawals through age 90 under the named stress case.",
            )
        st.caption(
            "Stress cases hold the retirement corpus at the moderate projection, then apply one shock: "
            "a 25% equity correction at retirement, 8% inflation, or conservative returns. "
            "They are separate scenarios, not a combined worst case."
        )
        withdrawal_equity = min(60.0, max(35.0, result["allocation"]["Equity"] - 10.0))
        withdrawal_debt = 100.0 - withdrawal_equity
        st.markdown(
            f"""
            **Illustrative operating plan**
            - Keep roughly 2–3 years of planned withdrawals in accessible, lower-volatility assets; avoid relying on a sale of property or locked accounts for near-term spending.
            - A starting retirement mix around **{withdrawal_equity:.0f}% diversified equity / {withdrawal_debt:.0f}% high-quality debt and cash** is an educational example, not a prescribed allocation.
            - Review withdrawals annually; set a spending guardrail after a major market decline rather than automatically raising withdrawals by inflation.
            - Rebalance systematically, maintain separate health cover and emergency liquidity, and plan tax-efficient withdrawals with a qualified tax professional.
            """
        )

    with st.container(border=True):
        st.subheader("Three retirement-age paths")
        if result["plans"]:
            plans_frame = pd.DataFrame(result["plans"])
            display = plans_frame.copy()
            for column in (
                "P90 illustrative corpus",
                "Required monthly investment",
                "Annual investment at today's rate",
            ):
                display[column] = display[column].map(format_inr)
            st.dataframe(display, hide_index=True, width="stretch")
            st.caption(
                "Plan A/B/C use ages 45/50/55 where those ages remain ahead of your current age and before your plan-through age. "
                "The retirement target year is estimated from your current age and the selected target age."
            )
        else:
            st.info("Plans A/B/C at ages 45, 50 and 55 do not fall within your remaining age range; use the custom target age above.")

    with st.container(border=True):
        st.subheader("Risk and next actions")
        gap = max(0.0, result["target_p90"] - result["projected_moderate"])
        risk_items = []
        if gap > 0:
            risk_items.append(
                f"**Corpus gap:** the moderate projection is {format_inr(gap)} below the 6% inflation P90 target."
            )
        age_95_success = result["age_success"].get(95)
        if age_95_success is not None and age_95_success < 0.8:
            risk_items.append("**Longevity / sequence risk:** the modeled probability of funding through age 95 is below 80%; test a later retirement, lower spending, or more conservative withdrawals.")
        if result["illiquid_assets"] > result["accessible_corpus"]:
            risk_items.append("**Liquidity concentration:** property and unrealized ESOPs exceed accessible investments; do not treat them as ready retirement cash.")
        if _state_number("health_cover") <= 0:
            risk_items.append("**Healthcare:** no current health cover amount was supplied; verify adequate independent cover and exclusions before retirement.")
        if not risk_items:
            risk_items.append("The dashboard did not flag a large modeled corpus gap; review the assumptions and stress scenarios rather than treating this as a guarantee.")
        for item in risk_items:
            st.markdown(f"- {item}")

        priorities = [
            ("1 · Protect", "Review health cover, emergency cash, beneficiaries and high-interest liabilities."),
            ("2 · Automate", f"Compare your SIP + available capacity ({format_inr(result['monthly_sip'])}/month) with the moderate requirement ({format_inr(result['required_by_return']['moderate'])}/month)."),
            ("3 · Separate goals", "Keep education, home and other near-term goals in separate buckets from retirement money."),
            ("4 · Rebalance", "Review the asset mix and withdrawal plan at least every six months; adjust for actual expenses and tax rules."),
        ]
        for title, detail in priorities:
            st.markdown(f"**{title}:** {detail}")

    with st.container(border=True):
        st.subheader("Indian tax and product-rule checkpoints")
        st.markdown(
            """
            Tax is not calculated by account, product, holding period, or old/new regime in this planner. Equity and debt gains, interest/dividends, EPF/PPF and NPS withdrawals may receive different treatment; the relevant rule depends on the applicable tax year and product. For Tax Year 2026–27, check the Income Tax Department's current Income-tax Act, 2025 resources as well as any transition guidance for earlier years. Do not treat the optional tax/fee drag as a tax estimate.

            Verify current rules with official sources before acting:
            - [Income Tax Department portal and tax resources](https://www.incometax.gov.in/iec/foportal/)
            - [PFRDA FAQ: NPS exits and withdrawals](https://www.pfrda.org.in/w/faqs/exits-and-withdrawals-from-national-pension-system-nps-for-all-citizen-model)
            - [EPFO official portal](https://www.epfindia.gov.in/)

            Check health insurance exclusions, waiting periods and pre-existing condition coverage; keep children's higher-education funding separate. This is financial education and planning support, not personal investment, tax, or legal advice; consult a SEBI-registered investment adviser and qualified tax professional.
            """
        )


st.markdown('<div class="eyebrow">A CLEARER PATH TO FINANCIAL INDEPENDENCE</div>', unsafe_allow_html=True)
st.title("How much do you need to retire?")
st.markdown(
    '<div class="hero"><span class="eyebrow">INDIA · FIRE PLANNER</span><br>'
    '<span style="font-size:1.04rem;color:#d3ddef">A practical, editable view of your retirement number, monthly investing path, and the assumptions behind both.</span><br>'
    '<span class="small">Your entries stay in this Streamlit session. Nothing is sent to an external planning service.</span></div>',
    unsafe_allow_html=True,
)

step = int(st.session_state.get("planner_step", 1))
step_names = ("Your spending", "Your finances", "Your dashboard")
step_columns = st.columns(3)
for index, (col, name) in enumerate(zip(step_columns, step_names), start=1):
    with col:
        class_name = "step-active" if index == step else ("step-done" if index < step else "")
        status = "CURRENT" if index == step else ("READY" if index < step else "NEXT")
        st.markdown(
            f'<div class="step-card {class_name}"><div class="step-number">{index:02d} · {status}</div>'
            f'<div class="step-name">{name}</div></div>',
            unsafe_allow_html=True,
        )
        if st.button(f"Open {name}", key=f"navigate_step_{index}", width="stretch"):
            _save_visible_draft(step)
            st.session_state["planner_step"] = index
            st.rerun()

st.markdown("")
assumptions: dict[str, Any] | None = None
if step == 1:
    _show_inputs_step_one()
elif step == 2:
    _show_inputs_step_two()
else:
    assumptions = _show_assumptions_step()

nav_cols = st.columns(2)
with nav_cols[0]:
    if step > 1 and st.button("← Back", key=f"back_{step}"):
        _save_visible_draft(step)
        st.session_state["planner_step"] = step - 1
        st.rerun()
with nav_cols[1]:
    if step < 3 and st.button("Continue →", key=f"continue_{step}", type="primary"):
        _save_visible_draft(step)
        st.session_state["planner_step"] = step + 1
        st.rerun()
    elif step == 3 and st.button(
        "Generate my FIRE dashboard",
        key="generate_dashboard",
        type="primary",
        width="stretch",
    ):
        st.session_state["show_results"] = True

result_data: dict[str, Any] | None = None
if step == 3 and st.session_state.get("show_results") and assumptions is not None:
    result_data = _chart_data_and_compute(assumptions)
    if result_data is not None:
        _render_results(result_data)

sticky_text = "Complete your inputs to see a personalized estimate"
sticky_value = "Your FIRE target will appear here"
if result_data is not None:
    sticky_text = f"Target retirement age {result_data['retirement_age']} · 6% inflation · illustrative P90"
    sticky_value = (
        f"FIRE target {format_inr(result_data['target_p90'])} · "
        f"moderate projection {format_inr(result_data['projected_moderate'])}"
    )
st.markdown(
    f'<div class="sticky-summary"><div><div class="sticky-label">{sticky_text}</div>'
    f'<div class="sticky-value">{sticky_value}</div></div>'
    '<div class="sticky-cta">Your plan · your assumptions</div></div>',
    unsafe_allow_html=True,
)

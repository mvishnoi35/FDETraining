# India FIRE Planner

A Streamlit financial-education dashboard for exploring financial independence and retirement scenarios in India. It keeps user-entered figures in the current Streamlit session and does not send them to an external service.

## Run locally

From this directory, create or activate a Python environment, then install the listed packages:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open the local URL printed by Streamlit. On first use, complete the three steps and enter `0` wherever a requested amount does not apply; blank required inputs are not treated as zero.

## Model notes

- Return, inflation, and volatility values are editable planning assumptions, not forecasts or guarantees.
- The retirement target includes future spending, planned one-off goals, healthcare and emergency buffers, and estimated liabilities at retirement.
- Pre-retirement one-off goals are conservatively ring-fenced in the target rather than simulated as dated withdrawals; enter their already-earmarked accessible balance so it is excluded from retirement investments.
- Monte Carlo results use a simplified normal annual-return model. They illustrate sequence risk and are not probabilities of real-world investment outcomes.
- The app does not calculate account-specific taxes or fees. Where known, the user can enter a tax/fee drag in the return assumptions; otherwise the dashboard labels projections as before individual taxes and fees.
- Tax rules, product liquidity, and NPS/EPF/PPF withdrawal rules can change. Check the linked official sources and consult a qualified professional for personal advice.
- Property, EPF/VPF, PPF, NPS, Sovereign Gold Bonds, and unrealized ESOPs are shown separately from the immediately accessible corpus.

## Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

# Maker-Checker Payment Control (simple version)

Python + Streamlit. No database. Data is saved in data.json (delete it to reset).

## Run (PowerShell)
    pip install streamlit
    python -m streamlit run app.py

## Demo (pick the user in the left sidebar)
1. Asha (Maker): New payment tab -> Rs 100000 -> Save -> Payments tab -> Submit.
2. Meera (Checker): Approve -> status becomes RELEASED.
3. Asha: create Rs 750000 and submit. Meera approves -> 1/2. Meera approves again -> blocked.
   Kiran approves -> RELEASED.
4. Anil (Auditor): Audit log tab shows every action and every blocked attempt.

## What it shows
- Lifecycle: DRAFT -> PENDING -> RELEASED (or REJECTED)
- Maker-checker: a maker can never approve their own payment (checked in approve())
- Authorization: only checkers approve; 2 different checkers for Rs 5,00,000 or more
- Audit: every action and blocked attempt is logged; entries are only added, never edited

## Assumptions / next steps
- Demo users, no passwords (production: real login/SSO)
- JSON file instead of a database (production: PostgreSQL)
- Release is simulated (production: bank API)

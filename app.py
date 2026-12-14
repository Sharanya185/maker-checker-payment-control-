"""
Maker-Checker Payment Control - simple version (Python + Streamlit, no database).
Run:  python -m streamlit run app.py
Data is saved in data.json (delete it to reset the demo).
"""
import json
import os
from datetime import datetime

import streamlit as st

DATA_FILE = "data.json"
BIG_AMOUNT = 500000          # payments >= this need 2 different checkers

# username -> role  (demo users; pick one in the sidebar)
USERS = {
    "Asha": "MAKER",
    "Ravi": "MAKER",
    "Meera": "CHECKER",
    "Kiran": "CHECKER",
    "Anil": "AUDITOR",
}


# ---------------------------------------------------------------- storage
def load():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE) as f:
            return json.load(f)
    return {"payments": [], "audit": []}


def save(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)


def log(data, user, action, pid="", note=""):
    """Add one line to the audit log (we only ever append, never edit)."""
    data["audit"].append({
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "user": user, "role": USERS.get(user, "?"),
        "action": action, "payment": pid, "note": note,
    })


# ---------------------------------------------------------------- business rules
def create_payment(data, user, name, account, amount, purpose):
    pid = f"PAY-{len(data['payments']) + 1:03d}"
    data["payments"].append({
        "id": pid, "maker": user, "beneficiary": name, "account": account,
        "amount": amount, "purpose": purpose, "status": "DRAFT",
        "needed": 2 if amount >= BIG_AMOUNT else 1, "approvals": [],
    })
    log(data, user, "CREATED", pid, f"amount {amount}")
    save(data)


def find(data, pid):
    return next(p for p in data["payments"] if p["id"] == pid)


def submit(data, user, pid):
    p = find(data, pid)
    if p["maker"] != user or p["status"] != "DRAFT":
        return "Not allowed."
    p["status"] = "PENDING"
    log(data, user, "SUBMITTED", pid)
    save(data)
    return None


def approve(data, user, pid):
    """Returns an error message if blocked, else None."""
    p = find(data, pid)
    if USERS[user] != "CHECKER":
        err = "Only a checker can approve."
    elif p["maker"] == user:                       # the maker-checker rule
        err = "Maker cannot approve their own payment."
    elif p["status"] != "PENDING":
        err = f"Payment is {p['status']}, cannot approve."
    elif user in p["approvals"]:
        err = "You already approved this payment."
    else:
        err = None

    if err:
        log(data, user, "APPROVE_BLOCKED", pid, err)   # blocked attempts are logged too
        save(data)
        return err

    p["approvals"].append(user)
    log(data, user, "APPROVED", pid, f"{len(p['approvals'])}/{p['needed']}")
    if len(p["approvals"]) >= p["needed"]:
        p["status"] = "RELEASED"
        log(data, "system", "RELEASED", pid)
    save(data)
    return None


def reject(data, user, pid, reason):
    p = find(data, pid)
    if USERS[user] != "CHECKER" or p["maker"] == user or p["status"] != "PENDING":
        log(data, user, "REJECT_BLOCKED", pid)
        save(data)
        return "Not allowed."
    if len(reason.strip()) < 5:
        return "Please give a reason (min 5 characters)."
    p["status"] = "REJECTED"
    log(data, user, "REJECTED", pid, reason)
    save(data)
    return None


# ---------------------------------------------------------------- UI
st.set_page_config(page_title="Maker-Checker Payments", layout="wide")
st.title("Maker-Checker Payment Control")

user = st.sidebar.selectbox("Log in as", list(USERS))
role = USERS[user]
st.sidebar.write(f"Role: **{role}**")
st.sidebar.caption(f"Payments of Rs {BIG_AMOUNT:,} or more need 2 different checkers.")

data = load()

tabs = ["Payments"] + (["New payment"] if role == "MAKER" else []) + ["Audit log"]
tab_objs = st.tabs(tabs)

# ---- Payments tab
with tab_objs[0]:
    visible = [p for p in data["payments"]
               if role == "AUDITOR" or p["status"] != "DRAFT" or p["maker"] == user]
    if not visible:
        st.info("No payments yet.")
    for p in reversed(visible):
        with st.container(border=True):
            c1, c2, c3 = st.columns([3, 2, 2])
            c1.markdown(f"**{p['id']}** - {p['beneficiary']}  \n{p['purpose']}")
            c2.markdown(f"Rs {p['amount']:,.2f}  \nMaker: {p['maker']}")
            c3.markdown(f"**{p['status']}**  \nApprovals: {len(p['approvals'])}/{p['needed']}")

            if role == "MAKER" and p["maker"] == user and p["status"] == "DRAFT":
                if st.button("Submit for approval", key="s" + p["id"]):
                    submit(data, user, p["id"])
                    st.rerun()

            if role == "CHECKER" and p["status"] == "PENDING":
                b1, b2, b3 = st.columns([1, 1, 3])
                if b1.button("Approve", key="a" + p["id"]):
                    err = approve(data, user, p["id"])
                    if err:
                        st.error(err)
                    else:
                        st.success("Approved.")
                        st.rerun()
                reason = b3.text_input("Reject reason", key="r" + p["id"])
                if b2.button("Reject", key="x" + p["id"]):
                    err = reject(data, user, p["id"], reason)
                    if err:
                        st.error(err)
                    else:
                        st.rerun()

# ---- New payment tab (makers only)
if role == "MAKER":
    with tab_objs[1]:
        with st.form("new", clear_on_submit=True):
            name = st.text_input("Beneficiary name")
            account = st.text_input("Account number")
            amount = st.number_input("Amount (Rs)", min_value=0.0, step=1000.0)
            purpose = st.text_input("Purpose")
            if st.form_submit_button("Save as draft"):
                if not name.strip() or not account.strip().isdigit() or amount <= 0:
                    st.error("Enter a name, a numeric account number and an amount above 0.")
                else:
                    create_payment(data, user, name.strip(), account.strip(), amount, purpose.strip())
                    st.success("Draft created. Submit it from the Payments tab.")

# ---- Audit tab
with tab_objs[-1]:
    st.caption("Every action and every blocked attempt is recorded. Entries are only ever added.")
    if data["audit"]:
        st.dataframe(list(reversed(data["audit"])), use_container_width=True, hide_index=True)
    else:
        st.info("Nothing logged yet.")

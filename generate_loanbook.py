"""
generate_loanbook.py
---------------------
Generates a star-schema loan-book dataset for a Collections / Credit-Risk MI
dashboard, with realistic month-on-month delinquency transitions (a Markov-style
roll between DPD buckets, including cures and charge-offs).

Outputs to ../data:
    dim_account.csv      one row per account
    dim_date.csv         monthly date dimension
    fact_arrears.csv     monthly account snapshot (the grain)
Seeded for reproducibility.
"""
import csv, os, random
from datetime import date
import numpy as np

random.seed(11); np.random.seed(11)
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
os.makedirs(DATA, exist_ok=True)

# DPD buckets (delinquency states)
BUCKETS = {0: "Current", 1: "1-30 DPD", 2: "31-60 DPD", 3: "61-90 DPD", 4: "90+ DPD (Default)"}
# IFRS 9 staging mapped from bucket
def ifrs9_stage(b):
    return "Stage 1" if b == 0 else ("Stage 2" if b in (1, 2) else "Stage 3")

PRODUCTS = [("Personal Loan", 0.40), ("Credit Card", 0.35), ("Mortgage", 0.25)]
REGIONS = [("North", 0.22), ("Midlands", 0.20), ("South", 0.28),
           ("Scotland", 0.12), ("Wales", 0.08), ("London", 0.10)]
RISK_GRADES = [("A", 0.25), ("B", 0.30), ("C", 0.25), ("D", 0.14), ("E", 0.06)]

def wc(pairs):
    items, w = zip(*pairs); return random.choices(items, weights=w, k=1)[0]

# Transition matrix rows: P(next_state | current_state), tuned by risk grade.
# Base matrix (average grade). Higher grades (D/E) get nudged toward worsening.
BASE_T = {
    0: [0.94, 0.05, 0.005, 0.003, 0.002],   # Current
    1: [0.45, 0.30, 0.20, 0.04, 0.01],       # 1-30: many cure, some roll
    2: [0.20, 0.18, 0.30, 0.27, 0.05],       # 31-60
    3: [0.10, 0.08, 0.12, 0.35, 0.35],       # 61-90: high roll to default
    4: [0.03, 0.0, 0.0, 0.02, 0.95],         # 90+: largely absorbing (charge-off handled separately)
}
GRADE_RISK = {"A": -0.4, "B": -0.15, "C": 0.0, "D": 0.35, "E": 0.7}

def transition(state, grade):
    probs = list(BASE_T[state])
    shift = GRADE_RISK[grade]
    if state < 4 and shift != 0:
        # move probability mass toward worse states for risky grades, toward cure for good
        worse = sum(probs[state + 1:]) if state < 4 else 0
        adj = max(-0.9, min(0.9, shift)) * 0.15
        # increase worsening for positive shift, increase cure for negative
        if shift > 0 and state < 4:
            probs[min(state + 1, 4)] += adj
            probs[0] = max(0.0, probs[0] - adj)
        elif shift < 0:
            probs[0] += -adj
            probs[min(state + 1, 4)] = max(0.0, probs[min(state + 1, 4)] + adj)
    s = sum(probs); probs = [p / s for p in probs]
    return np.random.choice([0, 1, 2, 3, 4], p=probs)

# ---- dim_date: 18 monthly snapshots ----
months = []
y, m = 2024, 1
for i in range(18):
    d = date(y, m, 1)
    months.append(d)
    m += 1
    if m > 12: m = 1; y += 1

with open(os.path.join(DATA, "dim_date.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["snapshot_date", "year", "month", "month_name", "quarter"])
    for d in months:
        w.writerow([d.isoformat(), d.year, d.month, d.strftime("%b"), f"Q{(d.month-1)//3+1}"])

# ---- dim_account ----
N = 3000
accounts = []
for aid in range(700000, 700000 + N):
    product = wc(PRODUCTS)
    orig = {"Personal Loan": np.random.uniform(2000, 25000),
            "Credit Card": np.random.uniform(500, 12000),
            "Mortgage": np.random.uniform(80000, 350000)}[product]
    accounts.append({
        "account_id": aid,
        "product": product,
        "region": wc(REGIONS),
        "risk_grade": wc(RISK_GRADES),
        "original_amount": round(orig, 2),
        "open_date": (date(2020, 1, 1)).isoformat(),
    })

with open(os.path.join(DATA, "dim_account.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["account_id", "product", "region", "risk_grade",
                                      "original_amount", "open_date"])
    w.writeheader(); w.writerows(accounts)

# ---- fact_arrears: evolve each account's state month over month ----
fact = []
# initial state: most current, some already delinquent
state = {}
balance = {}
for a in accounts:
    s0 = np.random.choice([0, 1, 2, 3, 4], p=[0.85, 0.07, 0.04, 0.025, 0.015])
    state[a["account_id"]] = s0
    balance[a["account_id"]] = a["original_amount"] * np.random.uniform(0.3, 1.0)

grade_of = {a["account_id"]: a["risk_grade"] for a in accounts}

for d in months:
    for a in accounts:
        aid = a["account_id"]
        s = state[aid]
        bal = balance[aid]
        bucket = s
        fact.append({
            "snapshot_date": d.isoformat(),
            "account_id": aid,
            "balance": round(bal, 2),
            "dpd_bucket": BUCKETS[bucket],
            "bucket_order": bucket,
            "ifrs9_stage": ifrs9_stage(bucket),
            "in_arrears": 0 if bucket == 0 else 1,
        })
        # evolve to next month
        ns = transition(s, grade_of[aid])
        # balance: current accounts amortise slightly; delinquent balances drift up with fees
        if ns == 0:
            bal *= np.random.uniform(0.97, 0.995)
        else:
            bal *= np.random.uniform(1.0, 1.03)
        state[aid] = int(ns)
        balance[aid] = bal

with open(os.path.join(DATA, "fact_arrears.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["snapshot_date", "account_id", "balance",
                                      "dpd_bucket", "bucket_order", "ifrs9_stage", "in_arrears"])
    w.writeheader(); w.writerows(fact)

print(f"dim_account: {len(accounts):,} rows")
print(f"dim_date:    {len(months)} monthly snapshots")
print(f"fact_arrears:{len(fact):,} rows")

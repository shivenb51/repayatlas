"""Checks every headline KPI twice: the app's SQL against a separate Pandas calculation on the raw rows."""
from datetime import date, timedelta

import pandas as pd
import pytest

PERIODS = [("2026-07-01", "2026-12-31"), ("2026-01-01", "2026-12-31"), ("2026-04-10", "2026-09-17")]


def emi_frame(tables, to, loan_type=None):
    """One row per EMI with how much was paid by its due date and by `to`."""
    loans = tables["loans"]
    loans = loans[loans.disbursed_on <= to]
    if loan_type:
        loans = loans[loans.loan_type == loan_type]
    emis = tables["installments"].merge(loans[["id"]], left_on="loan_id", right_on="id", suffixes=("", "_loan"))
    pay = tables["payments"].merge(emis[["id", "due_date"]], left_on="installment_id", right_on="id", suffixes=("", "_emi"))
    pay = pay[pay.paid_on <= to]
    emis["paid"] = emis.id.map(pay.groupby("installment_id").amount.sum()).fillna(0)
    emis["on_time"] = emis.id.map(pay[pay.paid_on <= pay.due_date].groupby("installment_id").amount.sum()).fillna(0)
    return loans, emis, pay


@pytest.mark.parametrize("start,to", PERIODS)
@pytest.mark.parametrize("loan_type", [None, "Two-wheeler loan"])
def test_dashboard_kpis_match_raw_data(client, manager, tables, start, to, loan_type):
    params = {"from": start, "to": to, **({"loan_type": loan_type} if loan_type else {})}
    k = client.get("/api/dashboard", params=params, headers=manager).json()["kpis"]
    s, t = date.fromisoformat(start), date.fromisoformat(to)
    loans, emis, pay = emi_frame(tables, t, loan_type)

    assert k["total_portfolio"] == loans.principal.sum()
    assert k["outstanding"] == loans.principal.sum() - (emis.paid - emis.interest_due).clip(lower=0).sum()
    past = emis[emis.due_date < t]
    assert k["overdue"] == (past.amount_due - past.paid).sum()

    late = pay[pay.paid_on > pay.due_date]
    recovered = late[late.paid_on >= s].amount.sum()
    assert k["recovered"] == recovered

    # overdue at the start = the same overdue formula run on the day before the period
    _, before, _ = emi_frame(tables, s - timedelta(days=1), loan_type)
    before = before[before.due_date < s - timedelta(days=1)]
    opening = (before.amount_due - before.paid).sum()
    fresh = emis[(emis.due_date >= s - timedelta(days=1)) & (emis.due_date < t)]
    newly = (fresh.amount_due - fresh.on_time).sum()
    assert k["recovery_rate"] == pytest.approx(100 * recovered / (opening + newly), abs=0.051)

    due = emis[(emis.due_date >= s) & (emis.due_date <= t)]
    assert k["emis_due"] == len(due)
    assert k["completion_rate"] == pytest.approx(100 * (due.paid >= due.amount_due).mean(), abs=0.051)
    assert k["on_time_rate"] == pytest.approx(100 * (due.on_time >= due.amount_due).mean(), abs=0.051)
    unpaid = emis.assign(open=emis.paid < emis.amount_due).groupby("loan_id").open.any()
    assert k["active_borrowers"] == unpaid.sum()


@pytest.mark.parametrize("start,to", PERIODS)
def test_overdue_balance_reconciles(client, manager, start, to):
    """opening overdue + newly overdue - recovered = closing overdue"""
    k = client.get("/api/dashboard", params={"from": start, "to": to}, headers=manager).json()["kpis"]
    assert k["opening_overdue"] + k["newly_overdue"] - k["recovered"] == k["overdue"]


def test_charts_add_up_to_the_cards(client, manager):
    d = client.get("/api/dashboard", params={"from": "2026-07-01", "to": "2026-12-31"}, headers=manager).json()
    assert sum(b["overdue"] for b in d["ageing"]) == d["kpis"]["overdue"]
    assert sum(b["outstanding"] for b in d["ageing"]) == d["kpis"]["outstanding"]
    assert sum(b["borrowers"] for b in d["ageing"]) == d["kpis"]["active_borrowers"]
    assert sum(m["recovered"] for m in d["trend"]) == d["kpis"]["recovered"]
    assert d["trend"][-1]["overdue"] == d["kpis"]["overdue"]
    par = sum(b["outstanding"] for b in d["ageing"] if b["bucket"] in ("31-60", "61-90", "90+"))
    assert d["kpis"]["par30"] == pytest.approx(100 * par / d["kpis"]["outstanding"], abs=0.051)


def test_borrower_table_matches_dashboard(client, manager):
    k = client.get("/api/dashboard", headers=manager).json()["kpis"]
    rows, page = [], 1
    while True:
        r = client.get("/api/borrowers", params={"page": page, "page_size": 100}, headers=manager).json()
        rows += r["rows"]
        if page == r["pages"]:
            break
        page += 1
    assert len(rows) == 1000 == len({r["code"] for r in rows})
    assert sum(r["overdue"] for r in rows) == k["overdue"]
    assert sum(r["outstanding"] for r in rows) == k["outstanding"]


def test_dpd_bucket_and_segment_rules(client, manager, tables):
    to = date(2026, 12, 31)
    _, emis, _ = emi_frame(tables, to)
    unpaid = emis[(emis.due_date < to) & (emis.paid < emis.amount_due)]
    first = unpaid.groupby("loan_id").due_date.min()
    expected = {loan: (to - d).days for loan, d in first.items()}
    code = {i: f"BR-{1000 + i}" for i in range(1, 1001)}
    rows = {}
    for page in range(1, 11):
        for r in client.get("/api/borrowers", params={"page": page, "page_size": 100}, headers=manager).json()["rows"]:
            rows[r["code"]] = r
    for loan in range(1, 1001):
        r = rows[code[loan]]
        dpd = expected.get(loan, 0)
        assert r["dpd"] == dpd
        assert r["bucket"] == ("Current" if dpd == 0 else "1-30" if dpd <= 30 else "31-60" if dpd <= 60 else "61-90" if dpd <= 90 else "90+")
        if dpd > 90:
            assert r["segment"] == "Critical" and r["repayment_status"] == "NPA"
        elif dpd > 30:
            assert r["segment"] == "At risk"


def test_agent_and_case_kpis_match_raw_data(client, manager, tables):
    s, t = date(2026, 7, 1), date(2026, 12, 31)
    rows = client.get("/api/agents/performance", params={"from": str(s), "to": str(t)}, headers=manager).json()["agents"]
    cases, fu = tables["cases"], tables["follow_ups"].copy()
    fu["day"] = fu.scheduled_at.dt.date
    pay = tables["payments"].merge(tables["installments"][["id", "due_date"]], left_on="installment_id", right_on="id")
    for r in rows:
        mine = cases[cases.agent_id == r["id"]]
        opened = mine[(mine.opened_on >= s) & (mine.opened_on <= t)]
        assert r["assigned"] == len(opened)
        assert r["resolution_rate"] == pytest.approx(100 * (opened.status == "resolved").mean(), abs=0.051)
        done = mine[mine.resolved_on.notna()]
        done = done[(done.resolved_on >= s) & (done.resolved_on <= t)]
        assert r["resolution_days"] == pytest.approx(pd.Series([(a - b).days for a, b in zip(done.resolved_on, done.opened_on)]).mean(), abs=0.051)
        tasks = fu[(fu.agent_id == r["id"]) & (fu.day >= s) & (fu.day <= t)]
        assert r["followup_rate"] == pytest.approx(100 * (tasks.status == "completed").mean(), abs=0.051)
        money = pay[(pay.agent_id == r["id"]) & (pay.paid_on >= s) & (pay.paid_on > pay.due_date)].amount.sum()
        assert r["recovered"] == money
        assert r["productivity"] == round(money / r["followups_done"])


def test_team_totals_equal_the_sum_of_agents(client, manager):
    a = client.get("/api/analytics", headers=manager).json()
    k, rows = a["kpis"], a["agents"]
    assert k["agent_recovered"] == sum(r["recovered"] for r in rows)
    assert k["followups_done"] == sum(r["followups_done"] for r in rows)
    assert k["productivity"] == round(k["agent_recovered"] / k["followups_done"])


def test_funnel_never_increases(client, manager):
    a = client.get("/api/analytics", params={"from": "2026-01-01"}, headers=manager).json()
    counts = [s["cases"] for s in a["funnel"]["stages"]]
    assert counts == sorted(counts, reverse=True)
    assert counts[0] == a["kpis"]["opened"]
    assert a["funnel"]["resolved"] == counts[-1] + a["funnel"]["resolved_outside_funnel"]
    assert a["funnel"]["resolved_without_promise"] <= a["funnel"]["resolved_outside_funnel"]
    assert all(s["drop"] == s["drop_paid"] + s["drop_open"] for s in a["funnel"]["stages"])
    assert sum(s["borrowers"] for s in a["segments"]) == a["kpis"]["active_borrowers"]


def test_same_seed_gives_same_data():
    from seed.generate import generate
    a, b = generate(60, 7), generate(60, 7)
    assert all(a[k].equals(b[k]) for k in a)


def test_every_owned_case_has_a_next_step(tables):
    """An open case with an agent must have a pending follow-up or an open promise, otherwise it is stuck."""
    cases = tables["cases"]
    owned = set(cases[(cases.status != "resolved") & cases.agent_id.notna()].id)
    pending = set(tables["follow_ups"].query("status == 'pending'").case_id)
    promised = set(tables["commitments"].query("status == 'open'").case_id)
    assert owned <= pending | promised
    open_ids = set(cases[cases.status != "resolved"].id)
    assert pending | promised <= open_ids


def test_payments_never_exceed_the_emi(tables):
    paid = tables["payments"].groupby("installment_id").amount.sum()
    due = tables["installments"].set_index("id").amount_due
    assert (paid <= due.loc[paid.index]).all()

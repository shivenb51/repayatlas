"""Deeper product analytics, calculated with Pandas from case-level rows."""
import pandas as pd

from app.money import short_inr
from app.services.metrics import Filters, SEGMENTS, ratio

FUNNEL = ["Case opened", "Agent assigned", "Borrower reached", "Promise made", "Promise kept", "Dues cleared"]
PAYMENT_WINDOW_DAYS = 7


def load_frames(conn, f: Filters) -> dict[str, pd.DataFrame]:
    """Cases opened in the period, plus everything that happened on them."""
    p = f.params()
    scope = """SELECT c.id FROM cases c JOIN loans l ON l.id = c.loan_id WHERE c.opened_on BETWEEN %(start)s AND %(to)s
               AND (%(loan_type)s::text IS NULL OR l.loan_type = %(loan_type)s)"""

    def frame(sql, columns):
        return pd.DataFrame(conn.execute(sql, p).fetchall(), columns=columns)

    return {
        "cases": frame(f"SELECT id, agent_id, status, opened_on, resolved_on FROM cases WHERE id IN ({scope})",
                       ["id", "agent_id", "status", "opened_on", "resolved_on"]),
        "follow_ups": frame(f"SELECT case_id, channel, status, outcome, completed_on FROM follow_ups WHERE case_id IN ({scope})",
                            ["case_id", "channel", "status", "outcome", "completed_on"]),
        "promises": frame(f"SELECT case_id, status FROM commitments WHERE case_id IN ({scope})", ["case_id", "status"]),
        "payments": frame(f"SELECT DISTINCT case_id, paid_on FROM payments WHERE case_id IN ({scope})", ["case_id", "paid_on"]),
    }


def funnel(frames) -> dict:
    """Each stage counts only cases that also passed every earlier stage, so it can never go up."""
    cases, fu, pr = frames["cases"], frames["follow_ups"], frames["promises"]
    reached = set(fu.loc[(fu.status == "completed") & (fu.outcome != "no_answer"), "case_id"])
    stages = [set(cases.id), set(cases.loc[cases.agent_id.notna(), "id"]), reached, set(pr.case_id),
              set(pr.loc[pr.status == "kept", "case_id"]), set(cases.loc[cases.status == "resolved", "id"])]
    resolved = stages[-1]
    rows, still_in = [], stages[0]
    for name, stage in zip(FUNNEL, stages):
        lost, before, still_in = still_in - stage, len(still_in), still_in & stage
        rows.append({"stage": name, "cases": len(still_in), "of_all": ratio(len(still_in), len(stages[0])),
                     "drop": len(lost), "drop_rate": ratio(len(lost), before),
                     # a borrower who left the funnel may still have paid, so split the two groups
                     "drop_paid": len(lost & resolved), "drop_open": len(lost - resolved)})
    return {"stages": rows, "resolved": len(resolved), "resolved_outside_funnel": len(resolved - still_in),
            "resolved_without_promise": len(resolved - set(pr.case_id))}


def followup_effectiveness(frames) -> list[dict]:
    """For each channel: was the borrower reached, and did any payment follow within 7 days?"""
    done = frames["follow_ups"].query("status == 'completed'").reset_index(names="fid")
    if done.empty:
        return []
    merged = done.merge(frames["payments"], on="case_id", how="left")
    gap = (pd.to_datetime(merged.paid_on) - pd.to_datetime(merged.completed_on)).dt.days
    done["paid_after"] = done.fid.isin(merged.loc[gap.between(0, PAYMENT_WINDOW_DAYS), "fid"])
    done["reached"] = done.outcome != "no_answer"
    table = done.groupby("channel").agg(completed=("fid", "size"), reached=("reached", "sum"), paid=("paid_after", "sum"))
    return [{"channel": ch, "completed": int(r.completed), "reached_rate": ratio(r.reached, r.completed),
             "paid_rate": ratio(r.paid, r.completed)} for ch, r in table.sort_values("completed", ascending=False).iterrows()]


def segment_summary(conn, f: Filters) -> list[dict]:
    rows = conn.execute("""SELECT segment, principal_outstanding AS outstanding, overdue_amount AS overdue
        FROM loan_snapshot(%(to)s) WHERE segment <> 'Closed'
          AND (%(loan_type)s::text IS NULL OR loan_type = %(loan_type)s)""", f.params()).fetchall()
    frame = pd.DataFrame(rows, columns=["segment", "outstanding", "overdue"])
    table = frame.groupby("segment").agg(borrowers=("overdue", "size"), outstanding=("outstanding", "sum"),
                                         overdue=("overdue", "sum")).reindex(list(SEGMENTS), fill_value=0)
    return [{"segment": s, "borrowers": int(r.borrowers), "outstanding": float(r.outstanding), "overdue": float(r.overdue),
             "share": ratio(r.borrowers, table.borrowers.sum()), "rule": SEGMENTS[s][0], "action": SEGMENTS[s][1]}
            for s, r in table.iterrows()]


def completion_by_type(conn, f: Filters) -> list[dict]:
    rows = conn.execute("""
        SELECT l.loan_type, i.amount_due, COALESCE(SUM(p.amount) FILTER (WHERE p.paid_on <= i.due_date), 0) AS on_time,
               COALESCE(SUM(p.amount) FILTER (WHERE p.paid_on <= %(to)s), 0) AS paid
        FROM installments i JOIN loans l ON l.id = i.loan_id LEFT JOIN payments p ON p.installment_id = i.id
        WHERE i.due_date BETWEEN %(start)s AND %(to)s AND (%(loan_type)s::text IS NULL OR l.loan_type = %(loan_type)s)
        GROUP BY i.id, l.loan_type""", f.params()).fetchall()
    frame = pd.DataFrame(rows, columns=["loan_type", "amount_due", "on_time", "paid"])
    out = []
    for name, g in frame.groupby("loan_type"):
        on_time, paid = int((g.on_time >= g.amount_due).sum()), int((g.paid >= g.amount_due).sum())
        out.append({"loan_type": name, "emis": len(g), "on_time": ratio(on_time, len(g)),
                    "late": ratio(paid - on_time, len(g)), "unpaid": ratio(len(g) - paid, len(g))})
    return out


def observations(kpis, cases, funnel_data, channels, agents, trend, queue) -> list[dict]:
    """Plain if-then rules that turn numbers into something a manager can act on. No AI involved."""
    notes = []

    def note(title, detail, action, link):
        notes.append({"title": title, "detail": detail, "action": action, "link": link})

    # The leak that matters is cases that left the funnel AND are still unpaid.
    worst = max(funnel_data["stages"][1:], key=lambda s: s["drop_open"])
    if worst["drop_open"]:
        previous = FUNNEL[FUNNEL.index(worst["stage"]) - 1].lower()
        actions = {"Agent assigned": "Assign every new case within a day",
                   "Borrower reached": "Switch channel after the first no-answer",
                   "Promise made": "Offer a part-payment date when the full amount is refused",
                   "Promise kept": "Send a reminder one day before the promised date",
                   "Dues cleared": "Agree a second date for the balance"}
        note(f"Most unpaid cases stall between {previous} and {worst['stage'].lower()}",
             f"{worst['drop']} cases left the funnel here: {worst['drop_paid']} paid anyway and {worst['drop_open']} are still unpaid.",
             actions[worst["stage"]], "/cases")
    if funnel_data["resolved"]:
        share = ratio(funnel_data["resolved_without_promise"], funnel_data["resolved"])
        if share >= 25:
            note(f"{share}% of resolved cases paid without ever making a promise",
                 f"{funnel_data['resolved_without_promise']} of {funnel_data['resolved']} resolved cases cleared their dues with no commitment on record.",
                 "Test a digital reminder first and send agents only to cases that stay unpaid", "/analytics")
    over = [a for a in agents if a["flag"] == "Over capacity"]
    if over:
        spare = sorted((a for a in agents if a["load"] < 70), key=lambda a: a["load"])[:2]
        text = " and ".join(f"{a['name']} ({a['open_cases']} of {a['capacity']})" for a in over)
        note(f"{len(over)} agent{'s are' if len(over) > 1 else ' is'} over capacity", f"{text}.",
             f"Move new cases to {' or '.join(a['name'] for a in spare)}" if spare else "Add capacity", "/agents")
    if queue["unassigned"]:
        note(f"{queue['unassigned']} open cases have no agent",
             f"The oldest has waited {queue['oldest_wait']} days. {short_inr(queue['unassigned_overdue'])} is overdue on them.",
             "Assign them today", "/cases?queue=unassigned")
    if len(channels) > 1:
        best, weak = max(channels, key=lambda c: c["reached_rate"]), min(channels, key=lambda c: c["reached_rate"])
        note(f"{best['channel']} reaches borrowers most often",
             f"{best['reached_rate']}% reached, against {weak['reached_rate']}% for {weak['channel']}.",
             f"Test replacing the second {weak['channel']} attempt with a call", "/analytics")
    if worst["stage"] != "Promise kept" and cases["promise_kept_rate"] is not None and cases["promise_kept_rate"] < 75:
        note(f"{100 - cases['promise_kept_rate']:.1f}% of promises are broken",
             f"{cases['broken']} promises were broken and {cases['kept']} were kept.",
             "Remind borrowers one day before the promised date", "/cases?status=promised")
    if len(trend) >= 2 and trend[-1]["overdue"] > trend[0]["overdue"]:
        note("Overdue balance is still growing",
             f"It moved from {short_inr(trend[0]['overdue'])} to {short_inr(trend[-1]['overdue'])} over the period.",
             "Focus on accounts between 1 and 30 days past due", "/borrowers?bucket=1-30")
    return notes

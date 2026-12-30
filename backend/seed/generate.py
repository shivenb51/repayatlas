"""Creates the synthetic dataset. No real person, lender or loan is represented.

How it works: each borrower gets a hidden repayment habit (reliable, irregular,
strained or defaulter). We then walk day by day through 2026. EMIs fall due, some are
missed, a case opens at 5 days past due, an agent follows up, promises are made and
kept or broken, and payments come in. The same random seed always gives the same data.

IMPORTANT: patterns in the output (for example "WhatsApp connects less than a field visit")
exist because we chose the probabilities below. They are assumptions, not market findings.
"""
import calendar
import random
from datetime import date, datetime, time, timedelta

import pandas as pd

from app.money import inr

GO_LIVE = date(2026, 1, 1)     # every loan is up to date when RepayAtlas goes live
CASE_OPENS_AT_DPD = 5
MISSED_AFTER_DAYS = 3

FIRST = ("Aarav Aditi Akash Amit Ananya Anil Anjali Arjun Asha Bhavna Chirag Deepa Deepak Divya Farhan Gaurav "
         "Geeta Harish Imran Isha Jyoti Karan Kavita Kiran Lakshmi Manish Meera Mohan Nadia Naveen Neha Nikhil "
         "Nisha Pallavi Pooja Pradeep Priya Rahul Rajesh Rakesh Rekha Ritu Rohit Sachin Sana Sandeep Sanjay "
         "Shalini Shreya Sneha Sunil Suresh Swati Tanvi Tarun Uma Varun Vidya Vijay Vikram Yash Zoya").split()
LAST = ("Agarwal Ahmed Bansal Bhat Chauhan Chopra Das Desai Dutta Fernandes Ghosh Gupta Iyer Jain Joshi Kapoor "
        "Khan Kulkarni Kumar Malhotra Mehta Menon Mishra Nair Pandey Patel Patil Pillai Rao Rathore Reddy Saxena "
        "Sethi Shah Sharma Shetty Singh Sinha Thomas Tiwari Varma Verma Yadav").split()
CITIES = [("Delhi", "Delhi"), ("Mumbai", "Maharashtra"), ("Pune", "Maharashtra"), ("Bengaluru", "Karnataka"),
          ("Hyderabad", "Telangana"), ("Chennai", "Tamil Nadu"), ("Kolkata", "West Bengal"),
          ("Jaipur", "Rajasthan"), ("Lucknow", "Uttar Pradesh"), ("Ahmedabad", "Gujarat"),
          ("Indore", "Madhya Pradesh"), ("Kochi", "Kerala")]
OCCUPATIONS = ["Salaried, private", "Salaried, government", "Self-employed", "Shop owner", "Gig worker"]

# loan type: share, amount range, step, interest range, tenures in months
PRODUCTS = {
    "Personal loan":         (0.38, (50_000, 500_000), 10_000, (14, 24), (12, 18, 24, 36)),
    "Two-wheeler loan":      (0.24, (60_000, 150_000), 5_000, (11, 18), (18, 24, 30, 36)),
    "Consumer durable loan": (0.22, (12_000, 80_000), 1_000, (10, 16), (6, 9, 12, 15)),
    "Business loan":         (0.16, (200_000, 1_200_000), 25_000, (14, 20), (12, 24, 36)),
}

# habit: share, chance of paying on time, chance of paying late without any help,
#        days late when that happens, chance to promise once reached, chance to keep a promise
HABITS = {
    "reliable":  (0.62, 0.975, 0.95, (1, 6),   0.75, 0.92),
    "irregular": (0.22, 0.68,  0.50, (3, 25),  0.55, 0.74),
    "strained":  (0.11, 0.38,  0.18, (10, 40), 0.42, 0.50),
    "defaulter": (0.05, 0.05,  0.03, (30, 70), 0.24, 0.20),
}

# Capacity is scaled to this small dataset. Real agents carry far more cases.
# name, region, capacity, skill (scales promises), discipline (does tasks on time), share of new cases
AGENTS = [
    ("Rhea Kapadia",    "North", 12, 1.12, 0.96, 1.0), ("Dev Malik",      "North", 12, 1.00, 0.90, 1.0),
    ("Sameer Qureshi",  "North", 12, 0.92, 0.84, 1.0), ("Ira Deshmukh",   "West",  12, 1.15, 0.94, 1.0),
    ("Kabir Lobo",      "West",  12, 0.96, 0.62, 1.7), ("Tara Bhonsle",   "West",  12, 1.04, 0.91, 1.0),
    ("Vivek Raman",     "South", 14, 1.06, 0.93, 1.0), ("Leela Krishnan", "South", 14, 1.10, 0.95, 1.1),
    ("Joel Mathew",     "South", 12, 0.88, 0.66, 1.6), ("Ayesha Siddiq",  "East",  12, 1.02, 0.88, 0.9),
    ("Rohan Sengupta",  "East",  14, 0.95, 0.86, 0.9), ("Mitali Baruah",  "East",  10, 1.00, 0.90, 0.6),
]
# channel: how often agents use it, chance the borrower is actually reached
CHANNELS = {"Call": (0.48, 0.52), "WhatsApp": (0.26, 0.44), "SMS": (0.14, 0.20), "Field visit": (0.12, 0.70)}
MODES = ["UPI", "Auto-debit", "Net banking", "Debit card", "Cash at branch"]


def pick(rng, options):
    """Weighted choice from {name: (weight, ...)}."""
    return rng.choices(list(options), weights=[v[0] for v in options.values()])[0]


def add_months(d: date, n: int, day: int) -> date:
    y, m = divmod(d.month - 1 + n, 12)
    y, m = d.year + y, m + 1
    return date(y, m, min(day, calendar.monthrange(y, m)[1]))


def build_schedule(principal: int, annual_rate: float, tenure: int):
    """Standard reducing-balance EMI. Returns (emi, [(principal_part, interest_part), ...])."""
    r = annual_rate / 1200
    emi = round(principal * r * (1 + r) ** tenure / ((1 + r) ** tenure - 1))
    balance, rows = principal, []
    for n in range(1, tenure + 1):
        interest = round(balance * r)
        part = balance if n == tenure else emi - interest   # last EMI absorbs rounding
        rows.append((part, interest))
        balance -= part
    return emi, rows


class Simulation:
    def __init__(self, n_borrowers=1000, seed=42, as_of=date(2026, 12, 31)):
        self.rng, self.n, self.as_of = random.Random(seed), n_borrowers, as_of
        self.t = {name: [] for name in ("agents", "borrowers", "loans", "installments", "payments",
                                        "cases", "follow_ups", "commitments", "case_events")}
        self.receipts = 0
        self.cancelled = set()                                              # follow-ups no longer needed

    def add(self, table, **row):
        row = {"id": len(self.t[table]) + 1, **row}
        self.t[table].append(row)
        return row

    def event(self, case, day, kind, detail, actor="System"):
        self.add("case_events", case_id=case["id"], event_on=day, kind=kind, detail=detail, actor=actor)

    def run(self) -> dict[str, pd.DataFrame]:
        for name, region, capacity, *_ in AGENTS:
            self.add("agents", name=name, region=region, capacity=capacity)
        states = [self.make_loan(i) for i in range(self.n)]
        day = GO_LIVE
        while day <= self.as_of:
            for s in states:
                if s["loan"]["disbursed_on"] < day:
                    self.step(s, day)
            day += timedelta(days=1)
        self.t["follow_ups"] = [f for f in self.t["follow_ups"] if f["id"] not in self.cancelled]
        return {name: pd.DataFrame(rows) for name, rows in self.t.items()}

    # ---- borrowers and loans -------------------------------------------------
    def make_loan(self, i):
        rng = self.rng
        name = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
        city, state = rng.choice(CITIES)
        product = pick(rng, PRODUCTS)
        _, (low, high), step, (r1, r2), tenures = PRODUCTS[product]
        principal = int(round(rng.triangular(low, high, low + (high - low) * 0.3) / step) * step)
        rate, tenure = round(rng.uniform(r1, r2) * 2) / 2, rng.choice(tenures)
        emi, rows = build_schedule(principal, rate, tenure)
        borrower = self.add("borrowers", code=f"BR-{1001 + i}", name=name,
                            phone=f"+91 00000 {rng.randrange(100000):05d}",     # not a dialable number
                            email=f"{name.lower().replace(' ', '.')}{i}@example.com",
                            city=city, state=state, occupation=rng.choice(OCCUPATIONS),
                            monthly_income=int(round(emi * rng.uniform(2.6, 6.5), -3)) or 9000)
        disbursed = date(2025, 7, 1) + timedelta(days=rng.randrange(0, 440))     # Jul 2025 to mid Sep 2026
        loan = self.add("loans", borrower_id=borrower["id"], loan_type=product, principal=principal,
                        annual_rate=rate, tenure_months=tenure, emi_amount=emi, disbursed_on=disbursed)
        due_day = rng.choice([3, 5, 10, 15, 28])
        first = add_months(disbursed, 1, due_day)
        installments = []
        for n, (part, interest) in enumerate(rows, 1):
            inst = self.add("installments", loan_id=loan["id"], number=n, due_date=add_months(first, n - 1, due_day),
                            principal_due=part, interest_due=interest, amount_due=part + interest)
            installments.append([inst, part + interest])                        # [row, still unpaid]
        s = {"loan": loan, "inst": installments, "habit": pick(rng, HABITS), "case": None, "cures": [],
             "mode": rng.choice(MODES),
             # strained and defaulting borrowers behave normally until this day
             "stress_from": GO_LIVE + timedelta(days=rng.randrange(0, 330))}
        for pair in installments:                                               # history before go-live is clean
            if pair[0]["due_date"] < GO_LIVE:
                self.pay(s, pair[0]["due_date"], pair[1])
        return s

    # ---- money ----------------------------------------------------------------
    def due(self, s, day):
        return [p for p in s["inst"] if p[0]["due_date"] <= day and p[1] > 0]

    def pay(self, s, day, amount):
        """Applies money to the oldest unpaid EMI first."""
        self.receipts += 1
        case, left = s["case"], amount
        for pair in self.due(s, day):
            if left <= 0:
                break
            used = min(left, pair[1])
            pair[1] -= used
            left -= used
            self.add("payments", receipt_no=f"RC-{self.receipts:06d}", loan_id=s["loan"]["id"],
                     installment_id=pair[0]["id"], case_id=case["id"] if case else None,
                     agent_id=case["agent_id"] if case else None, amount=used, paid_on=day, mode=s["mode"])
        if case:
            paid = amount - left
            self.event(case, day, "payment", f"Payment of {inr(paid)} received")
            overdue = [p for p in self.due(s, day) if p[0]["due_date"] < day]
            if not overdue:
                case.update(status="resolved", resolved_on=day)
                self.event(case, day, "resolved", "All overdue EMIs cleared")
                self.close_out(s, day)

    # ---- one borrower, one day --------------------------------------------------
    def step(self, s, day):
        rng = self.rng
        stressed = s["habit"] in ("strained", "defaulter") and day >= s["stress_from"]
        habit = s["habit"] if stressed or s["habit"] in ("reliable", "irregular") else "reliable"
        _, on_time, self_cure, late_range, _, _ = HABITS[habit]

        for pair in s["inst"]:
            if pair[0]["due_date"] == day and pair[1] > 0:
                if rng.random() < on_time:
                    self.pay(s, day, sum(p[1] for p in self.due(s, day)) if rng.random() < 0.5 else pair[1])
                elif rng.random() < self_cure:
                    s["cures"].append(day + timedelta(days=rng.randint(*late_range)))
        if day in s["cures"]:
            owed = sum(p[1] for p in self.due(s, day))
            if owed:
                self.pay(s, day, owed)

        overdue = [p for p in s["inst"] if p[0]["due_date"] < day and p[1] > 0]
        if not overdue:
            return
        dpd = (day - overdue[0][0]["due_date"]).days
        if s["case"] is None and dpd >= CASE_OPENS_AT_DPD:
            self.open_case(s, day, dpd, sum(p[1] for p in overdue))
        elif s["case"]:
            self.work_case(s, day, dpd, habit)

    # ---- collections workflow -----------------------------------------------------
    def open_case(self, s, day, dpd, overdue):
        s["case"] = self.add("cases", loan_id=s["loan"]["id"], agent_id=None, status="new", opened_on=day,
                             opened_dpd=dpd, opened_overdue=overdue, assigned_on=None, resolved_on=None)
        slow = self.rng.random() < 0.20                                     # some cases wait in the queue
        s["assign_on"] = day + timedelta(days=self.rng.randint(7, 24) if slow else self.rng.randint(0, 2))
        s["task"], s["promise"], s["broken"] = None, None, 0
        self.event(s["case"], day, "opened", f"Case opened at {dpd} days past due, {inr(overdue)} overdue")

    def close_out(self, s, day):
        if s["promise"]:                                                    # paid before the promise fell due
            s["promise"]["status"] = "kept"
        if s["task"]:                                                       # the visit is no longer needed
            self.cancelled.add(s["task"]["id"])
        s["case"] = s["task"] = s["promise"] = None

    def schedule(self, s, day, wait):
        slot = datetime.combine(day + timedelta(days=wait), time(self.rng.randint(9, 17), self.rng.choice([0, 15, 30, 45])))
        s["task"] = self.add("follow_ups", case_id=s["case"]["id"], agent_id=s["case"]["agent_id"],
                             channel=pick(self.rng, CHANNELS), scheduled_at=slot, status="pending",
                             outcome=None, notes="", completed_on=None)
        s["do_on"] = self.when_done(s, slot.date())

    def when_done(self, s, slot):
        discipline = AGENTS[s["case"]["agent_id"] - 1][4]
        if self.rng.random() < discipline:
            return slot
        if self.rng.random() < 0.35:
            return slot + timedelta(days=self.rng.randint(1, MISSED_AFTER_DAYS))
        return None                                                         # will be missed

    def work_case(self, s, day, dpd, habit):
        rng, case = self.rng, s["case"]
        if case["agent_id"] is None:
            if day >= s["assign_on"]:
                i = rng.choices(range(len(AGENTS)), weights=[a[5] for a in AGENTS])[0]
                case.update(agent_id=i + 1, status="assigned", assigned_on=day)
                self.event(case, day, "assigned", f"Assigned to {AGENTS[i][0]}", "Anita Verghese")
                self.schedule(s, day, rng.randint(0, 2))
            return
        agent = AGENTS[case["agent_id"] - 1]

        promise = s["promise"]
        if promise:
            if day == promise["due_on"] and s["will_keep"]:
                promise["status"] = "kept"
                self.pay(s, day, promise["amount"])
                if s["case"]:                                               # part payment: keep working the case
                    s["promise"] = None
                    case["status"] = "contacted"
                    self.schedule(s, day, rng.randint(3, 6))
            elif day > promise["due_on"]:
                promise["status"], s["promise"] = "broken", None
                s["broken"] += 1
                self.event(case, day, "promise_broken", f"Promise of {inr(promise['amount'])} was not kept")
                if s["broken"] >= 2 or dpd > 90:
                    case["status"] = "escalated"
                    self.event(case, day, "escalated", "Escalated after broken promises", agent[0])
                else:
                    case["status"] = "contacted"
                self.schedule(s, day, rng.randint(1, 3))
            return

        if dpd > 90 and case["status"] in ("assigned", "contacted"):
            case["status"] = "escalated"
            self.event(case, day, "escalated", "Escalated: more than 90 days past due", agent[0])

        task = s["task"]
        if task is None:
            self.schedule(s, day, rng.randint(2, 6))
        elif s["do_on"] and day >= s["do_on"]:
            self.complete_task(s, day, habit, agent)
        elif s["do_on"] is None and day > task["scheduled_at"].date() + timedelta(days=MISSED_AFTER_DAYS):
            task["status"] = "missed"
            self.event(case, day, "missed", f"{task['channel']} follow-up missed", agent[0])
            self.schedule(s, day, rng.randint(1, 4))

    def complete_task(self, s, day, habit, agent):
        rng, case, task = self.rng, s["case"], s["task"]
        _, _, _, _, p_promise, p_keep = HABITS[habit]
        skill = agent[3]
        task.update(status="completed", completed_on=day)
        s["task"] = None
        if rng.random() > CHANNELS[task["channel"]][1]:
            task.update(outcome="no_answer", notes="No response")
            self.event(case, day, "follow_up", f"{task['channel']}: no response", agent[0])
            self.schedule(s, day, rng.randint(2, 6))
            return
        if case["status"] == "assigned":
            case["status"] = "contacted"
        if rng.random() < min(p_promise * skill, 0.95):
            owed = sum(p[1] for p in self.due(s, day))
            amount = owed if rng.random() < 0.7 or owed < 2000 else int(round(owed * rng.uniform(0.4, 0.7), -2))
            task.update(outcome="promise_to_pay", notes="Agreed to pay")
            due_on = day + timedelta(days=rng.randint(2, 8))
            s["promise"] = self.add("commitments", case_id=case["id"], agent_id=case["agent_id"], amount=amount,
                                    promised_on=day, due_on=due_on, status="open")
            s["will_keep"] = rng.random() < min(p_keep * skill, 0.97)
            case["status"] = "promised"
            self.event(case, day, "promised", f"{task['channel']}: promised {inr(amount)} by {due_on:%d %b %Y}", agent[0])
        else:
            refused = rng.random() < 0.3
            task.update(outcome="refused" if refused else "spoke",
                        notes="Disputes the amount" if refused else "Asked for more time")
            self.event(case, day, "follow_up", f"{task['channel']}: {task['notes'].lower()}", agent[0])
            self.schedule(s, day, rng.randint(3, 7))


def generate(n_borrowers=1000, seed=42, as_of=date(2026, 12, 31)):
    return Simulation(n_borrowers, seed, as_of).run()

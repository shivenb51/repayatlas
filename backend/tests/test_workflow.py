"""The collections workflow: happy path, guardrails and permissions."""
AS_OF = "2026-12-31"


def find_case(client, headers, **params):
    return client.get("/api/cases", params=params, headers=headers).json()["rows"][0]


def test_overdue_case_goes_from_new_to_resolved(client, manager):
    case = find_case(client, manager, queue="unassigned")
    url, owed = f"/api/cases/{case['id']}", case["overdue"]
    before = client.get("/api/dashboard", headers=manager).json()["kpis"]

    # no work is possible before somebody owns the case
    slot = {"channel": "Call", "scheduled_at": f"{AS_OF}T10:00:00"}
    assert client.post(f"{url}/follow-ups", json=slot, headers=manager).status_code == 409

    r = client.post(f"{url}/assign", json={"agent_id": 4}, headers=manager)
    assert r.json()["case"]["status"] == "assigned" and r.json()["case"]["agent"] == "Ira Deshmukh"

    r = client.post(f"{url}/follow-ups", json=slot, headers=manager)
    task = r.json()["follow_ups"][0]
    r = client.post(f"/api/follow-ups/{task['id']}/complete", json={"outcome": "spoke", "notes": "Salary delayed"}, headers=manager)
    assert r.json()["case"]["status"] == "contacted"

    r = client.post(f"{url}/commitments", json={"amount": int(owed), "due_on": AS_OF}, headers=manager)
    assert r.json()["case"]["status"] == "promised"

    r = client.post(f"{url}/payments", json={"amount": int(owed) - 1000}, headers=manager)
    assert r.json()["case"]["status"] == "promised" and r.json()["case"]["overdue"] == 1000
    r = client.post(f"{url}/payments", json={"amount": 1000}, headers=manager)
    done = r.json()
    assert done["case"]["status"] == "resolved" and done["receipt"]["resolved"]
    assert done["commitments"][0]["status"] == "kept"

    after = client.get("/api/dashboard", headers=manager).json()["kpis"]
    assert before["overdue"] - after["overdue"] == owed == after["recovered"] - before["recovered"]
    assert client.post(f"{url}/payments", json={"amount": 1}, headers=manager).status_code == 409


def test_case_cannot_be_closed_while_money_is_owed(client, manager):
    case = find_case(client, manager, status="contacted")
    r = client.post(f"/api/cases/{case['id']}/status", json={"status": "resolved", "reason": "please"}, headers=manager)
    assert r.status_code == 409 and "still overdue" in r.json()["detail"]


def test_contact_window_is_enforced(client, manager):
    case = find_case(client, manager, status="contacted")
    url = f"/api/cases/{case['id']}/follow-ups"
    for time in ("07:59", "19:01", "22:30"):
        r = client.post(url, json={"channel": "Call", "scheduled_at": f"2027-01-02T{time}:00"}, headers=manager)
        assert r.status_code == 422 and "between 08:00 and 19:00" in r.json()["detail"]


def test_payment_and_promise_limits(client, manager):
    case = find_case(client, manager, status="contacted")
    url, too_much = f"/api/cases/{case['id']}", int(case["overdue"]) + 1
    assert client.post(f"{url}/payments", json={"amount": too_much}, headers=manager).status_code == 422
    assert client.post(f"{url}/payments", json={"amount": -5}, headers=manager).status_code == 422
    assert client.post(f"{url}/commitments", json={"amount": too_much, "due_on": AS_OF}, headers=manager).status_code == 422
    assert client.post(f"{url}/commitments", json={"amount": 100, "due_on": "2026-12-01"}, headers=manager).status_code == 422


def test_escalate_and_return(client, manager):
    case = find_case(client, manager, status="contacted")
    url = f"/api/cases/{case['id']}/status"
    assert client.post(url, json={"status": "escalated", "reason": "Borrower disputes the loan"}, headers=manager).json()["case"]["status"] == "escalated"
    assert client.post(url, json={"status": "escalated", "reason": "again"}, headers=manager).status_code == 409
    assert client.post(url, json={"status": "contacted", "reason": "Dispute settled"}, headers=manager).json()["case"]["status"] == "contacted"


def test_reassigning_moves_the_pending_task(client, manager):
    case = next(c for c in client.get("/api/cases", params={"page_size": 100}, headers=manager).json()["rows"]
                if c["next_at"] and c["agent_id"] not in (None, 6))
    r = client.post(f"/api/cases/{case['id']}/assign", json={"agent_id": 6}, headers=manager).json()
    assert r["case"]["agent"] == "Tara Bhonsle" and r["follow_ups"][0]["agent"] == "Tara Bhonsle"


def test_open_case_only_for_overdue_borrower_without_one(client, manager):
    def first(**p):
        return client.get("/api/borrowers", params=p, headers=manager).json()["rows"]
    current = first(repayment_status="Current")[0]
    assert client.post("/api/cases", json={"borrower_code": current["code"]}, headers=manager).status_code == 409
    has_case = next(b for b in first(repayment_status="Overdue") if b["case_id"])
    assert client.post("/api/cases", json={"borrower_code": has_case["code"]}, headers=manager).status_code == 409


def test_manager_can_start_a_case_early(client, manager):
    """Borrowers 1 to 4 days late have no automatic case yet, but a manager can open one."""
    rows = client.get("/api/borrowers", params={"bucket": "1-30", "order": "asc", "page_size": 100}, headers=manager).json()["rows"]
    early = next(b for b in rows if b["dpd"] < 5 and not b["case_id"])
    r = client.post("/api/cases", json={"borrower_code": early["code"]}, headers=manager)
    assert r.status_code == 201 and r.json()["case"]["status"] == "new" and r.json()["case"]["overdue"] == early["overdue"]


def test_login_and_permissions(client, manager, agent):
    assert client.get("/api/dashboard").status_code == 401
    assert client.post("/api/auth/login", json={"email": "manager@repayatlas.demo", "password": "wrong"}).status_code == 401
    assert client.get("/api/meta", headers={"Authorization": "Bearer nonsense"}).status_code == 401
    # agents see their own cases and nothing else
    assert client.get("/api/dashboard", headers=agent).status_code == 403
    mine = client.get("/api/cases", params={"page_size": 100}, headers=agent).json()["rows"]
    assert mine and all(c["agent_id"] == 1 for c in mine)
    other = next(c for c in client.get("/api/cases", params={"page_size": 100}, headers=manager).json()["rows"] if c["agent_id"] not in (None, 1))
    assert client.get(f"/api/cases/{other['id']}", headers=agent).status_code == 404
    assert client.post(f"/api/cases/{mine[0]['id']}/assign", json={"agent_id": 2}, headers=agent).status_code == 403


def test_search_filter_sort_and_export(client, manager):
    r = client.get("/api/borrowers", params={"search": "BR-1005"}, headers=manager).json()
    assert [b["code"] for b in r["rows"]] == ["BR-1005"]
    assert client.get("/api/borrowers", params={"search": "%"}, headers=manager).json()["total"] == 0
    p = {"loan_type": "Business loan", "bucket": "90+", "sort": "overdue", "order": "asc", "page_size": 100}
    rows = client.get("/api/borrowers", params=p, headers=manager).json()["rows"]
    assert rows and all(b["loan_type"] == "Business loan" and b["dpd"] > 90 for b in rows)
    assert [b["overdue"] for b in rows] == sorted(b["overdue"] for b in rows)
    csv = client.get("/api/reports/borrowers.csv", params=p, headers=manager)
    assert csv.headers["content-type"].startswith("text/csv") and len(csv.text.strip().splitlines()) == len(rows) + 1
    for name in ("cases", "agents", "monthly", "kpis"):
        assert client.get(f"/api/reports/{name}.csv", headers=manager).status_code == 200
    assert client.get("/api/dashboard", params={"from": "2026-12-31", "to": "2026-01-01"}, headers=manager).status_code == 422
    assert client.get("/api/borrowers", params={"sort": "id; DROP TABLE loans"}, headers=manager).status_code == 422

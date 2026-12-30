-- RepayAtlas database schema (PostgreSQL 14+).
-- Running this file drops and recreates every table.

DROP FUNCTION IF EXISTS loan_snapshot(date);
DROP TABLE IF EXISTS case_events, commitments, follow_ups, payments, cases,
                     installments, loans, borrowers, users, agents CASCADE;

CREATE TABLE agents (
    id          SERIAL PRIMARY KEY,
    name        TEXT NOT NULL,
    region      TEXT NOT NULL,
    capacity    INT  NOT NULL CHECK (capacity > 0)      -- open cases one agent can handle well
);

CREATE TABLE users (
    id            SERIAL PRIMARY KEY,
    email         TEXT NOT NULL UNIQUE,
    name          TEXT NOT NULL,
    role          TEXT NOT NULL CHECK (role IN ('manager', 'agent')),
    agent_id      INT REFERENCES agents(id),
    password_hash TEXT NOT NULL,
    CHECK (role = 'manager' OR agent_id IS NOT NULL)
);

CREATE TABLE borrowers (
    id              SERIAL PRIMARY KEY,
    code            TEXT NOT NULL UNIQUE,               -- BR-1001
    name            TEXT NOT NULL,
    phone           TEXT NOT NULL,
    email           TEXT NOT NULL,
    city            TEXT NOT NULL,
    state           TEXT NOT NULL,
    occupation      TEXT NOT NULL,
    monthly_income  NUMERIC(12,2) NOT NULL
);

CREATE TABLE loans (
    id              SERIAL PRIMARY KEY,
    borrower_id     INT NOT NULL UNIQUE REFERENCES borrowers(id),   -- one loan per borrower keeps the model simple
    loan_type       TEXT NOT NULL,
    principal       NUMERIC(12,2) NOT NULL CHECK (principal > 0),
    annual_rate     NUMERIC(5,2)  NOT NULL,
    tenure_months   INT NOT NULL CHECK (tenure_months > 0),
    emi_amount      NUMERIC(12,2) NOT NULL,
    disbursed_on    DATE NOT NULL
);

CREATE TABLE installments (
    id            SERIAL PRIMARY KEY,
    loan_id       INT NOT NULL REFERENCES loans(id),
    number        INT NOT NULL,
    due_date      DATE NOT NULL,
    principal_due NUMERIC(12,2) NOT NULL,
    interest_due  NUMERIC(12,2) NOT NULL,
    amount_due    NUMERIC(12,2) NOT NULL,
    UNIQUE (loan_id, number),
    CHECK (amount_due = principal_due + interest_due)
);

CREATE TABLE cases (
    id             SERIAL PRIMARY KEY,
    loan_id        INT NOT NULL REFERENCES loans(id),
    agent_id       INT REFERENCES agents(id),            -- NULL = nobody owns it yet
    status         TEXT NOT NULL CHECK (status IN
                     ('new', 'assigned', 'contacted', 'promised', 'escalated', 'resolved')),
    opened_on      DATE NOT NULL,
    opened_dpd     INT NOT NULL,
    opened_overdue NUMERIC(12,2) NOT NULL,
    assigned_on    DATE,
    resolved_on    DATE,
    CHECK ((status = 'resolved') = (resolved_on IS NOT NULL)),
    CHECK (status <> 'new' OR agent_id IS NULL)
);
-- A loan can have many cases over time but only one open case at once.
CREATE UNIQUE INDEX one_open_case_per_loan ON cases (loan_id) WHERE status <> 'resolved';

-- One row = money applied to one EMI. A receipt that clears three EMIs creates three rows.
CREATE TABLE payments (
    id             SERIAL PRIMARY KEY,
    receipt_no     TEXT NOT NULL,
    loan_id        INT NOT NULL REFERENCES loans(id),
    installment_id INT NOT NULL REFERENCES installments(id),
    case_id        INT REFERENCES cases(id),             -- set when a collections case was open
    agent_id       INT REFERENCES agents(id),            -- who owned the case on the payment date
    amount         NUMERIC(12,2) NOT NULL CHECK (amount > 0),
    paid_on        DATE NOT NULL,
    mode           TEXT NOT NULL
);

CREATE TABLE follow_ups (
    id            SERIAL PRIMARY KEY,
    case_id       INT NOT NULL REFERENCES cases(id),
    agent_id      INT NOT NULL REFERENCES agents(id),
    channel       TEXT NOT NULL CHECK (channel IN ('Call', 'WhatsApp', 'SMS', 'Field visit')),
    scheduled_at  TIMESTAMP NOT NULL,
    status        TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'completed', 'missed')),
    outcome       TEXT CHECK (outcome IN ('no_answer', 'spoke', 'promise_to_pay', 'refused')),
    notes         TEXT NOT NULL DEFAULT '',
    completed_on  DATE,
    CHECK ((status = 'completed') = (outcome IS NOT NULL)),
    -- RBI recovery-conduct rule: contact borrowers only between 08:00 and 19:00.
    CONSTRAINT contact_window CHECK (scheduled_at::time BETWEEN '08:00' AND '19:00')
);

CREATE TABLE commitments (                               -- "promise to pay" (PTP)
    id           SERIAL PRIMARY KEY,
    case_id      INT NOT NULL REFERENCES cases(id),
    agent_id     INT NOT NULL REFERENCES agents(id),
    amount       NUMERIC(12,2) NOT NULL CHECK (amount > 0),
    promised_on  DATE NOT NULL,
    due_on       DATE NOT NULL,
    status       TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'kept', 'broken')),
    CHECK (due_on >= promised_on)
);

CREATE TABLE case_events (                               -- append-only history shown as the case timeline
    id          SERIAL PRIMARY KEY,
    case_id     INT NOT NULL REFERENCES cases(id),
    event_on    DATE NOT NULL,
    kind        TEXT NOT NULL,
    detail      TEXT NOT NULL,
    actor       TEXT NOT NULL
);

CREATE INDEX ON installments (loan_id, due_date);
CREATE INDEX ON payments (installment_id, paid_on);
CREATE INDEX ON payments (loan_id);
CREATE INDEX ON payments (case_id);
CREATE INDEX ON follow_ups (case_id);
CREATE INDEX ON commitments (case_id);
CREATE INDEX ON case_events (case_id);

-- ---------------------------------------------------------------------------
-- loan_snapshot(d): the state of every loan at the close of day d.
-- Every balance, DPD, bucket and segment in the product comes from this one
-- function, so the dashboard, the borrower table and the exports cannot disagree.
-- ---------------------------------------------------------------------------
CREATE FUNCTION loan_snapshot(d DATE)
RETURNS TABLE (
    loan_id INT, borrower_id INT, loan_type TEXT, principal NUMERIC, emi_amount NUMERIC,
    principal_outstanding NUMERIC, overdue_amount NUMERIC, dpd INT, late_last_6 INT,
    bucket TEXT, repayment_status TEXT, segment TEXT
) LANGUAGE sql STABLE AS $$
WITH paid AS (
    SELECT p.installment_id, SUM(p.amount) AS paid, MAX(p.paid_on) AS last_paid
    FROM payments p WHERE p.paid_on <= d GROUP BY p.installment_id
),
inst AS (
    SELECT i.loan_id, i.due_date, i.interest_due, i.amount_due,
           COALESCE(p.paid, 0) AS paid, p.last_paid,
           ROW_NUMBER() OVER (PARTITION BY i.loan_id, i.due_date < d ORDER BY i.due_date DESC) AS recency
    FROM installments i LEFT JOIN paid p ON p.installment_id = i.id
),
per_loan AS (
    SELECT inst.loan_id,
           -- a payment covers the EMI's interest first, then its principal
           SUM(GREATEST(paid - interest_due, 0)) AS principal_repaid,
           COALESCE(SUM(amount_due - paid) FILTER (WHERE due_date < d), 0) AS overdue,
           COALESCE(d - MIN(due_date) FILTER (WHERE due_date < d AND paid < amount_due), 0) AS dpd,
           COUNT(*) FILTER (WHERE due_date < d AND recency <= 6
                              AND (paid < amount_due OR last_paid > due_date))::INT AS late6,
           BOOL_AND(paid >= amount_due) AS closed
    FROM inst GROUP BY inst.loan_id
)
SELECT l.id, l.borrower_id, l.loan_type, l.principal, l.emi_amount,
       l.principal - pl.principal_repaid, pl.overdue, pl.dpd, pl.late6,
       CASE WHEN pl.dpd = 0 THEN 'Current' WHEN pl.dpd <= 30 THEN '1-30'
            WHEN pl.dpd <= 60 THEN '31-60' WHEN pl.dpd <= 90 THEN '61-90' ELSE '90+' END,
       CASE WHEN pl.closed THEN 'Closed' WHEN pl.dpd = 0 THEN 'Current'
            WHEN pl.dpd <= 90 THEN 'Overdue' ELSE 'NPA' END,
       CASE WHEN pl.closed THEN 'Closed'
            WHEN pl.dpd > 90 THEN 'Critical'
            WHEN pl.dpd > 30 OR (pl.dpd > 0 AND pl.late6 >= 4) THEN 'At risk'
            WHEN pl.dpd > 0 THEN 'Early overdue'
            WHEN pl.late6 >= 2 THEN 'Irregular'
            ELSE 'Reliable' END
FROM loans l JOIN per_loan pl ON pl.loan_id = l.id
WHERE l.disbursed_on <= d;
$$;

# Architecture

RepayAtlas has three parts: a React app, a FastAPI server and a PostgreSQL database. Nothing else is needed to run it.

## How the parts connect

![Architecture](diagrams/architecture.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
flowchart LR
  U["Manager or agent<br/>(browser)"] --> R["React app<br/>pages, charts, forms"]
  R -->|"JSON over HTTP<br/>with a signed token"| A["FastAPI<br/>routers: auth, input checks"]
  A --> W["Workflow rules<br/>workflow.py"]
  A --> M["KPIs in SQL<br/>metrics.py"]
  A --> P["Analytics in Pandas<br/>analytics.py"]
  W --> D[("PostgreSQL")]
  M --> D
  P --> D
  G["Seed script<br/>synthetic data"] --> C["CSV files<br/>/data"]
  G --> D
```

</details>

| Layer | Job | Main files |
|---|---|---|
| React | Shows data and collects input. Holds no business rules. | `frontend/src/pages`, `components`, `api.js` |
| Routers | Check who is asking and whether the input is valid, then call a service | `backend/app/routers`, `schemas.py` |
| Services | Business logic: workflow rules, KPI formulas, analytics | `backend/app/services` |
| Database | Stores rows and protects them with constraints | `backend/sql/schema.sql` |
| Seed | Creates the synthetic dataset | `backend/seed` |

## Database

![Database](diagrams/database.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
erDiagram
  borrowers ||--|| loans : takes
  loans ||--|{ installments : "is repaid in"
  installments ||--o{ payments : "is paid by"
  loans ||--o{ cases : "can lead to"
  agents |o--o{ cases : owns
  cases ||--o{ follow_ups : has
  cases ||--o{ commitments : has
  cases ||--o{ case_events : records
  cases |o--o{ payments : "gets credit for"
  agents ||--o| users : "signs in as"
  borrowers { int id PK
    text code
    text name
    text city }
  loans { int id PK
    int borrower_id FK
    text loan_type
    numeric principal
    numeric emi_amount }
  installments { int id PK
    int loan_id FK
    date due_date
    numeric principal_due
    numeric interest_due }
  payments { int id PK
    int installment_id FK
    int case_id FK
    int agent_id FK
    numeric amount
    date paid_on }
  cases { int id PK
    int loan_id FK
    int agent_id FK
    text status
    date opened_on
    date resolved_on }
  follow_ups { int id PK
    int case_id FK
    text channel
    timestamp scheduled_at
    text status
    text outcome }
  commitments { int id PK
    int case_id FK
    numeric amount
    date due_on
    text status }
  case_events { int id PK
    int case_id FK
    text kind
    text detail }
  agents { int id PK
    text name
    int capacity }
  users { int id PK
    text email
    text role }
```

</details>

## Case workflow

![Case workflow](diagrams/case-workflow.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
stateDiagram-v2
  direction LR
  [*] --> New: EMI 5 days late
  New --> Assigned: manager assigns
  Assigned --> Contacted: borrower reached
  Assigned --> Promised: promise recorded
  Contacted --> Promised: promise recorded
  Promised --> Contacted: promise broken or part paid
  Promised --> Escalated: 2 broken promises
  Contacted --> Escalated: over 90 days late
  Escalated --> Contacted: returned
  Escalated --> Promised: promise recorded
  Promised --> Resolved: nothing overdue
  Contacted --> Resolved: nothing overdue
  Escalated --> Resolved: nothing overdue
  Resolved --> [*]
```

</details>

A payment can resolve a case from any stage, because borrowers often pay before anyone reaches them. In the seeded history, escalation happens by the two rules shown. In the app, a manager or agent escalates by hand and gives a reason.

## Five decisions worth explaining

1. **One function for every balance.** `loan_snapshot(date)` in `schema.sql` works out principal outstanding, overdue amount, days past due, ageing bucket and segment for every loan on any date. The dashboard, borrower table, case list and exports all call it, so they cannot disagree. It also lets the date filter show the book as it stood on a past date.
2. **A payment row belongs to one EMI.** If one receipt clears three EMIs, it creates three rows. This makes "was this money late?" a simple comparison of two dates.
3. **Rules live on the server.** The React app only displays what the API allows. Rules such as "contact only between 08:00 and 19:00" are checked in the API and again by a database constraint.
4. **A fixed business date.** The data ends on 31 December 2026 and the app treats that as today. Every demo shows the same numbers. Change `AS_OF_DATE` to move it.
5. **SQL for KPIs, Pandas for analysis.** Totals that appear on every page are SQL. Funnel and channel analysis join several tables case by case, which is easier to read in Pandas.

## Known limits

- One loan per borrower. Real lenders need many.
- The API recalculates balances on each request. That takes about 0.3 seconds for 1,000 loans. A lender with a million loans would store a daily snapshot table instead.
- Sign-in is basic: hashed passwords, signed tokens that last 12 hours, two roles. There is no password reset, rate limit or audit of who viewed a borrower.
- Tokens are kept in the browser's local storage, which is fine for a demo. A production app should use secure cookies.

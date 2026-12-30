"""PostgreSQL access: one connection pool and one connection (transaction) per request."""
from psycopg.rows import dict_row
from psycopg.types.numeric import FloatLoader
from psycopg_pool import ConnectionPool

from app.config import AS_OF, DATABASE_URL, MISSED_AFTER_DAYS


def _configure(conn):
    conn.row_factory = dict_row
    conn.adapters.register_loader("numeric", FloatLoader)     # amounts are whole rupees, so floats are exact


# jit=off: PostgreSQL would spend about 0.7 s compiling queries that run in 0.1 s on a dataset this small.
pool = ConnectionPool(DATABASE_URL, min_size=1, max_size=8, open=False, configure=_configure,
                      kwargs={"options": "-c jit=off"})


def get_db():
    """FastAPI dependency. Commits if the request succeeds and rolls back if it raises."""
    with pool.connection() as conn:
        yield conn


def roll_forward(conn, today=AS_OF):
    """Housekeeping at startup: late follow-ups become missed, unpaid promises become broken."""
    conn.execute("""UPDATE follow_ups SET status = 'missed'
                    WHERE status = 'pending' AND scheduled_at::date + %s::int < %s""", (MISSED_AFTER_DAYS, today))
    conn.execute("""WITH broken AS (UPDATE commitments SET status = 'broken'
                                    WHERE status = 'open' AND due_on < %s RETURNING case_id)
                    UPDATE cases SET status = 'contacted'
                    WHERE status = 'promised' AND id IN (SELECT case_id FROM broken)""", (today,))

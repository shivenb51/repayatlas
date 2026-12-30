"""All settings in one place. Override any of them with an environment variable."""
import os
from datetime import date

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://repayatlas:repayatlas@localhost:5432/repayatlas")

# The synthetic data ends on this day, so the app treats it as "today".
# A fixed business date keeps every number reproducible in a demo.
AS_OF = date.fromisoformat(os.getenv("AS_OF_DATE", "2026-12-31"))
DATA_START = date(2026, 1, 1)

# Demo-only default. Set a real secret if you ever deploy this.
JWT_SECRET = os.getenv("JWT_SECRET", "local-demo-secret-change-me-before-deploying")
TOKEN_HOURS = 12
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")

# RBI recovery-conduct rule, enforced in the API and again in the database.
CONTACT_START_HOUR, CONTACT_END_HOUR = 8, 19
# A pending follow-up not done this many days after its slot counts as missed.
MISSED_AFTER_DAYS = 3

"""Vercel entry point. Use an isolated production database."""

import os, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
os.environ.update(SORTSMART_RUNTIME="onnx", MODE="real", PYTHON_DOTENV_DISABLED="1")
from app.main import app
from app.models import Base, Environment, PickupPin, AlertSettings, PickupAlert
from app.db import Session
from app.seed import seed
from sqlalchemy import text, inspect

# Concurrent first requests must not race when creating the initial schema.
with Session.begin() as session:
    conn = session.connection()
    if not inspect(conn).has_table("environment"):
        conn.execute(text("SELECT pg_advisory_xact_lock(9139162)"))
        Base.metadata.create_all(conn)
        seed(session)
    environment = session.get(Environment, 1)
    if not environment or environment.mode != "real":
        raise RuntimeError("Production workspace unavailable")
    if not inspect(conn).has_table("pickup_alerts"):
        conn.execute(text("SELECT pg_advisory_xact_lock(9139162)"))
        for table in (PickupPin, AlertSettings, PickupAlert):
            table.__table__.create(conn, checkfirst=True)

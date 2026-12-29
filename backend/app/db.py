import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

load_dotenv(override=True)
MODE = os.getenv("MODE", "real")
assert MODE in ("demo", "real")
url = os.environ["DATABASE_URL"].replace("postgres://", "postgresql://", 1)
if url.startswith("postgresql://"):
    url = url.replace("postgresql://", "postgresql+psycopg2://", 1)
engine = create_engine(url, pool_pre_ping=True,pool_size=2,max_overflow=2)
Session = sessionmaker(engine, expire_on_commit=False)


def db():
    from .models import Environment
    from fastapi import HTTPException

    with Session() as s:
        env = s.get(Environment, 1)
        if not env or env.mode != MODE:
            raise HTTPException(503, "Database mode mismatch")
        yield s

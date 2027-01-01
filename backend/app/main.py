import os

import psycopg
from fastapi import FastAPI

app = FastAPI(title="TestSmith API")

DATABASE_URL = os.getenv("DATABASE_URL", "")


def database_ok() -> bool:
    if not DATABASE_URL:
        return False
    try:
        with psycopg.connect(DATABASE_URL, connect_timeout=2) as conn:
            conn.execute("SELECT 1")
        return True
    except psycopg.Error:
        return False


@app.get("/health")
def health():
    return {"status": "ok", "database": "ok" if database_ok() else "down"}

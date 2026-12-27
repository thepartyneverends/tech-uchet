import psycopg
from psycopg.rows import dict_row

from app.config import (
    DATABASE_URL, DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD,
    SCHEMA_FILE, SEED_FILE,
)


def connect():
    # Amvera передаёт DATABASE_URL или стандартные переменные PG*.
    params = {}
    if not DATABASE_URL and DB_HOST:
        if not all((DB_NAME, DB_USER, DB_PASSWORD)):
            raise RuntimeError("Заполните DB_NAME, DB_USER и DB_PASSWORD в .env")
        params = dict(host=DB_HOST, port=DB_PORT, dbname=DB_NAME,
                      user=DB_USER, password=DB_PASSWORD)

    return psycopg.connect(DATABASE_URL, **params, connect_timeout=8, row_factory=dict_row)


def initialize():
    with connect() as db:
        db.execute(SCHEMA_FILE.read_text(encoding="utf-8"))
        db.execute(SEED_FILE.read_text(encoding="utf-8"))

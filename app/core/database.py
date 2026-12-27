import os

import psycopg
from psycopg.rows import dict_row

from app.config import SCHEMA_FILE


def connect():
    # Строка подключения или параметры PGHOST, PGDATABASE, PGUSER и PGPASSWORD.
    return psycopg.connect(
        os.getenv("DATABASE_URL", ""), connect_timeout=8, row_factory=dict_row
    )


def create_tables():
    with connect() as db:
        db.execute(SCHEMA_FILE.read_text(encoding="utf8"))
        db.execute("create table if not exists versioning (tag text primary key)")
        if (
            not db.execute("select id from site").fetchone()
            and not db.execute("select tag from versioning").fetchone()
        ):
            for i, (name, signals) in enumerate(
                [
                    ("Резервуарный парк", "Уровень Р-01|%|72;Температура|°C|43"),
                    ("Насосная", "Давление на выходе|бар|4.3;Расход|м³/ч|85"),
                    (
                        "Водяной цикл",
                        "Подающий насос Н-1|А|16;Подающий насос Н-2|А|15;Градирня 1|°C|24;Градирня 2|°C|25",
                    ),
                    (
                        "Котельная",
                        "Давление пара|бар|8;Температура пара|°C|175;Расход пара|т/ч|6",
                    ),
                ]
            ):
                sid = db.execute(
                    "insert into site(name) values(%s) returning id", (name,)
                ).fetchone()["id"]
                cid = db.execute(
                    "insert into cabinet(name,site) values(%s,%s) returning id",
                    (f"ШУ-0{i + 1}", sid),
                ).fetchone()["id"]
                for j, model in [(0, "ПЛК210"), (1, "МВ210-101"), (3, "МУ210-402")]:
                    did = db.execute(
                        "insert into device(name,cabinet,inventory,fault) values(%s,%s,%s,%s) returning id",
                        (
                            model,
                            cid,
                            f"АУ-{100 + i * 4 + j}",
                            "Перегрев" if (i, j) == (3, 1) else "Норма",
                        ),
                    ).fetchone()["id"]
                    for line in (
                        signals
                        if j == 1
                        else ["Цикл ПЛК|мс|10", "", "", "Команда пуска|бит|1"][j]
                    ).split(";"):
                        tag, unit, val = line.split("|")
                        db.execute(
                            "insert into channel(device,name,unit,val) values(%s,%s,%s,%s)",
                            (did, tag, unit, float(val)),
                        )


def initialize():
    from app.core.signals import migrate, migrate_ethernet

    create_tables()
    migrate()
    migrate_ethernet()

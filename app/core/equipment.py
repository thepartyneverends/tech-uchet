import psycopg
from fastapi import HTTPException

from app.config import FAULTS as faults
from app.config import ROLES as roles
from app.core import database as db
from app.core import signals
from app.models.equipment import EditForm

tables = ("site", "cabinet", "device")
catalog = signals.models


def edit_equipment(form: EditForm, role: str):
    operation = form.op
    table = form.table
    if table not in tables or not (
        role == "admin" or role == "master" and operation == "add"
    ):
        raise HTTPException(403)
    name = form.name.strip()
    if table == "device" and operation in ("add", "rename") and name not in catalog:
        raise HTTPException(400, "Выберите модель из каталога ОВЕН")
    try:
        with db.connect() as connection:
            record_id = form.id
            if operation in ("add", "rename") and not name:
                raise ValueError
            if operation == "add":
                args = {}
                if table == "cabinet":
                    if not form.site:
                        raise ValueError
                    args["site"] = form.site
                elif table == "device":
                    if not form.cabinet or not form.inventory.strip():
                        raise ValueError
                    args.update(cabinet=form.cabinet, inventory=form.inventory.strip())
                args["name"] = name
                sql = (
                    "insert into "
                    + table
                    + "("
                    + ",".join(args)
                    + ") values("
                    + ",".join(["%s"] * len(args))
                    + ") returning id"
                )
                record_id = connection.execute(sql, list(args.values())).fetchone()[
                    "id"
                ]
                if table == "cabinet":
                    signals.seed_supply(connection, record_id)
                msg = "Добавлено"
            elif operation == "delete":
                name = connection.execute(
                    "delete from " + table + " where id=%s returning name", (record_id,)
                ).fetchone()["name"]
                msg = "Удалено"
            elif operation == "rename":
                if table == "device":
                    existing = connection.execute(
                        "select * from device where id=%s for update", (record_id,)
                    ).fetchone()
                    if not existing:
                        raise HTTPException(404)
                    if existing["eth_order"] is not None and existing["name"] != name:
                        raise HTTPException(
                            409, "Перед сменой модели отключите Ethernet."
                        )
                    if any(
                        h["slot"] not in signals.slots(name)
                        for h in connection.execute(
                            "select slot from channel where device=%s", (record_id,)
                        )
                    ):
                        raise HTTPException(
                            409,
                            "Смена модели невозможна. Есть несовместимые сигналы или служебные параметры.",
                        )
                connection.execute(
                    "update " + table + " set name=%s where id=%s", (name, record_id)
                )
                msg = "Переименование"
            elif operation == "fault" and table == "device" and form.fault in faults:
                name = connection.execute(
                    "update device set fault=%s where id=%s returning inventory",
                    (form.fault, record_id),
                ).fetchone()["inventory"]
                msg = form.fault
            else:
                raise HTTPException(400)
            connection.execute(
                "insert into event(actor,detail) values(%s,%s)",
                (roles[role], f"{msg} · {name} №{record_id}"),
            )
    except (ValueError, psycopg.IntegrityError, TypeError):
        raise HTTPException(
            409, "Проверьте уникальность, заполнение полей и наличие вложенных записей."
        )
    return {"message": msg}

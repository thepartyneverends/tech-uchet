import psycopg
from fastapi import HTTPException

from app.config import ROLES as roles
from app.core import database as db
from app.core import signals
from app.models.equipment import DeviceAddress, DeviceParameters, EditForm

tables = ("site", "cabinet", "device")
catalog = signals.models


def edit_equipment(form: EditForm, role: str):
    operation = form.op
    table = form.table
    if table not in tables or not (
        role == "admin" or role == "master" and operation == "add"
    ):
        raise HTTPException(403)
    if table == "site" and operation == "add":
        raise HTTPException(403, "Состав объектов на плане фиксирован")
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
                    if any(
                        h["slot"] not in signals.slots(name)
                        for h in connection.execute(
                            "select slot from channel where device=%s and slot is not null", (record_id,)
                        )
                    ):
                        raise HTTPException(
                            409,
                            "Смена модели невозможна. Есть несовместимые сигналы.",
                        )
                    if existing["name"] != name:
                        connection.execute(
                            "UPDATE device SET voltage=NULL, temperature=37, load_current=1.42 WHERE id=%s",
                            (record_id,),
                        )
                connection.execute(
                    "update " + table + " set name=%s where id=%s", (name, record_id)
                )
                msg = "Переименование"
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


def set_ip(device_id: int, address: DeviceAddress, role: str):
    if role not in ("admin", "master"):
        raise HTTPException(403)
    try:
        with db.connect() as connection:
            device = connection.execute(
                "UPDATE device SET ip=%s WHERE id=%s RETURNING inventory",
                (address.ip, device_id),
            ).fetchone()
            if not device:
                raise HTTPException(404, "Устройство не найдено")
            detail = f"{device['inventory']} · IP изменён на {address.ip}"
            connection.execute("INSERT INTO event(actor, detail) VALUES (%s, %s)", (roles[role], detail))
    except psycopg.errors.UniqueViolation:
        raise HTTPException(409, "Этот IP-адрес уже занят другим устройством")
    return {"message": "IP-адрес сохранён"}


def set_parameters(device_id: int, params: DeviceParameters, role: str):
    if role != "admin":
        raise HTTPException(403)
    with db.connect() as connection:
        device = connection.execute(
            "SELECT name, inventory FROM device WHERE id=%s FOR UPDATE", (device_id,)
        ).fetchone()
        if not device:
            raise HTTPException(404)
        if params.load_current is not None and device["name"] not in signals.power:
            raise HTTPException(422, "Выходной ток задаётся только для блока питания")
        connection.execute(
            "UPDATE device SET voltage=%s, temperature=%s, load_current=coalesce(%s, load_current) "
            "WHERE id=%s", (params.voltage, params.temperature, params.load_current, device_id)
        )
        detail = f"{device['inventory']} · {params.voltage} В · {params.temperature} °C"
        if params.load_current is not None:
            detail += f" · {params.load_current} А"
        connection.execute("INSERT INTO event(actor, detail) VALUES (%s, %s)", (roles[role], detail))
    return {"message": "Параметры сохранены"}

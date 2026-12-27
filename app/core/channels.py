import math

import psycopg
from fastapi import HTTPException

from app.core import database as db
from app.core.signals import slots, states
from app.models.equipment import SignalForm


def update_channel(form: SignalForm, role: str):
    if role not in ("admin", "master"):
        raise HTTPException(403)
    device_id = int(form.device)
    slot = form.slot
    try:
        with db.connect() as connection:
            device = connection.execute(
                "select * from device where id=%s for update", (device_id,)
            ).fetchone()
            if not device or slot not in slots(device["name"]):
                raise HTTPException(400)
            channel = connection.execute(
                "select * from channel where device=%s and slot=%s", (device_id, slot)
            ).fetchone()
            if channel and role != "admin":
                raise HTTPException(403)
            if str(channel["id"] if channel else "") != form.previous:
                raise ValueError
            if form.op == "remove":
                if not channel or role != "admin":
                    raise HTTPException(403)
                connection.execute("delete from channel where id=%s", (channel["id"],))
                msg = "Отключён " + channel["name"]
            else:
                name, unit, val, health = (
                    form.name.strip(),
                    form.unit.strip(),
                    float(form.val),
                    form.health,
                )
                if (
                    not name
                    or not unit
                    or not math.isfinite(val)
                    or health not in states
                ):
                    raise ValueError
                args = (name, unit, val, health, device_id, slot)
                if channel:
                    connection.execute(
                        "update channel set name=%s,unit=%s,val=%s,health=%s where device=%s and slot=%s",
                        args,
                    )
                else:
                    connection.execute(
                        "insert into channel(name,unit,val,health,device,slot) values(%s,%s,%s,%s,%s,%s)",
                        args,
                    )
                msg = f"{name} · {health}"
            connection.execute(
                "insert into event(actor,detail) values(%s,%s)",
                (
                    "Мастер" if role == "master" else "Администратор",
                    f"{device['inventory']} · {slot} · {msg}",
                ),
            )
    except (ValueError, psycopg.IntegrityError):
        raise HTTPException(
            409,
            "Проверьте данные и уникальность названия сигнала. Если канал изменён, обновите страницу.",
        )
    return {"message": msg}

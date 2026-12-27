import math

import psycopg
from fastapi import HTTPException

from app.core import database as db
from app.core.signals import slots, channel_status
from app.models.equipment import SignalForm


def update_channel(form: SignalForm, role: str):
    if role != "admin":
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
            if str(channel["id"] if channel else "") != form.previous:
                raise ValueError
            if form.op == "remove":
                if not channel:
                    raise HTTPException(403)
                connection.execute("delete from channel where id=%s", (channel["id"],))
                msg = "Отключён " + channel["name"]
            else:
                name, unit = form.name.strip(), form.unit.strip()
                val, low, high = map(float, (form.val, form.min_val, form.max_val))
                if not name or not unit or not all(map(math.isfinite, (val, low, high))):
                    raise ValueError
                if low >= high:
                    raise HTTPException(422, "Минимум должен быть меньше максимума")
                args = (name, unit, val, low, high, form.broken, device_id, slot)
                if channel:
                    connection.execute(
                        "UPDATE channel SET name=%s, unit=%s, val=%s, min_val=%s, "
                        "max_val=%s, broken=%s WHERE device=%s AND slot=%s", args
                    )
                else:
                    connection.execute(
                        "INSERT INTO channel(name, unit, val, min_val, max_val, broken, device, slot) "
                        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s)", args
                    )
                status = channel_status(dict(val=val, min_val=low, max_val=high, broken=form.broken))
                msg = f"{name} · {val} {unit} · {status}"
            connection.execute(
                "insert into event(actor,detail) values(%s,%s)",
                (
                    "Администратор",
                    f"{device['inventory']} · {slot} · {msg}",
                ),
            )
    except (ValueError, psycopg.IntegrityError):
        raise HTTPException(
            409,
            "Проверьте данные и уникальность названия сигнала. Если канал изменён, обновите страницу.",
        )
    return {"message": msg}

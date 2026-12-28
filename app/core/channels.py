import math

import psycopg
from fastapi import HTTPException

from app.config import ROLES
from app.core import database as db
from app.core.signals import slots, channel_status
from app.models.equipment import SignalForm


def update_channel(form: SignalForm, role: str):
    if role not in ("admin", "master"):
        raise HTTPException(403)
    if role == "master" and form.model_fields_set.intersection({"val", "broken"}):
        raise HTTPException(403, "Только администратор может задавать показание и обрыв")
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
                low, high = float(form.min_val), float(form.max_val)
                if role == "admin":
                    val, broken = float(form.val), form.broken
                else:
                    # Берём последнее показание под блокировкой, даже если форма открыта давно.
                    val = channel["val"] if channel else None
                    broken = channel["broken"] if channel else False
                if val is not None and not math.isfinite(val):
                    raise ValueError
                if not name or not unit or not math.isfinite(low) or not math.isfinite(high):
                    raise ValueError
                if low >= high:
                    raise HTTPException(422, "Минимум должен быть меньше максимума")
                args = (name, unit, val, low, high, broken, device_id, slot)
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
                status = channel_status(dict(val=val, min_val=low, max_val=high, broken=broken))
                if role == "master":
                    action = "Изменён" if channel else "Подключён"
                    msg = f"{action} {name} · {low:g}…{high:g} {unit} · {status}"
                else:
                    msg = f"{name} · {val} {unit} · {status}"
            connection.execute(
                "insert into event(actor,detail) values(%s,%s)",
                (
                    ROLES[role],
                    f"{device['inventory']} · {slot} · {msg}",
                ),
            )
    except (ValueError, psycopg.IntegrityError):
        raise HTTPException(
            409,
            "Проверьте данные и уникальность названия сигнала. Если канал изменён, обновите страницу.",
        )
    return {"message": msg}

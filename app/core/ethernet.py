from fastapi import HTTPException

from app.core import database as db
from app.core.signals import power
from app.models.equipment import EthernetForm


def update_connection(form: EthernetForm, role: str):
    if role not in ("admin", "master"):
        raise HTTPException(403)
    cabinet_id = form.cabinet

    with db.connect() as connection:
        if not connection.execute(
            "select id from cabinet where id=%s for update", (cabinet_id,)
        ).fetchone():
            raise HTTPException(404)
        rows = connection.execute(
            "select * from device where cabinet=%s order by eth_order nulls last,id for update",
            (cabinet_id,),
        ).fetchall()
        device = next((x for x in rows if x["id"] == form.id), None)
        if not device:
            raise HTTPException(404)
        linked = [x for x in rows if x["eth_order"] is not None]
        if form.op == "connect":
            if device in linked:
                raise HTTPException(409)
            after = form.after
            pos = (
                0
                if after == 0
                else next(
                    (i + 1 for i, x in enumerate(linked) if x["id"] == after), None
                )
            )
            if pos is None:
                raise HTTPException(409)
            linked.insert(pos, device)
            if any(x["name"] in power for x in linked[:-1]):
                raise HTTPException(
                    409, "Блок питания может быть только последним в цепочке."
                )
            msg = "Подключение Ethernet · " + (
                "ввод" if not pos else "после " + linked[pos - 1]["inventory"]
            )
        elif form.op == "disconnect":
            if role != "admin":
                raise HTTPException(403)
            if device not in linked:
                raise HTTPException(409)
            linked.remove(device)
            connection.execute(
                "update device set eth_order=null where id=%s", (device["id"],)
            )
            msg = "Отключение Ethernet"
        else:
            raise HTTPException(400)
        for i, x in enumerate(linked, 1):
            if x["eth_order"] != i:
                connection.execute(
                    "update device set eth_order=%s where id=%s", (i, x["id"])
                )
        connection.execute(
            "insert into event(actor,detail) values(%s,%s)",
            (
                "Мастер" if role == "master" else "Администратор",
                msg + " · " + device["inventory"],
            ),
        )
    return {"message": msg}

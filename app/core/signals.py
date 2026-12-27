import json
import math
import time

from app.config import DATA_FILE
from app.config import FAULTS as faults
from app.core import database as db

models = json.loads(DATA_FILE.read_text(encoding="utf8"))
power = {"БП120К-24": 24, "БП100К-12": 12}
states = ["Норма", "Предупреждение", "Ошибка"]


def slots(name):
    return [f"{kind} {j + 1:02}" for kind, n in models[name]["io"] for j in range(n)]


def seed_supply(c, cabinet):
    inv = f"БП-{cabinet:03}"
    if c.execute("select 1 from device where inventory=%s", (inv,)).fetchone():
        inv += f"-{time.time_ns()}"
    c.execute(
        "insert into device(name,cabinet,inventory) values('БП120К-24',%s,%s)",
        (cabinet, inv),
    )


def migrate():
    with db.connect() as c:
        c.execute("create table if not exists versioning (tag text primary key)")
        if not c.execute(
            "insert into versioning values ('fixed-io-v1') on conflict do nothing returning tag"
        ).fetchone():
            return
        c.execute(
            "alter table channel add column slot text, add column health text not null default 'Норма',add unique(device,slot)"
        )
        for d in c.execute("select id,name from device").fetchall():
            ids = slots(d["name"])
            for h in c.execute(
                "select id,name from channel where device=%s order by id", (d["id"],)
            ).fetchall():
                if h["name"] == "Цикл ПЛК" and d["name"].startswith("ПЛК"):
                    continue
                if ids:
                    c.execute(
                        "update channel set slot=%s where id=%s", (ids.pop(0), h["id"])
                    )
        for b in c.execute("select id from cabinet").fetchall():
            seed_supply(c, b["id"])


def prepare(rows):
    by_id = {m["id"]: m for m in rows[2]}
    for m in rows[2]:
        m.update(signals={}, service=[], raw=m["fault"])
    for h in rows[3]:
        m = by_id[h["device"]]
        if not h["slot"]:
            m["service"].append(h)
            continue
        m["signals"][h["slot"]] = h
        if h["health"] == "Ошибка" and m["raw"] == "Норма":
            m["fault"] = "Ошибка канала"
        if h["health"] == "Предупреждение" and m["fault"] == "Норма":
            m["fault"] = "Предупреждение"
    rows[2].sort(key=lambda m: m["name"] not in power)


def telemetry(d):
    nominal = power[d["name"]]
    if d["eth_order"] is None or d["fault"] == "Нет связи":
        return ["—"] * 4
    t = time.time() / 6 + d["id"]
    v = nominal * (0.72 if d["fault"] == "Сбой питания" else 1 + 0.002 * math.sin(t))
    amps = 1.42 + 0.1 * math.sin(t / 2)
    temp = (82 if d["fault"] == "Перегрев" else 38) + 0.4 * math.cos(t / 4)
    return [f"{v:.2f} В", f"{amps:.2f} А", f"{temp:.1f} °C", f"{v * amps:.1f} Вт"]


def migrate_ethernet():
    with db.connect() as c:
        if not c.execute(
            "insert into versioning values ('manual-lan-v1') on conflict do nothing returning tag"
        ).fetchone():
            return
        c.execute(
            "alter table device add column eth_order integer check(eth_order>0), add unique(cabinet,eth_order) deferrable initially deferred"
        )
        for cab in c.execute("select id from cabinet").fetchall():
            rows = c.execute(
                "select id,name from device where cabinet=%s order by id", (cab["id"],)
            ).fetchall()
            rows.sort(
                key=lambda x: (
                    2 if x["name"] in power else 0 if x["name"].startswith("ПЛК") else 1
                )
            )
            for pos, m in enumerate(rows, 1):
                c.execute("update device set eth_order=%s where id=%s", (pos, m["id"]))
                if m["name"] in power:
                    break


def get_values():
    with db.connect() as c:
        rows = c.execute(
            "select channel.*,fault,eth_order from channel join device on device.id=channel.device"
        ).fetchall()
        supplies = c.execute(
            "select * from device where name in ('БП120К-24','БП100К-12')"
        ).fetchall()
    result = {
        x["id"]: (
            "—"
            if x["eth_order"] is None
            or x["fault"] in faults[2:]
            or x["health"] == "Ошибка"
            else round(
                x["val"]
                * (
                    1
                    if x["unit"] == "бит"
                    else 1 + 0.02 * math.sin(time.time() / 4 + x["id"])
                ),
                2,
            )
        )
        for x in rows
    }
    return {
        **{str(k): v for k, v in result.items()},
        **{f"ps{m['id']}-{i}": v for m in supplies for i, v in enumerate(telemetry(m))},
    }

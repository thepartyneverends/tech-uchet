import json
import time

from app.config import DATA_FILE
from app.core import database as db

models = json.loads(DATA_FILE.read_text(encoding="utf8"))
power = {"БП120К-24": 24, "БП100К-12": 12}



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


def channel_status(channel):
    if channel["broken"]:
        return "Обрыв датчика"
    if not channel["min_val"] <= channel["val"] <= channel["max_val"]:
        return "Предупреждение"
    return "Норма"


def prepare(rows):
    by_id = {m["id"]: m for m in rows[2]}
    for m in rows[2]:
        m.update(signals={}, service=[], raw=m["fault"])
    for h in rows[3]:
        h["health"] = channel_status(h)
        m = by_id[h["device"]]
        if not h["slot"]:
            m["service"].append(h)
            continue
        m["signals"][h["slot"]] = h
        if h["broken"] and m["raw"] == "Норма":
            m["fault"] = "Ошибка канала"
        if h["health"] == "Предупреждение" and m["fault"] == "Норма":
            m["fault"] = "Предупреждение"
    rows[2].sort(key=lambda m: m["name"] not in power)


def telemetry(d):
    nominal = power[d["name"]]
    if d["eth_order"] is None or d["fault"] == "Нет связи":
        return ["—"] * 4
    voltage = "17.28 В" if nominal == 24 else "8.64 В"
    if d["fault"] != "Сбой питания":
        voltage = f"{nominal} В"
    temp = "82 °C" if d["fault"] == "Перегрев" else "38 °C"
    watts = "34.08 Вт" if nominal == 24 else "17.04 Вт"
    if d["fault"] == "Сбой питания":
        watts = "24.54 Вт" if nominal == 24 else "12.27 Вт"
    return [voltage, "1.42 А", temp, watts]


def get_values():
    with db.connect() as c:
        rows = c.execute(
            "SELECT channel.*, fault, eth_order FROM channel JOIN device ON device.id=channel.device"
        ).fetchall()
        supplies = c.execute(
            "SELECT * FROM device WHERE name IN ('БП120К-24','БП100К-12')"
        ).fetchall()
    result = {}
    for row in rows:
        unavailable = row["eth_order"] is None or row["fault"] in ("Нет связи", "Сбой питания")
        result[str(row["id"])] = "—" if unavailable or row["broken"] else row["val"]
    for device in supplies:
        for i, value in enumerate(telemetry(device)):
            result[f"ps{device['id']}-{i}"] = value
    return result

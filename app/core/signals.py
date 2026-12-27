import json
import time

from app.config import DATA_FILE
from app.core import database as db

models = json.loads(DATA_FILE.read_text(encoding="utf8"))
power = {"БП120К-24": 24, "БП100К-12": 12}

# Учебные пределы стенда. Для ПЛК и модулей принято питание 24 В.
OVERHEAT = 80


def voltage_limits(model):
    return (10.8, 13.2) if power.get(model) == 12 else (21.6, 26.4)


def diagnose(device):
    model = device["name"]
    voltage = device["voltage"]
    device["voltage"] = power.get(model, 24) if voltage is None else float(voltage)
    device["temperature"] = float(device["temperature"])
    device["load_current"] = float(device["load_current"])
    low, high = voltage_limits(model)
    device["limits"] = dict(low=low, high=high, overheat=OVERHEAT)
    issues = []
    if not low <= device["voltage"] <= high:
        issues.append("Сбой питания")
    if device["temperature"] >= OVERHEAT:
        issues.append("Перегрев")
    device["issues"] = issues
    # При сбое питания скрываем показания даже при одновременном перегреве.
    device["fault"] = issues[0] if issues else "Норма"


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
        diagnose(m)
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


def telemetry(device):
    voltage = device["voltage"]
    current = device["load_current"]
    return [
        f"{voltage:g} В", f"{current:g} А", f"{device['temperature']:g} °C",
        f"{voltage * current:.2f} Вт",
    ]


def get_values():
    from app.core.data_loader import get_equipment

    _, _, devices = get_equipment()
    result = {}
    for device in devices:
        if device["name"] in power:
            for i, value in enumerate(telemetry(device)):
                result[f"ps{device['id']}-{i}"] = value
        for row in [*device["service"], *device["signals"].values()]:
            unavailable = device["raw"] == "Сбой питания" or row["broken"]
            result[str(row["id"])] = "—" if unavailable else row["val"]
    return result

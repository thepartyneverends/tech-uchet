from fastapi import HTTPException
from jinja2 import Environment, FileSystemLoader

from app.config import BASE_DIR
from app.core.data_loader import get_equipment
from app.core.signals import models, power, slots, telemetry

# SVG-схемы собираются по записям конкретного щита.
templates = Environment(
    loader=FileSystemLoader(BASE_DIR / "app" / "templates"), autoescape=True
)
templates.globals.update(catalog=models, power=power)


def find(items, number):
    for item in items:
        if item["id"] == number:
            return item
    raise HTTPException(404, "Запись не найдена")


def get_plan():
    sites, cabinets, devices = get_equipment()
    return dict(
        sites=len(sites),
        cabinets=len(cabinets),
        devices=len(devices),
        faults=sum(d["fault"] != "Норма" for d in devices),
        drawing=templates.get_template("factory.html").render(
            S=sites, C=cabinets, D=devices
        ),
    )


def get_site(site_id):
    sites, cabinets, devices = get_equipment()
    site = find(sites, site_id)
    items = [c for c in cabinets if c["site"] == site_id]
    for cabinet in items:
        members = [d for d in devices if d["cabinet"] == cabinet["id"]]
        cabinet["count"] = len(members)
        cabinet["errors"] = sum(d["fault"] != "Норма" for d in members)
    return dict(site=site, cabinets=items)


def get_registry():
    sites, cabinets, devices = get_equipment()
    result = []
    for device in devices:
        cabinet = find(cabinets, device["cabinet"])
        site = find(sites, cabinet["site"])
        result.append(
            dict(
                id=device["id"],
                name=device["name"],
                inventory=device["inventory"],
                fault=device["fault"],
                cabinet=cabinet["name"],
                site=site["name"],
            )
        )
    return result


def get_cabinet(cabinet_id=None, device_id=None):
    sites, cabinets, devices = get_equipment()
    if device_id is not None:
        device = find(devices, device_id)
        cabinet_id = device["cabinet"]
    cabinet = find(cabinets, cabinet_id)
    site = find(sites, cabinet["site"])
    members = [d for d in devices if d["cabinet"] == cabinet_id]
    if device_id is None:
        drawing = templates.get_template("rail.html").render(c=cabinet, devices=members)
        return dict(site=site, cabinet=cabinet, devices=members, drawing=drawing)
    front = templates.get_template("front.html").module
    model = device["name"]
    return dict(
        site=site,
        cabinet=cabinet,
        device=device,
        group=models[model]["group"],
        source=models[model]["source"],
        label=front.label(model),
        summary=front.summary(model),
        ip=front.addr(device_id),
        power=power.get(model),
        slots=slots(model),
        readings=telemetry(device) if model in power else [],
        drawing=front.body(
            model, device_id, device["fault"], device["signals"]
        ),
    )


def get_models():
    front = templates.get_template("front.html").module
    return [
        dict(name=name, group=info["group"], drawing=front.preview(name))
        for name, info in models.items()
    ]

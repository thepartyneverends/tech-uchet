"""Проверки на собственной временной схеме PostgreSQL."""

import os
import unittest
from unittest.mock import patch
from uuid import uuid4

from fastapi import HTTPException


class StandTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = patch.dict(os.environ, TECH_LOCAL="1")
        env.start()
        cls.addClassCleanup(env.stop)
        from app.core import database, equipment_processor

        cls.loader = equipment_processor
        schema = "test_" + uuid4().hex
        with database.connect() as connection:
            connection.execute(f"CREATE SCHEMA {schema}")

        def cleanup():
            with database.connect() as connection:
                connection.execute(f"DROP SCHEMA {schema} CASCADE")

        cls.addClassCleanup(cleanup)
        os.environ["PGOPTIONS"] = "-c search_path=" + schema
        with database.connect() as connection:
            if (
                connection.execute("SELECT current_schema() AS name").fetchone()["name"]
                != schema
            ):
                raise RuntimeError("Не удалось изолировать тестовую схему")
        database.initialize()
        database.initialize()

    def rejected(self, status, action, form, role):
        with self.assertRaises(HTTPException) as error:
            action(form, role)
        self.assertEqual(error.exception.status_code, status)

    def test_plan(self):
        plan = self.loader.get_plan()
        self.assertEqual((plan["sites"], plan["cabinets"], plan["devices"]), (4, 4, 16))
        card = self.loader.get_cabinet(device_id=2)
        self.assertEqual(card["device"]["inventory"], "АУ-101")
        self.assertEqual(len(card["slots"]), 8)
        self.assertEqual(len(card["device"]["signals"]), 2)

    def test_ip(self):
        from app.core import database
        from app.core.equipment import set_ip
        from app.models.equipment import DeviceAddress

        original = self.loader.get_cabinet(device_id=2)["ip"]
        self.assertEqual(original, "10.26.0.3")
        with self.assertRaises(ValueError):
            DeviceAddress(ip="10.26.1.1/16")
        address = DeviceAddress(ip="192.168.10.11")
        with self.assertRaises(HTTPException) as error:
            set_ip(2, address, "operator")
        self.assertEqual(error.exception.status_code, 403)
        set_ip(2, address, "master")
        try:
            database.initialize()
            card = self.loader.get_cabinet(device_id=2)
            self.assertEqual(card["ip"], str(address.ip))
            self.assertIn("IP 192.168.10.11<", card["drawing"])
            rail = self.loader.get_cabinet(cabinet_id=card["cabinet"]["id"])
            self.assertIn("IP 192.168.10.11<", rail["drawing"])
            with self.assertRaises(HTTPException) as error:
                set_ip(1, address, "admin")
            self.assertEqual(error.exception.status_code, 409)
        finally:
            set_ip(2, DeviceAddress(ip=original), "admin")

    def test_restart(self):
        from app.core import database

        with database.connect() as db:
            db.execute("UPDATE site SET name='Парк после правки' WHERE id=1")
        database.initialize()
        with database.connect() as db:
            name = db.execute("SELECT name FROM site WHERE id=1").fetchone()["name"]
            self.assertEqual(name, "Парк после правки")
            self.assertEqual(db.execute("SELECT count(*) AS n FROM channel").fetchone()["n"], 15)

    def test_channel(self):
        from app.core.channels import update_channel
        from app.models.equipment import SignalForm

        form = SignalForm(
            op="save",
            device=2,
            slot="AI 08",
            name="Проверка",
            val="2",
            unit="А",
            min_val="0", max_val="1", broken=True,
        )
        self.rejected(403, update_channel, form, "operator")
        self.rejected(
            400, update_channel, form.model_copy(update={"slot": "AI 09"}), "admin"
        )
        self.rejected(403, update_channel, form, "master")
        self.rejected(422, update_channel, form.model_copy(update={"min_val": "1"}), "admin")
        update_channel(form, "admin")
        card = self.loader.get_cabinet(device_id=2)
        channel = card["device"]["signals"][form.slot]
        self.assertEqual(channel["health"], "Обрыв датчика")
        from app.core.signals import get_values
        form.previous = str(channel["id"])
        self.assertEqual(get_values()[form.previous], "—")
        self.assertIn("#db3636", card["drawing"])
        form.broken = False
        for value in ("-1", "2", "0", "1"):
            form.val = value
            update_channel(form, "admin")
            card = self.loader.get_cabinet(device_id=2)
            signal = card["device"]["signals"][form.slot]
            warning = value in ("-1", "2")
            self.assertEqual(signal["health"], "Предупреждение" if warning else "Норма")
            self.assertEqual(get_values()[form.previous], float(value))
            if warning:
                self.assertIn("#df9b00", card["drawing"])
                self.assertIn("#df9b00", self.loader.get_cabinet(cabinet_id=1)["drawing"])
        self.assertEqual(get_values(), get_values())
        form.op = "remove"
        self.rejected(403, update_channel, form, "master")
        update_channel(form, "admin")
        self.assertNotIn(
            form.slot, self.loader.get_cabinet(device_id=2)["device"]["signals"]
        )

    def test_master_channels(self):
        from app.core.channels import update_channel
        from app.core.signals import get_values
        from app.core.data_loader import get_events
        from app.models.equipment import SignalForm

        def read():
            return self.loader.get_cabinet(device_id=2)["device"]["signals"]["AI 07"]

        form = SignalForm(op="save", device=2, slot="AI 07", name="Контроль",
                          unit="В", min_val="1", max_val="5")
        self.rejected(403, update_channel, form, "operator")
        for params in ({"val": "0"}, {"broken": False}, {"broken": True}):
            self.rejected(403, update_channel, form.model_copy(update=params), "master")
        update_channel(form, "master")
        channel = read()
        form.previous = str(channel["id"])
        self.assertIsNone(channel["val"])
        self.assertEqual(channel["health"], "Нет показания")
        self.assertEqual(get_values()[form.previous], "—")
        update_channel(form.model_copy(update={"val": "3", "broken": True}), "admin")
        form.name, form.unit, form.max_val = "Давление", "бар", "4"
        update_channel(form, "master")
        channel = read()
        self.assertEqual((channel["name"], channel["unit"], channel["max_val"]),
                         ("Давление", "бар", 4))
        self.assertEqual((channel["val"], channel["broken"]), (3, True))
        self.rejected(403, update_channel, form.model_copy(update={"broken": False}), "master")
        self.rejected(403, update_channel, form.model_copy(update={"val": "2"}), "master")
        form.op = "remove"
        self.rejected(403, update_channel, form, "operator")
        update_channel(form, "master")
        self.assertNotIn(form.slot, self.loader.get_cabinet(device_id=2)["device"]["signals"])
        self.assertEqual(get_events()[0]["actor"], "Мастер")

    def test_new_device(self):
        from app.core.equipment import edit_equipment
        from app.core.channels import update_channel
        from app.core.signals import get_values
        from app.models.equipment import EditForm, SignalForm

        form = EditForm(
            op="add", table="device", name="МВ210-101", inventory="test", cabinet=1
        )
        self.rejected(403, edit_equipment, form, "operator")
        edit_equipment(form, "master")
        cabinet = self.loader.get_cabinet(cabinet_id=1)
        form.id = next(x["id"] for x in cabinet["devices"] if x["inventory"] == "test")
        self.assertNotIn("Ethernet", cabinet["drawing"])
        self.assertNotIn("ETH", cabinet["drawing"])
        signal = SignalForm(op="save", device=form.id, slot="AI 01", name="Уровень",
                            unit="%", val="55", min_val="10", max_val="90")
        update_channel(signal, "admin")
        device = self.loader.get_cabinet(device_id=form.id)["device"]
        self.assertNotIn("eth_order", device)
        key = str(device["signals"]["AI 01"]["id"])
        self.assertEqual(get_values()[key], 55)
        from app.core.equipment import set_parameters
        from app.models.equipment import DeviceParameters
        set_parameters(form.id, DeviceParameters(voltage=17, temperature=37), "admin")
        self.assertEqual(get_values()[key], "—")
        form.op = "delete"
        edit_equipment(form, "admin")

    def test_fixed_plan(self):
        from app.core.equipment import edit_equipment
        from app.models.equipment import EditForm

        for role in ("operator", "master", "admin"):
            form = EditForm(table="site", op="add", name="Новый объект")
            self.rejected(403, edit_equipment, form, role)

    def test_parameters(self):
        from app.core.equipment import set_parameters
        from app.models.equipment import DeviceParameters
        from app.core.signals import get_values, voltage_limits

        self.assertEqual(voltage_limits("БП100К-12"), (10.8, 13.2))
        def save(params, role):
            set_parameters(13, params, role)

        params = DeviceParameters(voltage=24, temperature=82, load_current=2)
        for role in ("master", "operator"):
            self.rejected(403, save, params, role)
        for voltage, temperature, expected in (
            (24, 82, "Перегрев"), (24, 80, "Норма"),
            (24, 29.9, "Низкая температура"), (24, 30, "Норма"),
            (17, 82, "Сбой питания"), (17, 37, "Сбой питания"),
            (26.41, 37, "Сбой питания"), (26.4, 37, "Норма"),
            (21.6, 79.9, "Норма"), (24, 38, "Норма"),
        ):
            params.voltage, params.temperature = voltage, temperature
            save(params, "admin")
            card = self.loader.get_cabinet(device_id=13)
            self.assertEqual(card["device"]["fault"], expected)
            registry = next(x for x in self.loader.get_registry() if x["id"] == 13)
            self.assertEqual(registry["fault"], expected)
        self.assertEqual(get_values()["ps13-3"], "48.00 Вт")

    def test_supply_model(self):
        from app.core.equipment import edit_equipment
        from app.models.equipment import EditForm

        form = EditForm(table="device", op="rename", id=13, name="БП100К-12")
        self.rejected(403, edit_equipment, form, "master")
        edit_equipment(form, "admin")
        card = self.loader.get_cabinet(device_id=13)
        self.assertEqual(card["device"]["inventory"], "БП-001")
        self.assertEqual(card["device"]["voltage"], 12)
        self.assertEqual(card["device"]["limits"]["low"], 10.8)
        self.assertIn("100 Вт", card["drawing"])
        form.name = "БП120К-24"
        edit_equipment(form, "admin")

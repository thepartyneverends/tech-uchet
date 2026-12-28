"""Данные форм оборудования."""

from ipaddress import IPv4Address
from typing import Literal

from pydantic import BaseModel, Field


class EditForm(BaseModel):
    table: str
    op: Literal["add", "delete", "rename"]
    id: int = 0
    name: str = ""
    site: int | None = None
    cabinet: int | None = None
    inventory: str = ""


class DeviceAddress(BaseModel):
    ip: IPv4Address


class DeviceParameters(BaseModel):
    voltage: float = Field(ge=0, le=1000, allow_inf_nan=False)
    temperature: float = Field(ge=-273.15, le=1000, allow_inf_nan=False)
    load_current: float | None = Field(default=None, ge=0, le=1000, allow_inf_nan=False)


class SignalForm(BaseModel):
    device: int
    slot: str
    op: Literal["save", "remove"]
    previous: str = ""
    name: str = ""
    unit: str = ""
    val: str = ""
    min_val: str = ""
    max_val: str = ""
    broken: bool = False

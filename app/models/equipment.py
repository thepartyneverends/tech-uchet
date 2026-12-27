"""Данные форм оборудования."""

from typing import Literal

from pydantic import BaseModel


class EditForm(BaseModel):
    table: str
    op: Literal["add", "delete", "rename", "fault"]
    id: int = 0
    name: str = ""
    site: int | None = None
    cabinet: int | None = None
    inventory: str = ""
    fault: str = ""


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


class EthernetForm(BaseModel):
    cabinet: int
    id: int
    op: Literal["connect", "disconnect"]
    after: int | None = None

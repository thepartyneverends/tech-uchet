import os
import secrets
from pathlib import Path

# Базовые пути
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_FILE = DATA_DIR / "models.json"
SCHEMA_FILE = DATA_DIR / "schema.sql"

# Настройки API
API_TITLE = "Учёт оборудования АСУ ТП"
API_DESCRIPTION = "План предприятия, электрощиты и диагностика каналов"
API_VERSION = "2.0"
API_V1_PREFIX = "/api/v1"

# Настройки сервера
HOST = "127.0.0.1"
PORT = int(os.getenv("PORT", "5097"))
RELOAD = False
LOCAL = os.getenv("TECH_LOCAL") == "1"

# Роли и состояния оборудования
ROLES = {"admin": "Администратор", "master": "Мастер", "operator": "Оператор"}
FAULTS = ["Норма", "Перегрев", "Сбой питания", "Нет связи", "Ошибка канала"]


# Учебные настройки включаются только при локальном запуске.
def setting(name, default, minimum):
    if LOCAL:
        return os.getenv(name, default)
    value = os.getenv(name, "")
    if len(value.strip()) < minimum:
        raise RuntimeError(f"Задайте {name}, минимум {minimum} символов")
    return value


SESSION_SECRET = setting("SESSION_SECRET", secrets.token_urlsafe(32), 32)
PASSWORDS = {key: setting(key.upper() + "_PASSWORD", "demo26", 16) for key in ROLES}
if not LOCAL and len(set(PASSWORDS.values())) != len(ROLES):
    raise RuntimeError("Укажите разные пароли для трёх ролей")

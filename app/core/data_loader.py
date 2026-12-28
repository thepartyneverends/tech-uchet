"""Чтение данных об оборудовании и журнале из PostgreSQL."""
from app.core.database import connect
from app.core.signals import prepare


class DataLoader:
    def load(self):
        with connect() as db:
            db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
            rows = [
                db.execute(f"SELECT {columns} FROM {table} ORDER BY id").fetchall()
                for table, columns in (
                    ("site", "*"), ("cabinet", "*"),
                    ("device", "id, cabinet, name, inventory, host(ip) AS ip, voltage, temperature, load_current"),
                    ("channel", "*"),
                )
            ]
        prepare(rows)
        return rows[:3]

    def load_events(self, limit: int, offset: int):
        with connect() as db:
            return db.execute(
                "SELECT * FROM event ORDER BY id DESC LIMIT %s OFFSET %s",
                (limit, offset)
            ).fetchall()


data_loader = DataLoader()


def get_equipment():
    # Изменения, сделанные мастером, должны быть видны при следующем запросе.
    return data_loader.load()


def get_events(limit=100, offset=0):
    return data_loader.load_events(limit, offset)

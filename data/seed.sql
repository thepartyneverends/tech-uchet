-- Первичное заполнение. При повторном запуске сохраняем изменения пользователя.
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM versioning WHERE tag <> 'channel-limits-v1') OR EXISTS (SELECT 1 FROM site) THEN
        RETURN;
    END IF;

    INSERT INTO site (name) VALUES
        ('Резервуарный парк'), ('Насосная'), ('Водяной цикл'), ('Котельная');

    INSERT INTO cabinet (site, name)
    SELECT id, 'ШУ-0' || row_number() OVER (ORDER BY id)
    FROM site ORDER BY id;

    INSERT INTO device (cabinet, name, inventory, eth_order, fault)
    SELECT c.id, d.model, 'АУ-' || (100 + 4 * (c.num - 1) + d.offset_id), d.position,
           CASE WHEN c.num = 4 AND d.position = 2 THEN 'Перегрев' ELSE 'Норма' END
    FROM (SELECT id, row_number() OVER (ORDER BY id) AS num FROM cabinet) c
    CROSS JOIN (VALUES
        ('ПЛК210', 0, 1),
        ('МВ210-101', 1, 2),
        ('МУ210-402', 3, 3)
    ) AS d(model, offset_id, position)
    ORDER BY c.id, d.position;

    INSERT INTO device (cabinet, name, inventory, eth_order)
    SELECT id, 'БП120К-24', 'БП-' || lpad(id::text, 3, '0'), 4
    FROM cabinet ORDER BY id;

    INSERT INTO channel (device, name, unit, val, slot, min_val, max_val)
    SELECT d.id, s.name, s.unit, s.val, s.slot, s.min_val, s.max_val
    FROM (VALUES
        ('АУ-100', 'Цикл ПЛК', 'мс', 10, NULL, 1, 50),
        ('АУ-101', 'Уровень Р-01', '%', 72, 'AI 01', 10, 90),
        ('АУ-101', 'Температура', '°C', 43, 'AI 02', 20, 65),
        ('АУ-103', 'Команда пуска', 'бит', 1, 'DO 01', 0, 1),
        ('АУ-104', 'Цикл ПЛК', 'мс', 10, NULL, 1, 50),
        ('АУ-105', 'Давление на выходе', 'бар', 4.3, 'AI 01', 2, 6),
        ('АУ-105', 'Расход', 'м³/ч', 85, 'AI 02', 40, 120),
        ('АУ-107', 'Команда пуска', 'бит', 1, 'DO 01', 0, 1),
        ('АУ-108', 'Цикл ПЛК', 'мс', 10, NULL, 1, 50),
        ('АУ-109', 'Подающий насос Н-1', 'А', 16, 'AI 01', 5, 20),
        ('АУ-109', 'Подающий насос Н-2', 'А', 15, 'AI 02', 5, 20),
        ('АУ-109', 'Градирня 1', '°C', 24, 'AI 03', 15, 35),
        ('АУ-109', 'Градирня 2', '°C', 25, 'AI 04', 15, 35),
        ('АУ-111', 'Команда пуска', 'бит', 1, 'DO 01', 0, 1),
        ('АУ-112', 'Цикл ПЛК', 'мс', 10, NULL, 1, 50),
        ('АУ-113', 'Давление пара', 'бар', 8, 'AI 01', 5, 10),
        ('АУ-113', 'Температура пара', '°C', 175, 'AI 02', 150, 195),
        ('АУ-113', 'Расход пара', 'т/ч', 6, 'AI 03', 2, 10),
        ('АУ-115', 'Команда пуска', 'бит', 1, 'DO 01', 0, 1)
    ) AS s(inventory, name, unit, val, slot, min_val, max_val)
    JOIN device d ON d.inventory = s.inventory
    ORDER BY d.id, s.slot;

    INSERT INTO versioning (tag) VALUES ('fixed-io-v1'), ('manual-lan-v1'), ('demo-v1');
END $$;

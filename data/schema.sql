CREATE TABLE IF NOT EXISTS site (
    id serial PRIMARY KEY,
    name text UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS cabinet (
    id serial PRIMARY KEY,
    site integer NOT NULL REFERENCES site,
    name text NOT NULL,
    UNIQUE (site, name)
);

CREATE TABLE IF NOT EXISTS device (
    id serial PRIMARY KEY,
    cabinet integer NOT NULL REFERENCES cabinet,
    name text NOT NULL,
    inventory text UNIQUE NOT NULL,
    fault text NOT NULL DEFAULT 'Норма',
    eth_order integer CHECK (eth_order > 0),
    UNIQUE (cabinet, eth_order) DEFERRABLE INITIALLY DEFERRED
);

CREATE TABLE IF NOT EXISTS channel (
    id serial PRIMARY KEY,
    device integer NOT NULL REFERENCES device ON DELETE CASCADE,
    name text NOT NULL,
    unit text NOT NULL,
    val double precision NOT NULL,
    slot text,
    health text NOT NULL DEFAULT 'Норма',
    UNIQUE (device, name),
    UNIQUE (device, slot)
);

CREATE TABLE IF NOT EXISTS event (
    id serial PRIMARY KEY,
    stamp timestamp DEFAULT localtimestamp,
    actor text NOT NULL,
    detail text NOT NULL
);

CREATE TABLE IF NOT EXISTS versioning (
    tag text PRIMARY KEY
);

-- При первом обновлении сохраняем показания уже настроенных каналов.
ALTER TABLE channel ADD COLUMN IF NOT EXISTS min_val double precision;
ALTER TABLE channel ADD COLUMN IF NOT EXISTS max_val double precision;
ALTER TABLE channel ADD COLUMN IF NOT EXISTS broken boolean NOT NULL DEFAULT false;

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM versioning WHERE tag = 'channel-limits-v1') THEN
        RETURN;
    END IF;
    UPDATE channel SET
        min_val = CASE WHEN unit = 'бит' THEN 0 ELSE least(0, val) END,
        max_val = CASE WHEN unit = 'бит' THEN 1 ELSE greatest(100, val) END,
        broken = (health = 'Ошибка');
    UPDATE channel SET min_val = r.low, max_val = r.high
    FROM (VALUES
        ('Цикл ПЛК', 1, 50),
        ('Уровень Р-01', 10, 90),
        ('Температура', 20, 65),
        ('Команда пуска', 0, 1),
        ('Давление на выходе', 2, 6),
        ('Расход', 40, 120),
        ('Подающий насос Н-1', 5, 20),
        ('Подающий насос Н-2', 5, 20),
        ('Градирня 1', 15, 35),
        ('Градирня 2', 15, 35),
        ('Давление пара', 5, 10),
        ('Температура пара', 150, 195),
        ('Расход пара', 2, 10)
    ) AS r(label, low, high)
    WHERE channel.name = r.label;
    ALTER TABLE channel ALTER COLUMN min_val SET NOT NULL,
                         ALTER COLUMN max_val SET NOT NULL,
                         ADD CONSTRAINT channel_limits CHECK (min_val < max_val);
    INSERT INTO versioning VALUES ('channel-limits-v1');
END $$;

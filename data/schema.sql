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
    voltage numeric,
    temperature numeric NOT NULL DEFAULT 37,
    load_current numeric NOT NULL DEFAULT 1.42
);

-- При обновлении переносим старые учебные состояния в численные параметры.
-- У нового прибора без заданного напряжения используется номинал модели.
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_attribute WHERE attrelid = 'device'::regclass
        AND attname = 'voltage' AND NOT attisdropped
    ) THEN
        ALTER TABLE device ADD COLUMN voltage numeric,
                            ADD COLUMN temperature numeric NOT NULL DEFAULT 37,
                            ADD COLUMN load_current numeric NOT NULL DEFAULT 1.42;
        UPDATE device SET
            temperature = CASE WHEN fault = 'Перегрев' THEN 82
                               WHEN name IN ('БП120К-24', 'БП100К-12') THEN 38 ELSE 37 END,
            voltage = CASE WHEN fault = 'Сбой питания' THEN
                CASE WHEN name = 'БП100К-12' THEN 8.64
                     WHEN name = 'БП120К-24' THEN 17.28 ELSE 17 END
            END;
    END IF;
END $$;

CREATE TABLE IF NOT EXISTS channel (
    id serial PRIMARY KEY,
    device integer NOT NULL REFERENCES device ON DELETE CASCADE,
    name text NOT NULL,
    unit text NOT NULL,
    val double precision,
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

-- Новый датчик мастера не имеет показания до первого ввода администратором.
ALTER TABLE channel ALTER COLUMN val DROP NOT NULL;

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

-- Сохраняем прежнюю нумерацию и пропускаем адреса, занятые вручную.
ALTER TABLE device ADD COLUMN IF NOT EXISTS ip inet
    CHECK (family(ip) = 4 AND masklen(ip) = 32);
CREATE UNIQUE INDEX IF NOT EXISTS device_ip_unique ON device (ip);

CREATE OR REPLACE FUNCTION assign_device_ip() RETURNS trigger AS $$
DECLARE
    n integer;
BEGIN
    FOR i IN 0..65023 LOOP
        n := (NEW.id % 65024 + i) % 65024;
        NEW.ip := format('10.26.%s.%s', n / 254, n % 254 + 1)::inet;
        IF NOT EXISTS (SELECT 1 FROM device WHERE ip = NEW.ip) THEN
            RETURN NEW;
        END IF;
    END LOOP;
    RAISE EXCEPTION 'Нет свободных IP-адресов';
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS device_auto_ip ON device;
CREATE TRIGGER device_auto_ip BEFORE INSERT OR UPDATE OF ip ON device
    FOR EACH ROW WHEN (NEW.ip IS NULL) EXECUTE FUNCTION assign_device_ip();

-- При первом запуске после обновления заполняем старые записи.
UPDATE device SET ip = NULL WHERE ip IS NULL;
ALTER TABLE device ALTER COLUMN ip SET NOT NULL;

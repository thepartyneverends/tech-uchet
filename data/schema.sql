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

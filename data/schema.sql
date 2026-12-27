CREATE TABLE IF NOT EXISTS site(id serial PRIMARY KEY, name text UNIQUE NOT NULL);
CREATE TABLE IF NOT EXISTS cabinet(id serial PRIMARY KEY, site integer NOT NULL REFERENCES site, name text NOT NULL, UNIQUE(site,name));
CREATE TABLE IF NOT EXISTS device(id serial PRIMARY KEY, cabinet integer NOT NULL REFERENCES cabinet, name text NOT NULL, inventory text UNIQUE NOT NULL, fault text NOT NULL DEFAULT 'Норма');
CREATE TABLE IF NOT EXISTS channel(id serial PRIMARY KEY, device integer NOT NULL REFERENCES device ON DELETE CASCADE, name text NOT NULL, unit text NOT NULL, val double precision NOT NULL, UNIQUE(device,name));
CREATE TABLE IF NOT EXISTS event(id serial PRIMARY KEY, stamp timestamp DEFAULT localtimestamp, actor text NOT NULL, detail text NOT NULL);

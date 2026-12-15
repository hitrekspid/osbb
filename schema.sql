CREATE TABLE buildings(id INTEGER PRIMARY KEY, address TEXT NOT NULL, name TEXT);
CREATE TABLE apartments(
  id INTEGER PRIMARY KEY, building_id INTEGER NOT NULL REFERENCES buildings(id),
  number TEXT NOT NULL UNIQUE, area REAL NOT NULL CHECK(area>0),
  account_no TEXT NOT NULL UNIQUE, owner TEXT NOT NULL);
CREATE TABLE users(
  id INTEGER PRIMARY KEY, login TEXT NOT NULL UNIQUE, pass_hash TEXT NOT NULL,
  role TEXT NOT NULL CHECK(role IN ('admin','staff','head','resident')),
  apartment_id INTEGER REFERENCES apartments(id), active INTEGER NOT NULL DEFAULT 1);
CREATE TABLE residents(
  id INTEGER PRIMARY KEY, apartment_id INTEGER NOT NULL REFERENCES apartments(id) ON DELETE CASCADE,
  full_name TEXT NOT NULL, phone TEXT);
CREATE TABLE meters(
  id INTEGER PRIMARY KEY, apartment_id INTEGER NOT NULL REFERENCES apartments(id),
  service TEXT NOT NULL, serial TEXT NOT NULL UNIQUE, active INTEGER NOT NULL DEFAULT 1);
CREATE TABLE readings(
  id INTEGER PRIMARY KEY, meter_id INTEGER NOT NULL REFERENCES meters(id),
  period TEXT NOT NULL, value REAL NOT NULL CHECK(value>=0), source TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'pending', UNIQUE(meter_id, period));
CREATE TABLE tariffs(
  id INTEGER PRIMARY KEY, service TEXT NOT NULL, rate REAL NOT NULL CHECK(rate>=0),
  valid_from TEXT NOT NULL);
CREATE TABLE charges(
  id INTEGER PRIMARY KEY, apartment_id INTEGER NOT NULL REFERENCES apartments(id),
  period TEXT NOT NULL, service TEXT NOT NULL, volume REAL NOT NULL, rate REAL NOT NULL,
  amount REAL NOT NULL, recalculated INTEGER NOT NULL DEFAULT 0);
CREATE TABLE payments(
  id INTEGER PRIMARY KEY, apartment_id INTEGER NOT NULL REFERENCES apartments(id),
  amount REAL NOT NULL CHECK(amount>0), paid_at TEXT NOT NULL, method TEXT NOT NULL);
CREATE TABLE audit_log(
  id INTEGER PRIMARY KEY, user_id INTEGER REFERENCES users(id), action TEXT NOT NULL,
  details TEXT, ts TEXT NOT NULL);
CREATE INDEX ix_charges_apt_period ON charges(apartment_id, period);
CREATE INDEX ix_payments_apt ON payments(apartment_id);
CREATE INDEX ix_readings_meter ON readings(meter_id, period);
CREATE VIEW v_balance AS
 SELECT a.id apartment_id, a.number,
   COALESCE((SELECT SUM(amount) FROM payments p WHERE p.apartment_id=a.id),0) -
   COALESCE((SELECT SUM(amount) FROM charges c WHERE c.apartment_id=a.id),0) AS balance
 FROM apartments a;

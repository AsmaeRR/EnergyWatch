-- Exécution : cqlsh -f schema.cql
-- (si l'ancien keyspace existe : DROP KEYSPACE energy;  puis relancer ce fichier)
CREATE KEYSPACE IF NOT EXISTS energy
  WITH replication = {'class': 'SimpleStrategy', 'replication_factor': 1};
USE energy;

-- ===== Référentiels =====
CREATE TABLE IF NOT EXISTS buildings (
  building_id text PRIMARY KEY, name text, city text, surface_m2 int);

CREATE TABLE IF NOT EXISTS meters (
  meter_id text PRIMARY KEY, building_id text, location text);

-- ===== Séries temporelles : une partition = un compteur + un jour =====
CREATE TABLE IF NOT EXISTS readings_by_meter_day (
  meter_id text, day date, ts timestamp, kwh double, voltage double,
  PRIMARY KEY ((meter_id, day), ts)
) WITH CLUSTERING ORDER BY (ts DESC)
  AND compaction = {'class': 'TimeWindowCompactionStrategy',
                    'compaction_window_unit': 'DAYS', 'compaction_window_size': 1};

-- ===== Résultats d'analyse =====
CREATE TABLE IF NOT EXISTS daily_by_meter (
  meter_id text, day date, kwh double, n_readings int,
  PRIMARY KEY ((meter_id), day)) WITH CLUSTERING ORDER BY (day DESC);

CREATE TABLE IF NOT EXISTS daily_by_building (
  building_id text, day date, meter_id text, kwh double,
  PRIMARY KEY ((building_id), day, meter_id))
  WITH CLUSTERING ORDER BY (day DESC, meter_id ASC);

CREATE TABLE IF NOT EXISTS anomalies_by_building (
  building_id text, day date, meter_id text, kind text, score double,
  n_points int, status text, detected_at timestamp,
  PRIMARY KEY ((building_id), day, meter_id))
  WITH CLUSTERING ORDER BY (day DESC, meter_id ASC);

-- ===== Application : utilisateurs, rôles, affectations =====
CREATE TABLE IF NOT EXISTS users (
  username text PRIMARY KEY, full_name text, email text,
  user_role text,            -- ADMIN | ANALYST | MANAGER
  pw text,                   -- sel$hash PBKDF2
  active boolean, created_at timestamp);

CREATE TABLE IF NOT EXISTS manager_buildings (
  username text, building_id text,
  PRIMARY KEY ((username), building_id));

CREATE TABLE IF NOT EXISTS notifications_by_user (
  username text, nid timeuuid, title text, message text, level text, is_read boolean,
  PRIMARY KEY ((username), nid)) WITH CLUSTERING ORDER BY (nid DESC);

CREATE TABLE IF NOT EXISTS recommendations_by_building (
  building_id text, rid timeuuid, title text, body text, priority text,
  status text, author text,
  PRIMARY KEY ((building_id), rid)) WITH CLUSTERING ORDER BY (rid DESC);

CREATE TABLE IF NOT EXISTS anomaly_events (
  building_id text, day date, meter_id text, eid timeuuid,
  author text, kind text, message text,
  PRIMARY KEY ((building_id), day, meter_id, eid))
  WITH CLUSTERING ORDER BY (day DESC, meter_id ASC, eid DESC);

CREATE TABLE IF NOT EXISTS settings (key text PRIMARY KEY, value text);

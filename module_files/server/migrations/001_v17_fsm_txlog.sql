-- Warband Co-op Campaign v17 SQLite Migration
-- Fresh database reference schema. The production upgrader is migrate() in
-- lua/coop/battle_ipc.lua. It checks PRAGMA table_info inside a write
-- transaction and adds only missing columns on legacy databases.

PRAGMA journal_mode = WAL;
PRAGMA synchronous = FULL;
PRAGMA temp_store = MEMORY;
PRAGMA busy_timeout = 1000;

CREATE TABLE IF NOT EXISTS slots (
  slot INTEGER PRIMARY KEY,
  busy INTEGER NOT NULL DEFAULT 0,
  battle_id INTEGER NOT NULL DEFAULT 0,
  heartbeat INTEGER NOT NULL DEFAULT 0,
  state INTEGER NOT NULL DEFAULT 0,
  generation INTEGER NOT NULL DEFAULT 0,
  world_id INTEGER NOT NULL DEFAULT 0,
  worker INTEGER NOT NULL DEFAULT 0,
  idle INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS tx_log (
  uid INTEGER NOT NULL,
  req_id INTEGER NOT NULL,
  kind INTEGER NOT NULL DEFAULT 0,
  status INTEGER NOT NULL DEFAULT 1,
  ts INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (uid, req_id)
);

CREATE INDEX IF NOT EXISTS idx_tx_log_ts ON tx_log(ts);

CREATE TABLE IF NOT EXISTS scene_presence (
  slot INTEGER NOT NULL, uid INTEGER NOT NULL,
  battle_id INTEGER NOT NULL, generation INTEGER NOT NULL,
  worker INTEGER NOT NULL, seen INTEGER NOT NULL,
  PRIMARY KEY (slot, uid)
);

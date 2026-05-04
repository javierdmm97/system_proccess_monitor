import logging

import aiosqlite

logger = logging.getLogger(__name__)

_SCHEMA = """
-- migration: 001_initial_schema

CREATE TABLE IF NOT EXISTS cpu_snapshots (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    ts              INTEGER NOT NULL,
    cpu_user_pct    REAL    NOT NULL DEFAULT 0,
    cpu_system_pct  REAL    NOT NULL DEFAULT 0,
    cpu_iowait_pct  REAL    NOT NULL DEFAULT 0,
    cpu_softirq_pct REAL    NOT NULL DEFAULT 0,
    cpu_total_pct   REAL    NOT NULL DEFAULT 0,
    irqs_per_sec    REAL    NOT NULL DEFAULT 0,
    ctx_switches_s  REAL    NOT NULL DEFAULT 0,
    load_avg_1m     REAL    NOT NULL DEFAULT 0,
    ram_total_bytes INTEGER NOT NULL DEFAULT 0,
    ram_used_bytes  INTEGER NOT NULL DEFAULT 0,
    processes_run   INTEGER NOT NULL DEFAULT 0,
    processes_disk  INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_snapshots_ts ON cpu_snapshots(ts);

CREATE TABLE IF NOT EXISTS cpu_cores (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    ts          INTEGER NOT NULL,
    core_id     INTEGER NOT NULL,
    usage_pct   REAL    NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_cores_ts ON cpu_cores(ts);

CREATE TABLE IF NOT EXISTS process_samples (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    ts          INTEGER NOT NULL,
    pid         INTEGER NOT NULL,
    name        TEXT    NOT NULL,
    cpu_pct     REAL    NOT NULL DEFAULT 0,
    ram_bytes   INTEGER NOT NULL DEFAULT 0,
    threads     INTEGER NOT NULL DEFAULT 0,
    status      TEXT    NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_proc_ts   ON process_samples(ts);
CREATE INDEX IF NOT EXISTS idx_proc_name ON process_samples(name, ts);

CREATE TABLE IF NOT EXISTS interrupt_sources (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    ts          INTEGER NOT NULL,
    source_name TEXT    NOT NULL,
    count       INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_irq_ts ON interrupt_sources(ts);

CREATE TABLE IF NOT EXISTS cpu_peaks (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    ts          INTEGER NOT NULL,
    cpu_pct     REAL    NOT NULL,
    pid         INTEGER,
    proc_name   TEXT,
    duration_s  REAL    NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_peaks_cpu_pct ON cpu_peaks(cpu_pct DESC);

CREATE TABLE IF NOT EXISTS windows_events (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    ts          INTEGER NOT NULL,
    source      TEXT    NOT NULL DEFAULT '',
    event_id    INTEGER NOT NULL DEFAULT 0,
    level       TEXT    NOT NULL DEFAULT 'Information',
    message     TEXT    NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_events_ts ON windows_events(ts);
"""


_SCHEMA_PHASE2 = """
-- migration: 002_ai_alerting

CREATE TABLE IF NOT EXISTS chat_conversations (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at  INTEGER NOT NULL,
    title       TEXT    NOT NULL DEFAULT 'New Chat',
    provider    TEXT    NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS chat_messages (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id INTEGER NOT NULL
        REFERENCES chat_conversations(id) ON DELETE CASCADE,
    ts              INTEGER NOT NULL,
    role            TEXT    NOT NULL,
    content         TEXT    NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_chat_msgs_conv ON chat_messages(conversation_id, ts);

CREATE TABLE IF NOT EXISTS alert_rules (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL,
    metric      TEXT    NOT NULL,
    threshold   REAL    NOT NULL,
    operator    TEXT    NOT NULL DEFAULT 'gt',
    webhook_url TEXT    NOT NULL DEFAULT '',
    cooldown_s  INTEGER NOT NULL DEFAULT 300,
    enabled     INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS alerts (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    rule_id      INTEGER NOT NULL REFERENCES alert_rules(id) ON DELETE CASCADE,
    ts           INTEGER NOT NULL,
    metric_value REAL    NOT NULL,
    message      TEXT    NOT NULL DEFAULT '',
    notified     INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_alerts_ts   ON alerts(ts);
CREATE INDEX IF NOT EXISTS idx_alerts_rule ON alerts(rule_id, ts);
"""


async def run_migrations(db: aiosqlite.Connection) -> None:
    logger.info("Running DB migrations")
    await db.executescript(_SCHEMA)
    await db.executescript(_SCHEMA_PHASE2)
    await db.commit()
    logger.info("DB migrations complete")

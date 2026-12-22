CREATE TABLE laiyingde_state (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    owner_hash TEXT,
    key_hash TEXT,
    snapshot_id TEXT,
    exported_at INTEGER,
    received_at INTEGER,
    workouts INTEGER NOT NULL DEFAULT 0
);
--> statement-breakpoint
INSERT INTO laiyingde_state (id) VALUES (1);
--> statement-breakpoint
CREATE TABLE laiyingde_chunks (
    snapshot_id TEXT NOT NULL,
    part INTEGER NOT NULL,
    gzip_bytes BLOB NOT NULL,
    PRIMARY KEY (snapshot_id, part)
) WITHOUT ROWID;

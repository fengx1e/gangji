CREATE TABLE laiyingde_changes (
    seq INTEGER PRIMARY KEY AUTOINCREMENT,
    id TEXT NOT NULL UNIQUE,
    created_at INTEGER NOT NULL,
    op TEXT NOT NULL,
    summary TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'applied', 'failed', 'undone')),
    message TEXT,
    settled_at INTEGER
);
--> statement-breakpoint
CREATE INDEX laiyingde_changes_status ON laiyingde_changes (status, seq);

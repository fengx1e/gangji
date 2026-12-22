-- The project was renamed from 杠迹 (gangji) to 来硬的 (laiyingde). 0000–0002 already ran on deployed databases
-- and stay as written, so they still create the old table names; this step moves the tables and their rows.
ALTER TABLE gangji_state RENAME TO laiyingde_state;
--> statement-breakpoint
ALTER TABLE gangji_chunks RENAME TO laiyingde_chunks;
--> statement-breakpoint
DROP INDEX gangji_changes_status;
--> statement-breakpoint
ALTER TABLE gangji_changes RENAME TO laiyingde_changes;
--> statement-breakpoint
CREATE INDEX laiyingde_changes_status ON laiyingde_changes (status, seq);

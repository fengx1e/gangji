-- Only unclaimed changes can be cancelled. Older pending rows may already be on the phone.
ALTER TABLE gangji_changes ADD COLUMN claimed INTEGER NOT NULL DEFAULT 0;
--> statement-breakpoint
UPDATE gangji_changes SET claimed = 1 WHERE status = 'pending';

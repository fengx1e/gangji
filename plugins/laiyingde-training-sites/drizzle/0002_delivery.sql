-- Protect existing rows and writes from older Workers. New Workers explicitly insert claimed=0.
ALTER TABLE laiyingde_changes ADD COLUMN claimed INTEGER NOT NULL DEFAULT 1;

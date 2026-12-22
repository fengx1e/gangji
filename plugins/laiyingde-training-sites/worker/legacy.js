// Names from before the project was renamed from 杠迹 (gangji) to 来硬的 (laiyingde), in this Worker.
// This is the only Worker file that still spells them, and it only accepts them: phones that have not updated
// still upload to the old paths with the old header and backup format. The old table names live on only in
// drizzle/0000–0002, which deployed databases already ran; 0003_rename.sql moves those tables.
export const legacy = {
  syncPrefix: '/gangji/v1/',
  exportHeader: 'X-Gangji-Exported-At',
  backupFormat: 'gangji-backup',
};

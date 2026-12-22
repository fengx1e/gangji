// Names from before the project was renamed from 杠迹 (gangji) to 来硬的 (laiyingde), in this plugin.
// This is the only plugin file that still spells them, and it only reads them: backups exported by older phone
// versions, and the environment variables and settings file set up before the rename keep working.
module.exports = {
  backupFormat: 'gangji-backup',
  env: { backup: 'GANGJI_BACKUP', token: 'GANGJI_LOCAL_TOKEN', webhook: 'GANGJI_WEBHOOK' },
  configFile: '.gangji-training.json',
};

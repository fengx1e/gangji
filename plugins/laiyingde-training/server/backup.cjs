const fs = require('node:fs/promises');
const os = require('node:os');
const path = require('node:path');

const MAX_BYTES = 64 * 1024 * 1024; // Backup.MAX_BYTES
const legacy = require('./legacy.cjs');
const FORMAT = 'laiyingde-backup';
const known = format => format === FORMAT || format === legacy.backupFormat;

class ToolError extends Error {
  constructor(code, message) {
    super(message);
    this.code = code;
  }
}

function object(value) {
  return value !== null && typeof value === 'object' && !Array.isArray(value);
}

function localPath(value) {
  if (typeof value !== 'string' || !path.isAbsolute(value) || /^[\\/]{2}/.test(value)) {
    throw new ToolError('INVALID_PATH', '请配置本机文件或文件夹的绝对路径。');
  }
  return value;
}

async function inspect(file) {
  try {
    return await fs.lstat(file);
  } catch (error) {
    if (error.code === 'ENOENT' || error.code === 'ENOTDIR') {
      throw new ToolError('BACKUP_NOT_FOUND', '找不到配置的来硬的备份文件或文件夹。');
    }
    throw new ToolError('BACKUP_UNREADABLE', '无法读取配置的来硬的备份，请检查文件权限。');
  }
}

async function readJson(file, stat, maxBytes = MAX_BYTES) {
  if (!stat.isFile() || stat.size > maxBytes) {
    throw new ToolError('INVALID_FILE', '请选择大小不超过 64 MiB 的普通 JSON 备份文件。');
  }
  let raw;
  try {
    raw = await fs.readFile(file, 'utf8');
  } catch (error) {
    if (error.code === 'ENOENT') {
      throw new ToolError('BACKUP_NOT_FOUND', '找不到配置的来硬的备份文件。');
    }
    throw new ToolError('BACKUP_UNREADABLE', '无法读取配置的来硬的备份，请检查文件权限。');
  }
  try {
    return JSON.parse(raw.replace(/^\uFEFF/, ''));
  } catch {
    throw new ToolError('INVALID_JSON', '备份 JSON 无法解析，请在来硬的中重新导出。');
  }
}

async function configuredPath(env, configFile) {
  const fromEnv = env.LAIYINGDE_BACKUP || env[legacy.env.backup];
  if (fromEnv) return localPath(fromEnv);
  // A settings file made before the rename, when the new one does not exist.
  const old = path.join(path.dirname(configFile), legacy.configFile);
  if (path.basename(configFile) !== legacy.configFile) {
    try { await fs.access(configFile); } catch { try { await fs.access(old); configFile = old; } catch { /* neither */ } }
  }
  try {
    const config = await readJson(configFile, await inspect(configFile), 64 * 1024);
    return localPath(config?.backupPath);
  } catch (error) {
    if (error.code === 'BACKUP_NOT_FOUND') {
      throw new ToolError('BACKUP_NOT_CONFIGURED', '请设置 LAIYINGDE_BACKUP 或在用户目录的 .laiyingde-training.json 中配置 backupPath。');
    }
    throw new ToolError('INVALID_CONFIG', '请检查用户目录的 .laiyingde-training.json，其中 backupPath 应为本机绝对路径。');
  }
}

const format = require('./format.cjs');
function validateWorkout(workout, version) {
  if (!object(workout) || typeof workout.session !== 'string' || !workout.session ||
      typeof workout.name !== 'string' || !Number.isSafeInteger(workout.startedAt) ||
      !Number.isSafeInteger(workout.endedAt) || workout.startedAt <= 0 ||
      workout.endedAt < workout.startedAt || workout.endedAt > 8.64e15 ||
      !Array.isArray(workout.moves) || (workout.kept !== undefined && !Array.isArray(workout.kept)) ||
      (workout.marks !== undefined && !object(workout.marks))) return false;

  return (workout.kept || []).concat(workout.moves).every(move =>
    format.validMove(move, version, workout.marks || {}));
}

function validateBackup(backup) {
  if (!known(backup?.format)) {
    throw new ToolError('INVALID_FORMAT', '文件格式不符，请使用来硬的「数据备份 → 导出备份」生成的 JSON。');
  }
  if (![1, 2].includes(backup.version)) {
    throw new ToolError('UNSUPPORTED_VERSION', '备份版本不受支持，插件支持版本 1 和 2。');
  }
  if (!Number.isSafeInteger(backup.exportedAt) || !Array.isArray(backup.history) ||
      !backup.history.every(w => validateWorkout(w, backup.version)) ||
      (backup.version === 2 && backup.templates !== undefined && (!Array.isArray(backup.templates) ||
        !backup.templates.every(plan => Array.isArray(plan?.moves) && plan.moves.every(m => format.validMove(m, 2, {}, true))))) || !object(backup.personal)) {
    throw new ToolError('INVALID_BACKUP', '备份缺少有效的导出时间、训练历史或个人数据，请重新导出。');
  }
  if (format.hasForeignIds(backup)) throw new ToolError('MIGRATION_REQUIRED', '请先在本地转换备份中的旧动作编号。');
  return backup;
}

async function newestBackup(directory) {
  let entries;
  try {
    entries = await fs.readdir(directory, { withFileTypes: true });
  } catch {
    throw new ToolError('BACKUP_UNREADABLE', '无法读取配置的备份文件夹。');
  }
  let newest;
  let modified = -Infinity;
  for (const entry of entries) {
    if (!entry.isFile() || !entry.name.toLowerCase().endsWith('.json')) continue;
    const file = path.join(directory, entry.name);
    let stat, backup;
    try {
      stat = await inspect(file);
      if (!stat.isFile() || stat.size > MAX_BYTES) continue;
      backup = await readJson(file, stat);
    } catch (error) {
      if (error.code === 'INVALID_JSON' || error.code === 'BACKUP_NOT_FOUND') continue;
      throw error;
    }
    if (!known(backup?.format) || !Number.isSafeInteger(backup.exportedAt)) continue;
    if (!newest || backup.exportedAt > newest.exportedAt ||
        (backup.exportedAt === newest.exportedAt && stat.mtimeMs > modified)) {
      newest = backup;
      modified = stat.mtimeMs;
    }
  }
  if (!newest) {
    throw new ToolError('BACKUP_NOT_FOUND', '文件夹中找不到来硬的导出的 JSON 备份。');
  }
  return newest;
}

async function loadBackup({ env = process.env, configFile = path.join(os.homedir(), '.laiyingde-training.json') } = {}) {
  const file = await configuredPath(env, configFile);
  const stat = await inspect(file);
  return validateBackup(stat.isDirectory() ? await newestBackup(file) : await readJson(file, stat));
}

module.exports = { loadBackup, ToolError, object };

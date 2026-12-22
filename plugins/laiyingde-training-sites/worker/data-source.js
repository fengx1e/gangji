class ToolError extends Error {
  constructor(code, message) {
    super(message);
    this.code = code;
  }
}

function object(value) {
  return value !== null && typeof value === 'object' && !Array.isArray(value);
}

async function loadBackup({ backup }) {
  return backup;
}

function importLaiYingDe(name) {
  switch (name) {
    case './format.cjs': return format;
    case './vendor/stats.js': return stats;
    case './vendor/catalog.json': return catalog;
    case './backup.cjs': return { loadBackup, ToolError, object };
    default: throw new Error('Unsupported LaiYingDe source module');
  }
}

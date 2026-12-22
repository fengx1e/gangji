const readline = require('node:readline');
const { name, version } = require('../plugin.json');
const { ToolError, object } = require('./backup.cjs');
const { tools, callTool } = require('./tools.cjs');

const supported = ['2025-11-25', '2025-06-18', '2025-03-26', '2024-11-05'];
let protocolVersion = supported[0];

function send(id, payload) {
  process.stdout.write(JSON.stringify({ jsonrpc: '2.0', id, ...payload }) + '\n');
}

function rpcError(id, code, message) {
  send(id, { error: { code, message } });
}

function toolResult(value, isError = false) {
  return {
    content: [{ type: 'text', text: JSON.stringify(value) }],
    ...(protocolVersion >= '2025-06-18' ? { structuredContent: value } : {}),
    ...(isError ? { isError } : {}),
  };
}

async function handle(line) {
  let request;
  try {
    request = JSON.parse(line);
  } catch {
    return rpcError(null, -32700, 'Parse error');
  }
  if (!object(request) || request.jsonrpc !== '2.0' || typeof request.method !== 'string') {
    return rpcError(null, -32600, 'Invalid request');
  }
  if (!Object.hasOwn(request, 'id')) return; // Client notifications have no response.
  const { id, method, params } = request;
  if (typeof id !== 'string' && !Number.isSafeInteger(id)) return rpcError(null, -32600, 'Invalid request');

  switch (method) {
    case 'initialize': {
      if (typeof params?.protocolVersion !== 'string') return rpcError(id, -32602, 'Invalid params');
      protocolVersion = supported.includes(params.protocolVersion) ? params.protocolVersion : supported[0];
      return send(id, { result: { protocolVersion, capabilities: { tools: {} }, serverInfo: { name, version } } });
    }
    case 'ping': return send(id, { result: {} });
    case 'tools/list': return send(id, { result: { tools } });
    case 'tools/call': {
      if (!tools.some(tool => tool.name === params?.name)) return rpcError(id, -32602, 'Unknown tool');
      let result;
      try {
        result = toolResult(await callTool(params.name, params.arguments === undefined ? {} : params.arguments));
      } catch (error) {
        const info = error instanceof ToolError
          ? { code: error.code, message: error.message }
          : { code: 'INTERNAL_ERROR', message: '无法处理来硬的备份。' };
        result = toolResult({ error: info }, true);
      }
      return send(id, { result });
    }
    default: return rpcError(id, -32601, 'Method not found');
  }
}

async function serve() {
  const lines = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
  for await (const line of lines) await handle(line);
}

serve().catch(() => { process.exitCode = 1; });

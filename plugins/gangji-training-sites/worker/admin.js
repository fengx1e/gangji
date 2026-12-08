const adminPath = '/manage/sync';

function adminPage({ configured, key, revoked = false }) {
  const state = configured ? '已启用上传密钥' : '尚未启用上传密钥';
  const issued = key ? '<section><h2>新的上传密钥</h2><p>此页面只显示一次。复制到杠迹的「上传密钥」。</p>' +
    '<label>上传密钥 <input type="text" spellcheck="false" autocomplete="off" readonly value="' + key +
    '"></label></section>' : '';
  return html('<main><h1>杠迹同步设置</h1><p>' + state + '</p>' +
    (revoked ? '<p>上传密钥已作废。已有快照仍可查询。</p>' : '') + issued +
    '<form method="post"><button name="action" value="rotate">' + (configured ? '更换上传密钥' : '生成上传密钥') +
    '</button>' + (configured ? ' <button name="action" value="revoke">作废上传密钥</button>' : '') +
    '</form><p>更换或作废后，旧上传密钥立即失效。</p></main>', '杠迹同步设置');
}

async function handleAdmin(request, db) {
  try {
    const ownerHash = await ownerAccess(db, request);
    if (!ownerHash) return new Response(null, { status: 401, headers });
    if (request.method === 'GET') {
      const state = await db.prepare('SELECT key_hash IS NOT NULL AS configured FROM gangji_state WHERE id = 1').first();
      return adminPage({ configured: Boolean(state?.configured) });
    }
    if (request.method !== 'POST') return new Response(null, { status: 405, headers: { ...headers, Allow: 'GET, POST' } });
    if (request.headers.get('Origin') !== new URL(request.url).origin) {
      return new Response(null, { status: 403, headers });
    }
    const chunks = [];
    try {
      await readChunks(request.body, 1024, chunk => chunks.push(chunk));
    } catch {
      return new Response(null, { status: 400, headers });
    }
    const form = new URLSearchParams(await new Blob(chunks).text());
    switch (form.get('action')) {
      case 'rotate': {
        const key = await rotateKey(db, ownerHash);
        return key ? adminPage({ configured: true, key }) : new Response(null, { status: 403, headers });
      }
      case 'revoke':
        await revokeKey(db, ownerHash);
        return adminPage({ configured: false, revoked: true });
      default:
        return new Response(null, { status: 400, headers });
    }
  } catch {
    return new Response('同步设置暂不可用，请稍后重试。', { status: 503, headers });
  }
}

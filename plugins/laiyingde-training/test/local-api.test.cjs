const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs/promises'),path=require('node:path'),os=require('node:os');
const {handler,subscription}=require('../server/local-api.cjs');
const load=async()=>({exportedAt:1000,personal:{name:'private'},history:[{name:'training',notes:{secret:'private'}}]});
test('local API includes exercise data only for an explicit read and omits notes',async()=>{
  const token='x'.repeat(32),h=handler(token,load);
  let status,body;
  const res={writeHead:n=>status=n,end:text=>body=text};
  await h({method:'GET',headers:{},url:'/v1/history'},res);assert.equal(status,403);
  await h({method:'GET',headers:{authorization:'Bearer '+token},url:'/v1/history'},res);
  assert.equal(status,200);assert.doesNotMatch(body,/private/);
});
test('webhook retries with one ID and skips delivered events across restart',async()=>{
  const dir=await fs.mkdtemp(path.join(os.tmpdir(),'laiyingde-event-')),file=path.join(dir,'id'),messages=[];
  const poll=()=>subscription('https://example.invalid',load,async(url,options)=>{
    messages.push(options.body);return {ok:messages.length>1};
  },file)();
  await assert.rejects(poll);await poll();await poll();
  assert.equal(messages.length,2);assert.equal(messages[0],messages[1]);assert.doesNotMatch(messages[0],/private|training/);
  await fs.unlink(file);await fs.rmdir(dir);
});

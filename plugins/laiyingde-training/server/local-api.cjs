'use strict';
// Optional loopback companion to stdio MCP. Reads only the configured validated backup.
const http=require('node:http');
const {createHash,timingSafeEqual}=require('node:crypto');
const fs=require('node:fs/promises');
const path=require('node:path'),os=require('node:os');
const {loadBackup}=require('./backup.cjs');
const digest=text=>createHash('sha256').update(text).digest();
function snapshot(data){
  const summary={event:'backup.changed',exportedAt:data.exportedAt,workouts:data.history.length,plans:data.templates?.length||0};
  return {...summary,id:digest(JSON.stringify(summary)).toString('hex')};
}
function handler(token,load=loadBackup){
  if(!token||token.length<32)throw Error('请配置至少 32 位的本地访问令牌');
  return async(req,res)=>{
    const write=(code,data)=>{res.writeHead(code,{'content-type':'application/json; charset=utf-8','cache-control':'no-store'});res.end(JSON.stringify(data));};
    if(req.method!=='GET'||req.headers.origin||!timingSafeEqual(digest(req.headers.authorization||''),digest('Bearer '+token)))return write(403,{error:'拒绝访问'});
    try{
      const backup=await load();
      if(req.url==='/v1/summary')return write(200,snapshot(backup));
      if(req.url==='/v1/plans')return write(200,backup.templates||[]);
      if(req.url==='/v1/history')return write(200,backup.history.map(({session,name,startedAt,endedAt,moves,marks,kept})=>({session,name,startedAt,endedAt,moves,marks,kept})));
      write(404,{error:'未知资源'});
    }catch{write(503,{error:'本地备份不可用'});}
  };
}
function subscription(url,load=loadBackup,post=fetch,file=path.join(os.homedir(),'.laiyingde-event-'+digest(url).toString('hex').slice(0,16))){
  if(new URL(url).protocol!=='https:')throw Error('回调地址需要 HTTPS');
  let busy=false;
  return async()=>{
    if(busy)return;busy=true;
    try{
      const event=snapshot(await load());
      const last=await fs.readFile(file,'utf8').catch(e=>{if(e.code!=='ENOENT')throw e;return '';});
      if(last===event.id)return;
      const response=await post(url,{method:'POST',headers:{'content-type':'application/json','idempotency-key':event.id},
        body:JSON.stringify(event),signal:AbortSignal.timeout(12000),redirect:'error'});
      if(!response.ok)throw Error('回调未确认');
      await fs.writeFile(file,event.id,{mode:0o600});
    }finally{busy=false;}
  };
}
if(require.main===module){
  const env=process.env;
  const legacy=require('./legacy.cjs').env,webhook=env.LAIYINGDE_WEBHOOK||env[legacy.webhook];
  http.createServer(handler(env.LAIYINGDE_LOCAL_TOKEN||env[legacy.token])).listen(48673,'127.0.0.1');
  if(webhook){
    const poll=subscription(webhook);
    const check=()=>poll().catch(()=>console.error('回调失败，将于下一周期重试'));
    setInterval(check,60000);check();
  }
}
module.exports={handler,subscription};

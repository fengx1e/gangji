'use strict';
window.LaiyingdeTools = (() => {
  const routes = new Map(), modules = [], slots = {};
  let ctx, panel, cleanup;
  const esc = s => String(s ?? '').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const btn = (op,title,id='') => '<button type="button" class="tool-link" data-tool="'+esc(op)+'" data-ref="'+esc(id)+'">'+esc(title)+'</button>';
  const row = (...children) => '<div class="tool-row">'+children.join('')+'</div>';
  const note = text => text ? '<div class="tool-note">'+esc(text)+'</div>' : '';
  const input = (id,title,value='',type='text',attrs='') => '<label>'+esc(title)+'<input id="t-'+id+'" type="'+type+'" value="'+esc(value)+'" '+attrs+'></label>';
  const select = (id,title,items,value) => '<label>'+esc(title)+'<select id="t-'+id+'">'+Object.entries(items).map(([k,v])=>
    '<option value="'+esc(k)+'"'+(String(value)===k?' selected':'')+'>'+esc(v)+'</option>').join('')+'</select></label>';
  const el = id => document.getElementById('t-'+id);
  const val = id => el(id)?.value.trim() || '';
  const num = (id,min,max,step=1) => {
    const n=Number(val(id));
    if (!val(id)||!Number.isFinite(n)||n<min||n>max||Math.abs(n/step-Math.round(n/step))>1e-6)
      throw Error((el(id)?.parentElement.firstChild.textContent||'输入')+' 应为 '+min+'–'+max+'，步进 '+step);
    return n;
  };
  const model=()=>ctx.ui.model, prefs=()=>model().personal?.tools||{}, work=()=>model().workout;
  const send=(action,data)=>ctx.send(action,data);
  const save=(key,value)=>send('preference',{key,value});
  const set=(op,fn)=>routes.set(op,fn);
  const slot=(name,fn)=>(slots[name] ||= []).push(fn);
  const html=(name,...args)=>(slots[name]||[]).map(fn=>fn(...args)||'').join('');
  const clone=x=>JSON.parse(JSON.stringify(x));
  function close(){
    if(!panel)return false;
    cleanup?.(); cleanup=null;
    panel.remove();panel=null;
    return true;
  }
  function error(msg){
    if(!panel) return show('操作未完成',note(msg));
    panel.querySelector('.tool-alert').textContent=msg;
  }
  function show(title,body,confirm,submit,mount){
    close();
    panel=document.createElement('div');panel.className='tool-panel';
    panel.innerHTML='<div class="sheet" role="dialog" aria-modal="true" aria-label="'+esc(title)+'"><div class="sheet-head"><h3 class="sheet-title">'+esc(title)+'</h3>'+
      '<button type="button" class="icon-btn" data-tool="close" aria-label="关闭">×</button></div><div class="sheet-body">'+body+
      '</div><div class="tool-alert" role="status"></div>'+(submit?'<button type="button" class="btn btn-primary btn-wide" id="t-ok">'+esc(confirm)+'</button>':'')+'</div>';
    document.getElementById('app').append(panel);
    panel.onclick=e=>{if(e.target===panel)close();};
    if(submit) el('ok').onclick=()=>run(submit);
    if(mount){ const dispose=mount(panel);if(typeof dispose==="function")cleanup=dispose; }
  }
  async function run(fn){try{await fn();}catch(e){error(e.message);}}
  const api={btn,row,note,input,select,el,val,num,esc,show,close,error,save,prefs,set,slot,html,model,work,send,clone,
    stats:window.LaiyingdeStats, get ctx(){return ctx;},get panel(){return panel;},
    register:fn=>modules.push(fn), init(c){ctx=c;modules.forEach(fn=>fn(api));},
    open:(op,id)=>run(()=>routes.get(op)(id))};
  set('close',close);
  document.addEventListener('click',e=>{
    const b=e.target.closest('[data-tool]');
    if(!b)return;
    e.preventDefault();e.stopPropagation();api.open(b.dataset.tool,b.dataset.ref);
  },true);
  return api;
})();

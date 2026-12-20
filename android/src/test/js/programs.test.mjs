import {test} from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
import programs from '../../main/assets/programs.js';

const window={};
vm.runInNewContext(fs.readFileSync(new URL('../../main/assets/catalog.js',import.meta.url),'utf8'),{window});
const by=new Map(window.EXERCISE_LIST.map(x=>[x.k,x]));
const meta=x=>({log:x.lt||'weight_reps',sides:x.sd||'both',load:x.ld||'total'});

test('every program builds from catalog exercises with sane targets',()=>{
  const ids=new Set();
  for(const pg of programs.list){
    assert.ok(!ids.has(pg.id),pg.id);ids.add(pg.id);
    for(const [k,vals] of Object.entries(programs.FILTERS))assert.ok(vals.includes(pg[k]),pg.id+' '+k);
    assert.ok(pg.plans.length>=2&&pg.plans.length<=pg.days+1,pg.id);
    for(const key of Object.keys(pg.rules||{}))assert.ok(pg.plans.some(d=>d[1].some(m=>m[0]===key)),pg.id+' '+key);
    pg.plans.forEach((_,i)=>{
      const p=programs.plan(pg,i,k=>by.get(k),meta);
      assert.ok(p.name.length<=30&&p.moves.length>=3&&p.moves.length<=24,pg.id);
      for(const g of p.moves){
        assert.ok(g.sets.length>=1&&g.sets.length<=30);
        for(const s of g.sets){
          if(s[7]){assert.ok(s[7].min>0&&s[7].max>=s[7].min&&s[7].max<=999);if(s[7].pct)assert.ok(s[7].pct>=30&&s[7].pct<=110);}
          else assert.match(g.log,/time/);
        }
      }
    });
  }
  const circuit=programs.plan(programs.list.find(pg=>pg.id==='fatloss-gym'),0,k=>by.get(k),meta);
  assert.deepEqual(circuit.moves.map(g=>g.circuit||''),['c1','c1','c1','c1','c1','']);
  assert.deepEqual(circuit.moves.map(g=>g.rest??null),[15,15,15,15,null,null]);
  const five=programs.plan(programs.list.find(pg=>pg.id==='linear-5x5'),1,k=>by.get(k),meta);
  assert.deepEqual(five.moves.map(g=>g.rule),['linear:2.5:3:10','linear:2.5:3:10','linear:5:3:10']);
  assert.throws(()=>programs.plan({name:'x',rest:90,plans:[['x',[['nope',3,8,10]]]]},0,k=>by.get(k),meta),/课表动作需更新/);
});

test('the questionnaire ranks by place, level, goal, days and time',()=>{
  const none=()=>0;
  const home=programs.recommend({days:3,minutes:40,level:'新手',goal:'综合',place:'徒手'},none);
  assert.ok(home.length&&home.every(r=>r.program.equip==='徒手'));
  const db=programs.recommend({days:4,minutes:60,level:'有基础',goal:'增肌',place:'哑铃'},none);
  assert.equal(db[0].program.id,'db-upper-lower');
  assert.ok(db.every(r=>['哑铃','徒手'].includes(r.program.equip)));
  const strong=programs.recommend({days:4,minutes:75,level:'进阶',goal:'力量',place:'健身房'},none);
  assert.ok(['strength-wave','powerbuild-4'].includes(strong[0].program.id),strong[0].program.id);
  assert.ok(strong.slice(0,2).every(r=>r.program.goal==='力量'&&r.program.days===4));
  // More days, small equipment and fat loss each have programs of their own.
  const pick=a=>programs.recommend({days:3,minutes:60,level:'新手',goal:'综合',place:'健身房',...a},none)[0].program;
  assert.equal(pick({days:2}).days,2);
  assert.equal(pick({days:6,level:'进阶',goal:'增肌'}).id,'ppl-6');
  assert.equal(pick({days:5,level:'进阶',goal:'增肌'}).days,5);
  assert.equal(pick({goal:'减脂'}).goal,'减脂');
  assert.equal(pick({place:'弹力带'}).equip,'弹力带');
  assert.equal(pick({place:'壶铃'}).equip,'壶铃');
  assert.equal(pick({place:'徒手',goal:'减脂'}).id,'hiit-bw');
  assert.ok(programs.recommend({days:3,minutes:60,level:'新手',goal:'综合',place:'健身房'},none).every(r=>!['壶铃','弹力带'].includes(r.program.equip)));
  const short=programs.recommend({days:3,minutes:30,level:'新手',goal:'综合',place:'健身房'},none);
  assert.equal(short[0].program.id,'express');
  assert.ok(strong.find(r=>r.program.minutes>75)?.trim!==false);
  const gym=programs.recommend({days:3,minutes:60,level:'新手',goal:'综合',place:'gym'},pg=>pg.equip==='杠铃'||pg.equip==='健身房'?4:0);
  assert.ok(!['健身房','杠铃'].includes(gym[0].program.equip));
  assert.match(gym.find(r=>r.program.equip==='杠铃').reasons.join(),/需替换 4 个/);
});

// Independent training stays local until the phone acknowledges this session.
export function start(client, now) {
    const names = ['杠铃卧推','杠铃深蹲','杠铃俯身划船']
    const keys = ['barbell-bench-press','barbell-squat','barbell-bent-over-row-overhand']
    return { epoch:client, session:'manual_watch_'+now.toString(36)+'_'+Math.random().toString(36).slice(2,9),
      name:'手表独立训练', startedAt:now,endedAt:0,selected:1,rev:1,restSeconds:90,restUntil:0,finishSupported:true,
      moves:names.map((name,i)=>({key:keys[i],name,sets:[1,2,3,4].map(j=>[4*i+j,0,10,0])})) }
}

export function archive(solo, now, version) {
  return {v:version,type:'archive',session:solo.session,startedAt:solo.startedAt,
          endedAt:Math.max(now,solo.startedAt+1),name:solo.name,marks:{},notes:{},
          moves:solo.moves.map(g=>({key:g.key,name:g.name,sets:g.sets.filter(s=>s[3])})).filter(g=>g.sets.length)}
}

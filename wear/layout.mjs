import { FORMS } from '../vela/src/common/form.js'

const names=['status','clockText','heading','headingSmall','subLabel','metrics','metric','caption','value',
  'unit','actions','btn','clock','restBadge','next','restActions','smallBtn','restPrimary','editTag',
  'stepper','stepBtn','editVal','padValue','padRow','padKey','padActions','padBtn','slot','wheel','wBtnOn','wBtnOff']
const properties=['width','height','font-size','border-radius','margin-top','margin-bottom']
export function readLayout(ux) {
  const css=ux.split('<style>')[1].split('</style>')[0].replace(/\/\*[\s\S]*?\*\//g,'')
  const rules={}
  for(const [,name,body] of css.matchAll(/\.([\w-]+)\s*\{([^}]+)\}/g)){
    const style=rules[name]||(rules[name]={})
    for(const [,key,value] of body.matchAll(/([\w-]+)\s*:\s*(\d+)px/g))
      if(properties.includes(key)) style[key]=Number(value)
  }
  return Object.fromEntries(FORMS.map(form=>[form,Object.fromEntries(names.map(name=>{
    if (!rules[name]) throw Error('Missing Vela style .'+name)
    return [name,{...rules[name],...rules[name+'-'+form]}]
  }))]))
}
const web={
  '#status':'status','#confirm header':'heading','#confirm small':'subLabel',
  '#confirm .actions':'actions','#confirm .actions button':'btn',
  '#meta':'clockText','#group header':'heading','#group small':'subLabel','#group .metrics':'metrics',
  '#group .metric':'metric','#group .metric span':'caption','#group .metric strong':'value','#group .metric b':'unit',
  '#group .actions':'actions','#group .actions button':'btn','#edit .actions':'actions','#edit .actions button':'btn',
  '#rest #timer':'clock','#rest #badge':'restBadge','#rest #next':'next','#rest small':'subLabel',
  '#rest .row':'restActions','#rest .row button':'smallBtn','#edit small':'editTag','#edit header':'headingSmall',
  '#edit .step':'stepper','#edit .step button':'stepBtn','#edit .step button.accent':'editVal',
  '#pad #typed':'padValue','#pad .row':'padRow','#pad .row button':'padKey','#pad .bottom':'padActions',
  '#pad .bottom button':'padBtn','#wheel':'wheel','#wheel .slot':'slot','#wheel .slot button':'wBtnOff',
  '#wheel .slot.focus button':'wBtnOn'
}
export function webLayout(layout){
  return FORMS.map(form=>Object.entries(web).map(([selector,name])=>{
    if(form==='pill' && ['smallBtn','restActions','subLabel','clockText'].includes(name))return ''
    const style=Object.entries(layout[form][name]).map(([k,v])=>k+':'+(100*v/466).toFixed(3)+'vw').join(';')
    return 'html[data-form="'+form+'"] '+selector+'{'+style+'}'
  }).join('\n')).join('\n')
}

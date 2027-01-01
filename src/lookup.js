// 只解析读者当前指向的段落。用 Range 跨过页码锚点与文献链接，不拆分正文。
function enableWordLookup(){
 const section=$('section'),tip=$('#wordTip'),cache=new WeakMap()
 let current=null,ipa
 function pronunciation(source){
  ipa??=['gb','us'].map(region=>JSON.parse($('#ipa-en-'+region).textContent))
  const key=source.replaceAll('’',"'").replace(/\s/g,'')
  const values=ipa.map(dict=>{
   const word=Object.hasOwn(dict,key)?key:key.toLowerCase()
   return Object.hasOwn(dict,word)?dict[word]:null
  })
  return values.some(Boolean)?{key,values}:null
 }
 function nodes(el){
  const walker=document.createTreeWalker(el,NodeFilter.SHOW_TEXT)
  let total=0,items=[]
  while(walker.nextNode()){
   const node=walker.currentNode
   if(node.length)items.push({node,start:total,end:total+=node.length})
  }
  return items
 }
 function rangeAt(list,a,b){
  const first=list.find(p=>p.end>a),last=list.find(p=>p.end>=b)
  if(!first||!last||a>=b)return null
  const r=document.createRange()
  r.setStart(first.node,a-first.start);r.setEnd(last.node,b-last.start)
  return r
 }
 function findWord(e){
  if(!state.words||!state.dual||e.target.closest('a')||!getSelection().isCollapsed)return
  const en=e.target.closest('.en[data-pairs]')
  if(!en)return
  const pos=document.caretPositionFromPoint?.(e.clientX,e.clientY)
  const caret=pos||document.caretRangeFromPoint?.(e.clientX,e.clientY)
  if(!caret)return
  const node=pos?pos.offsetNode:caret.startContainer
  const offset=pos?pos.offset:caret.startOffset
  if(!en.contains(node)||node.parentElement?.closest('a'))return
  if(!cache.has(en)){
   const zh=en.nextElementSibling
   cache.set(en,{pairs:JSON.parse(en.dataset.pairs),source:nodes(en),dest:nodes(zh),text:zh.textContent,
    units:JSON.parse(en.dataset.units||'[]'),
    phrases:JSON.parse(en.dataset.phrases||'[]'),
    hints:new Map((en.dataset.hints||'').split(';').map(item=>item.split(':')))})
  }
  const {pairs,source,dest,text,phrases,hints,units}=cache.get(en)
  const part=source.find(t=>t.node===node)
  if(!part)return
  const index=part.start+offset
  for(let i=0;i<pairs.length;i+=4){
   const a=pairs[i],b=pairs[i+1]
   const [start,end]=units.find(([l,r])=>l<=a&&b<=r)||[a,b]
   if(index<start)break
   if(index>end)continue
   const left=rangeAt(source,start,end)
   if(!left)continue
   const box=Array.from(left.getClientRects()).find(r=>e.clientX>=r.left&&e.clientX<=r.right&&e.clientY>=r.top-3&&e.clientY<=r.bottom+3)
   if(!box)continue
   let u=pairs[i+2],v=pairs[i+3]
   const context=u<0
   if(context)u=-u-1
   const right=rangeAt(dest,u,v)
   if(!right)continue
   let phrase=''
   for(let k=0;k<phrases.length;k+=4){
    const [start,end,x,y]=phrases.slice(k,k+4)
    if(a>=start&&b<=end){
     phrase=text.slice(x,y)
     break
    }
   }
   // 短语共用中文高亮，音标按实际点到的词取；缩写则按整体读。
   const unit=left.toString()
   const offset=Math.min(index-start,unit.length-1)
   const token=Array.from(unit.matchAll(/[A-Za-z]+(?:[-’'][A-Za-z]+)*/g))
    .find(m=>offset>=m.index&&offset<=m.index+m[0].length)
   const sound=pronunciation(unit)||(token&&!/\d/.test(unit)&&pronunciation(token[0]))
   return {en,i,left,right,context,phrase,hint:hints.get(String(a)),text,u,v,sound}
  }
 }
 function reset(){
  current=null;tip.hidden=true
  for(const name of ['word-en','word-zh','word-context'])CSS.highlights?.delete(name)
 }
 function position(){
  if(!current)return
  const target=current.atTranslation?current.right:current.left
  const rect=target.getClientRects()[0]
  if(!rect){reset();return}
  if(current.jump){
   const dest=current.right.getBoundingClientRect()
   current.jump.hidden=!current.atTranslation&&dest.top>=68&&dest.bottom<=innerHeight
   current.jump.textContent=current.atTranslation?'返回原词':'定位译文'
  }
  if(rect.bottom<65||rect.top>innerHeight){tip.hidden=true;return}
  tip.hidden=false
  // 侧栏展开时以实际可见的阅读区域为边界，收起后恢复整个视口。
  const minLeft=$('#sidebar').getBoundingClientRect().right+8
  const maxRight=document.documentElement.clientWidth-8
  tip.style.maxWidth=Math.min(310,innerWidth*.9,maxRight-minLeft)+'px'
  const center=rect.left+(rect.width-tip.offsetWidth)/2
  tip.style.left=Math.max(minLeft,Math.min(maxRight-tip.offsetWidth,center))+'px'
  const top=rect.top-tip.offsetHeight-7
  tip.style.top=Math.max(8,Math.min(innerHeight-tip.offsetHeight-8,top>68?top:rect.bottom+6))+'px'
 }
 function show(pair){
  reset()
  current=pair
  const {left,right,context,phrase,hint,text,u,v}=pair
  const meaning=document.createElement('span')
  const retained=!context&&left.toString().replace(/[’']s$/i,'').toLowerCase()===right.toString().toLowerCase()
  meaning.textContent=context?(hint?'常用义：'+hint:'未找到独立译词'):retained?'译文保留原文':right.toString()
  tip.replaceChildren(meaning)
  if(pair.sound){
   const sounds=document.createElement('div')
   sounds.className='sounds'
   pair.sound.values.forEach((value,i)=>{
    if(!value)return
    const item=document.createElement('span'),label=document.createElement('b')
    item.className='ipa'
    label.textContent=i?'美':'英'
    item.setAttribute('aria-label',(i?'美式':'英式')+'音标 '+value)
    item.append(label,'/'+value+'/')
    sounds.append(item)
   })
   tip.prepend(sounds)
  }
  function note(label){
   const line=document.createElement('small')
   line.textContent=label
   tip.append(line)
  }
  if(phrase&&phrase!==right.toString())note('词组：'+phrase)
  if(hint&&!context&&hint!==right.toString())note('常用义：'+hint)
  if(context){
   const excerpt=right.toString()
   note('语境参考：'+excerpt.slice(0,48)+(excerpt.length>48?'…':''))
  }else if(!retained&&!phrase){
   // 屏幕狭窄或译文在视口外时，仍然能读到实际译法和前后文。
   const lo=Math.max(0,u-11),hi=Math.min(text.length,v+11)
   if(lo<u||hi>v){
    const line=document.createElement('small'),mark=document.createElement('mark')
    mark.textContent=text.slice(u,v)
    line.append((lo?'…':'')+text.slice(lo,u),mark,text.slice(v,hi)+(hi<text.length?'…':''))
    tip.append(line)
   }
  }
  const jump=document.createElement('button')
  pair.jump=jump
  jump.type='button'
  jump.onclick=()=>{
   pair.atTranslation=!pair.atTranslation
   const range=pair.atTranslation?right:left
   const rect=range.getClientRects()[0]
   if(!rect){reset();return}
   window.scrollBy({top:rect.top-innerHeight*.42,behavior:'instant'})
   position()
  }
  tip.append(jump)
  if(CSS.highlights){
   CSS.highlights.set('word-en',new Highlight(left))
   CSS.highlights.set(context?'word-context':'word-zh',new Highlight(right))
  }
  position()
 }
 document.addEventListener('click',e=>{
  if(tip.contains(e.target))return
  const pair=section.contains(e.target)?findWord(e):null
  if(!pair||(pair.en===current?.en&&pair.i===current.i&&pair.sound?.key===current.sound?.key))reset()
  else show(pair)
 },true)
 document.addEventListener('keydown',e=>{if(e.key==='Escape')reset()})
 addEventListener('scroll',position,{passive:true})
 addEventListener('resize',reset)
}
enableWordLookup()

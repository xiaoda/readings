// 只解析读者当前指向的段落。用 Range 跨过页码锚点与文献链接，不拆分正文。
function enableWordLookup(){
 const section=$('section'),tip=$('#wordTip'),cache=new WeakMap()
 let current=null,locked=false,delay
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
   return {en,i,left,right,context,phrase,hint:hints.get(String(a)),text,u,v}
  }
 }
 function reset(){
  clearTimeout(delay)
  current=null;locked=false;tip.hidden=true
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
  tip.style.left=Math.max(8,Math.min(innerWidth-tip.offsetWidth-8,rect.left+(rect.width-tip.offsetWidth)/2))+'px'
  const top=rect.top-tip.offsetHeight-7
  tip.style.top=Math.max(8,Math.min(innerHeight-tip.offsetHeight-8,top>68?top:rect.bottom+6))+'px'
 }
 function show(pair,pin){
  if(!pair){reset();return}
  if(current?.en===pair.en&&current.i===pair.i&&locked===pin)return
  reset();current=pair;locked=pin
  const {left,right,context,phrase,hint,text,u,v}=pair
  const meaning=document.createElement('span')
  const retained=!context&&left.toString().replace(/[’']s$/i,'').toLowerCase()===right.toString().toLowerCase()
  meaning.textContent=context?(hint?'常用义：'+hint:'未找到独立译词'):retained?'译文保留原文':right.toString()
  tip.classList.toggle('locked',pin)
  tip.replaceChildren(meaning)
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
  }else if(!retained&&!phrase&&(pin||innerWidth<=760||right.getBoundingClientRect().bottom>innerHeight||right.getBoundingClientRect().top<68)){
   // 屏幕狭窄或译文在视口外时，仍然能读到实际译法和前后文。
   const lo=Math.max(0,u-11),hi=Math.min(text.length,v+11)
   if(lo<u||hi>v){
    const line=document.createElement('small'),mark=document.createElement('mark')
    mark.textContent=text.slice(u,v)
    line.append((lo?'…':'')+text.slice(lo,u),mark,text.slice(v,hi)+(hi<text.length?'…':''))
    tip.append(line)
   }
  }
  if(pin){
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
  }
  const paint=()=>{
   if(CSS.highlights){
    CSS.highlights.set('word-en',new Highlight(left))
    CSS.highlights.set(context?'word-context':'word-zh',new Highlight(right))
   }
   if(pin||context)position()
   else delay=setTimeout(position,260)
  }
  // 鼠标移过冠词等无独立译词的片段时，不让整句反复闪烁。
  if(context&&!pin)delay=setTimeout(paint,350)
  else paint()
 }
 section.addEventListener('pointermove',e=>{
  if(locked||e.pointerType==='touch')return
  if(e.buttons){reset();return}
  show(findWord(e),false)
 })
 section.addEventListener('pointerleave',()=>{if(!locked)reset()})
 document.addEventListener('click',e=>{
  if(tip.contains(e.target))return
  const pair=section.contains(e.target)?findWord(e):null
  if(locked&&pair&&pair.en===current.en&&pair.i===current.i)reset()
  else show(pair,true)
 },true)
 document.addEventListener('keydown',e=>{if(e.key==='Escape')reset()})
 addEventListener('scroll',()=>locked?position():reset(),{passive:true})
 addEventListener('resize',reset)
}
enableWordLookup()

// 只解析读者当前指向的段落。用 Range 跨过页码锚点与文献链接，不拆分正文。
function enableWordLookup(){
 const section=$('section'),tip=$('#wordTip'),cache=new WeakMap()
 const segmenter=globalThis.Intl?.Segmenter && new Intl.Segmenter('zh-CN',{granularity:'word'})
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
   cache.set(en,{pairs:JSON.parse(en.dataset.pairs),source:nodes(en),dest:nodes(zh),segments:segmenter?.segment(zh.textContent)})
  }
  const {pairs,source,dest,segments}=cache.get(en)
  const part=source.find(t=>t.node===node)
  if(!part)return
  const index=part.start+offset
  for(let i=0;i<pairs.length;i+=4){
   const a=pairs[i],b=pairs[i+1]
   if(index<a)break
   if(index>b)continue
   const left=rangeAt(source,a,b)
   if(!left)continue
   const box=Array.from(left.getClientRects()).find(r=>e.clientX>=r.left&&e.clientX<=r.right&&e.clientY>=r.top-3&&e.clientY<=r.bottom+3)
   if(!box)continue
   let u=pairs[i+2],v=pairs[i+3]
   const context=u<0
   if(context)u=-u-1
   if(!context&&segments){
    const x=segments.containing(u),y=segments.containing(v-1)
    // 避免只选中双字词的半个字或英文专名的一部分。
    if(x?.isWordLike&&x.index<u&&x.segment.length<=5)u=x.index
    if(y?.isWordLike&&y.segment.length<=5)v=y.index+y.segment.length
   }
   const right=rangeAt(dest,u,v)
   if(right)return {en,i,left,right,context}
  }
 }
 function reset(){
  clearTimeout(delay)
  current=null;locked=false;tip.hidden=true
  for(const name of ['word-en','word-zh','word-context'])CSS.highlights?.delete(name)
 }
 function position(){
  if(!current)return
  const rect=current.left.getBoundingClientRect()
  if(rect.bottom<65||rect.top>innerHeight){tip.hidden=true;return}
  tip.hidden=false
  tip.style.left=Math.max(8,Math.min(innerWidth-tip.offsetWidth-8,rect.left+(rect.width-tip.offsetWidth)/2))+'px'
  tip.style.top=(rect.top-tip.offsetHeight>76?rect.top-tip.offsetHeight-7:rect.bottom+6)+'px'
 }
 function show(pair,pin){
  if(!pair){reset();return}
  if(current?.en===pair.en&&current.i===pair.i&&locked===pin)return
  reset();current=pair;locked=pin
  const {left,right,context}=pair
  const word=document.createElement('b'),meaning=document.createElement(context?'small':'span')
  word.textContent=left.toString()
  meaning.textContent=context?'结合整句理解':right.toString()
  tip.classList.toggle('locked',pin)
  tip.replaceChildren(word,meaning)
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
  const pair=section.contains(e.target)?findWord(e):null
  if(locked&&pair&&pair.en===current.en&&pair.i===current.i)reset()
  else show(pair,true)
 },true)
 document.addEventListener('keydown',e=>{if(e.key==='Escape')reset()})
 addEventListener('scroll',()=>locked?position():reset(),{passive:true})
 addEventListener('resize',reset)
}
enableWordLookup()

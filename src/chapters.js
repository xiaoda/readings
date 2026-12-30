// 每次仅让一章参与页面布局。目录、全文搜索和书签仍使用全书的稳定段落索引。
history.scrollRestoration='manual'
// 7.6 的英文标题在 PDF 中折为两行。合并残行，并迁移旧版按段落编号保存的书签。
const tailIndex=blocks.findIndex((row,i)=>row.querySelector('.en')?.textContent==='big techs'&&blocks[i-1]?.textContent.startsWith('7.6 '))
if(tailIndex>0){
 const heading=blocks[tailIndex-1],en=heading.querySelector('.en')
 const start=en.textContent.length+1,zh=heading.querySelector('.zh').textContent.indexOf('大厂')
 en.append(' big techs')
 en.dataset.pairs=JSON.stringify([...JSON.parse(en.dataset.pairs),start,start+3,zh,zh+2,start+4,start+9,zh,zh+2])
 blocks.splice(tailIndex,1)[0].remove()
 if(!state.merged76){
  const migrate=i=>i>=tailIndex?i-1:i
  state.marks=[...new Set(state.marks.map(migrate))]
  if(state.reading)state.reading.block=migrate(state.reading.block)
  state.merged76=true
 }
}
const chapters=heads.map((head,i)=>({
 head, rows:blocks.slice(blocks.indexOf(head),heads[i+1]?blocks.indexOf(heads[i+1]):undefined),
 parts:[],pages:[]
}))
const owner=new Map(), blockID=new Map(blocks.map((el,i)=>[el,i]))
chapters.forEach((ch,i)=>{
 for(const row of ch.rows){
  owner.set(row,i)
  if(row.matches('h3'))ch.parts.push(row)
  ch.pages.push(row,...row.querySelectorAll('[data-p]'))
 }
})
const bio=$('#bio')
const bioTitle='About the Author'
owner.set(bio,0)
let active=-1,here=0,marks=false,timer,highlighted=null
const navButtons=new Map(),folds=new Map()
const max=()=>Math.max(0,root.scrollHeight-innerHeight)
const ratio=()=>max()?Math.min(1,Math.max(0,scrollY/max())):0
function locate(nodes,threshold=105){
 let l=0,r=nodes.length
 while(l<r){let m=(l+r)>>1;if(nodes[m].getBoundingClientRect().top<=threshold)l=m+1;else r=m}
 return Math.max(0,l-1)
}
function expand(i,open){
 const pair=folds.get(i)
 if(!pair)return
 pair.group.hidden=!open
 pair.toggle.setAttribute('aria-expanded',String(open))
 pair.toggle.title=(open?'收起':'展开')+'第 '+(i-1)+' 章目录'
}
function activate(i){
 if(i===active)return
 if(active<0)blocks.forEach(row=>row.hidden=owner.get(row)!==i)
 else{
  chapters[active].rows.forEach(row=>row.hidden=true)
  chapters[i].rows.forEach(row=>row.hidden=false)
  expand(active,false)
 }
 active=i
 expand(i,true)
 highlighted=null
 for(const el of [$('.hero'),bio,$('.languages')])el.hidden=i!==0
 $('article').classList.toggle('inChapter',i!==0)
 $('#chapterEnd').hidden=false
 for(const [name,step] of [['prev',-1],['next',1]]){
  const title=titles[i+step],btn=$('#'+name),end=$('#'+name+'End')
  btn.disabled=end.hidden=!title
  btn.title=title||''
  end.textContent=!title?'':step<0?'← 上一章 · '+title:'下一章 · '+title+' →'
  btn.onclick=end.onclick=()=>jump(heads[i+step])
 }
 $('#backRef').hidden=true
}
function readingPoint(){
 const rect=blocks[here].getBoundingClientRect()
 return {chapter:active,ratio:ratio(),block:here,top:rect.top,height:rect.height}
}
function restorePoint(point){
 const anchor=blocks[point.block]
 if(owner.get(anchor)===active&&point.ratio>0&&point.ratio<1){
  const rect=anchor.getBoundingClientRect()
  // 标题维持距顶部的位置；长段落重排后按已读比例定位。
  const top=point.height&&point.top<0?95-(95-point.top)*rect.height/point.height:point.top
  scrollBy(0,rect.top-top)
 }else scrollTo(0,max()*point.ratio)
}
function remember(){
 state.reading=readingPoint()
 save()
}
function jump(el){
 if(!owner.has(el))return
 const i=owner.get(el)
 activate(i)
 if(el===chapters[i].head||el.matches('h3'))expand(i,true)
 if(mobile.matches)setSidebar(false)
 closePop()
 const start=el===chapters[i].head&&i>0
 scrollTo(0,start?0:scrollY+el.getBoundingClientRect().top-94)
 highlighted=null
 update()
 remember()
}
function reveal(b){
 if(!b||!nav.clientHeight)return
 if(b.offsetTop<nav.scrollTop||b.offsetTop+b.offsetHeight>nav.scrollTop+nav.clientHeight)
  nav.scrollTop=Math.max(0,b.offsetTop-nav.clientHeight*.36)
}
function directory(saved=false){
 marks=saved;nav.replaceChildren();navButtons.clear();folds.clear()
 $('#toc').classList.toggle('on',!saved);$('#saved').classList.toggle('on',saved)
 function item(container,el,num,label){
  const b=document.createElement('button')
  b.innerHTML='<small>'+num+'</small>'
  b.append(label)
  b.title=el.querySelector('.en')?.textContent||label
  b.onclick=()=>jump(el)
  container.append(b);navButtons.set(el,b)
  return b
 }
 if(saved){
  if(!state.marks.length)nav.innerHTML='<center>暂无书签，点击顶部书签图标添加</center>'
  for(const k of state.marks){
   const el=blocks[k]
   if(el)item(nav,el,icon('bookmark'),el.textContent.trim().slice(0,55)||'PDF 第 '+el.dataset.p+' 页')
  }
 }else{
  item(nav,bio,icon('book'),bioTitle).onclick=()=>{bio.open=true;jump(bio)}
  chapters.forEach(({head,parts},i)=>{
   if([2,11].includes(i))nav.append(document.createElement('hr'))
   const row=document.createElement('div')
   row.className='chapterRow';nav.append(row)
   item(row,head,parts.length?String(i-1).padStart(2,'0'):icon(i===12?'book':'file'),titles[i])
   if(!parts.length)return
   const toggle=document.createElement('button'),group=document.createElement('div')
   toggle.className='fold'
   toggle.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m9 5 7 7-7 7"/></svg>'
   group.className='subnav';group.id='subnav-'+i
   toggle.setAttribute('aria-controls',group.id)
   toggle.onclick=()=>expand(i,group.hidden)
   row.append(toggle);nav.append(group)
   folds.set(i,{toggle,group})
   for(const el of parts){
    const text=el.querySelector('.en').textContent
    const [num,...rest]=text.split(' ')
    const b=item(group,el,num,rest.join(' '))
    if(num.split('.').length>2)b.className='deep'
   }
   expand(i,i===active)
  })
 }
 highlighted=null;update()
}
function update(){
 const {head,parts,rows}=chapters[active]
 here=blockID.get(rows[locate(rows)])
 const part=parts.length&&parts[0].getBoundingClientRect().top<=105?parts[locate(parts)]:null
 const focus=active===0&&head.getBoundingClientRect().top>105?bio:part||head
 if(highlighted!==focus){
  highlighted=focus
  const number=part?' · '+part.querySelector('.en').textContent.split(' ')[0]:''
  $('#chapter').textContent=' /　'+(focus===bio?bioTitle:titles[active]+number)
  const numbered=active>=2&&active<=10
  $('#compactTitle').classList.toggle('numbered',numbered)
  $('#compactTitle').textContent=part?number.slice(3):numbered?'Ch. '+(active-1):focus===bio?'Readings':titles[active]
  $('#compactTitle').title=$('#chapter').textContent.slice(3)
  if(!marks){
   for(const [el,b] of navButtons){
    b.classList.toggle('on',el===focus)
    b.classList.toggle('parent',el===head&&!!part)
    if(el===focus)b.setAttribute('aria-current','location')
    else b.removeAttribute('aria-current')
   }
   reveal(navButtons.get(folds.get(active)?.group.hidden?head:focus))
  }
 }
 const exists=state.marks.includes(here)
 $('#mark').classList.toggle('on',exists);$('#mark').title=exists?'移除书签':'添加书签'
 const progress=ratio()
 $('header').style.setProperty('--read',progress*100+'%')
 $('#progress').value=progress*1000;$('#percent').textContent=Math.round(progress*100)+'%'
}
function resume(){
 layout()
 const stored=state.reading
 if(stored&&chapters[stored.chapter]){
  activate(stored.chapter)
  restorePoint(stored)
 }else if(state.pos>0){
  // 旧版使用全文比例，先在完整布局中找回所在段落，再切换为章内位置。
  const y=state.pos*max(),anchor=blocks[locate(blocks,y-scrollY+105)]
  const offset=anchor.getBoundingClientRect().top+scrollY-y
  activate(owner.get(anchor))
  scrollTo(0,anchor.getBoundingClientRect().top+scrollY-offset)
 }else{activate(0);scrollTo(0,0)}
 directory();remember()
}

heads[4].id='methodology'
$('#bioMethod').onclick=e=>{e.preventDefault();jump(heads[4])}
// 7.6 的英文标题在 PDF 中折为两行。合并残行，并迁移旧版按段落编号保存的书签。
const tailIndex=blocks.findIndex((row,i)=>row.querySelector('.en')?.textContent==='big techs'&&blocks[i-1]?.textContent.startsWith('7.6 '))
if(tailIndex>0){
 const heading=blocks[tailIndex-1],en=heading.querySelector('.en')
 const start=en.textContent.length+1,zh=heading.querySelector('.zh').textContent.indexOf('大厂')
 en.append(' big techs')
 en.dataset.pairs=JSON.stringify([...JSON.parse(en.dataset.pairs),start,start+3,zh,zh+2,start+4,start+9,zh,zh+2])
 blocks.splice(tailIndex,1)[0].remove()
}
// 合并后的段落编号依赖此前所有合并，必须按正文顺序迁移，不能按修复时间迁移。
if(!state.joinedV1){
 blocks.forEach((row,first)=>{
  let count=Number(row.dataset.joined)
  if(!state.merged13&&row.dataset.p==='21'&&row.textContent.startsWith('According to the definition'))count=12
  if(!state.merged251&&row.dataset.p==='45'&&row.textContent.startsWith('Second, research concerning'))count=12
  if(!state.merged76&&tailIndex>0&&first===tailIndex-1)count=2
  if(!count)return
  const migrate=i=>i<=first?i:Math.max(first,i-count+1)
  state.marks=[...new Set(state.marks.map(migrate))]
  if(state.reading){
   const p=state.reading
   if(p.block>=first&&p.block<first+count){p.top=94;p.height=0}
   p.block=migrate(p.block)
  }
 })
 state.merged13=state.merged251=state.merged76=state.joinedV1=true
}

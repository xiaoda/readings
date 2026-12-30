heads[4].id='methodology'
$('#bioMethod').onclick=e=>{e.preventDefault();jump(heads[4])}
// 旧版 1.3 首段占用 12 个段落编号，先迁移它，再处理后面的 7.6。
if(!state.merged13){
 const first=blocks.findIndex(row=>row.dataset.p==='21'&&row.textContent.startsWith('According to the definition'))
 if(first>=0){
  const migrate=i=>i<first?i:Math.max(first,i-11)
  state.marks=[...new Set(state.marks.map(migrate))]
  if(state.reading){
   const p=state.reading
   if(p.block>=first&&p.block<first+12){p.top=94;p.height=0}
   p.block=migrate(p.block)
  }
  state.merged13=true
 }
}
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

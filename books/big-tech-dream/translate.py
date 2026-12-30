"""用已安装的本地翻译模型导出本文的英中词级注意力，供 align.py 离线使用。"""
import sys,json,re,time
from pathlib import Path
sys.path.insert(0,'../../.translation/lib')
import sentencepiece,ctranslate2,pysbd
p=Path('../../.translation/translate-en_zh-1_9')
sp=sentencepiece.SentencePieceProcessor(model_file=str(p/'sentencepiece.model'))
model=ctranslate2.Translator(str(p/'model'),compute_type='int8',inter_threads=4,intra_threads=2)
seg=pysbd.Segmenter(language='en',clean=False)
d=json.loads(Path('.translation/english.json').read_text('utf8'))
jobs={s:[a.strip() for a in seg.segment(s) if a.strip()] for s in d}
sent=list(dict.fromkeys(t for arr in jobs.values() for t in arr))
cache={}
start=time.time()
for i in range(0,len(sent),384):
 batch=sent[i:i+384]
 results=model.translate_batch(sp.encode(batch,out_type=str),max_batch_size=24,beam_size=4,no_repeat_ngram_size=5,max_decoding_length=300,max_input_length=512,return_attention=True)
 for t,r in zip(batch,results):
  tokens=sp.encode(t,return_type='proto').pieces
  from itertools import accumulate
  pos=list(accumulate((len(x.surface) for x in tokens),initial=0))
  output=[]
  for piece,scores in zip(r.hypotheses[0],r.attention[0]):
   ids=sorted(range(min(len(tokens),len(scores))),key=scores.__getitem__,reverse=True)[:4]
   output.append([piece.replace('▁',' '),[[pos[j],pos[j+1],round(scores[j],3)] for j in ids if scores[j]>.08]])
  cache[t]=output
 print(i,round(time.time()-start),flush=True)
Path('.translation/attention.json').write_text(json.dumps([jobs,cache],ensure_ascii=False),'utf8')


if not Path('zh.json').exists():
    def decode(t):
        return ''.join(piece for piece,_ in cache[t]).strip().replace('<unk>','…')
    zh={text:''.join(map(decode,parts)) or text for text,parts in jobs.items()}
    Path('zh.json').write_text(json.dumps(zh,ensure_ascii=False,indent=1),'utf8')

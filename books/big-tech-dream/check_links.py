from pathlib import Path
import json,requests,re,time,threading,sys,concurrent.futures as cf
from bs4 import BeautifulSoup
from urllib.parse import urlsplit,unquote
P=Path('audit')
def save(name,data):
 (P/name).write_text(json.dumps(data,ensure_ascii=False,indent=1),'utf8')
def read(name):
 return json.loads((P/name).read_text('utf8'))
if not (P/'refs.json').exists():
 soup=BeautifulSoup(Path('../../public/books/big-tech-dream/index.html').read_text('utf8'),'html.parser')
 refs={}
 for i,r in enumerate(soup.select('.ref')):
  a=r.select('a')
  refs[str(i)]=dict(ref=r.select_one('.ref-text').get_text(),src=a[0]['href'] if len(a)>1 else '',query=a[-1]['href'],title=unquote(a[-1]['href'].split('?q=')[1]))
 assert len(refs)==180
 save('refs.json',refs)
refs=read('refs.json')
locks={}
def check(pair):
 k,url=pair
 host=urlsplit(url).hostname
 lock=locks.setdefault(host,threading.Lock())
 with lock:
  time.sleep(.55 if host=='scholar.google.com' else .2)
 data={'url':url}
 try:
  with requests.get(url,timeout=(6,12),stream=True) as r:
   data.update(code=r.status_code,final=r.url)
   buf=bytearray()
   for chunk in r.iter_content(32768):
    buf.extend(chunk)
    if len(buf)>2500000:break
   if buf[:5]==b'%PDF-':
    data['title']='PDF'
    import fitz
    with fitz.open(stream=bytes(buf),filetype='pdf') as pdf:
     data['title']='PDF '+str(len(pdf))+'p'
     data['sample']=' '.join(pdf[0].get_text().split())[:450]
   elif 'api.openalex.org'==host and r.ok:
    j=json.loads(buf)
    data.update(title=j['title'],oa=[l.get('pdf_url') or l.get('landing_page_url') for l in j['locations'] if l['is_oa']])
   else:
    soup=BeautifulSoup(bytes(buf),'html.parser',from_encoding=r.encoding if r.encoding!='ISO-8859-1' else None)
    data['title']=' '.join(soup.title.stripped_strings)[:180] if soup.title else ''
    body=' '.join(soup.stripped_strings)
    data.update(size=len(body),sample=body[:360],end=body[-220:])
    data['pdf']=[x.get('content') for x in soup.select('meta[name=citation_pdf_url]')]
 except Exception as e:data['err']=str(e)[:210]
 return k,data
def run(name,urls,n=10):
 result={}
 with cf.ThreadPoolExecutor(n) as pool:
  tasks=[pool.submit(check,x) for x in urls.items() if x[1]]
  for f in cf.as_completed(tasks):
   k,v=f.result();result[k]=v
   if len(result)%10==0:save(name+'.json',result);print(name,len(result),flush=True)
 save(name+'.json',result)
if __name__=='__main__':
 mode=sys.argv[1]
 if mode=='oa':run(mode,{i:'https://api.openalex.org/works/'+x['src'] for i,x in refs.items() if 'doi.org' in x['src']},4)
 elif mode in ('src','query'):run(mode,{i:x[mode] for i,x in refs.items()},3 if mode=='query' else 12)
 else:run(mode,read(mode+'-urls.json'))

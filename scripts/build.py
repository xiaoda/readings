"""在项目根目录运行 python scripts/build.py，生成离线版和在线版。"""
import argparse, base64, fitz, html, pathlib, re, json, sys
import citations
P = pathlib.Path
parser=argparse.ArgumentParser(description=__doc__)
mode=parser.add_mutually_exclusive_group()
mode.add_argument('--extract',action='store_true')
mode.add_argument('--offline',action='store_true')
mode.add_argument('--online',action='store_true')
args=parser.parse_args()
images={}
source = next(P('pdf').glob('Big tech*.pdf'))
doc = fitz.open(source)
chapters = {5:'Abstract',13:'Acknowledgements',14:'Introduction',27:'Literature Review',52:'Methodology',64:'History and Culture',89:'Worker-Generated Content',105:'Horse-Racing Competition',131:'Wheels of the Vehicle',158:'The Dashed Big Tech Dream',183:'Conclusions',191:'Appendix',208:'Bibliography'}
tables = {67:(65,535),136:(523,755),137:(65,323)}
out=[]
def encode(data):
    return base64.b64encode(data).decode()
def add(tag,n,t):
    out.append([tag,n,html.escape(t,quote=False)])
def picture(n,top,bottom):
    pix=doc[n-1].get_pixmap(matrix=fitz.Matrix(2.3,2.3),clip=fitz.Rect(87,top,550,bottom))
    name=f'page-{n}.jpg'
    images[name]=pix.tobytes("jpg",jpg_quality=89)
    out.append(['figure',n,f'<img loading="lazy" width="{pix.width}" height="{pix.height}" alt="PDF 第 {n} 页" src="assets/{name}">'])
for n in [5,6,*range(13,224)]:
    page=doc[n-1]
    lines=[]
    for b in page.get_text('dict',flags=0)['blocks']:
        for l in b['lines']:
            x,y,_,_=l['bbox']
            t=' '.join(''.join(s['text'] for s in l['spans']).split())
            if t and (n<7 or y<754) and not (n==5 and y<230):
                lines.append((x,y,t))
    if n in chapters:
        title=chapters[n]
        if 14<=n<=183:
            title=' '.join(lines.pop(0)[2] for _ in range(2 if n in (89,131,158) else 1))
            assert title.startswith('Chapter'),title
        elif n in (13,208): lines.pop(0)
        add('h2',n,title)
    if n in (37,103) or 191<=n<=207:
        picture(n,42,758)
        continue
    clip=tables.get(n)
    if n in (50,53,73):
        box=page.get_image_info()[0]['bbox']
        clip=(box[1],box[3])
    if clip: lines.append((0,clip[0],''))
    for x,y,t in sorted(lines,key=lambda l:l[1]):
        if not t:
            picture(n,*clip)
            continue
        if clip and clip[0]<=y<clip[1]:continue
        if re.match(r'^[1-9]\.\d+(?:\.\d+)*\s+[A-Z“‘(]',t):
            add('h3',n,t)
            continue
        tag='blockquote' if n<208 and 140<x<148 else 'p'
        start=(x<125 if n>=208 else 128<x<140 or x>150)
        if out[-1][0]!=tag or start:
            add(tag,n,t)
        else:
            prev=out[-1][2]
            marker=f'<span data-p="{n}"></span>'
            if out[-1][1]==n or marker in prev:
                marker=''
            out[-1][2]+= ('' if prev.endswith(('-','/')) else ' ')+marker+html.escape(t,quote=False)
def plain(s):
    return html.unescape(re.sub(r'<span data-p="\d+"></span>', '', s)).strip()

if args.extract:
    texts=list(dict.fromkeys(plain(s) for tag,n,s in out if tag!='figure' and (n<208 or tag=='h2')))
    P('.translation').mkdir(exist_ok=True)
    P('.translation/english.json').write_text(json.dumps(texts,ensure_ascii=False),'utf8')
    sys.exit(0)
translations=json.loads(P('zh.json').read_text('utf8'))
alignment=json.loads(P('alignment.json').read_text('utf8'))
ref_start=next(i for i,(_,n,_) in enumerate(out) if n==208)+1
records=citations.prepare([html.unescape(re.sub('<[^>]*>', '', s)) for _,_,s in out[ref_start:]])
assert len(records)==180 and records[71]['name']=='Lei'
pattern=citations.patterns(records)
def render(index,tag,n,s):
    if index>=ref_start:
        i=index-ref_start
        return f'<p class="ref" id="ref-{i}" data-p="{n}">{citations.bibliography(i,s,records)}</p>\n'
    if tag!='figure' and (n<208 or tag=='h2'):
        key=plain(s)
        zh=translations[key]
        if not zh.strip():
            raise ValueError(key)
        s,zh=citations.annotate(s,html.escape(zh),pattern,records)
        coords=json.dumps(alignment[key],separators=(',',':'))
        s=f'<span class="en" data-pairs="{coords}">{s}</span><span class="zh" lang="zh-CN">{zh}</span>'
    return f'<{tag} data-p="{n}">{s}</{tag}>\n'
body=''.join(render(i,*item) for i,item in enumerate(out))
template=P('src/reader.html.in').read_text('utf8')
template=template.replace('@@LOOKUP@@',P('src/lookup.js').read_text('utf-8-sig'))
template=template.replace('@@CHAPTERS@@',P('src/chapters.js').read_text('utf-8-sig'))
pdf=source.read_bytes()

def write_page(path,content,pdf_url,embedded):
    page=template.replace('@@BODY@@',content).replace('@@PDF_URL@@',pdf_url).replace('@@PDF@@',embedded)
    path.write_text(page,encoding='utf8')
    print(f'{path}: {path.stat().st_size:,} bytes')

if not args.online:
    offline=re.sub(r'src="assets/(page-\d+\.jpg)"',
                   lambda m:'src="data:image/jpeg;base64,'+encode(images[m[1]])+'"',body)
    write_page(P('index.html'),offline,'',encode(pdf))
if not args.offline:
    assets=P('public/assets')
    assets.mkdir(parents=True,exist_ok=True)
    (assets/'original.pdf').write_bytes(pdf)
    for name,data in images.items():
        (assets/name).write_bytes(data)
    write_page(P('public/index.html'),body,'assets/original.pdf','')

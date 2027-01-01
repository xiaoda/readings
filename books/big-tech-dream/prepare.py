"""在项目根目录运行 python scripts/build.py，生成阅读器。"""
import argparse, shutil, fitz, html, pathlib, re, json, sys
import citations
import abbreviations
from word_lookup import refine
from revisions import combine, revise, repair_quote, join_fragments
P = pathlib.Path
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--extract',action='store_true')
parser.add_argument('--output',type=P)
args=parser.parse_args()
images={}
source = next(P('pdf').glob('Big tech*.pdf'))
doc = fitz.open(source)
chapters = {5:'Abstract',13:'Acknowledgements',14:'Introduction',27:'Literature Review',52:'Methodology',64:'History and Culture',89:'Worker-Generated Content',105:'Horse-Racing Competition',131:'Wheels of the Vehicle',158:'The Dashed Big Tech Dream',183:'Conclusions',191:'Appendix',208:'Bibliography'}
tables = {67:(65,535),136:(523,755),137:(65,323)}
out=[]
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
    lines.sort(key=lambda l:l[1])
    # 第 21 页 1.3 首段的两端对齐使同一行被拆成多个文本块。
    # 先按基线和横坐标还原整行，只用最左侧的缩进判断段落。
    if n==21:
        rows=[]
        for x,y,t in lines:
            if not rows or y-rows[-1][0][1]>0.5:
                rows.append([])
            rows[-1].append((x,y,t))
        lines=[(min(row)[0],row[0][1],' '.join(t for x,y,t in sorted(row))) for row in rows]
    for x,y,t in lines:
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
translations,alignment=revise()
figure_lines=combine('figures-2.json','figures-34.json','figures-56.json','figures-79.json','figures-appendix.json')
ref_titles=combine('titles-0.json','titles-90.json')
assert set(ref_titles)=={str(i) for i in range(180)}
assert set(figure_lines)=={str(n) for tag,n,_ in out if tag=='figure'}
repair_quote(out,plain,translations,alignment)
merged=join_fragments(out,plain,translations,alignment)
# 旧版翻译缓存只包含 12 个残片。整段校订及对应词组随源码保留。
intro=next(plain(s) for tag,n,s in out if n==21 and tag=='p' and s.startswith('According to the definition'))
translations[intro]=zh_intro=(
    '根据国家统计局（2017）《国民经济行业分类》中的定义，本文研究的互联网行业是指互联网、软件和信息技术服务业。'
    '该行业主要包括互联网平台、信息服务、搜索引擎、网络游戏、网络安全、运行维护服务，以及基础软件和应用软件开发服务。'
    '因此，基础电信服务、电信运营商和网络硬件不在本研究的范围内。')
alignment[intro]=pairs=[]
offset=0
zh_start=0
for phrase,meaning in [
    ('According to','根据'),('the definition','定义'),('in','中'),
    ('Industrial classification for national economic activities','国民经济行业分类'),
    ('by the National Bureau of Statistics','国家统计局'),('2017','2017'),
    ('the Internet industry','互联网行业'),('studied here','本文研究'),('refers to','是指'),
    ('Internet','互联网'),('software','软件'),('and','和'),('information technology services','信息技术服务业'),
    ('It','该行业'),('primarily','主要'),('includes','包括'),('Internet platforms','互联网平台'),
    ('information services','信息服务'),('search engines','搜索引擎'),('online gaming','网络游戏'),
    ('cybersecurity','网络安全'),('operation and maintenance services','运行维护服务'),
    ('as well as','以及'),('basic','基础软件'),('and','和'),('applied software','应用软件'),
    ('development services','开发服务'),('Therefore','因此'),('basic telecommunication services','基础电信服务'),
    ('telecom operators','电信运营商'),('and','和'),('network hardware','网络硬件'),
    ('are not','不在'),('within','内'),('the scope','范围'),('of this study','本研究')
]:
    start=intro.index(phrase,offset)
    assert not intro[offset:start].strip(' ,.“”()')
    offset=start+len(phrase)
    # 分句定位，避免重复的“互联网”和“和”命中前文。
    if phrase in ('refers to','It','Therefore'):
        zh_start=zh_intro.index(meaning)
    dest=zh_intro.index(meaning,zh_start)
    for word in re.finditer(r'\w+',phrase):
        pairs.extend([start+word.start(),start+word.end(),dest,dest+len(meaning)])
assert intro[offset:]=='.'
ref_start=next(i for i,(_,n,_) in enumerate(out) if n==208)+1
records=citations.prepare([html.unescape(re.sub('<[^>]*>', '', s)) for _,_,s in out[ref_start:]])
assert len(records)==180 and records[71]['name']=='Lei'
pattern=citations.patterns(records)
def caption(lines):
    chunks=[]
    columns=0
    for line in lines:
        cells=html.escape(line).split('｜')
        if columns and len(cells)==1:
            chunks.append('</table></div>')
            columns=0
        if len(cells)==1:
            chunks.append(f'<p>{cells[0]}</p>')
            continue
        cell='td' if columns else 'th'
        if not columns:
            columns=len(cells)
            chunks.append('<div class="table-scroll" tabindex="0"><table>')
        assert len(cells)==columns
        chunks.append('<tr>'+''.join(f'<{cell}>{c}</{cell}>' for c in cells)+'</tr>')
    if columns:
        chunks.append('</table></div>')
    return '<figcaption class="zh" lang="zh-CN">'+''.join(chunks)+'</figcaption>'

def render(index,tag,n,s):
    join=''
    if index>=ref_start:
        i=index-ref_start
        title=html.escape(citations.CHINESE_TITLES.get(i,ref_titles[str(i)]))
        return f'<p class="ref" id="ref-{i}" data-p="{n}"><span class="ref-zh" lang="zh-CN">{title}</span>{citations.bibliography(i,s,records)}</p>\n'
    if tag=='figure':
        s+=caption(figure_lines[str(n)])
    if tag!='figure' and (n<208 or tag=='h2'):
        key=plain(s)
        if key in merged:
            join=f' data-joined="{merged[key]}"'
        zh=translations[key]
        if not zh.strip():
            raise ValueError(key)
        pairs,spans,hints,units=refine(key,zh,alignment[key],key==intro)
        extra = f' data-phrases="{json.dumps(spans,separators=(",",":"))}"' if spans else ''
        if units:
            extra += f' data-units="{json.dumps(units,separators=(",",":"))}"'
        if hints:
            extra += f' data-hints="{html.escape(hints)}"'
        s,zh=citations.annotate(s,html.escape(zh),pattern,records)
        coords=json.dumps(pairs,separators=(',',':'))
        s=f'<span class="en" data-pairs="{coords}"{extra}>{s}</span><span class="zh" lang="zh-CN">{zh}</span>'
    return f'<{tag} data-p="{n}"{join}>{s}</{tag}>\n'
body=''.join(abbreviations.annotate(render(i,*item)) for i,item in enumerate(out))
assets=args.output/'assets'
assets.mkdir(parents=True,exist_ok=True)
shutil.copyfile(source,assets/'original.pdf')
for name,data in images.items():
    (assets/name).write_bytes(data)
sys.stdout.buffer.write(body.encode('utf8'))

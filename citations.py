"""将本论文的作者年份引文与文末书目配对；阅读器不在后台请求外站。"""
import re, html, json
from pathlib import Path
from urllib.parse import quote, urlsplit

# 书目中未给网址的著作，按作者与书名核对出版社或期刊页面。
EXTRA = {
21:'https://www.isc.org.cn/article/22500319628488704.html',
22:'https://www.isc.org.cn/article/27460980540829696.html',
65:'https://tupress.temple.edu/books/engineering-culture',
68:'https://www.ucpress.edu/books/gender-and-the-south-china-miracle/paper',
96:'https://www.miit.gov.cn/gxsj/tjfx/hlw/art/2024/art_124d2e32ae694b588f4168547af806d2.html',
99:'https://www.stats.gov.cn/xxgk/tjbz/gjtjbz/201710/P020200612582987902992.PDF',
156:'https://tupress.temple.edu/books/play-to-submission',
175:'https://tupress.temple.edu/books/chinatown',
10:'https://www.versobooks.com/products/1160-the-politics-of-production',
13:'https://onlinelibrary.wiley.com/resolve/openurl?genre=book&isbn=9781444319514',
16:'https://www.plutobooks.com/product/dying-for-an-iphone/',
41:'https://www.routledge.com/Digital-Labour-and-Karl-Marx/Fuchs/p/book/9780415716161',
49:'https://www.wiley.com/en-us/the-condition-of-postmodernity-an-enquiry-into-the-origins-of-cultural-change-p-9780631162940',
50:'https://academic.oup.com/book/40603',
51:'https://dukeupress.edu/liquidated',
60:'https://www.versobooks.com/products/2518-work-without-the-worker',
71:'https://press.princeton.edu/books/hardcover/9780691212838/the-gilded-cage',
108:'https://www.versobooks.com/en-gb/products/2191-intern-nation',
109:'https://www.dukeupress.edu/Made-in-China',
119:'https://press.uchicago.edu/ucp/books/book/chicago/L/bo3533904.html',
125:'https://www.politybooks.com/bookdetail?book_slug=platform-capitalism--9781509504862',
139:'https://www.web.mit.edu/schock/www/docs/18.2terranova.pdf',
142:'https://doi.org/10.1177/0950017013479827',
160:'https://press.princeton.edu/books/paperback/9780691118529/global-body-shopping',
}
YEAR=r'(?:18|19|20)\d\d[a-z]?'
def author_names(raw):
    raw=raw.removesuffix(' (eds)')
    raw=re.sub(r',? (?:[A-Z]\.-?)+(?=,| |$)', '', raw)
    return raw

def prepare(refs):
    records=[]
    verified=json.loads(Path('audit/verified.json').read_text('utf8'))
    assert len(verified)==len(refs)
    for i,t in enumerate(refs):
        authors,year,rest=re.split(r' \(('+YEAR+r')\) ',t,maxsplit=1)
        name=author_names(authors)
        title=rest.split('Available at:')[0].strip()
        if title.startswith('‘'):
            title=title[1:].split('’,')[0]
        else:
            title=title.split('. ')[0]
        link=EXTRA.get(i,'')
        label='出版社页面'
        if 'http' in rest:
            link='http'+rest.split('http',1)[1].split('(Accessed')[0].replace(' ','').rstrip('.')
            link=link.replace('/money//money/','/money/')
            link=re.split(r'\?(?:uid|srsltid|u_atoken)=',link)[0]
            label='文献原链'
        if 'doi.org/' in link:label='DOI 原文'
        if i in (99,139):label='原文 PDF'
        if i in (21,22,96):label='官方发布'
        if link:assert urlsplit(link).scheme in ('http','https') and urlsplit(link).hostname
        search='https://scholar.google.com/scholar?q='+quote(name.split(',')[0]+' '+title)
        review=verified[str(i)]
        assert review['original']==link and review['title']==name.split(',')[0]+' '+title,(i,title)
        records.append(dict(name=name,year=year,title=title,link=review['url'],
                            label=review['label'],search=search,review=review))
    return records

def patterns(records):
    options={}
    for i,r in enumerate(records):
        name=r['name']
        aliases={35:'Elder Glen',36:'Wu, Li, and Liu',57:'Jia and Li',
                 99:'of Statistics',100:'Ministry of Foreign Trade and Economic Cooperation',
                 147:'U.S. Department of Labour'}
        names=[name,aliases[i]] if i in aliases else [name]
        if ', ' in name and ' and ' in name:names.append(name.split(',')[0]+' et al.')
        for a in names:
            k=(a,r['year'])
            assert k not in options,k
            options[k]=i
    authors='|'.join(re.escape(a) for a in sorted({a for a,y in options},key=len,reverse=True))
    regex=re.compile(r"(?<![\w-])("+authors+r")(?:[’']s)?(?:,? \(|, )("+YEAR+r")(?!\w)")
    return regex,options

def matches(s,pattern):
    regex,options=pattern
    for m in regex.finditer(s):
        name,year=m.groups()
        if (name,year) not in options:continue
        end=m.end()
        if '(' in m[0]:
            suffix=re.match(r'(?:, pp?\. [\d–-]+)?\)',s[end:])
            if suffix:end+=suffix.end()
        yield m.start(),end,options[name,year],m.start(2)
        extra=re.match(r', ('+YEAR+r')\b',s[end:])
        if extra and (name,extra[1]) in options:
            yield end+2,end+extra.end(),options[name,extra[1]],end+2

def external(url,label,attrs=''):
    return f'<a href="{html.escape(url)}" target="_blank" rel="noopener noreferrer" {attrs}>{label}</a>'

def bibliography(i,s,records):
    r=records[i]
    review=r['review']
    links=''
    if r['link']:
        primary='class="readable"' if review['kind'] in ('PDF','网页阅读') else ''
        links=external(r['link'],r['label']+' ↗',primary)
    if review['backup']:
        label='DOI' if 'doi.org/' in review['backup'] else '原始来源'
        links+=external(review['backup'],label+' ↗')
    links+=external(r['search'],'谷歌学术 ↗','title="该站点可能限流或要求验证"')
    desc=s.split('Available at:')[0].strip()
    if '(Accessed' in s:
        desc+=' (Accessed'+s.split('(Accessed',1)[1]
    note=html.escape(review['note'])
    return (f'<span class="ref-text">{desc}</span>'
            f'<span class="ref-links">{links}</span>'
            f'<span class="ref-note">{note}</span>')

def annotate(en,zh,pattern,records):
    found=list(matches(en,pattern))
    def anchor(value,i):
        r=records[i]
        attrs=f'class="cite" data-ref="{i}" aria-haspopup="dialog" title="查看文献：{html.escape(r["title"])}"'
        return external(r['link'] or r['search'],value,attrs)

    # 译文可能漏译、重排或重复年份，仅在同段同年次数一致时对齐。
    years={}
    for m in re.finditer(r'(?<!\d)'+YEAR+r'(?![a-z0-9])',en):
        years.setdefault(m[0],[]).append(m.start())
    translated=[]
    for start,end,i,ypos in reversed(found):
        en=en[:start]+anchor(en[start:end],i)+en[end:]
        y=records[i]['year']
        candidates=list(re.finditer(r'(?<!\d)'+y+r'(?![a-z0-9])',zh))
        if len(candidates)==len(years[y]):
            m=candidates[years[y].index(ypos)]
            if re.search(r'[(（,，;；]\s*$',zh[:m.start()]):
                translated.append((*m.span(),i))
    for start,end,i in sorted(translated,reverse=True):
        zh=zh[:start]+anchor(zh[start:end],i)+zh[end:]
    return en,zh

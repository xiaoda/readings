"""在最终校订的段落上对齐。短语限定查找范围，旧注意力只提供位置线索。"""
import json
import re
from collections import defaultdict
from pathlib import Path
from align import terms
from annotations import annotations


def entries(name):
    for line in Path(__file__).with_name(name + '.txt').read_text('utf-8-sig').splitlines():
        key, values = line.rsplit(' ', 1)
        yield key, values.split('|')


# 候选来自本地模型的单词译法与本文中文的交集，只作备选，优先使用校订词表。
candidates = dict(entries('word-candidates'))
senses = dict(terms)
for keys, values in entries('senses'):
    for key in keys.split(','):
        senses[key] = values
phrases = defaultdict(list)
for phrase, meanings in entries('phrases'):
    words = phrase.split()
    phrases[words[0]].append((words, meanings))
for group in phrases.values():
    group.sort(key=lambda item: -len(item[0]))

grammar = {}
for line in """
the 定冠词，特指
a,an 不定冠词，一或一个
of 表所属或关联
at,in,on 表位置或时间
for 为了、对于
as 作为、如同
to 到、向，或引出不定式
with 与、用、具有
it 它，也可作形式主语
is,are,were,be,was,been,being 是，或构成时态、被动语态
but 但是
and 和、并且
have,has,had 有，或构成完成时
from 来自、从
that 那，或引导从句
this 这、这个
these 这些
those 那些
its 它的
by 由、通过
which 哪个，或引导从句
or 或者
i,me 我
not 不、没有
do,did,does 做，或作助动词
there 那里，或表示存在
he,him 他
she 她
his 他的
her 她、她的
if 如果、是否
than 比
into 进入、变成
about 关于、大约
who 谁，或引导从句
so 因此、如此
my 我的
such 这样的
under 在…之下
both 两者都
""".strip().splitlines():
    keys, gloss = line.split()
    for key in keys.split(','):
        grammar[key] = gloss


# 校订时用原文和译文片段作锚点，避免把段内意译泛化为全书的常用义。
reviewed = {
    'In the summer of 2020, an in-depth news report': [
        ('Youxuan', '祐萱'), ('Lai', '赖'), ('half a year', '半年'),
        ('upon learning about', '得知算法', '得知'),
        ('strict control and workers', '管得如此之严', '严'),
        ('control and workers', '管得如此之严', '管'),
        ('workers’ painful', '骑手的遭遇', '骑手'),
        ('painful experiences', '痛心'),
        ('public’s daily', '人们日常生活', '人们'),
    ],
    'Although the workload and pressures in big tech are harsh': [
        ('harsh, he still dreams', '工作负担重、压力大', '负担重、压力大'),
    ],
}


def checked_words(en, zh):
    hits = {}
    for anchor, rules in reviewed.items():
        if anchor not in en:
            continue
        for source, target, *part in rules:
            if en.count(source)!=1 or zh.count(target)!=1:
                raise ValueError(f'需复核词义对照：{source} → {target}')
            term = part[0] if part else target
            start = zh.index(target)+target.index(term)
            hits[en.index(source)] = (start,start+len(term))
    return hits


safe_single = set('我你他她们年天周月岁亿钱车马雾桥茶床江云梦病死组')

def vocabulary(word):
    if word in grammar:
        return []
    if word in senses or word in candidates:
        return senses.get(word) or candidates[word]
    if len(word)>4:
        for suffix, replacement in [('ies','y'),('ing',''),('ing','e'),('ed',''),('ed','e'),('es',''),('s','')]:
            if word.endswith(suffix):
                base = word[:-len(suffix)]+replacement
                if base in senses or base in candidates:
                    return senses.get(base) or candidates[base]
    return []


def sentence_ranges(en, zh, rows, words):
    """按译词锚点和长度对齐句组，允许中英文分句数量不同，不强制一一对应。"""
    # 英文缩写、引文作者缩写和小数点不是段内句界。
    starts = [0]
    for m in re.finditer(r'[.!?][”’"\x27)]*\s+(?=[“‘"\x27(]*[A-Z0-9])',en):
        if not re.search(r'\b(?:[A-Z]|Dr|Prof|Ms|Mr|Mrs|vs|al|e\.g|i\.e)$',en[:m.start()]):
            starts.append(m.end())
    ends = [0]+[m.end() for m in re.finditer(r'[。！？][”’」）]*',zh) if m.end()<len(zh)]+[len(zh)]
    starts.append(len(en))
    n,m = len(starts)-1,len(ends)-1
    if n==1 or m==1:
        return [(0,len(zh),0,len(en))]*len(rows)
    # 每个英文句子与各中文句子的共同实词。重复术语对区分句子的贡献较小。
    groups = [[] for _ in range(n)]
    i = 0
    for k,(a,b,_,_) in enumerate(rows):
        while i<n-1 and a>=starts[i+1]:
            i+=1
        groups[i].append(k)
    anchors = []
    for group in groups:
        clues = []
        for k in group:
            vals = [v for v in vocabulary(words[k]) if len(v)>1]
            if len(words[k])>2 and en[rows[k][0]:rows[k][1]] in zh:
                vals.append(en[rows[k][0]:rows[k][1]])
            hits = {j for j in range(m) if any(zh.find(v,ends[j],ends[j+1])>=0 for v in vals)}
            if hits and len(hits)<m:
                clues.append(hits)
        anchors.append(clues)
    # 动态规划：优先保留可靠句界；换序或拆句时把相邻句作为一个搜索范围。
    costs = {(0,0):0}
    prev = {}
    for i in range(n):
        for j in range(m):
            if (i,j) not in costs:
                continue
            for di,dj in [(1,1),(1,2),(2,1),(1,3),(3,1),(2,2),(n-i,m-j)]:
                u,v=i+di,j+dj
                if u>n or v>m:
                    continue
                lost = sum(1/len(hit) for clues in anchors[i:u] for hit in clues if hit.isdisjoint(range(j,v)))
                gap = abs((starts[u]-starts[i])*len(zh)/len(en)-(ends[v]-ends[j]))
                cost = costs[i,j]+lost+gap*.035+(di+dj-2)*1.45
                if cost < costs.get((u,v),float('inf')):
                    costs[u,v]=cost
                    prev[u,v]=i,j
    limits = [None]*len(rows)
    while n:
        i,j=prev[n,m]
        for group in groups[i:n]:
            for k in group:
                limits[k]=(ends[j],ends[m],starts[i],starts[n])
        n,m=i,j
    return limits


# 已逐句校订的段落不再根据相对距离猜测词义。每行由译文起始片段及
# 按原文顺序排列的词条组成：_ 连接词组，@2 指本句第二处，~ 表示省译说明。
proofs = json.loads(Path(__file__).with_name('alignment-1.1.json').read_text('utf8'))


def proofread(en,zh,pairs,lines):
    words = list(zip(*[iter(pairs)]*4, strict=True))
    result, hints, units, spans = [], [], [], []
    starts = [zh.index(prefix) for prefix,_ in lines]+[len(zh)]
    if starts[0] or starts!=sorted(set(starts)):
        raise ValueError(f'译文分句错位：{en[:40]}')
    i = 0
    for (_,line),lo,hi in zip(lines,starts[:-1],starts[1:],strict=True):
        for entry in line.split():
            source,_,note = entry.partition('~')
            source,_,target = source.partition('=')
            parts = source.split('_')
            selected = words[i:i+len(parts)]
            if [en[a:b] for a,b,_,_ in selected]!=parts:
                raise ValueError(f'原词错位：{entry}，{en[:40]} 第 {i+1} 词')
            a,b = selected[0][0],selected[-1][1]
            i += len(parts)
            if len(parts)>1:
                units.append((a,b))
            if target:
                term,_,rank = target.partition('@')
                term = term.replace('_',' ')
                positions = list(re.finditer(re.escape(term),zh[lo:hi]))
                if len(positions)<int(rank or 1):
                    raise ValueError(f'未找到译词：{entry}，{zh[lo:hi]}')
                match = positions[int(rank or 1)-1]
                x,y = lo+match.start(),lo+match.end()
            else:
                note = note or grammar[source.lower()]
                x,y = -lo-1,hi
            for start,end,_,_ in selected:
                result.extend((start,end,x,y))
                if note:
                    hints.append(f'{start}:{note}')
    if i!=len(words):
        raise ValueError(f'漏词：{en[words[i][0]:]}')
    # 年代、缩写的标点和数字也属于可点击范围。
    for m in re.finditer(r'\b(?:\d{2,4}s|U\.\s*S\.|e\.g\.)',en):
        units = [(a,b) for a,b in units if not (m.start()<=a<b<=m.end())]
        units.append(m.span())
    # 仅当人工词位完整覆盖词组时，才显示附加的词组释义。
    keys = [en[a:b].lower() for a,b,_,_ in words]
    for i,key in enumerate(keys):
        for group,values in phrases.get(key,()):
            j=i+len(group)
            if keys[i:j]!=group:
                continue
            coords=result[4*i:4*j]
            x,y=min(coords[2::4]),max(coords[3::4])
            if x>=0 and zh[x:y] in values:
                spans.extend((coords[0],coords[-3],x,y))
                break
    return result,spans,';'.join(hints),sorted(units)


def refine(en, zh, pairs, manual=False):
    for prefix,lines in proofs.items():
        if en.startswith(prefix):
            return proofread(en,zh,pairs,lines)
    rows = list(zip(*[iter(pairs)] * 4, strict=True))
    words = [en[a:b].lower().removesuffix('’s').removesuffix("'s") for a,b,_,_ in rows]
    matches = {}
    spans = []
    hints = []
    checked = checked_words(en,zh)
    corrections,notes,units = annotations(en,zh,rows)
    checked.update(corrections)
    limits = sentence_ranges(en,zh,rows,words)
    def region(i):
        lo,hi,left,right = limits[i]
        return lo,hi,lo+(rows[i][0]-left)*(hi-lo)/(right-left)

    def locate(values, mid, lo=0, hi=len(zh)):
        options = []
        for rank, term in enumerate(values):
            start = zh.find(term, lo, hi)
            while start >= 0:
                options.append((abs(start-mid) + rank * 3, -len(term), start, start+len(term)))
                start = zh.find(term, start+1, hi)
        return min(options)[2:] if options else None

    for i, (a,b,x,y) in enumerate(rows):
        if i in matches:
            continue
        for keys, values in phrases.get(words[i], ()):
            end = i+len(keys)
            if words[i:end] != keys:
                continue
            last = rows[end-1][1]
            if re.search(r'[,.;:!?]', en[a:last]):
                continue
            lo,hi,mid = region(i)
            if limits[i] != limits[end-1]:
                continue
            if manual:
                hit = locate(values,x,x,y)
                if hit:
                    spans.extend((a,last,*hit))
                    for j in range(i,end):
                        matches[j] = hit
                break
            hit = locate(values, x if lo<=x<hi and abs(x-mid)<35 else mid, lo,hi)
            if hit and abs(hit[0]-mid) < max(55, (hi-lo)*.5):
                spans.extend((a,last,*hit))
                for j in range(i,end):
                    matches[j] = hit
                break

    result = []
    claimed = defaultdict(list)
    for i,(a,b,x,y) in enumerate(rows):
        word = words[i]
        values = vocabulary(word)
        direct = values if word not in candidates else []
        lo,hi,mid = region(i)
        # 旧译文可能已经换序或拆句。仅用附近的位置估计消歧。
        pivot = x if lo<=x<hi and abs(x-mid)<35 else mid
        if x>=0 and zh[x:y] not in values:
            pivot = mid
        hit = None
        if a in checked or a in notes:
            hit = checked.get(a)
            if a in notes:
                hints.append(f'{a}:{notes[a]}')
        elif (i in matches or manual) and not (word in grammar and i not in matches and y-x>1):
            lo,hi = matches.get(i,(x,y))
            hit = locate(values,lo,lo,hi) or (lo,hi)
            if zh[lo:hi]=='外卖骑手' and word in ('food','delivery'):
                hit = (lo,lo+2)
            if zh[lo:hi]=='大厂梦' and word in ('tech','big'):
                hit = (lo,lo+2)
            if zh[lo:hi] in ('近年来','硅谷','香港'):
                hit = (lo,hi)
            if direct and zh[slice(*hit)] not in direct and word not in ('silicon','valley','years','recent'):
                hints.append(f'{a}:{direct[0]}')
        elif word not in grammar:
            radius = max(35, min(65, (hi-lo)*.42))
            values = [v for v in values if len(v)>1 or x>=0 and zh[x:y]==v or v in safe_single and zh.count(v,lo,hi)==1]
            if len(word)>1 and word.isascii():
                literal = re.search(r'(?<![a-zA-Z])'+re.escape(word)+r'(?![a-zA-Z])',zh[lo:hi],re.I)
                if literal:
                    values = [literal[0],*values]
            hit = locate(values, pivot,lo,hi)
            # 两侧重复次数一致时按出现次序消歧，防止多次指到同一个中文词。
            if hit and words.count(word)>1:
                term = zh[slice(*hit)]
                repeated = [k for k,w in enumerate(words) if w==word and limits[k]==limits[i]]
                if zh.count(term,lo,hi)==len(repeated):
                    starts = [lo+m.start() for m in re.finditer(re.escape(term),zh[lo:hi])]
                    start = starts[repeated.index(i)]
                    hit = (start,start+len(term))
            if hit and abs(hit[0]-mid)>radius and abs(hit[0]-pivot)>18 and not (
                    values and len(word)>=4 and words.count(word)==1 and abs(hit[0]-mid)<max(65,(hi-lo)*.55)):
                hit = None
        if hit and a not in checked and not manual:
            # 固定搭配优先于同句中孤立单词的近似匹配。
            claimed[word,hit].append((i not in matches,abs(hit[0]-mid),i))
            if zh[slice(*hit)].lower()==word and values and values[0].lower()!=word:
                hints.append(f'{a}:{values[0]}')
        if not hit:
            if a not in notes and (word in grammar or direct or candidates.get(word)):
                hints.append(f'{a}:{grammar.get(word) or (direct or candidates[word])[0]}')
            # 仅提供语境，绝不把整句冒充单词释义。
            hit = (-1,len(zh))
        result.extend((a,b,*hit))

    # 若原文重复而译文省略，只保留位置最贴近的实词；其余显示常用义和语境。
    for (word,hit), occurrences in claimed.items():
        if len(occurrences)<2:
            continue
        for standalone,_,i in sorted(occurrences)[1:]:
            if not standalone:
                continue
            result[4*i+2:4*i+4]=[-1,len(zh)]
            if vocabulary(word) and word!=zh[slice(*hit)].lower():
                hints.append(f'{rows[i][0]}:{vocabulary(word)[0]}')

    # 优先参考邻近实词，避免整句错位时指到上一句或把整段染色。
    for j in range(0,len(result),4):
        if result[j+2]>=0:
            continue
        nearby = [result[k+2] for d in (4,-4,8,-8,12,-12,16,-16)
                  if 0<=(k:=j+d)<len(result) and result[k+2]>=0 and limits[k//4]==limits[j//4]]
        pos = nearby[0] if nearby else int(region(j//4)[2])
        lo = max((m.end() for m in re.finditer('[。！？；]',zh[:pos])), default=0)
        end = re.search('[。！？；]',zh[pos:])
        hi = pos+end.end() if end else len(zh)
        if hi-lo>48:
            lo = max(lo,zh.rfind('，',lo,pos)+1)
            comma = zh.find('，',pos,hi)
            if comma>pos:
                hi = comma
        result[j+2:j+4] = [-lo-1,hi]
    return result, spans, ';'.join(dict.fromkeys(hints)), sorted(set(units.values()))

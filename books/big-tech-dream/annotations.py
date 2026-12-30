"""对照校订稿识别被 PDF 拆开的缩写、数值单位、人物和上下文义。"""
import re
from collections import defaultdict


def annotations(en, zh, rows):
    hits = {}
    notes = {}
    intervals = {}
    used = defaultdict(set)

    def assign(a,b,term='',note='',*,span=None):
        """一个原文区间可以包含多个旧查词位置。只标注译文中实际存在的字。"""
        if span is None and term:
            choices = [(m.start(),m.end()) for m in re.finditer(re.escape(term),zh)
                       if m.start() not in used[term]]
            if choices:
                span = min(choices,key=lambda p:abs(p[0]-len(zh)*a/len(en)))
                used[term].add(span[0])
        for start,end,_,_ in rows:
            if a<=start and end<=b:
                if span:
                    hits[start] = span
                if note:
                    notes[start] = note
                if a!=start or b!=end:
                    intervals[start] = (a,b)

    def literal(source,term,note=''):
        for m in re.finditer(r'(?<![A-Za-z])'+re.escape(source)+r'(?![A-Za-z])',en):
            assign(*m.span(),term,note)

    # 引文里的年份、页码和拉丁缩写不能拆成代词或独立单词。
    for m in re.finditer(r'\b(?:i\.\s*e\.|e\.\s*g\.)',en,re.I):
        example = m[0][0].lower()=='e'
        label = '例如' if example else '即，也就是'
        targets = r'例如|比如|(?<=[（，；])如' if example else r'也就是|即(?!使|便|将|时)'
        near = [t for t in re.finditer(targets,zh) if abs(t.start()-m.start()*len(zh)/len(en))<20]
        span = min(near,key=lambda t:abs(t.start()-m.start()*len(zh)/len(en))).span() if near else None
        tail = en[m.end():].lstrip(', ')
        for prefix,target,term in [
            ('40 interviews','相当于每名组员','相当于'), ('the unemployed','如失业者','如'),
            ('approval','包括审批','包括'), ('workload','包括工作量','包括'),
            ('campus recruitment','等方式','等'), ('consumers','服务提供者等','等'),
            ('self,','身份认同等','等'), ('in the Cayman','维尔京群岛等','等'),
            ('software','软件开发等','等'), ('gig workers','外卖骑手等','等'),
        ]:
            if tail.startswith(prefix) and target in zh:
                start = zh.index(target)+target.index(term)
                span = (start,start+len(term))
                break
        assign(*m.span(),note=label if not span or zh[slice(*span)]=='等' else '',span=span)
    for m in re.finditer(r'\b(?:non-)?R\s*&\s*D(?:-centred)?\b',en):
        term = '非研发' if m[0].startswith('non') else '以研发为中心' if m[0].endswith('centred') else '研发'
        assign(*m.span(),term,term if term not in zh else '')
    for m in re.finditer(r'\bU\.\s*S\.',en):
        tail = en[m.end():].lstrip()
        if '中美两国' in zh and tail.startswith('appeared'):
            assign(*m.span(),'中美两国','美国')
            continue
        term = '美元' if tail.startswith('dollar') else '赴美上市' if '赴美上市' in zh and (tail.startswith('stock') or '美国' not in zh) else '美国'
        assign(*m.span(),term,'美国' if term!='美国' or term not in zh else '')
    for m in re.finditer(r'\bp\.\s*(\d+|[ivx]+)\b',en):
        target = re.search(r'(?:第\s*'+m[1]+r'\s*页|p\.\s*'+m[1]+r'\b)',zh)
        assign(*m.span(),note='第 '+m[1]+' 页',span=target.span() if target else None)
    for m in re.finditer(r'\b(\d{4})([ab])\b',en):
        assign(*m.span(),m[0],'同一作者同年发表的第'+('一' if m[2]=='a' else '二')+'篇文献')
    for m in re.finditer(r'\b((?:19|20)?\d0)s\b',en):
        decade = m[1][-2:]
        targets = [t for t in re.finditer(r'(?:20\s*世纪\s*)?'+decade+r'\s*年代|'+m[1]+r'\s*年代',zh)]
        if m[1]=='2000':
            targets += list(re.finditer(r'21\s*世纪(?:初|头十年)|本世纪初',zh))
        nearest = min(targets,key=lambda t:abs(t.start()-m.start()*len(zh)/len(en)),default=None)
        if nearest:
            assign(*m.span(),span=nearest.span())
        else:
            assign(*m.span(),note=m[1]+' 年代')
    for m in re.finditer(r'\b(\d+)k\b',en):
        n = int(m[1])
        t = re.search(r'(?<![.\d])'+re.escape(f'{n/10:g}')+r'\s*万',zh)
        assign(*m.span(),note=f'{n:,} 千，即 {n*1000:,}',span=t.span() if t else None)

    for source,target in [
        ('Pun Ngai','潘毅'),('Wang Xing','王兴'),('shaoqian','烧钱'),('Geer','吉尔'),
        ('system-that','制度，也就是'),('JD.com','京东'),('Sina.com','新浪网'),
        ('Li Keqiang','李克强'),('late Qing','晚清'),('tong bao tong fen','统包统分'),
        ('Qing Chu Yu Lan','青出于蓝'),('Song of the Ordinary','凡人歌'),
        ('Chuanhe Jian','简川訸'),('Zhang Xiaolong','张小龙'),('Jiao Tong','交通'),
        ('Giga-Zone Housing','Giga 区房'),('Qiqi','琪琪'),('Na Juan','那隽'),
        ('Party B','乙方'),('Party A','甲方'),('Q&A','问答'),('Q Coin','Q 币'),
        ('p.m.','晚上'),('1st floor','一楼'),('C9','九校联盟'),('BU','事业部'),
        ('B2B','企业对企业'),('C2C','个人对个人'),('°C','摄氏度'),
        ('[E]very','每个'),('Böhm','Böhm'),('López','López'),
    ]:
        if source in en and target in zh:
            literal(source,target)
    if en.startswith('Na:'):
        assign(0,2,'那隽')
    if en.startswith('Li:'):
        assign(0,2,'李晓悦')
    if '那隽' in zh:
        for m in re.finditer(r"\bNa[’']s",en):
            assign(*m.span(),'那隽')
    if '高广辉' in zh or '为丈夫追讨' in zh:
        for m in re.finditer(r"\bGao(?:[’']s)?\b(?!,| Guanghui)",en):
            assign(*m.span(),'高广辉' if '高广辉' in zh else '丈夫')
    if '杨女士' in zh:
        literal('Yang','杨女士')
    if '招聘协调员' in zh:
        literal('RC','招聘协调员')
    if '服务和内容提供商' in zh:
        for name,term,meaning in [('SPs','服务','服务提供商'),('CPs','内容提供商','内容提供商')]:
            if name in en:
                start=zh.index('服务和内容提供商')+'服务和内容提供商'.index(term)
                assign(en.index(name),en.index(name)+len(name),note=meaning,span=(start,start+len(term)))
    if '风险投资' in zh:
        literal('VC','风险投资')
    if '缺维生素 D' in zh:
        literal('Vitamin D','维生素 D')
    if 'A、B、C 轮' in zh:
        for letter in 'ABCG':
            literal(letter,letter,'风险投资的融资轮次')
    if 'C 公司' in zh:
        for letter in 'ABC':
            literal(letter,letter,'公司代号')
    if '字节跳动' in zh and '“B”' in zh:
        literal('B','“B”','企业英文名称的首字母')
    if 'X 站' in zh:
        literal('X','X 站','车站代号')
    for source,target in [
        ('employer(s)','雇主'),
        ('QQ Games','QQ 游戏'),('Manus AI','Manus AI'),

    ]:
        if source in en:
            if target in zh:
                literal(source,target)
    if '[t]he' in en:
        literal('[t]he','','定冠词（引文调整了大小写）')
    # 正文中的机构名已翻译，引文作者仍保留英文，不能抢占彼此的位置。
    for name,translation in (('Microsoft Research Asia','微软亚洲研究院'),
                             ('China Securities Regulatory Commission','中国证券监督管理委员会'),
                             ('Burawoy','布若威')):
        for m in re.finditer(r'\b'+name+r'\b',en):
            target = name if re.match(r',\s*\d{4}',en[m.end():]) else translation
            if target in zh:
                assign(*m.span(),target)
    for name in ('O’Doherty','Carnegie','Barrett'):
        if name in en and name in zh:
            literal(name,name)
    if '实习生和 RC' in zh and 'RCs' in en:
        pos=zh.rindex('RC')
        a=en.index('RCs')
        assign(a,a+3,note='招聘协调员',span=(pos,pos+2))
    # 人名在中文中如已改用代词，定位到相应指代，不能跳到上一次出现的人名。
    for source,token,target,part in [
        ('including Lucia herself','Lucia','算上她自己','她'),
        ('Shaw had brought','Shaw','她带了','她'),
        ('pulled Shaw','Shaw','把她单独','她'),
        ('lectures to Shaw','Shaw','她在训话时','训话'),
        ('Tok resigned','Tok','她辞了职','她'),
        ('Coby deleted','Coby','他在当天删除','他'),
        ('Gao’s widow','Gao’s','丈夫去世后','丈夫'),
    ]:
        if source in en and target in zh:
            a=en.index(source)+source.index(token)
            pos=zh.index(target)+target.index(part)
            if source=='lectures to Shaw':
                assign(a,a+len(token),note='人名，译文在此省略了被训话者')
            else:
                assign(a,a+len(token),span=(pos,pos+len(part)))
    if '京 B' in zh:
        for m,t in zip(re.finditer(r'\bB\b',en),re.finditer(r'京\s*B',zh)):
            assign(*m.span(),note='北京摩托车牌照类别',span=t.span())
    # “自此”一段有多处意译和转类，不能把 code 当成名词或把 publicly 当成“公开地”。
    if en.startswith('Since then, research and discussions on Chinese platform workers'):
        for source,target in [
            ('Since then','此后'),('proliferate','日益增多'),
            ('researchers','研究者'),('investigate','考察'),('operations','运作'),
            ('accountabilities','责任'),('helps','参与'),('code','编程'),
            ('operate','运营'),('largely','很大程度上'),('overlooked','忽视'),
            ('receiving','对他们的关注与讨论'),('insufficient','远远不够'),
            ('publicly','公众'),('academically','学术界'),
        ]:
            literal(source,target)
        for source,target,part in [
            ('and discussions','研究和讨论','和'),('on Chinese','关于中国','关于'),
            ('and social','福利与社会保障','与'),('and tech','企业和科技','和'),
            ('and maintain','运营和维护','和'),('and discussion both','关注与讨论','与'),
            ('both publicly','无论公众','无论'),('and academically','还是学术界','还是'),
        ]:
            a=en.index(source)
            start=zh.index(target)+target.index(part)
            assign(a,a+len(source.split()[0]),span=(start,start+len(part)))
        for source,hint in [('who helps','引导定语从句，修饰科技从业者'),('to investigate','引出不定式，说明开始做什么'),
                            ('is largely','与过去分词连用，表示被动'),('and accountabilities','连接“运作”和“责任”，译文用顿号并列')]:
            notes[en.index(source)] = hint
        notes[en.index('receiving')]='受到、获得（此处译文调整了语序）'
    if en.startswith('Focusing on platform workers is a good starting point.'):
        # 意译的搭配整体定位，避免把 paying、point 等拆开后显示无关义项。
        for source,target in [
            ('Focusing on','关注'),('starting point','起点'),
            ('Subsequently','在此基础上'),('paying attention to','进一步关注'),
            ('and indeed','乃至'),('sustenance','持续运转'),
            ('backstage','幕后运作'),('critical','更具批判性'),
            ('holistic','更全面'),('powerful','更具解释力'),
        ]:
            literal(source,target)
        # 用上下文限定重复词和语序有变化的两个并列结构。
        for source,target,term in [
            ('is a good','是一个很好','是'),('a good','是一个很好','一个'),
            ('good starting','很好的起点','很好'),('enable','得以存在','得以'),
            ('existence','得以存在','存在'),('and sustenance','存在并持续运转','并'),
            ('can give','能让我们','能'),('give us','能让我们','让'),
            ('us a clearer','能让我们','我们'),('clearer','更清楚地理解','更清楚地'),
            ('understanding','更清楚地理解','理解'),('and of the system','以及这一制度','以及'),
            ('system itself','这一制度本身','制度'),('itself','这一制度本身','本身'),
            ('This will','这也将','这'),('will also','这也将','将'),('also provide','这也将','也'),
            ('a more','提供一个','一个'),('more powerful','更具解释力','更'),
            ('for the analysis','为分析数字劳动','为'),
        ]:
            a=en.index(source)
            start=zh.index(target)+target.index(term)
            assign(a,a+len(source.split()[0]),span=(start,start+len(term)))
        notes[en.index('who enable')]='引导定语从句，修饰前面的劳动者'
        notes[en.index('and critical')]='连接三个并列修饰语，译文用顿号分隔'
    return hits,notes,intervals

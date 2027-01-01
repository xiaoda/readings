"""构建后运行 python scripts/check_lookup.py，校验实际生成页的中英文坐标和典型词义。"""
from collections import Counter
from pathlib import Path
import json
import re

from bs4 import BeautifulSoup


def groups(data):
    return zip(*[iter(data)]*4, strict=True)


def main():
    root = Path(__file__).resolve().parents[1]
    page = root / 'public/books/big-tech-dream/index.html'
    doc = BeautifulSoup(page.read_text('utf8'), 'html.parser')
    gb,us = (json.loads(doc.select_one('#ipa-en-'+region).string) for region in ('gb','us'))
    assert (gb['labour'],us['labour'])==('ˈleɪbə','ˈleɪbər')
    assert (gb['market'],us['market'])==('ˈmɑːkɪt','ˈmɑːrkɪt')
    assert gb['driving']==us['driving']=='ˈdraɪvɪŋ'
    for ipa in (gb,us):
        assert all(v and '/' not in v and 'ɹ' not in v for v in ipa.values())
    abbreviations = doc.select('section a.abbr')
    assert abbreviations and not doc.select('section a a'), '简称链接缺失或嵌套链接'
    for a in abbreviations:
        assert a['href'].startswith('https://') and a['target']=='_blank'
        assert 'noopener' in a['rel'] and a['title'] and a['aria-label']
        assert a['data-note'] and a['data-meaning'] and a['data-full']
        assert a.text not in ('AM','USD','QQ','REDnote')
        if a.text=='PM':
            assert a['data-meaning']=='产品经理' and not str(a.previous_sibling).rstrip()[-1:].isdigit()
    refs=doc.select('.ref')
    assert len(refs)==180
    for ref in refs:
        assert ref.select_one('.ref-tools')['data-title']
        assert ref.select_one('a[href^="https://xueshu.baidu.com/s?wd="]')
        assert ref.select_one('a[href^="https://scholar.google.com/"]')
    for name in ('BBC','CNNIC'):
        for a in abbreviations:
            if a.text==name:
                year = a.find_next_sibling('a')
                assert 'cite' in year['class'] and year.text.isdigit()
    counts = Counter()
    examples = {
        'Ever since digital platforms': '自从',
        'state that is fragmented': '状态',
        'unstable, and precarious': '不稳定',
        'precarious (Jones': '缺乏保障',
        'systems and labour organisation of the professionals': '制度',
        'engaged in design, programming': '从事',
        'human beings are interconnected': '人与人',
        'develop a mature': '摸索出',
        'business model that could cover': '商业',
        'cover the huge costs': '负担',
        'extract surplus from user data': '攫取',
        'network with more, even countless': '建立联系',
        'leveraging the network effects': '借助',
        'amounts of activity data': '数量',
        'industrial capital to information': '产业',
        'underlying logic of capital accumulation': '底层',
        'driving or regulating forces': '推动',
        'regulating forces of the state': '调控',
        'forces of the state and government': '作用',
        'behind the wave of digitalisation': '背后',
        'power of venture capital and transnational': '影响力',
        'careful examination and analysis': '仔细',
        'examination and analysis. The work systems': '考察',
        'driving forces behind the development of platform capitalism': '动力',
        'driving to work, restricting': '开车',
        'examination or refuses to participate': '考试',
        'Focusing on platform workers': '关注',
        'starting point. Subsequently': '起点',
        'paying attention to the professionals': '进一步关注',
        'sustenance of digital platforms': '持续运转',
        'backstage of digital capitalism, and': '幕后运作',
        'powerful, holistic': '更具解释力',
        'holistic, and critical': '更全面',
        'critical perspective for the analysis': '更具批判性',
        'proliferate (Chen': '日益增多',
        'researchers start to investigate': '研究者',
        'investigate platform companies': '考察',
        'operations and accountabilities': '运作',
        'accountabilities (Zhang': '责任',
        'helps design, code': '参与',
        'code, operate': '编程',
        'operate and maintain platforms': '运营',
        'publicly and academically': '公众',
        'academically.': '学术界',
        'stakeholders and scholars': '利益相关者',
        'harsh, or even dangerous': '严苛',
        'harsh labour conditions': '严苛',
        'harsh labour control': '严苛',
        'harsh regulations': '严厉',
        'harsh word,': '重话',
        'harsh words online': '尖刻',
        'streaming into China': '涌入',
        'deskill?': '去技能化',
        'proliferated, raising': '日益增多',
        'standardise, control or deskill': '标准化',
        'measurable?': '可衡量',
    }
    checked = Counter()
    for index, node in enumerate(doc.select('section .en'), 1):
        en = node.get_text()
        zh = node.find_next_sibling(class_='zh').get_text()
        where = (index, en[:40])
        assert en and zh and 'data-pairs' in node.attrs, where
        assert not any(ord(c)>0xffff for c in en+zh), ('需转换 UTF-16 坐标', where)
        words = {}
        last = 0
        hints = [item.split(':',1) for item in node.get('data-hints','').split(';') if item]
        gloss = {int(a):meaning for a,meaning in hints}
        assert len(hints)==len(gloss), ('重复释义',where)
        for a,b,x,y in groups(json.loads(node['data-pairs'])):
            first = x if x>=0 else -x-1
            assert last<=a<b<=len(en) and 0<=first<y<=len(zh), (where,a,b,x,y)
            assert not re.search('[a-zA-Z]',en[last:a]), ('漏词',where,en[last:a])
            last = b
            words[a] = b
            counts['精确范围' if x>=0 else '释义与语境' if a in gloss else '仅语境']+=1
            for start, translation in examples.items():
                if en.startswith(start,a):
                    assert x>=0 and zh[x:y]==translation, (where,start,zh[first:y])
                    checked[start]+=1
        assert not re.search('[a-zA-Z]',en[last:]), ('漏词',where,en[last:])
        assert gloss.keys()<=words.keys(), where
        for a,b in json.loads(node.get('data-units','[]')):
            assert 0<=a<b<=len(en) and any(a<=k<words[k]<=b for k in words), where
        for a,b,x,y in groups(json.loads(node.get('data-phrases','[]'))):
            assert a in words and b in words.values() and 0<=x<y<=len(zh), where
            counts['短语']+=1
        if en.startswith('Focusing on platform workers'):
            locations = [(x,y) for a,b,x,y in groups(json.loads(node['data-phrases']))
                         if en[a:b]=='digital labour']
            assert locations == [m.span() for m in re.finditer('数字劳动', zh)] and len(locations)==2, where
        counts['段落和标题']+=1
    assert counts['仅语境']==0, '发现无词义或说明的查词位置'
    assert not examples.keys()-checked.keys(), examples.keys()-checked.keys()
    print(dict(counts), '语义回归样例',sum(checked.values()))


if __name__=='__main__':
    main()

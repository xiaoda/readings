"""按原文索引装配逐章译文。绝不以旧机译填补缺失段落。"""
import json
import re
from pathlib import Path

import align


def read(name):
    return json.loads(Path(name).read_text('utf-8-sig'))


def combine(*names):
    values = {}
    for name in names:
        data = read(name)
        if values.keys() & data.keys():
            raise ValueError(f'{name} 中存在重复的译文键')
        values.update(data)
    return values


def join_fragments(rows, plain, translations, alignment):
    """在原分段和缓存之上恢复整段，保留页码和旧编号迁移信息。"""
    groups = read('joined.json') + read('joined-34.json') + read('joined-56.json')
    merged = {}
    for item in groups:
        first = item['first']
        parts = [first, *item['rest']]
        candidates = (i for i, (_, _, s) in enumerate(rows) if plain(s) == first)
        start = next((i for i in candidates if
                      [plain(s) for _, _, s in rows[i:i+len(parts)]] == parts), None)
        if start is None:
            raise ValueError(f'未找到完整原文段落：{first[:80]}')
        group = rows[start:start+len(parts)]
        tag, page, _ = group[0]
        markup = []
        last = page
        for _, n, part in group:
            markup.append(('' if n == last else f'<span data-p="{n}"></span>') + part)
            last = n
        body = ' '.join(markup)
        text = plain(body)
        translations[text] = item['zh']
        align.jobs[text] = [sent for part in parts for sent in align.jobs[part]]
        alignment[text] = align.align(text, item['zh'])
        rows[start:start+len(parts)] = [[tag, page, body]]
        merged[text] = len(group)
    return merged


def revise():
    translations = combine('revisions.json', 'translation-34.json', 'translation-56.json', 'translation-79.json')
    align.load_attention()
    missing = translations.keys() - align.jobs.keys()
    if missing:
        raise ValueError(f'校订段落与对齐数据不匹配：{next(iter(missing))[:80]}')
    return translations, {en: align.align(en, zh) for en, zh in translations.items()}


def repair_quote(rows, plain, translations, alignment):
    """第 45 页跨块的文献引注被逐词翻译。保留两侧的词义对齐，按新坐标拼接。"""
    start = next(i for i, (_, page, s) in enumerate(rows)
                 if page == 45 and s.startswith('Second, research concerning'))
    parts = [plain(s) for _, _, s in rows[start:start + 12]]
    left, right = parts[0], parts[-1]
    middle = ' '.join(parts[1:-1])
    assert middle == 'Smith, 2024, p. 158). They manage to survive and rely'
    en = ' '.join(parts)
    prefix = translations[left] + ' Smith, 2024, p. 158）。他们设法维持生计，越来越多地'
    translations[en] = prefix + translations[right]
    pairs = alignment[left].copy()
    for word, term in zip(re.finditer(r'[A-Za-z]+', middle),
                          ['Smith', 'p.', '他们', '设法', '维持生计', '维持生计', '越来越多地', '依靠'], strict=True):
        offset = len(left) + 1
        zh = translations[en].index(term, len(translations[left]))
        pairs.extend((offset + word.start(), offset + word.end(), zh, zh + len(term)))
    dx, dy = len(en) - len(right), len(prefix)
    for x, y, u, v in zip(*[iter(alignment[right])] * 4, strict=True):
        pairs.extend((x + dx, y + dx, u + dy if u >= 0 else u - dy, v + dy))
    alignment[en] = pairs
    rows[start:start + 12] = [['p', 45, ' '.join(s for _, _, s in rows[start:start + 12])]]

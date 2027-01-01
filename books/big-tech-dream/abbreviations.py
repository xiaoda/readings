"""为正文、图表和书目括号中的简称添加释义链接，不改变查词文本偏移。"""
import html
import re
from pathlib import Path

terms = {}
for line in Path(__file__).with_name('abbreviations.txt').read_text('utf8').splitlines():
    key, full, meaning, url, note = line.split('|')
    if key in terms or not url.startswith('https://'):
        raise ValueError(line)
    terms[key] = full, meaning, url, note

aliases = {'ICTs':'ICT', 'PMs':'PM', 'LLMs':'LLM', 'WGCs':'WGC'}
names = sorted((terms.keys() | aliases.keys()),key=len,reverse=True)
token = re.compile(r'(?<![A-Za-z])(?:'+'|'.join(map(re.escape,names))+r')(?![A-Za-z])')


def annotate(markup):
    # “机构, 年份”原来整个都是文献链接。只把年份留给原引用，避免嵌套 a。
    markup = re.sub(r'(<a [^>]*class="cite"[^>]*>)(BBC|CNNIC)(, )(\d{4}</a>)',
                    r'\2\3\1\4', markup)
    depth = 0
    in_link = False

    def replace(m):
        nonlocal depth
        value = m[0]
        if value in ('(', '（'):
            depth += 1
        elif value in (')', '）'):
            depth = max(0,depth-1)
        elif depth and not in_link:
            key = aliases.get(value,value)
            if value=='PM' and re.search(r'\d\s*$',m.string[:m.start()]):
                return value
            full, meaning, url, note = terms[key]
            title = html.escape(f'{meaning} · {full}')
            return (f'<a class="abbr" href="{html.escape(url)}" target="_blank" '
                    f'rel="noopener noreferrer" title="{title}" '
                    f'aria-haspopup="dialog" data-meaning="{html.escape(meaning)}" '
                    f'data-full="{html.escape(full)}" data-note="{html.escape(note)}" '
                    f'aria-label="{value}：{title}">{value}</a>')
        return value

    # 只处理文本节点，不能在 href、title 或已有链接中插入标签。
    parts = re.split(r'(<[^>]+>)', markup)
    for i,part in enumerate(parts):
        if i%2:
            if part.startswith('<a '):
                in_link = True
            elif part=='</a>':
                in_link = False
        else:
            parts[i] = text_pattern.sub(replace,part)
    return ''.join(parts)


text_pattern = re.compile(r'[()（）]|'+token.pattern)

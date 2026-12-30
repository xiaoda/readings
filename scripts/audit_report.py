"""合并逐条请求结果和人工比对结果。运行 python scripts/audit_report.py 后重新生成阅读器。"""
import csv
from check_links import read,save,refs,P
from collections import Counter
src=read('src.json')
scholar=read('query.json')
oa=read('oa.json')
bad={33:'页面显示文章已下线',40:'书籍页面 404',75:'DOI 未找到',139:'MIT 文件 404',141:'政府网页 404'}
special={20:'未确认正文',36:'安全检测页',47:'跳转提示页',67:'需机构登录',69:'需脚本加载',101:'登录提示',125:'空页面',136:'仅有页面标题',153:'安全检测页',176:'安全检测页'}
def status(i):
 v=src.get(str(i),{})
 c=v.get('code')
 if not v:return '原无直达地址'
 if i in bad:return bad[i]
 if i in special:return special[i]
 return {200:'响应正常',403:'访问受限',429:'频率受限',None:'连接失败或超时'}[c]
def numbers(s):return {int(k) for k in s.split()}
full=numbers('2 5 11 12 14 19 29 38 42 44 45 46 53 59 61 73 79 81 87 106 117 118 127 135 137 140 147 151 162 168 170 173 174 178')
# 以公开书目中的零基序号关联已检查的候选地址。
choices={}
def use(batch,label,keys):
 tests=read(batch+'.json')
 for key in keys.split():
  i=int(key.split('-')[0])
  test=tests[key]
  assert test.get('code')==200,(i,test)
  if label.startswith('PDF'):assert test['title'].startswith('PDF')
  choices[i]=(test['url'],label)
use('oa2','PDF 全文','24-0 27-0 39-0 85-2 89-1 102-0 104-0 134-0 142-1 146-1 163-0')
use('alt','PDF 全文','28-0 62 97 158')
use('alt','PDF 其他版本','91-0')
use('alt','在线阅读 · 其他版本','90')
use('alt','在线阅读','18-1 55-0')
use('alt','期刊摘要','133-0')
use('more','PDF 全文','15-1 75-0 98-0 120-1 159-0 169-0')
use('more','书目信息','7-0 40-1 77-2 84-1')
use('more','在线阅读','69-0 176-0')
use('books','书目信息','4-1 8-0 34-0 54-1 64-0')
use('books','在线阅读','149-1 177-1')
use('other','在线阅读','20 67')
use('other','项目官网','93')
use('other','书目信息','48 88 92 94')
use('other','PDF 期刊合刊','150')
use('last','PDF 全文','52 86 123 131-p')
use('last','书目信息','13 49 50 63 125 148 160')
use('files2','PDF 作者稿','145')
use('attach','PDF 全文','23 116')
use('new','PDF 全文','31')
use('new','在线阅读','66 139 161')
use('new','同榜单报道','33')
use('extra','在线阅读','36')
use('extra','书目信息','71-a 129-a')
use('extra','相关官方资料','141')
use('finish','在线阅读','153 164 165')
use('finish','相关报道','43')
use('finish','书目信息','130')
use('finish','收录书目','112')
use('new','书目信息','80-a 122')
notes={33:'同一榜单的另一篇报道，并非原文。',93:'微软官方项目页，并非原年份招聘帖。',28:'ERIC 收录的研究报告版，可能与书籍版本不同。',90:'公开英译版，版本和页码可能不同。',91:'公开英译版，版本和页码可能不同。',150:'整期 PDF，已定位至文件第 64 页（刊页 60）。',139:'电子版与刊载版可能存在差异。',75:'澳大利亚国立大学出版社收录版。'}
# 有独立索引记录，但本机未直接确认可访问，不纳入通过数。
indexed={6:('oa2','6-0'),17:('alt','17-0'),57:('other','57'),72:('alt','72-1'),74:('alt','74-0'),83:('alt','83-0'),103:('books','103-0'),144:('books','144-2'),152:('books','152-1'),154:('books','154-0'),157:('books','157-0'),164:('other','164'),171:('books','171-0'),1:('more','1-1'),3:('last','3'),30:('last','30'),37:('oa2','37-0'),129:('more','129-1')}
notes[141]='原网页已失效，改列国家统计局同期就业回顾，非原文。'
notes[43]='同一项目的后续报道，并非原刊文章。'
notes[112]='收录该章节的书籍页面，并非章节全文。'
indexed[166]=('finish','166')
indexed[100]=('extra','100')
indexed[82]=('finish','82')
def report():
 final={}
 rows=[]
 for k,x in refs.items():
  i=int(k)
  orig=x['src']
  url=orig
  label='来源页'
  confirmed=status(i)=='响应正常'
  if i in full:label='在线阅读'
  if i==99:label='PDF 全文'
  if i in (21,22):label='报告发布页'
  if i in (66,126,128):label='可能需登录'
  if i in choices:
   url,label=choices[i]
   confirmed=True
   if i==150:url+='#page=64'
  elif i in indexed:
   b,key=indexed[i]
   url=read(b+'.json')[key]['url']
   label='候选来源 · 受限'
  elif i in bad or not orig:
   url='';label='仅检索'
  elif not confirmed:
   label='DOI · 受限' if 'doi.org' in url else '原链接 · 未确认'
  note=notes.get(i,'')
  if not confirmed:
   note='未确认可直接访问，可尝试其他检索。' if url else '未找到可核实的直达页。'
   if i==82:note='作者发表目录，未确认可访问。可检索「知识劳动中的文化资本重塑」。'
   if oa.get(k,{}).get('code')==200:note+=' DOI 有书目记录。'
  elif not note and not label.startswith(('PDF','在线阅读')):note='可打开来源页，未确认免费全文。'
  fallback=orig if orig and orig!=url and i not in bad and (status(i)=='响应正常' or 'doi.org/' in orig) else ''
  if i==165:fallback=read('finish.json')['165-a']['url']
  kind='PDF' if label.startswith('PDF') else '网页阅读' if label.startswith('在线阅读') else '信息页或相关资料' if confirmed else '访问待确认' if url else '仅检索'
  final[k]=dict(url=url,label=label,kind=kind,backup=fallback,note=note,original=orig,title=x['title'])
  rows.append([i+1,x['ref'],orig,src.get(k,{}).get('code',''),status(i),kind,label,url,note,x['query'],'429 限流' if k in scholar else '同站点限流，未继续请求'])
 save('verified.json',final)
 with open('引用链接核验.csv','w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f)
  w.writerow(['序号','参考文献','原地址','原 HTTP','首次检查','当前类别','按钮','当前首选链接','说明','学术检索地址','学术检索检查'])
  w.writerows(rows)
 print(Counter(v['kind'] for v in final.values()))
 for group in ['仅检索','访问待确认']:
  print(group,[i for i,x in final.items() if x['kind']==group])
 print('changed',sum(bool(x['url']) and x['url']!=x['original'] for x in final.values()))
if __name__=='__main__':report()

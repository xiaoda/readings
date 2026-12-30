"""从逐句翻译注意力生成已校对文本中的字符坐标，不修改原文或译文。"""
import json,re,difflib
from pathlib import Path
# 优先使用在对应句中实际出现的术语，尤其是经过人工改写的摘要和标题。
terms={}
for line in """
abstract 摘要
acknowledgements 致谢
introduction 导论|引言
chapter 章
literature 文献
review 综述
methodology 研究方法
appendix 附录
bibliography 参考文献
conclusions 结论
recent,years 近年来
discussions 讨论
working 工作|劳动
arrangement 工作制|安排
extremely,long 超长
hours 工时|小时
days 六天|天
week 每周
am 早九点
pm 晚九点
china 中国
hustle 拼命工作
culture 文化
silicon,valley 硅谷
proliferated 日益增多|激增
raising 引起|引发
public 公众
concern 关注|担忧
tech 科技|技术
workers,worker 从业者|劳动者|工人|员工
conditions 状况|条件
financial,finance 金融
capital 资本
market,markets 市场
competition 竞争
political,regulations 政策监管
streaming 流动
lifting 放宽
governmental,policies 政策|政府
round 一批又一批
stock 上市|股票
big,techs 大厂|大型
keep 仍不断
methods 半结构式深度访谈
life,courses 生命历程|阶段
lived 切身
three 三个
different 不同
analyses,discusses 分析|讨论
lpt 劳动过程理论
uncovered 揭示
careers 生命历程
research 研究|本文
based 以
then 接着|此后
discuss 讨论
unprotected 缺少法律与政策保护
overlooked 忽视
hidden 隐蔽
action 行动
laws 法律
contributes 有助于|提供
first 较早
usually 平常
mainland 内地
grand 壮阔
view,views 海景|眼前的一切
coasts 两岸
hong,kong 香港
fog 雾
dense 浓重
accountabilities 问责
attention 关注|重视
security 保障
proliferate 激增
understanding,understandings 理解|了解
subsequently 随后
staff 人员|员工
existence 存在
control 控制|管制
role 作用|角色
transformation 转型|变化|转变
conditions 条件|状况
gaokao 高考
precariat 不稳定
autonomy 自主权|自主性
algorithms 算法
precarity 不稳定
organisation,organization 组织
recruitment 招聘|征聘
solidarity 团结
overtime 加班
exploitation 剥削
entrepreneurial 创业
regime 体制|制度
commodification 商品化
hierarchy 层级
resistance 抗争|抵抗|反抗
constantly 不断
evolves 变化
labour,labor 劳动|劳工
process 过程
micro 微观
level 层面|水平
great 剧烈|巨大
fluctuations 波动
golden 黄金
age 年代|时代
transnational 跨国
industry 行业|产业
internet 互联网|因特网
companies,company 企业|公司
listed 上市
rushing 涌入|涌向
endeavouring 希望|努力
achieve 实现
upward 向上
mobility 流动
nevertheless 然而
impassioned 热切
dream,dreams 梦想|大厂梦
vanished 化为泡影|消逝
large-scale 大规模
layoffs 裁员
extreme 超长|极端
decreasing 日渐稀少|减少
promotion 晋升
opportunities 机会
intelligent 聪明
graduates 毕业生
top 顶尖
universities,university 大学
belief 信念
change 改变|变化
world 世界
inhumane 缺乏人性
oppressive 充满压迫
workplace 职场|工作场所
reality 现实
however 然而
research,study 研究
internship 实习
experiences 经历|经验
limited 有限
theory 理论
insights 研究|见解
learning 学习
educational 教育
sociology 社会学
examines,examine,examining 考察|研究
interns,intern 实习生
subjectivity 主体性|主观性
potential 潜在|可能
resistance 抗争|反抗|抵抗
making 形成
dashing 破灭
giants 巨头
in-depth 深度|深入
semi-structured 半结构式
interviews 访谈|面试
participant 参与式
observation 观察
netnography 网络民族志
social 社交|社会
media 媒体
platforms,platform 平台
comprehensive 全面
dynamic 动态
specifically 具体而言
analyses 分析
student,students 学生
full-time 全职
transformation 变化|转型
meanings 意义
knowledge 知识
production 生产
surplus 剩余
value 价值
icts 信息与通信技术
organisation 组织
power 力量|权力
agency 能动性
backstage 幕后
localisation 本土化
capitalism 资本主义
digital,digitalised 数字化|数字
grievances 不满
collective 集体
precarious 不稳定
employment 就业|雇佣
monopolised 垄断
technologies 技术
management 管理
bad 糟糕
day 今天|天
bridge 桥
foggy 起了雾
blurred 模糊不清
scorchingly 晒得人睁不开眼
bright 睁不开眼
gig 零工
non-compete,non-competition 竞业限制
agreement,agreements 协议
deskill 去技能化
icts,ict 信息与通信技术
resistance 反抗|抗争
recruitment 招聘
participation,participant 参与式
observation 观察
compensation 补偿|赔偿
liquidated 违约金
pinduoduo 拼多多
mobility 流动
knowledge 知识
internships 实习
courses,course 生命历程
platform,platforms 平台
activism 劳工行动
semi-structured 半结构式
""".strip().splitlines():
 keys,values=line.split()
 for k in keys.split(','):terms.setdefault(k,[]).extend(v for v in values.split('|') if v not in terms[k])
stop=set('a an the of at in on for as to with it is are were be was but also and have has had from that their this these its by which or i they been would can there not do did will he she his her if than more into those about how who what them so my our such when we where why through between under both may could other'.split())
def positions(raw,zh):
 # 标点、空格及修订前后的译词长度可能不同。
 raw=raw.translate(str.maketrans('.,:;()','。，：；（）'))
 seq=difflib.SequenceMatcher(None,raw,zh,autojunk=False)
 pos=[None]*len(raw)
 for op,a,b,c,d in seq.get_opcodes():
  if op=='equal':
   for j in range(a,b):pos[j]=(c+j-a,c+j-a+1)
  elif op=='replace' and b-a<=6 and d-c<=7:
   for j in range(a,b):pos[j]=(c,d)
 return pos

def align(text,zh):
 raw='';sentences=[];cursor=0
 for s in jobs[text]:
  x=text.find(s,cursor)
  if x<0: x=cursor
  cursor=x+len(s)
  y=len(raw)
  tokens=[]
  for piece,att in cache[s]:
   tokens.append((len(raw),len(raw)+len(piece),att))
   raw+=piece
  sentences.append((x,s,y,len(raw),tokens))
 pos=positions(raw,zh)
 bounds=[0]
 for _,_,lo,hi,_ in sentences[:-1]:
  rough=hi*len(zh)/max(1,len(raw))
  left=next((p[1] for p in reversed(pos[:hi]) if p),rough)
  cuts=[m.end() for m in re.finditer('[。！？!?]',zh) if m.end()>bounds[-1]]
  end=min(cuts,key=lambda v:abs(v-left),default=left)
  if abs(end-left)>12:end=left
  bounds.append(min(len(zh)-1,max(bounds[-1],int(end))))
 bounds.append(len(zh))
 data=[]
 for idx,(base,s,lo,hi,tokens) in enumerate(sentences):
  a,b=bounds[idx:idx+2]
  if a>=b:a,b=0,len(zh)
  for m in re.finditer(r"[A-Za-z]+(?:[-’'][A-Za-z]+)*",s):
   word=m[0].lower().removesuffix('’s').removesuffix("'s")
   if word in stop:
    data.extend((base+m.start(),base+m.end(),-a-1,b))
    continue
   options=[]
   for l,r,att in tokens:
    if not att:continue
    weight=sum(w for begin,end,w in att if begin<m.end() and end>m.start())
    if weight<.18 or weight<att[0][2]*.38:continue
    part=[v for v in pos[l:r] if v]
    if not part:continue
    u,v=part[0][0],part[-1][1]
    if u<a or v>b:continue
    while u<v and zh[u] in ' 的和与对在了“”‘’（），。、':u+=1
    while u<v and zh[v-1] in ' 的和与对在了“”‘’（），。、':v-=1
    if u<v and re.fullmatch('[一-鿿a-zA-Z0-9]+',zh[u:v]) and (v-u<=len(raw[l:r])+2 or zh[u:v] in terms.get(word,[])):
     options.append((weight,u,v))
   best=max(options,default=(0,0,0))
   mid=best[1] if best[0] else a+(b-a)*m.start()/len(s)
   direct=[]
   for term in terms.get(word,[])+[m[0]]:
    if len(term)<2 and term.isascii():continue
    direct.extend((abs(a+t.start()-mid),a+t.start(),a+t.end()) for t in re.finditer(re.escape(term),zh[a:b],re.I))
   if not direct and terms.get(word) and text in opening:
    for term in terms[word]:
     if zh.count(term)==1:
      direct.append((0,zh.index(term),zh.index(term)+len(term)))
      break
   if s[m.start():m.end()]!=text[base+m.start():base+m.end()]:continue
   if text in opening and word=='state':
    u,v=-a-1,b
   elif text in opening and word in ('markets','stock') and '赴美上市' in zh:
    u=zh.index('赴美上市')
    v=u+4
   elif direct:
    _,u,v=min(direct)
   elif best[0]>=.28:
    _,u,v=best
    for w,l,r in options:
     if w>=.4 and l<=v and r>=u and max(r,v)-min(l,u)<=8:u,v=min(l,u),max(r,v)
   else:
    u,v=a,b
    # 负起点表示只定位到句子而非单独译词。
    u=-u-1
   data.extend((base+m.start(),base+m.end(),u,v))
 return data

def load_attention():
 global jobs,cache,opening
 jobs,cache=json.loads(Path('.translation/attention.json').read_text('utf8'))
 opening=set(list(jobs)[1:6])

if __name__=='__main__':
 load_attention()
 zh=json.loads(Path('zh.json').read_text('utf8'))
 output={t:align(t,z) for t,z in zh.items()}
 print('words',sum(len(x)//4 for x in output.values()),'context',sum(i<0 for x in output.values() for i in x[2::4]))
 Path('alignment.json').write_text(json.dumps(output,ensure_ascii=False,separators=(',',':')),'utf8')

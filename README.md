# Readings

中英对照阅读书目。首页是 `public/index.html`，每篇作品有独立的阅读地址、资源、书签和阅读进度。本地和 Web 使用同一份静态文件，不再生成单文件副本。

## 阅读与部署

- 本地预览：在项目根目录运行 `python preview.py`，打开输出的 127.0.0.1 地址。已提交的页面无需重新构建。
- 离线阅读：复制整个 `public/`，用浏览器打开其中的 `index.html`。不要只复制单个 HTML。浏览器对本地文件的存储支持不一，建议日常使用固定的站点地址。
- Vercel：项目根目录为仓库根目录，框架 Other，使用 `vercel.json` 中的 `public` 输出目录，不在云端安装依赖或构建。提交源码时一起提交更新后的 `public/`。发布前检查全文及 PDF 的使用权限；仓库公开时，站点访问保护不能阻止从仓库下载。
- 进度按浏览器、站点和作品标识分别保存。更换域名、端口、设备或从本地文件切换到网站不会自动同步。

## 目录与构建

```text
books/<slug>/               每篇作品的元数据、正文或专用解析脚本
src/                        共用书目模板、阅读器、导航、查词
scripts/build.py            构建入口
public/index.html           自动生成的书目首页
public/books/<slug>/
  index.html                阅读页
  assets/                   该作品的 PDF 和图片（可选）
```

在项目根目录执行（Python 3.12）：

```sh
python scripts/build.py --catalog       # 仅更新书目，复用已生成的阅读页
python scripts/build.py big-tech-dream  # 只重建一篇，同时更新书目
python scripts/build.py                 # 重建所有作品，需要对应的本地材料
```

不要直接修改生成的 HTML。删除作品时同步移除对应的源码和发布目录，再更新书目；构建器不会自动删除其他目录。

## 增加一篇双语文章

例如新建 `books/my-essay/`，标识仅使用小写英文字母、数字和单连字符，发布后保持不变。

`book.json`：

```json
{
  "title": "My Essay",
  "author": "Author",
  "publisher": "Journal",
  "year": "2026",
  "category": "Essay",
  "chapters": ["Introduction"]
}
```

`body.html` 是可信的正文片段，不包含外层 section：

```html
<h2><span class="en">Introduction</span><span class="zh">引言</span></h2>
<p><span class="en">The first paragraph.</span><span class="zh">第一段。</span></p>
```

执行 `python scripts/build.py my-essay`。首页自动收录，不必修改其他作品。每章以 h2 开头，顺序与 chapters 对应；可用 h3 添加以 1.1 等编号开头的小节。可选字段包括 subtitle、pages、firstNumbered 和 lastNumbered（编号章节的首尾下标，从 0 起）。可按需提供 bio.html（含 id="bio" 的 details）、custom.js 和词义对齐数据（英文 span 的 data-pairs）。

复杂作品可用专属 `prepare.py` 替代 body.html。构建器在该作品目录运行脚本，传入 `--output` 和阅读页输出目录，读取标准输出的 UTF-8 正文片段。诊断信息请写到标准错误。需要原文按钮时，在元数据中设置 `"pdf": true`，脚本输出 assets/original.pdf，并在段落上标注 data-p 页码。只运行可信的作品脚本。

## 重新生成 Big Tech Dream

这篇论文的页码、表格裁剪、翻译和引文匹配均为专用规则，不适用于任意 PDF。仓库已有可阅读的页面；只有重新构建才需要准备本地材料。

1. 在根目录安装依赖：`python -m pip install -r requirements.txt`。
2. 从[岭南大学论文库](https://commons.ln.edu.hk/otd/277/)获取有权使用的 PDF，保存为 `books/big-tech-dream/pdf/Big tech dream.pdf`。
3. 下载 [Argos 英译中模型 1.9](https://argos-net.com/v1/translate-en_zh-1_9.argosmodel)，按 ZIP 解压到根目录的 `.translation/`，确认存在 `.translation/translate-en_zh-1_9/model/model.bin` 和模型目录下的 sentencepiece.model。
4. 按顺序运行：

```sh
cd books/big-tech-dream
python prepare.py --extract
python translate.py
cd ../..
python scripts/build.py big-tech-dream
```

已有本地 PDF 和作品目录中的 `.translation/attention.json` 时，只需最后一步。正文译文来自 `revisions.json`（前言、第一、二、八章）与 `translation-*.json`（其余章节），误拆段落的合并规则和译文在 `joined*.json`，图表、附录与文献题名分别在 `figures-*.json`、`titles-*.json`。校订时修改对应中文值，保留原文键。构建时重新计算词义位置，不以旧机译填充缺译。

引用核验结果是历史快照，不保证外部链接持续可用。audit_report.py 依赖未发布的本地核验记录，正常构建无需运行。

翻译模型使用 Argos 打包的 OPUS-MT（Jörg Tiedemann、Santhosh Thottingal，原模型 CC BY 4.0）。机器翻译和词义对齐仅供参考。

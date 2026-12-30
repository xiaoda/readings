# Readings

为岭南大学博士论文 *Big Tech Dream* 定制的单页阅读器，支持双语排版、词义联动、分章阅读、全文搜索、书签和文献导航。页码、图表裁剪和书目匹配针对这份 223 页的 PDF，不适用于任意 PDF。

## 本地构建

在线版产物已纳入 Git，可直接运行 `python preview.py --online`。如需重新构建，请在项目根目录使用 Python 3.12。仓库不包含翻译模型、独立的翻译与对齐数据或离线版 HTML。

1. 从[岭南大学论文库](https://commons.ln.edu.hk/otd/277/)获取 PDF，保存为 `pdf/Big tech dream.pdf`。
2. 安装依赖：`python -m pip install -r requirements.txt`。
3. 下载 [Argos 英译中模型 1.9](https://argos-net.com/v1/translate-en_zh-1_9.argosmodel)，按 ZIP 解压到 `.translation/`，确认有 `.translation/translate-en_zh-1_9/model/model.bin` 和同级模型目录下的 `sentencepiece.model`。
4. 依次执行：

```sh
python scripts/build.py --extract
python scripts/translate.py
python scripts/align.py
python scripts/build.py
```

翻译在本机完成。可在运行对齐前人工校订 `zh.json` 的译文值，保留英文键及顺序。为保护校订成果，已有译文时不会重新生成。只修改界面时仅需重新运行最后一步。

## 两种输出

默认同时生成两版，也可单独构建。以下命令都从项目根目录执行：

| 版本 | 单独构建 | 产物 | 本机预览 |
| --- | --- | --- | --- |
| 离线 | `python scripts/build.py --offline` | `index.html`，内嵌图表及 PDF，可直接打开 | `python preview.py` |
| 在线 | `python scripts/build.py --online` | `public/index.html` 和 `public/assets/`，图表和 PDF 按需加载 | `python preview.py --online` |

预览只监听本机，打开终端打印的地址。在线版须保留整个目录结构。书签、设置和阅读位置保存在当前浏览器中，不会跨设备或域名同步。

## 使用 Vercel 个人部署

两版都包含全文。`public/` 包含论文 PDF、译文和图表。仅在有权托管时部署。个人使用请使用私有仓库，Vercel 访问保护不会限制 GitHub 上的文件下载，禁止搜索引擎收录也不等于访问控制。

1. 在 Vercel 准备一个独立项目，选择 Other，根目录为项目根目录。先配置[部署保护](https://vercel.com/docs/deployment-protection)，确认覆盖预览和生产域名（All Deployments）。如果无法保护目标地址，请先保持本地使用。
2. 可关联包含 `public/` 的私有 Git 仓库自动部署。源码变更后，先在本地重建在线版，将更新后的 `public/` 一同提交并推送。若改用手动部署，安装 Vercel CLI 并登录，运行 `vercel link` 关联上述项目，再执行以下步骤。
3. 运行 `python scripts/build.py --online` 并预览。检查 `public/` 仅包含本次生成的首页、图表和 PDF。
4. 在项目根目录运行 `vercel deploy` 创建预览。用未登录窗口确认首页和 `/assets/original.pdf` 都受到保护，登录后验证阅读、图表及 PDF。确认后如需上线，再运行 `vercel deploy --prod` 并复查生产地址的保护。

`vercel.json` 跳过云端依赖安装和构建，只发布 `public/`。[.vercelignore](https://vercel.com/docs/deployments/vercel-ignore) 限制 CLI 上传范围。更新时重新在本地构建、预览和部署。

## 项目结构

- `src/`：两版共用的界面模板、章节导航和词义联动。
- `scripts/`：构建、翻译、词义对齐、引用匹配及维护脚本。
- `audit/verified.json`：引用来源配置。核验结果是历史快照，不保证外部链接持续可用。`scripts/audit_report.py` 依赖未发布的本地核验记录，正常构建不需运行。

翻译模型使用 Argos 打包的 OPUS-MT（Jörg Tiedemann、Santhosh Thottingal，原模型 CC BY 4.0）。机器翻译和词义对齐仅供参考。

# Readings

为岭南大学博士论文 *Big Tech Dream* 定制的离线单页阅读器，支持双语排版、词义联动、分章阅读、全文搜索、书签和文献导航。页码、图表裁剪和书目匹配针对这份 223 页的 PDF，不适用于任意 PDF。

## 本地构建

在项目根目录使用 Python 3.12。请自行获取有权使用的材料，仓库不包含论文、译文、翻译模型或生成的 HTML。

1. 从[岭南大学论文库](https://commons.ln.edu.hk/otd/277/)获取 PDF，保存为 `pdf/Big tech dream.pdf`。
2. 安装依赖：`python -m pip install -r requirements.txt`。
3. 下载 [Argos 英译中模型 1.9](https://argos-net.com/v1/translate-en_zh-1_9.argosmodel)，按 ZIP 解压到 `.translation/`，确认有 `.translation/translate-en_zh-1_9/model/model.bin` 和同级模型目录下的 `sentencepiece.model`。
4. 依次执行：

```sh
python build.py --extract
python translate.py
python align.py
python build.py
python preview.py
```

打开终端输出端口对应的 `http://127.0.0.1:端口/`，或直接打开生成的 `index.html`。生成文件内含作品全文，仅供本地使用，请勿公开上传。

翻译在本机完成。可在运行对齐前人工校订 `zh.json` 的译文值，保留英文键及顺序。为保护校订成果，已有译文时不会重新生成。只修改界面时只需运行 `python build.py`。

## 项目结构

- `reader.html.in`、`chapters.js`、`lookup.js`：界面、导航和词义联动。
- `citations.py`、`audit/verified.json`：引文匹配及来源配置。核验结果是历史快照，不保证外部链接持续可用。
- `check_links.py` 和 `audit_report.py`：维护用脚本。后者依赖未发布的本地核验记录，正常构建不需运行。

翻译模型使用 Argos 打包的 OPUS-MT（Jörg Tiedemann、Santhosh Thottingal，原模型 CC BY 4.0）。机器翻译和词义对齐仅供参考。

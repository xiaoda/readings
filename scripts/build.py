"""生成静态书目和阅读页；不传作品标识时构建全部作品。"""
import argparse
import html
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
SITE = ROOT / "public"


def read(path):
    return path.read_text(encoding="utf-8-sig")


def render(template, fields):
    return re.sub(r"@@([A-Z_]+)@@", lambda m: fields[m[1]], read(SRC / template))


def build_book(folder, meta, fields):
    output = SITE / "books" / folder.name
    output.mkdir(parents=True, exist_ok=True)
    if (folder / "prepare.py").exists():
        body = subprocess.check_output(
            [sys.executable, "prepare.py", "--output", str(output)], cwd=folder,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
        ).decode("utf8")
    else:
        body = read(folder / "body.html")
    if len(re.findall(r"<h2\b", body)) != len(meta["chapters"]) or not meta["chapters"]:
        raise ValueError(f"{folder.name}: 正文 h2 和章节列表不匹配")
    if meta.get("pdf") and not (output / "assets/original.pdf").is_file():
        raise FileNotFoundError(f"{folder.name}: 缺少 assets/original.pdf")
    nav = dict(titles=meta["chapters"], firstNumbered=meta.get("firstNumbered", 0),
               lastNumbered=meta.get("lastNumbered", len(meta["chapters"]) - 1))
    def ipa(region):
        if "data-pairs=" not in body:
            return "{}"
        entries = json.loads(read(SRC / f"ipa-en-{region}.json"))
        return json.dumps(entries, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")

    page = render("reader.html.in", {
        **fields, "BODY": body,
        "IPA_GB": ipa("gb"), "IPA_US": ipa("us"),
        "IPA_NOTICES": read(SRC / "ipa-notices.txt") if "data-pairs=" in body else "",
        "NAV": json.dumps(nav, ensure_ascii=False).replace("<", r"\u003c"),
        "BIO": read(folder / "bio.html") if (folder / "bio.html").exists() else "",
        "CUSTOM": read(folder / "custom.js") if (folder / "custom.js").exists() else "",
        "CHAPTERS": read(SRC / "chapters.js"), "LOOKUP": read(SRC / "lookup.js"),
        "HIDE_PDF": "" if meta.get("pdf") else "hidden",
        "HIDE_LOOKUP": "" if "data-pairs=" in body else "hidden",
    })
    (output / "index.html").write_text(page, encoding="utf8")
    print(f"books/{folder.name}/index.html")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slug", nargs="?", help="仅重建指定作品及书目")
    parser.add_argument("--catalog", action="store_true", help="仅更新书目")
    args = parser.parse_args()
    books = {p.parent.name: p for p in sorted((ROOT / "books").glob("*/book.json"))}
    if not books or (args.slug and args.slug not in books):
        parser.error("未找到作品，请检查 books/*/book.json")
    entries = []
    for slug, manifest in books.items():
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
            parser.error(f"无效作品标识：{slug}")
        meta = json.loads(read(manifest))
        fields = {k.upper(): html.escape(str(meta[k])) for k in
                  ("title", "author", "publisher", "year", "category")}
        fields.update(SLUG=slug, SUBTITLE=html.escape(meta.get("subtitle", "")).replace("\n", "<br>"),
                      NUMBER=f"{len(entries)+1:02}", PAGES=f" · {int(meta['pages'])} 页" if meta.get("pages") else "")
        if not args.catalog and (not args.slug or args.slug == slug):
            build_book(manifest.parent, meta, fields)
        if not (SITE / "books" / slug / "index.html").is_file():
            parser.error(f"请先构建 {slug}")
        entries.append(render("entry.html.in", fields))
    home = render("index.html.in", {"ENTRIES": "".join(entries), "COUNT": str(len(entries))})
    (SITE / "index.html").write_text(home, encoding="utf8")
    print(f"index.html ({len(entries)})")


if __name__ == "__main__":
    main()

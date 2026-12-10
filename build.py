import hashlib
import json
import re
import sys
from datetime import date
from html import escape
from pathlib import Path

from bs4 import BeautifulSoup
from weasyprint import HTML

DOCS = Path(__file__).resolve().parent / "docs"
PDFS = DOCS / "pdfs"
CATALOG = DOCS / "catalog.json"
EXCLUDED = {"LGNS-615"}

PDF_STYLE = """
@page {
    size: A4;
    margin: 19mm 17mm 21mm;
    @bottom-center { content: counter(page); font-size: 10pt; }
}
body { font: 11pt/1.75 'Noto Sans CJK KR', sans-serif; color: #162d28; }
h1 { font-size: 22pt; }
h2 { font-size: 13pt; color: #286248; break-after: avoid; }
p { white-space: pre-wrap; overflow-wrap: anywhere; }
"""

SITE_STYLE = """
* { box-sizing: border-box; }
body { margin: 0; background: #f6f5ef; color: #182e26; font: 17px/1.6 system-ui, sans-serif; }
main { max-width: 900px; margin: auto; padding: clamp(40px,8vw,110px) 24px; }
header { border-bottom: 3px solid #27533e; padding-bottom: 28px; }
h1 { font-size: clamp(32px,5vw,62px); line-height: 1.15; letter-spacing: -.06em; margin: 0; }
article { display: flex; align-items: center; justify-content: space-between; gap: 16px;
          border-bottom: 1px solid #b9c6ba; padding: 24px 0; }
time { color: #506458; font-size: 14px; }
h2 { font-size: 21px; margin: 4px 0; }
a { white-space: nowrap; color: white; background: #24573d; border-radius: 5px;
    padding: 9px 14px; text-decoration: none; }
@media(max-width: 540px) { article { align-items: start; flex-direction: column; } }
"""


def add_meeting(source, day, key, entries):
    if key in EXCLUDED:
        return

    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    filename = f"{day}-{key}.pdf"
    destination = PDFS / filename
    if entries.get(key, {}).get("source_hash") == digest and destination.is_file():
        return

    page = BeautifulSoup(source.read_text(encoding="utf-8"), "html.parser")
    heading = page.select_one("h1")
    main = page.select_one("main")
    if heading is None or main is None:
        raise ValueError(f"회의 본문을 찾지 못했습니다: {source.name}")

    title = heading.get_text(" ", strip=True)
    for element in main.select("details, script, style, button"):
        element.decompose()

    document = (
        f'<html lang="ko"><meta charset="utf-8"><style>{PDF_STYLE}</style>'
        f"<h1>{escape(title)}</h1><p>{day} · 한국어 회의록</p>{main}</html>"
    )
    HTML(string=document).write_pdf(destination)
    entries[key] = dict(title=title, day=day, file=filename, source_hash=digest)


def build():
    PDFS.mkdir(parents=True, exist_ok=True)
    entries = json.loads(CATALOG.read_text(encoding="utf-8")) if CATALOG.exists() else {}

    for key in EXCLUDED:
        entries.pop(key, None)
        for pdf in PDFS.glob(f"*-{key}.pdf"):
            pdf.unlink()

    if len(sys.argv) == 4:
        source, day, key = sys.argv[1:]
        add_meeting(Path(source), date.fromisoformat(day).isoformat(), key, entries)
    else:
        for source in sorted(Path(sys.argv[1]).glob("*/*.html")):
            if re.fullmatch(r"LGNS-\d+", source.stem):
                day = date.fromisoformat(source.parent.name).isoformat()
                add_meeting(source, day, source.stem, entries)

    CATALOG.write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")
    rows = []
    for item in sorted(entries.values(), key=lambda x: (x["day"], x["file"]), reverse=True):
        title = escape(item["title"])
        day = escape(item["day"])
        filename = escape(item["file"], quote=True)
        rows.append(
            f"<article><div><time>{day}</time><h2>{title}</h2></div>"
            f'<a download href="pdfs/{filename}">PDF 다운로드 ↓</a></article>'
        )

    index = (
        '<!doctype html><html lang="ko"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>LGNS 한국어 회의록 자료실</title><style>{SITE_STYLE}</style>"
        "<main><header><h1>LGNS 한국어 회의록 자료실</h1>"
        "<p>회의 날짜를 확인하고 한국어 전문을 PDF로 내려받으세요.</p></header>"
        + "".join(rows) + "</main></html>"
    )
    (DOCS / "index.html").write_text(index, encoding="utf-8")


if __name__ == "__main__":
    build()

import hashlib
from datetime import date
from html import escape
from pathlib import Path
import json
import re
import sys

from bs4 import BeautifulSoup
from weasyprint import HTML

ROOT = Path(__file__).resolve().parent / 'docs'
CSS = """
@page { size:A4; margin:19mm 17mm 21mm; @bottom-center {content:counter(page);font:10pt sans-serif;color:#526758}}
body{font:11pt/1.75 'Noto Sans CJK KR',sans-serif;color:#162d28;overflow-wrap:anywhere}
h1{font-size:22pt;line-height:1.45} h2{font-size:13pt;color:#286248;break-after:avoid}
time{color:#476459;font-weight:bold} article,section{border-top:.4pt solid #cbd8d0}
p{white-space:pre-wrap;orphans:2;widows:2} time+span{margin-left:8pt}
"""
def add(source, day, key, entries):
    page = BeautifulSoup(source.read_text(encoding='utf8'),'html.parser')
    heading = page.select_one('h1')
    main = page.select_one('main')
    if not heading or not main:
        raise ValueError(f'회의 본문 없음: {source.name}')
    title = heading.get_text(' ',strip=True)
    for element in main.select('details,script,style,button'):
        element.decompose()
    filename = f'{day}-{key}.pdf'
    dest = ROOT/'pdfs'/filename
    doc = f'<html lang="ko"><meta charset="utf-8"><style>{CSS}</style><h1>{escape(title)}</h1><p>{day} · 한국어 회의록</p>{main}</html>'
    HTML(string=doc).write_pdf(dest)
    entries[key] = dict(title=title,day=day,file=filename)
def build():
    catalog = ROOT/'catalog.json'
    entries = json.loads(catalog.read_text()) if catalog.exists() else {}
        entries.pop('LGNS-615', None)
    (ROOT / 'pdfs' / '2026-12-10-LGNS-615.pdf').unlink(missing_ok=True)
    if len(sys.argv)==4:
        add(Path(sys.argv[1]), date.fromisoformat(sys.argv[2]), sys.argv[3], entries)
    else:
        for file in sorted(Path(sys.argv[1]).glob('*/*.html')):
                        if file.stem != 'LGNS-615' and re.fullmatch(r'LGNS-\d+',file.stem):
                day = date.fromisoformat(file.parent.name).isoformat()
                digest = hashlib.sha256(file.read_bytes()).hexdigest()
                if entries.get(file.stem, {}).get('source_hash') != digest:
                    add(file,day,file.stem,entries)
                    entries[file.stem]['source_hash'] = digest
    catalog.write_text(json.dumps(entries,ensure_ascii=False,default=str,indent=2))
    rows = []
    for entry in sorted(entries.values(),key=lambda e:(str(e['day']),e['file']),reverse=True):
        href = 'pdfs/'+entry['file']
        rows.append(f'<article><div><time>{entry["day"]}</time><h2>{escape(entry["title"])}</h2></div><a download href="{href}">PDF 다운로드 ↓</a></article>')
    (ROOT/'index.html').write_text("""<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>LGNS 한국어 회의록 자료실</title><style>*{box-sizing:border-box}body{background:#f6f5ef;color:#182e26;font:17px/1.6 system-ui,sans-serif;margin:0}main{max-width:900px;margin:auto;padding:clamp(40px,8vw,110px) 24px}h1{font-size:clamp(32px,5vw,62px);letter-spacing:-.075em;line-height:1.15;margin:0 0 18px}header{border-bottom:3px solid #27533e;padding-bottom:28px}article{display:flex;align-items:center;justify-content:space-between;gap:16px;border-bottom:1px solid #b9c6ba;padding:24px 0}time{color:#506458;font-size:14px}h2{font-size:21px;margin:4px 0}a{white-space:nowrap;color:white;background:#24573d;border-radius:5px;padding:9px 14px;text-decoration:none}@media(max-width:540px){article{align-items:start;flex-direction:column}}</style><main><header><h1>LGNS 한국어 회의록 자료실</h1><p>회의 날짜를 확인하고 한국어 전문을 PDF로 내려받으세요.</p></header>"""+''.join(rows)+'</main></html>')
if __name__=='__main__':
    build()

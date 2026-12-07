#!/usr/bin/env python3
"""Gera as artes do Instagram do XCardon (JPEG 1080x1350) a partir de um JSON de post.

Uso:
  python3 scripts/render.py posts/2026-12-07-1030/post.json

O JSON tem:
{
  "slides": [
    {"type": "capa", "kicker": "BARBEARIAS", "title": "...", "subtitle": "..."},
    {"type": "texto", "title": "...", "body": "..."},
    {"type": "lista", "title": "...", "items": ["...", "..."]},
    {"type": "conversa", "title": "...", "messages": [{"from": "cliente", "text": "..."}, {"from": "xcardon", "text": "..."}]},
    {"type": "cta", "title": "...", "body": "..."}
  ]
}
As imagens saem na mesma pasta do JSON: slide-1.jpg, slide-2.jpg, ...
"""
import html
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
import base64


def _font(name):
    data = base64.b64encode((ROOT / "fonts" / name).read_bytes()).decode()
    fmt = "truetype" if name.endswith(".ttf") else "opentype"
    return f"url(data:font/{fmt};base64,{data}) format('{fmt}')"

BRAND = json.loads((ROOT / "brand.json").read_text(encoding="utf-8"))
C = BRAND["cores"]

W, H = 1080, 1350


def esc(t):
    # **trecho** vira destaque na cor de acento
    t = html.escape(t or "")
    parts = t.split("**")
    out = []
    for i, p in enumerate(parts):
        out.append(f'<span class="hl">{p}</span>' if i % 2 else p)
    return "".join(out).replace("\n", "<br>")


def logo_html():
    logo = ROOT / BRAND.get("logo", "logo.png")
    if logo.exists():
        data = base64.b64encode(logo.read_bytes()).decode()
        return f'<img class="logo-img" src="data:image/png;base64,{data}">'
    # X em pixels (provisório até o logo oficial entrar em brand/logo.png)
    grid = [
        "1000001",
        "0100010",
        "0010100",
        "0001000",
        "0010100",
        "0100010",
        "1000001",
    ]
    cells = []
    for r, row in enumerate(grid):
        for c, v in enumerate(row):
            if v == "1":
                op = 1 if (r + c) % 3 else 0.55
                cells.append(f'<i style="grid-row:{r+1};grid-column:{c+1};opacity:{op}"></i>')
    return f'<div class="px">{"".join(cells)}</div><span class="wordmark">XCARDON</span>'


CSS = f"""
@font-face {{ font-family: P; src: {_font('Poppins-Bold.ttf')}; font-weight: 700; }}
@font-face {{ font-family: P; src: {_font('Poppins-Medium.ttf')}; font-weight: 500; }}
@font-face {{ font-family: I; src: {_font('Inter-Regular.otf')}; font-weight: 400; }}
@font-face {{ font-family: I; src: {_font('Inter-SemiBold.otf')}; font-weight: 600; }}
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{ width:{W}px; height:{H}px; background:{C['fundo']}; color:{C['texto']}; font-family:I; overflow:hidden; }}
.card {{ position:relative; width:{W}px; height:{H}px; padding:96px 88px 0; display:flex; flex-direction:column; }}
.bg {{ position:absolute; inset:0; z-index:0;
  background:
    radial-gradient(900px 700px at 100% 0%, {C['acento']}22, transparent 60%),
    radial-gradient(700px 600px at 0% 100%, {C['acento2']}18, transparent 60%);
}}
.dots {{ position:absolute; right:64px; top:64px; display:grid; grid-template-columns:repeat(6,14px); gap:8px; z-index:0; }}
.dots i {{ width:14px; height:14px; background:{C['acento']}; display:block; }}
.content {{ position:relative; z-index:1; flex:1; display:flex; flex-direction:column; }}
.kicker {{ align-self:flex-start; font-family:P; font-weight:500; font-size:26px; letter-spacing:4px; color:{C['fundo']};
  background:{C['acento']}; padding:10px 22px; border-radius:6px; margin-bottom:44px; }}
h1 {{ font-family:P; font-weight:700; line-height:1.08; letter-spacing:-1.5px; }}
.capa h1 {{ font-size:92px; margin-top:auto; }}
.capa .sub {{ font-size:38px; line-height:1.4; color:{C['texto2']}; margin:40px 0 150px; max-width:860px; }}
.texto .content, .lista .content, .cta .content {{ justify-content:center; }}
.texto h1, .lista h1, .conversa h1, .cta h1 {{ font-size:72px; margin-bottom:56px; }}
.conversa .content {{ justify-content:center; }}
.body {{ font-size:44px; line-height:1.5; color:{C['texto2']}; }}
.hl {{ color:{C['acento']}; }}
ul {{ list-style:none; display:flex; flex-direction:column; gap:40px; }}
li {{ display:flex; align-items:center; gap:30px; font-size:44px; line-height:1.4; color:{C['texto2']}; }}
li b {{ flex:none; width:68px; height:68px; border-radius:10px; background:{C['acento']}1f; color:{C['acento']};
  font-family:P; font-weight:700; font-size:30px; display:flex; align-items:center; justify-content:center; }}
.chat {{ background:{C['chat_fundo']}; border:1px solid #ffffff14; border-radius:28px; padding:36px 32px; display:flex; flex-direction:column; gap:20px; }}
.chat .tag {{ align-self:center; font-size:22px; letter-spacing:3px; color:{C['texto2']}; opacity:.7; margin-bottom:6px; }}
.msg {{ max-width:80%; font-size:34px; line-height:1.4; padding:18px 24px; border-radius:22px; }}
.msg.cliente {{ align-self:flex-start; background:#ffffff12; border-top-left-radius:6px; }}
.msg.xcardon {{ align-self:flex-end; background:{C['acento']}; color:{C['fundo']}; border-top-right-radius:6px; }}
.msg small {{ display:block; font-family:P; font-weight:500; font-size:20px; letter-spacing:2px; opacity:.65; margin-bottom:6px; }}
.cta .btn {{ align-self:flex-start; margin-top:64px; font-family:P; font-weight:700; font-size:40px; color:{C['fundo']};
  background:{C['acento']}; padding:26px 44px; border-radius:16px; }}
.foot {{ position:relative; z-index:1; height:130px; display:flex; align-items:center; justify-content:space-between;
  border-top:1px solid #ffffff14; margin-top:40px; }}
.brand {{ display:flex; align-items:center; gap:18px; }}
.px {{ display:grid; grid-template-columns:repeat(7,7px); grid-template-rows:repeat(7,7px); gap:2px; }}
.px i {{ background:{C['acento']}; display:block; }}
.wordmark {{ font-family:P; font-weight:700; font-size:30px; letter-spacing:5px; }}
.logo-img {{ height:52px; }}
.site {{ font-size:26px; color:{C['texto2']}; }}
.count {{ font-family:P; font-weight:500; font-size:24px; color:{C['texto2']}; }}
"""


def slide_html(s, idx, total):
    t = s.get("type", "texto")
    inner = ""
    if s.get("kicker"):
        inner += f'<div class="kicker">{esc(s["kicker"])}</div>'
    if t == "capa":
        inner += f'<h1>{esc(s["title"])}</h1><div class="sub">{esc(s.get("subtitle",""))}</div>'
    elif t == "texto":
        inner += f'<h1>{esc(s["title"])}</h1><div class="body">{esc(s.get("body",""))}</div>'
    elif t == "lista":
        lis = "".join(f"<li><b>{i+1}</b><span>{esc(x)}</span></li>" for i, x in enumerate(s["items"]))
        inner += f'<h1>{esc(s["title"])}</h1><ul>{lis}</ul>'
    elif t == "conversa":
        msgs = "".join(
            f'<div class="msg {m["from"]}"><small>{"CLIENTE" if m["from"]=="cliente" else "XCARDON"}</small>{esc(m["text"])}</div>'
            for m in s["messages"]
        )
        inner += f'<h1>{esc(s["title"])}</h1><div class="chat"><div class="tag">SIMULAÇÃO</div>{msgs}</div>'
    elif t == "cta":
        inner += f'<h1>{esc(s["title"])}</h1><div class="body">{esc(s.get("body",""))}</div>'
        inner += f'<div class="btn">{esc(s.get("button", BRAND["cta_padrao"]))}</div>'
    dots = "".join(f'<i style="opacity:{0.15 + 0.12*((k*7)%6)}"></i>' for k in range(12))
    count = f'<span class="count">{idx}/{total}</span>' if total > 1 else f'<span class="site">{BRAND["site"]}</span>'
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{CSS}</style></head>
<body><div class="card {t}"><div class="bg"></div><div class="dots">{dots}</div>
<div class="content">{inner}</div>
<div class="foot"><div class="brand">{logo_html()}</div>{count}</div></div></body></html>"""


def main():
    spec_path = Path(sys.argv[1]).resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    slides = spec["slides"]
    out = []
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=BRAND.get("chrome", "/usr/bin/google-chrome"))
        pg = b.new_page(viewport={"width": W, "height": H})
        for i, s in enumerate(slides, 1):
            pg.set_content(slide_html(s, i, len(slides)), wait_until="load")
            pg.evaluate("document.fonts.ready")
            # Checagem de estouro: texto não pode passar da área útil
            overflow = pg.evaluate(
                "(() => { const c=document.querySelector('.content'); return c.scrollHeight > c.clientHeight + 2; })()"
            )
            if overflow:
                raise SystemExit(f"ERRO: o slide {i} tem texto demais e estourou a arte. Encurte o texto.")
            f = spec_path.parent / f"slide-{i}.jpg"
            pg.screenshot(path=str(f), type="jpeg", quality=90)
            out.append(f.name)
        b.close()
    print(json.dumps(out))


if __name__ == "__main__":
    main()

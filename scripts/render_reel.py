#!/usr/bin/env python3
"""Gera um Reels do XCardon (MP4 1080x1920, 30 fps, H.264 + faixa de áudio silenciosa) a partir de um JSON.

Uso:
  python3 scripts/render_reel.py posts/2026-12-14-1230/reel.json

O JSON tem:
{
  "scenes": [
    {"type": "gancho",   "kicker": "ESCRITÓRIOS", "title": "...", "subtitle": "..."},
    {"type": "conversa", "title": "...", "messages": [{"from": "cliente", "text": "..."}, {"from": "xcardon", "text": "..."}]},
    {"type": "texto",    "title": "...", "body": "..."},
    {"type": "lista",    "title": "...", "items": ["...", "..."]},
    {"type": "cta",      "title": "...", "body": "...", "button": "Teste no xcardon.com.br"}
  ]
}
Cada cena pode ter "dur" (segundos) para forçar a duração; sem isso, a duração é calculada pelo tamanho do texto.
Na conversa, as mensagens aparecem uma a uma, com "digitando..." antes de cada resposta do XCardon,
e o selo SIMULAÇÃO fica sempre visível.
Saídas na pasta do JSON: reel.mp4 e capa.jpg (capa = cena de gancho completa).
Use **trecho** para destacar palavras na cor de acento.
"""
import json
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render import BRAND, C, _font, esc, logo_html  # noqa: E402

W, H = 1080, 1920
FPS = 30
FADE = 0.3  # segundos de fade entre cenas
RATE = 4.2  # palavras lidas por segundo (ritmo do Reels)

CSS = f"""
@font-face {{ font-family: P; src: {_font('Poppins-Bold.ttf')}; font-weight: 700; }}
@font-face {{ font-family: P; src: {_font('Poppins-Medium.ttf')}; font-weight: 500; }}
@font-face {{ font-family: I; src: {_font('Inter-Regular.otf')}; font-weight: 400; }}
@font-face {{ font-family: I; src: {_font('Inter-SemiBold.otf')}; font-weight: 600; }}
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{ width:{W}px; height:{H}px; background:{C['fundo']}; color:{C['texto']}; font-family:I; overflow:hidden; }}
.bg {{ position:absolute; inset:0;
  background:
    radial-gradient(1000px 900px at 100% 0%, {C['acento']}22, transparent 60%),
    radial-gradient(900px 800px at 0% 100%, {C['acento2']}20, transparent 60%); }}
.dots {{ position:absolute; right:72px; top:250px; display:grid; grid-template-columns:repeat(6,14px); gap:8px; }}
.dots i {{ width:14px; height:14px; background:{C['acento']}; display:block; }}
/* área segura do Reels: evita o topo (~240px) e a base (~420px), onde ficam os botões do Instagram */
#scene {{ position:absolute; left:88px; right:88px; top:300px; bottom:470px; display:flex; flex-direction:column; justify-content:center; }}
.brandbar {{ position:absolute; left:88px; right:88px; bottom:330px; display:flex; align-items:center; justify-content:space-between; }}
.logo-img {{ height:56px; }}
.px {{ display:grid; grid-template-columns:repeat(7,7px); grid-template-rows:repeat(7,7px); gap:2px; }}
.px i {{ background:{C['acento']}; display:block; }}
.wordmark {{ font-family:P; font-weight:700; font-size:30px; letter-spacing:5px; }}
.brand {{ display:flex; align-items:center; gap:18px; }}
.site {{ font-size:28px; color:{C['texto2']}; }}
.kicker {{ align-self:flex-start; font-family:P; font-weight:500; font-size:30px; letter-spacing:4px; color:{C['fundo']};
  background:{C['acento']}; padding:12px 24px; border-radius:6px; margin-bottom:48px; }}
h1 {{ font-family:P; font-weight:700; line-height:1.08; letter-spacing:-1.5px; font-size:80px; margin-bottom:52px; }}
.gancho h1 {{ font-size:104px; }}
.sub {{ font-size:44px; line-height:1.4; color:{C['texto2']}; }}
.body {{ font-size:50px; line-height:1.45; color:{C['texto2']}; }}
.hl {{ color:{C['acento']}; }}
ul {{ list-style:none; display:flex; flex-direction:column; gap:40px; }}
li {{ display:flex; align-items:center; gap:30px; font-size:48px; line-height:1.35; color:{C['texto2']}; }}
li b {{ flex:none; width:72px; height:72px; border-radius:10px; background:{C['acento']}1f; color:{C['acento']};
  font-family:P; font-weight:700; font-size:32px; display:flex; align-items:center; justify-content:center; }}
.conversa h1 {{ font-size:66px; margin-bottom:40px; }}
.chat {{ background:{C['chat_fundo']}; border:1px solid #ffffff14; border-radius:30px; padding:34px 30px; display:flex; flex-direction:column; gap:22px; }}
.chat .tag {{ align-self:center; font-family:P; font-weight:500; font-size:26px; letter-spacing:4px; color:{C['fundo']};
  background:{C['texto2']}; padding:6px 18px; border-radius:6px; margin-bottom:4px; }}
.msg {{ max-width:84%; font-size:38px; line-height:1.38; padding:20px 26px; border-radius:24px; }}
.msg.cliente {{ align-self:flex-start; background:#ffffff14; border-top-left-radius:6px; }}
.msg.xcardon {{ align-self:flex-end; background:{C['acento']}; color:{C['fundo']}; border-top-right-radius:6px; }}
.msg small {{ display:block; font-family:P; font-weight:500; font-size:22px; letter-spacing:2px; opacity:.65; margin-bottom:6px; }}
.msg {{ position:relative; }}
.typing {{ position:absolute; right:0; top:0; white-space:nowrap; background:{C['acento']}33; color:{C['acento']}; font-size:30px; padding:14px 24px; border-radius:24px; border-top-right-radius:6px; }}
.btn {{ align-self:flex-start; margin-top:64px; font-family:P; font-weight:700; font-size:46px; color:{C['fundo']};
  background:{C['acento']}; padding:28px 48px; border-radius:18px; }}
"""

# Anima os elementos com data-in (aparece), data-out (some e libera espaço) conforme o tempo t da cena.
JS = """
window.setT = (t, dur, fade) => {
  const ease = x => 1 - Math.pow(1 - Math.min(Math.max(x, 0), 1), 3);
  document.querySelectorAll('[data-in]').forEach(el => {
    const a = parseFloat(el.dataset.in), o = el.dataset.out ? parseFloat(el.dataset.out) : 1e9;
    if (t < a || t >= o) { el.style.visibility = 'hidden'; return; }
    el.style.visibility = 'visible';
    const p = ease((t - a) / 0.4);
    el.style.opacity = p;
    el.style.transform = `translateY(${(1 - p) * 34}px)`;
  });
  document.querySelectorAll('.typing').forEach(el => {
    const n = 1 + Math.floor(t * 3) % 3; el.textContent = 'digitando' + '.'.repeat(n);
  });
  const fin = Math.min(t / fade, 1), fout = Math.min((dur - t) / fade, 1);
  document.getElementById('scene').style.opacity = Math.max(0, Math.min(fin, fout));
};
"""


def words(s):
    return len((s or "").replace("**", "").split())


def build_scene(s):
    """Devolve (html_interno, duração em segundos)."""
    t = s.get("type", "texto")
    parts, at = [], 0.2
    if s.get("kicker"):
        parts.append(f'<div class="kicker" data-in="{at}">{esc(s["kicker"])}</div>')
        at += 0.25
    parts.append(f'<h1 data-in="{at}">{esc(s.get("title", ""))}</h1>')
    read = at + 0.5 + words(s.get("title")) / RATE
    if t == "gancho":
        if s.get("subtitle"):
            parts.append(f'<div class="sub" data-in="{at + 0.5}">{esc(s["subtitle"])}</div>')
            read += words(s["subtitle"]) / RATE
        dur = max(3.0, read + 0.4)
    elif t == "texto":
        parts.append(f'<div class="body" data-in="{at + 0.8}">{esc(s.get("body", ""))}</div>')
        dur = read + words(s.get("body")) / RATE + 0.6
    elif t == "lista":
        lis, k = [], read
        for i, x in enumerate(s["items"]):
            lis.append(f'<li data-in="{k:.2f}"><b>{i + 1}</b><span>{esc(x)}</span></li>')
            k += 0.4 + words(x) / RATE
        parts.append(f'<ul>{"".join(lis)}</ul>')
        dur = k + 0.8
    elif t == "conversa":
        msgs, k = [], read - 0.3
        for m in s["messages"]:
            who = "CLIENTE" if m["from"] == "cliente" else "XCARDON"
            typing = ""
            if m["from"] == "xcardon":
                typing = f'<span class="typing" data-in="{k:.2f}" data-out="{k + 0.9:.2f}">digitando...</span>'
                k += 0.9
            msgs.append(f'<div class="msg {m["from"]}" data-in="{k:.2f}">{typing}<small>{who}</small>{esc(m["text"])}</div>')
            k += 0.5 + words(m["text"]) / RATE
        parts.append(f'<div class="chat"><div class="tag">SIMULAÇÃO</div>{"".join(msgs)}</div>')
        dur = k + 0.9
    elif t == "cta":
        parts.append(f'<div class="body" data-in="{at + 0.7}">{esc(s.get("body", ""))}</div>')
        parts.append(f'<div class="btn" data-in="{at + 1.3}">{esc(s.get("button", BRAND["cta_padrao"]))}</div>')
        dur = max(4.0, read + words(s.get("body")) / RATE + 1.5)
    else:
        raise SystemExit(f"ERRO: tipo de cena desconhecido: {t}")
    return f'<div class="{t}" style="display:flex;flex-direction:column">{"".join(parts)}</div>', float(s.get("dur", round(dur, 2)))


def page_html(inner):
    dots = "".join(f'<i style="opacity:{0.15 + 0.12 * ((k * 7) % 6)}"></i>' for k in range(12))
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{CSS}</style><script>{JS}</script></head>
<body><div class="bg"></div><div class="dots">{dots}</div>
<div id="scene">{inner}</div>
<div class="brandbar"><div class="brand">{logo_html()}</div><span class="site">{BRAND['site']}</span></div></body></html>"""


def main():
    spec_path = Path(sys.argv[1]).resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    out_dir = spec_path.parent
    mp4 = out_dir / "reel.mp4"
    scenes = [build_scene(s) for s in spec["scenes"]]
    total = sum(d for _, d in scenes)
    if total > 60:
        raise SystemExit(f"ERRO: o Reels ficou com {total:.0f}s (máximo 60). Encurte o texto.")

    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error",
         "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "mjpeg", "-i", "-",
         "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", str(FPS),
         "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", str(mp4)],
        stdin=subprocess.PIPE,
    )
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=BRAND.get("chrome", "/usr/bin/google-chrome"))
        pg = b.new_page(viewport={"width": W, "height": H})
        for i, (inner, dur) in enumerate(scenes, 1):
            pg.set_content(page_html(inner), wait_until="load")
            pg.evaluate("document.fonts.ready")
            pg.evaluate(f"setT({dur - FADE - 0.01}, {dur}, {FADE})")
            pg.evaluate("document.getElementById('scene').style.opacity = 1")
            overflow = pg.evaluate(
                "(() => { const c=document.getElementById('scene'); return c.scrollHeight > c.clientHeight + 2; })()"
            )
            if overflow:
                raise SystemExit(f"ERRO: a cena {i} tem texto demais e estourou a área segura. Encurte o texto.")
            if i == 1:
                pg.screenshot(path=str(out_dir / "capa.jpg"), type="jpeg", quality=90)
            for f in range(int(round(dur * FPS))):
                pg.evaluate(f"setT({f / FPS}, {dur}, {FADE})")
                ff.stdin.write(pg.screenshot(type="jpeg", quality=88))
        b.close()
    ff.stdin.close()
    if ff.wait() != 0:
        raise SystemExit("ERRO: o ffmpeg falhou ao gerar o vídeo.")
    print(json.dumps({"video": mp4.name, "capa": "capa.jpg", "segundos": round(total, 1)}))


if __name__ == "__main__":
    main()

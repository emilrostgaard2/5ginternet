#!/usr/bin/env python3
"""Henter selskabernes logoer fra deres egne sider og laver PNG-udgaver.

    python3 _build/hent_logoer.py

For hvert selskab i data/selskaber.json med 'logo_kilde':
  type "fil":    SVG-filen på url hentes, som den er.
  type "inline": siden på url hentes, og det første <svg> med det viewBox,
                 der står i 'viewbox', klippes ud (logoet i sidehovedet).
  type "symbol": SVG-spritet på url hentes, og <symbol id=...> laves om til en <svg>.

Logoet gemmes som assets/logo/<logo>. Findes filen allerede, røres den ikke.
Derefter får alle SVG-logoer en kvadratisk PNG på 800 x 800 med hvid baggrund i
assets/logo/png/<slug>.png, som produkt-schema bruger. Kræver cairosvg og Pillow.
"""
import io
import json
import os
import re
import sys
import urllib.request

ROD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = "Mozilla/5.0 (compatible; 5goverblik/1.0; +https://5goverblik.dk/om-siden/)"


def hent(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "da-DK"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def ren_svg(s):
    s = re.sub(r"<script.*?</script>", "", s, flags=re.S | re.I)
    s = re.sub(r"\son\w+=\"[^\"]*\"", "", s)
    if "xmlns=" not in s[:300]:
        s = s.replace("<svg", '<svg xmlns="http://www.w3.org/2000/svg"', 1)
    return s.strip()


def udtraek(k):
    tekst = hent(k["url"])
    if k["type"] == "fil":
        m = re.search(r"<svg.*</svg>", tekst, re.S)
        return m.group(0) if m else None
    if k["type"] == "inline":
        for m in re.finditer(r"<svg\b[^>]*>.*?</svg>", tekst, re.S):
            if f'viewBox="{k["viewbox"]}"' in m.group(0)[:400]:
                return m.group(0)
        return None
    if k["type"] == "symbol":
        m = re.search(r'<symbol[^>]*id="' + re.escape(k["id"]) + r'"[^>]*>(.*?)</symbol>', tekst, re.S)
        if not m:
            return None
        vb = re.search(r'viewBox="([^"]+)"', m.group(0)[:300])
        return f'<svg viewBox="{vb.group(1) if vb else "0 0 100 30"}">{m.group(1)}</svg>'
    return None


def png(svg_sti, ud):
    import cairosvg
    from PIL import Image
    raa = cairosvg.svg2png(url=svg_sti, output_width=1400)
    lg = Image.open(io.BytesIO(raa)).convert("RGBA")
    bbox = lg.getbbox()
    if bbox:
        lg = lg.crop(bbox)
    lg.thumbnail((640, 640))
    bg = Image.new("RGB", (800, 800), "#ffffff")
    bg.paste(lg, ((800 - lg.width) // 2, (800 - lg.height) // 2), lg)
    bg.save(ud)


def main():
    sel = json.load(open(os.path.join(ROD, "data", "selskaber.json"), encoding="utf-8"))["selskaber"]
    os.makedirs(os.path.join(ROD, "assets", "logo", "png"), exist_ok=True)
    fejl = 0
    for s in sel:
        sti = os.path.join(ROD, "assets", "logo", s["logo"])
        if not os.path.exists(sti) and s.get("logo_kilde"):
            try:
                svg = udtraek(s["logo_kilde"])
                if not svg:
                    raise RuntimeError("logoet blev ikke fundet på siden")
                open(sti, "w", encoding="utf-8").write(ren_svg(svg))
                print(f"Hentet {s['logo']} fra {s['logo_kilde']['url']}")
            except Exception as f:
                fejl += 1
                print(f"FEJL {s['slug']}: {f}")
                continue
        p = os.path.join(ROD, "assets", "logo", "png", f"{s['slug']}.png")
        if os.path.exists(sti) and sti.endswith(".svg") and not os.path.exists(p):
            try:
                png(sti, p)
                print(f"PNG {p}")
            except Exception as f:
                fejl += 1
                print(f"FEJL PNG {s['slug']}: {f}")
    return 1 if fejl else 0


if __name__ == "__main__":
    sys.exit(main())

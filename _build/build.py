#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bygger 5goverblik.dk som statiske HTML-sider.

    python3 _build/bredbaand.py   # henter 5G-tilbud fra Adtraction (kræver kanal-id)
    python3 _build/build.py       # bygger alle sider, sitemap, robots, .htaccess
    python3 _build/validate.py    # skal sige "Validering OK" før upload

Samme motor som fibernetoverblik.dk og telemobil.dk: data i data/, tekst og skabelon i _build/,
færdig HTML i roden. Alle tilbud står i HTML'en fra start.
"""
import datetime as dt
import hashlib
import html
import json
import os
import re
import struct
import sys

ROD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tekster as T  # noqa: E402


def laes(navn):
    with open(os.path.join(ROD, "data", navn), encoding="utf-8") as f:
        return json.load(f)


SITE = laes("site.json")
DOM = SITE["domaene"]
BASE = f"https://{DOM}"
I_DAG = dt.date.today()
I_DAG_ISO = I_DAG.isoformat()

MDR = ["januar", "februar", "marts", "april", "maj", "juni", "juli", "august",
       "september", "oktober", "november", "december"]


def maaned():
    return f"{MDR[I_DAG.month - 1]} {I_DAG.year}"


def dato(iso):
    d = dt.date.fromisoformat(iso)
    return f"{d.day}. {MDR[d.month - 1]} {d.year}"


def e(t):
    return html.escape(str(t), quote=True)


def gen(navn):
    return navn + "'" if navn[-1].lower() in "sxz" else navn + "s"


def kr(n):
    return f"{int(round(n)):,}".replace(",", ".")


# ---------------------------------------------------------------- data

SELSKABER = {s["slug"]: s for s in laes("selskaber.json")["selskaber"]}
UDEN_PRIS = laes("selskaber.json").get("uden_offentlig_pris", [])
FEED = laes("bredbaand.json")
MANUEL = laes("manuelle_priser.json")


def indlaes_tilbud():
    """Feedets 5G-tilbud + håndaflæste tilbud + rettelser. Udløbne poster tæller ikke."""
    ud = []
    for a in FEED.get("abonnementer", []):
        if a.get("teknologi") != "5g":
            continue
        a = dict(a)
        sel = SELSKABER.get(a["udbyder"], {})
        a["udbyder_navn"] = sel.get("navn", a["udbyder_navn"])
        a["provision"] = sel.get("provision", True)
        if sel.get("feed_note"):
            a["betingelse"] = sel["feed_note"]
        a["kilde_tekst"] = f"Pris fra {gen(a['udbyder_navn'])} datafeed hos Adtraction, hentet {dato(FEED['hentet'])}"
        a["kilde_url"] = None
        ud.append(a)
    for r in MANUEL.get("rettelser", []):
        if I_DAG_ISO > r["udloeber"]:
            continue
        for a in ud:
            if a["udbyder"] == r["udbyder"] and all(a.get(k) == v for k, v in r["match"].items()):
                if all(a.get(k) == v for k, v in r["saet"].items()):
                    continue
                if r["saet"].get("skjul"):
                    a["skjul"] = True
                a.update(r["saet"])
                a["kilde_tekst"] = f"Pris aflæst på {r['kilde']} {dato(r['aflaest'])}"
                a["kilde_url"] = r["url"]
    for t in MANUEL.get("tilbud", []):
        if I_DAG_ISO > t["udloeber"]:
            continue
        a = {k: v for k, v in t.items() if k not in ("robot_tekst",)}
        a["kilde_tekst"] = f"Pris aflæst på {t['kilde']} {dato(t['aflaest'])}"
        a["kilde_url"] = t["url"]
        ud.append(a)
    ud = [a for a in ud if not a.get("skjul")]
    for a in ud:
        # Partnerlink kun, når linket faktisk er et sporingslink fra Adtraction
        a["partnerlink"] = bool(a.get("provision", True) and a.get("link") and ("/t/t?" in a["link"] or "adtraction" in a["link"]))
        m = min(a.get("intro_mdr") or 0, 12) if a.get("intro_pris") else 0
        a["aar1"] = (a["intro_pris"] or 0) * m + a["pris"] * (12 - m) + (a.get("oprettelse") or 0)
        m6 = min(a.get("intro_mdr") or 0, 6) if a.get("intro_pris") else 0
        a["mdr6"] = (a["intro_pris"] or 0) * m6 + a["pris"] * (6 - m6) + (a.get("oprettelse") or 0)
    ud.sort(key=lambda a: (a["aar1"], 0 if a.get("provision", True) else 1, a["udbyder"], -a["ned"]))
    return ud


TILBUD = indlaes_tilbud()


def opdater_historik():
    """Skriver dagens 5G-priser ind i data/prishistorik.json (én måling pr. dag).
    Det er de priser, siden viser, altså feedet med rettelserne fra selskabernes egne sider.
    Dagens måling overskrives ved hver bygning, så den sidste kørsel på dagen tæller."""
    sti = os.path.join(ROD, "data", "prishistorik.json")
    try:
        h = json.load(open(sti, encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        h = {"maalinger": []}
    dato_feed = FEED.get("hentet")
    if dato_feed:
        h["maalinger"] = [m for m in h["maalinger"] if m["dato"] != dato_feed]
        h["maalinger"].append({"dato": dato_feed, "priser": {
            a["id"]: {"pris": a["pris"], "intro": a.get("intro_pris"), "mdr": a.get("intro_mdr") or 0, "udbyder": a["udbyder"]}
            for a in TILBUD}})
        h["maalinger"].sort(key=lambda m: m["dato"])
        json.dump(h, open(sti, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    return h


HIST = opdater_historik()


def aendringer(tid):
    """[(dato, (pris, intro, mdr))] hver gang tilbuddets pris ændrede sig."""
    ud = []
    for m in HIST["maalinger"]:
        v = m["priser"].get(tid)
        if not v:
            continue
        t = (v["pris"], v.get("intro"), v.get("mdr") or 0)
        if not ud or ud[-1][1] != t:
            ud.append((m["dato"], t))
    return ud


def kort_dato(iso):
    d = dt.date.fromisoformat(iso)
    return f"{d.day}. {MDR[d.month - 1][:3]}."


def historik_tekst(a):
    ae = aendringer(a.get("id", ""))
    if not ae:
        return ""
    if len(ae) == 1:
        return f"Prisen har ikke ændret sig siden {kort_dato(ae[0][0])}"
    d, (p, i, m) = ae[-1]
    pp = ae[-2][1][0]
    if p != pp:
        return f"Normalprisen ændret {kort_dato(d)} fra {kr(pp)} til {kr(p)} kr./md."
    return f"Kampagnen ændret {kort_dato(d)}"


def aar1_hist(v):
    m = min(v.get("mdr") or 0, 12) if v.get("intro") else 0
    return (v.get("intro") or 0) * m + v["pris"] * (12 - m)


def historik_maerke(a):
    """Mærke og lille graf ud fra de daglige målinger. Kun når feedets seneste pris er den, der vises."""
    tid = a.get("id", "")
    serie = [(m["dato"], m["priser"][tid]) for m in HIST["maalinger"] if tid in m["priser"]]
    if len(serie) < 5 or serie[-1][1]["pris"] != a["pris"] or (serie[-1][1].get("intro") or 0) != (a.get("intro_pris") or 0):
        return ""
    ys = [aar1_hist(v) for _, v in serie]
    nu, lo, hi = ys[-1], min(ys), max(ys)
    if lo == hi:
        kl, t = "n", f"Uændret siden {kort_dato(serie[0][0])}"
    elif nu == lo:
        kl, t = "g", f"Laveste pris siden {kort_dato(serie[0][0])}"
    else:
        d = max(serie[i][0] for i in range(len(ys)) if ys[i] == lo)
        kl, t = "r", f"{kr(nu - lo)} kr. dyrere end {kort_dato(d)}"
    W, H = 70, 18
    sp = hi - lo or 1
    pts = " ".join(f"{i * W / (len(ys) - 1):.1f},{H - 3 - (y - lo) * (H - 6) / sp:.1f}" for i, y in enumerate(ys))
    farve = {"g": "#4338ca", "n": "#7c83a0", "r": "#c2410c"}[kl]
    return (f'<span class="hm hm-{kl}"><svg viewBox="0 0 {W} {H}" width="{W}" height="{H}" aria-hidden="true">'
            f'<polyline points="{pts}" fill="none" stroke="{farve}" stroke-width="2"/></svg>{t}</span>')


def mindstepris(a):
    b = a.get("binding") or 0
    if not b:
        return None
    m = min(a.get("intro_mdr") or 0, b) if a.get("intro_pris") else 0
    return (a.get("intro_pris") or 0) * m + a["pris"] * (b - m) + (a.get("oprettelse") or 0)


def data_tekst(d):
    if d == "fri":
        return "Fri data"
    if isinstance(d, int):
        return f"{kr(d)} GB"
    return ""


def egenskaber(a):
    """Router og datagrænse: først selskabets egen side, så feedets fordele."""
    s = SELSKABER.get(a["udbyder"], {})
    f = s.get("fakta", {})
    ford = a.get("fordele") or []
    router = next((x for x in ford if "router" in x.lower()), "") or f.get("router") or ""
    router = re.sub(r"\s*-\s*Ubegr.*$", "", router).strip()
    data = data_tekst(a.get("data"))
    gratis_router = bool(router) and any(w in router.lower() for w in ("gratis", "lån", "inkl", "med i prisen", "0 kr"))
    return {"router": router, "data": data, "gratis_router": gratis_router, "f": f, "s": s}


def detaljer(a):
    g = egenskaber(a)
    f, s = g["f"], g["s"]
    io = lambda x: e(x) if x else '<span class="io">Ikke oplyst</span>'
    mp = mindstepris(a)
    def t24():
        m = min(a.get("intro_mdr") or 0, 24) if a.get("intro_pris") else 0
        return (a.get("intro_pris") or 0) * m + a["pris"] * (24 - m) + (a.get("oprettelse") or 0)
    if isinstance(a.get("data"), int):
        enh = ("Pris pr. GB efter kampagnen", f"{a['pris'] / a['data']:.2f}".replace(".", ",") + " kr.")
    else:
        enh = ("Pris pr. Mbit efter kampagnen", f"{a['pris'] / a['ned']:.2f}".replace(".", ",") + " kr.")
    kol = [
        ("Pris", [("Pris i bindingsperioden med oprettelse" if mp is not None else "Binding",
                   e(f"{kr(mp)} kr.") if mp is not None else "Ingen, du betaler kun for de måneder, du har det"),
                  (enh[0], e(enh[1])), ("Over 24 mdr. i alt", e(f"{kr(t24())} kr.")),
                  ("Efter kampagnen", e(f"{kr(a['pris'])} kr./md."))]),
        ("Udstyr og data", [("Router", io(g["router"])), ("Datagrænse", io(g["data"])), ("Hastighed hos selskabet", io(f.get("hastighed")))]),
        ("Kontrakt", [("Binding", f"{a['binding']} mdr." if a.get("binding") else "Ingen"), ("Opsigelse", io(f.get("opsigelse"))),
                      ("Oprettelse", f"{kr(a.get('oprettelse') or 0)} kr."), ("Mobilnet", io(s.get("net")))]),
        ("Levering og hjælp", [("Hastighed op til", f"{kr(a['ned'])}/{kr(a['op'])} Mbit/s"), ("Levering", io(f.get("levering"))),
                               ("Kundeservice", io(f.get("kundeservice"))), ("Bemærk", io(f.get("ekstra")))]),
    ]
    h = "".join(f'<div><p class="det-h">{hd}</p><dl>' + "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in l) + "</dl></div>" for hd, l in kol)
    kl = [e(a["kilde_tekst"])]
    if s.get("fakta_url"):
        kl.append(f'{kilde(s["fakta_url"], s["fakta_url"].split("/")[2].replace("www.", ""))} aflæst {dato(s["fakta_aflaest"])}')
    h += f'<p class="det-k">Kilder: {" og ".join(kl)}. »Ikke oplyst« betyder, at jeg ikke har fundet oplysningen på selskabets egen side.</p>'
    return h


def kampagne_slut(a):
    if not a.get("intro_pris"):
        return ""
    m = I_DAG.month - 1 + a["intro_mdr"]
    return f"Bestiller du i dag, gælder introprisen til omkring {MDR[m % 12]} {I_DAG.year + m // 12}"


def kampagne_slut_kort(a):
    if not a.get("intro_pris"):
        return "Ingen kampagne"
    m = I_DAG.month - 1 + a["intro_mdr"]
    return f"Ca. {MDR[m % 12]} {I_DAG.year + m // 12}"


SELSKABER_MED_TILBUD = sorted({a["udbyder"] for a in TILBUD})


def logo_str(fil):
    """Bredde ved 22 px højde, læst fra filen selv, så <img> får faste mål."""
    sti = os.path.join(ROD, "assets", "logo", fil)
    if fil.endswith(".svg"):
        s = open(sti, encoding="utf-8").read(600)
        m = re.search(r'viewBox="[\d.\-]+ [\d.\-]+ ([\d.]+) ([\d.]+)"', s)
        w, h = float(m.group(1)), float(m.group(2))
    else:
        b = open(sti, "rb").read(64)
        if b[12:16] == b"VP8X":
            w = int.from_bytes(b[24:27], "little") + 1
            h = int.from_bytes(b[27:30], "little") + 1
        elif b[12:16] == b"VP8 ":
            w, h = struct.unpack("<HH", b[26:30])
            w, h = w & 0x3FFF, h & 0x3FFF
        else:
            w, h = 100, 22
    return round(22 * w / h)


def logo(slug, hoejde=22):
    s = SELSKABER.get(slug)
    if not s or not s.get("logo") or not os.path.exists(os.path.join(ROD, "assets", "logo", s["logo"])):
        return ""
    hoejde = round(hoejde * s.get("logo_skala", 1))
    b = round(logo_str(s["logo"]) * hoejde / 22)
    return (f'<img class="logo" src="/assets/logo/{s["logo"]}" alt="{e(s["navn"])} 5G-internet" '
            f'width="{b}" height="{hoejde}" loading="lazy" decoding="async">')


# ---------------------------------------------------------------- byggesten

def filversion(rel):
    with open(os.path.join(ROD, rel), "rb") as f:
        return hashlib.sha1(f.read()).hexdigest()[:8]


NAV = [
    ("/", "Sammenlign"),
    ("/billigste-5g-internet/", "Billigste 5G"),
    ("/5g-internet-uden-binding/", "Uden binding"),
    ("/5g-udbydere/", "Udbydere"),
    ("/5g-router/", "5G-router"),
    ("/5g-hastighed/", "Hastighed"),
    ("/5g-daekning/", "Dækning"),
    ("/5g-internet-sommerhus/", "Sommerhus"),
]

FOD = [
    ("Sammenlign", [("/", "Sammenlign 5G-internet"), ("/billigste-5g-internet/", "Billigste 5G-internet"),
                    ("/5g-internet-uden-binding/", "5G-internet uden binding"), ("/5g-daekning/", "5G-dækning pr. postnummer"), ("/5g-internet-sommerhus/", "5G-internet i sommerhuset")]),
    ("Udbydere", [("/5g-udbydere/", "Alle 5G-udbydere"), ("/oister-5g-internet/", "Oister 5G-internet"), ("/3-5g-internet/", "3 5G-internet"),
                  ("/telmore-5g-internet/", "Telmore 5G-internet"), ("/hiper-5g-internet/", "Hiper 5G-internet"),
                  ("/norlys-5g-internet/", "Norlys 5G-internet"), ("/eesy-5g-internet/", "eesy 5G-internet"), ("/callme-5g-internet/", "Call me 5G-internet"),
                  ("/duka-5g-internet/", "Duka 5G-internet")]),
    ("Guides", [("/5g-router/", "5G-router og placering"), ("/5g-hastighed/", "5G-hastighed og data"), ("/5g-eller-fibernet/", "5G eller kabel?")]),
    ("Om", [("/om-siden/", "Om siden og metode"), ("/om-siden/#annoncer", "Annonceoplysning"), ("/privatliv/", "Privatliv og cookies")]),
]

SIDER = []        # (sti, titel) til sitemap
FAQ_SET = {}


def header(sti):
    links = "".join(
        f'<a href="{h}"{" aria-current=\"page\"" if h == sti else ""}>{e(t)}</a>' for h, t in NAV)
    return f"""<header class="top">
 <div class="w top-in">
  <a class="mærke" href="/" aria-label="5goverblik, forsiden"><svg class="mærke-ikon" viewBox="0 0 64 64" aria-hidden="true"><rect width="64" height="64" rx="16" fill="#4338ca"/><circle cx="28" cy="28" r="14" fill="none" stroke="#fff" stroke-width="5.5"/><path d="M38.5 38.5L50 50" stroke="#fff" stroke-width="6" stroke-linecap="round"/><path d="M22 33v-4M28 33v-9M34 33v-14" stroke="#ff8a5c" stroke-width="4" stroke-linecap="round"/></svg><span class="mærke-t">5g<span>overblik</span></span></a>
  <button type="button" class="menu-knap" aria-expanded="false" aria-controls="hovedmenu"><span class="menu-ik" aria-hidden="true"></span>Menu</button>
  <nav class="nav" id="hovedmenu" aria-label="Hovedmenu">{links}</nav>
 </div>
</header>"""


def soester(noegle):
    """Link til en af ejerens egne søstersider. Bruges kun i forfatterboksen på forsiden."""
    u = SITE["soestersider"][noegle]
    return f'<a href="{e(u)}" rel="noopener">{e(u.split("//")[1].strip("/"))}</a>'


def footer():
    kol = "".join(
        f'<div><p class="fod-h">{e(o)}</p><ul>' +
        "".join(f'<li><a href="{h}">{e(t)}</a></li>' for h, t in l) + "</ul></div>"
        for o, l in FOD)
    return f"""<footer class="fod" data-fast>
 <div class="w fod-in"><div class="fod-om"><p class="mærke mærke-lys"><svg class="mærke-ikon" viewBox="0 0 64 64" aria-hidden="true"><rect width="64" height="64" rx="16" fill="#4338ca"/><circle cx="28" cy="28" r="14" fill="none" stroke="#fff" stroke-width="5.5"/><path d="M38.5 38.5L50 50" stroke="#fff" stroke-width="6" stroke-linecap="round"/><path d="M22 33v-4M28 33v-9M34 33v-14" stroke="#ff8a5c" stroke-width="4" stroke-linecap="round"/></svg><span class="mærke-t">5g<span>overblik</span></span></p><p>5goverblik sammenligner udelukkende 5G-internet til hjemmet. Siden ejes af {e(SITE['firma'])}, {cvr_link()}. Ved hvert tilbud kan du se, om knappen er et annoncelink, som giver mig provision.</p></div>{kol}</div>
</footer>"""


def kort_svar(tekst):
    return f'<div class="kort-svar"><p><strong>Kort svar:</strong> {tekst}</p></div>'


def faqblok(spm, sti):
    FAQ_SET[sti] = [q for q, _ in spm]
    pkt = "".join(f'<details class="faq-p"><summary>{e(q)}</summary><div>{a}</div></details>' for q, a in spm)
    return f'<section class="faq" id="faq"><h2>Spørgsmål og svar</h2>{pkt}</section>'


def faq_jsonld(spm):
    return {
        "@context": "https://schema.org", "@type": "FAQPage",
        "mainEntity": [{"@type": "Question", "name": q,
                        "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"<[^>]+>", "", a)}}
                       for q, a in spm]}


def kilde(url, navn):
    return f'<a href="{e(url)}" rel="noopener" target="_blank">{e(navn)}</a>'


def annonce():
    return ('<p class="annonce" data-fast>Annonceoplysning: Knapper mærket »Annoncelink« giver mig provision, når du bestiller. '
            'Listen er sorteret efter, hvad tilbuddet koster det første år. Ved præcis samme pris kommer annoncøren først. '
            '<a href="/om-siden/#annoncer">Læs om annoncerne</a></p>')


def binding_tekst(m):
    return "Ingen" if not m else f"{m} mdr."


MAKS_AAR = max([a["aar1"] for a in TILBUD] or [1])


def _billigst(f):
    l = [a for a in TILBUD if f(a)]
    return min(l, key=lambda a: (a["aar1"], 0 if a.get("provision", True) else 1)) if l else None


BILLIGST = _billigst(lambda a: True)
BILLIGST_UB = _billigst(lambda a: not a.get("binding"))
BILLIGST_FRI = _billigst(lambda a: a.get("data") == "fri")


def knap_html(a, kort=False):
    s = SELSKABER.get(a["udbyder"], {})
    navn = a.get("udbyder_navn") or s.get("navn", a["udbyder"])
    if a.get("partnerlink"):
        return (f'<a class="knap" href="{e(a["link"])}" rel="sponsored nofollow noopener" target="_blank" '
                f'data-ud="{e(a["udbyder"])}">Se tilbud</a>' + ("" if kort else "<small>Annoncelink</small>"))
    under = f"Jeg får ikke provision fra {e(navn)}" if not a.get("provision", True) else f"Almindeligt link til {e(navn)}"
    return (f'<a class="knap knap-alm" href="{e(a["link"])}" rel="noopener" target="_blank">Gå til {e(navn)}</a>'
            + ("" if kort else f"<small>{under}</small>"))


def tilbudsraekke(a, skjult=False):
    s = SELSKABER.get(a["udbyder"], {})
    navn = a.get("udbyder_navn") or s.get("navn", a["udbyder"])
    lg = logo(a["udbyder"]) or f"<b>{e(navn)}</b>"
    side = (f'<a href="/{a["udbyder"]}-5g-internet/" aria-label="{e(navn)}, om selskabet">{lg}</a>' if s.get("side")
            else f'<span aria-label="{e(navn)}">{lg}</span>')
    maerke = ""
    if a is BILLIGST or a["aar1"] == BILLIGST["aar1"]:
        maerke = '<span class="maerke">Billigst første år</span>'
    elif a is BILLIGST_UB:
        maerke = '<span class="maerke">Billigst uden binding</span>'
    elif a is BILLIGST_FRI:
        maerke = '<span class="maerke">Billigst med fri data</span>'
    kil = (kilde(a["kilde_url"], a["kilde_tekst"]) if a.get("kilde_url") else e(a["kilde_tekst"]))
    note = f'. <span class="r-note">{e(a["betingelse"])}</span>' if a.get("betingelse") else ""
    bredde = max(8, round(100 * a["aar1"] / MAKS_AAR))
    skj = " hidden" if skjult else ""
    ks = kampagne_slut(a)
    ekstra = (historik_maerke(a) + (f'<span class="r-ekstra">{e(ks)}.</span> ' if ks else ""))
    g = egenskaber(a)
    mp = mindstepris(a)
    bnd = "Ingen" if not a.get("binding") else f'{a["binding"]} mdr.'
    if a.get("intro_pris"):
        md = f'<b class="tal">{kr(a["intro_pris"])} kr.</b><span class="r-u">i {a["intro_mdr"]} mdr., så {kr(a["pris"])} kr.</span>'
    else:
        md = f'<b class="tal">{kr(a["pris"])} kr.</b><span class="r-u">fast pris</span>'
    data = f'<b>{e(g["data"])}</b>' if g["data"] else '<span class="io">Ikke oplyst</span>'
    rtr = e(g["router"]) if g["router"] else "Router ikke oplyst"
    fri = 1 if a.get("data") == "fri" else 0
    beskriv = f"{a['navn']} · op til {kr(a['ned'])}/{kr(a['op'])} Mbit/s · {g['data'] or 'datagrænse ikke oplyst'} · {'ingen binding' if not a.get('binding') else str(a['binding']) + ' mdr. binding'}"
    return f"""<tr data-tilbud data-udbyder="{e(navn)}" data-beskriv="{e(beskriv)}" data-ned="{a['ned']}" data-binding="{a.get('binding') or 0}" data-aar="{a['aar1']}" data-pris="{a['pris']}" data-intro="{a.get('intro_pris') or 0}" data-mdr="{a.get('intro_mdr') or 0}" data-opr="{a.get('oprettelse') or 0}" data-prov="{1 if a.get('partnerlink') else 0}" data-navn="{e(a['navn'])}" data-op="{a['op']}" data-slut="{e(kampagne_slut_kort(a))}" data-data="{e(g['data'] or 'Ikke oplyst')}" data-fridata="{fri}" data-router="{1 if g['gratis_router'] else 0}" data-bind0="{0 if a.get('binding') else 1}" data-min="{mp if mp is not None else a['pris']}"{' class="foerst"' if a is BILLIGST else ''}{skj}>
 <td class="r-n"><label class="sml-v"><input type="checkbox" aria-label="Sammenlign {e(navn)} {e(a['navn'])}"><span class="nr tal">{{nr}}</span><span class="sml-txt">Sammenlign</span></label></td>
 <th scope="row" class="r-navn-c"><span class="r-navn"><span class="r-logo">{side}</span><small>{e(navn)} {e(a['navn'])}</small>{maerke}</span></th>
 <td class="r-c" data-l="Hastighed"><b class="tal">{kr(a['ned'])}/{kr(a['op'])}</b><span class="r-u">Mbit/s op til</span></td>
 <td class="r-c" data-l="Datagrænse">{data}</td>
 <td class="r-c" data-l="Pris pr. md.">{md}</td>
 <td class="r-c" data-l="Oprettelse/router"><b class="tal">{kr(a.get('oprettelse') or 0)} kr.</b><span class="r-u">{rtr}</span></td>
 <td class="r-c" data-l="Binding"><b>{bnd}</b></td>
 <td class="r-c r-aar"><span class="aar tal">{kr(a['aar1'])} kr.</span><span class="mb" aria-hidden="true"><i style="width:{bredde}%"></i></span></td>
 <td class="r-knap">{knap_html(a)}<button type="button" class="det-knap" aria-expanded="false">Detaljer</button></td>
</tr>
<tr class="r-kilde" data-kilde-for{skj}><td colspan="9">{ekstra}{kil}{note}</td></tr>
<tr class="r-det" hidden><td colspan="9"><div class="det">{detaljer(a)}</div></td></tr>"""


TABELLER_PAA_SIDE = {}


def tilbudstabel(liste, overskrift, sti, synlige=8, undertekst="", filtre=True, periodevaelger=True, adresse=False):
    """Højst to sammenligningsbokse pr. side. Alle rækker står i HTML'en;
    knapper og filtre fjerner/sætter kun hidden."""
    TABELLER_PAA_SIDE[sti] = TABELLER_PAA_SIDE.get(sti, 0) + 1
    if TABELLER_PAA_SIDE[sti] > 2:
        raise SystemExit(f"{sti}: mere end to sammenligningsbokse")
    tid = f"t{TABELLER_PAA_SIDE[sti]}"
    rk = "".join(tilbudsraekke(a, i >= synlige).replace("{nr}", str(i + 1), 1) for i, a in enumerate(liste))
    mere = (f'<div class="mere"><button type="button" class="vis-alle" data-vis="{tid}">Vis alle {len(liste)} tilbud</button></div>'
            if len(liste) > synlige else "")
    under = f'<p class="tab-under">{undertekst}</p>' if undertekst else ""
    chips = ""
    if filtre and len(liste) > 3:
        chips = ('<div class="chips" role="group" aria-label="Filtrér tilbud"><button type="button" class="on" data-f="alle">Alle</button>' +
                 ('<button type="button" data-f="ned:1000">1.000 Mbit/s</button>' if 0 < sum(a["ned"] >= 1000 for a in liste) < len(liste) else "") +
                 ('<button type="button" data-f="ub">Uden binding</button>' if any(not a.get("binding") for a in liste) and any(a.get("binding") for a in liste) else "") +
                 "</div>")
    vk = []
    for v, t, test in (("fridata", "Fri data", lambda a: a.get("data") == "fri"),
                       ("router", "Gratis router", lambda a: egenskaber(a)["gratis_router"]),
                       ("bind0", "Ingen binding", lambda a: not a.get("binding")),
                       ("opr0", "Gratis oprettelse", lambda a: not a.get("oprettelse"))):
        n = sum(1 for a in liste if test(a))
        if filtre and 0 < n < len(liste):
            vk.append(f'<label><input type="checkbox" data-v="{v}"> {t}</label>')
    vis_kun = (f'<div class="vis-kun" role="group" aria-label="Vis kun"><span>Vis kun</span>{"".join(vk)}</div>' if vk else "")
    sorter = ('<label class="sorter-l">Sortér efter <select class="sorter"><option value="aar">Pris i perioden</option>'
              '<option value="min">Pris i bindingsperioden</option><option value="pris">Pris efter kampagnen</option>'
              '<option value="t24">Pris over 24 mdr.</option><option value="ppm">Pris pr. Mbit</option>'
              '<option value="ned">Hastighed</option><option value="bind">Kortest binding</option></select></label>') if filtre else ""
    periode = ('<div class="periode" role="group" aria-label="Vis pris over"><span>Pris over</span>'
               '<button type="button" data-p="6">6 mdr.</button><button type="button" data-p="12" class="on">12 mdr.</button>'
               '<button type="button" data-p="24">24 mdr.</button></div>') if periodevaelger else ""
    return f"""<section class="sammenligning boks-hvid" data-sammenligning id="{tid}">
 <div class="lh"><div><h2>{overskrift}</h2>{under}</div>{chips}</div>
 {tabel_adr(tid + "-adr") if adresse else ""}
 <div class="vaerktoej">{periode}{sorter}</div>
 {vis_kun}
 {annonce()}
 <div class="adr-bjaelke" hidden></div>
 <table class="tilbud">
  <thead><tr><th scope="col"><span class="sr">Placering</span>#</th><th scope="col">Udbyder</th><th scope="col">Hastighed</th><th scope="col">Datagrænse</th><th scope="col">Pris pr. md.</th><th scope="col">Oprettelse/router</th><th scope="col">Binding</th><th scope="col" class="aar-h">Første år</th><th scope="col"><span class="sr">Bestil</span></th></tr></thead>
  <tbody>{rk}</tbody>
 </table>
 {mere}
</section>"""


def vinderkort():
    """Tre kort over listen. Kun beregnet ud fra data."""
    valg = [("Billigst første år", BILLIGST, None), ("Billigst med fri data", BILLIGST_FRI, None),
            ("Billigst uden binding", BILLIGST_UB, "Kan opsiges løbende")]
    set_, ud = [], []
    for lbl, a, ekstra in valg:
        if not a or a in set_:
            continue
        set_.append(a)
        spar = (a["pris"] - a["intro_pris"]) * min(a["intro_mdr"], 12) if a.get("intro_pris") else 0
        linje2 = ekstra or (f"Introprisen sparer {kr(spar)} kr. det første år" if spar else f"Oprettelse {kr(a.get('oprettelse') or 0)} kr.")
        md = f"{kr(a['intro_pris'])} kr./md. i {a['intro_mdr']} mdr." if a.get("intro_pris") else f"{kr(a['pris'])} kr./md."
        dt = data_tekst(a.get("data")) or "datagrænse ikke oplyst"
        ud.append(f"""<div class="vk"><p class="vk-lbl">{e(lbl)}</p><div class="vk-logo">{logo(a['udbyder'], 26) or '<b>' + e(a['udbyder_navn']) + '</b>'}</div>
<p class="vk-pris"><span class="serif">{kr(a['aar1'])} kr.</span> første år</p>
<p class="vk-u">{e(dt)} · {md}<br>{binding_tekst(a.get('binding')) if a.get('binding') else 'Ingen'} binding · {e(linje2)}</p>
<div class="vk-cta">{knap_html(a, kort=True)}<a class="lnk" href="#t1">Se alle</a></div></div>""")
    return f'<div class="vinder">{"".join(ud)}</div>'


ORG = {"@type": "Organization", "@id": BASE + "/#org", "name": SITE["firma"], "url": BASE + "/",
       "identifier": {"@type": "PropertyValue", "propertyID": "CVR", "value": SITE["cvr"]},
       "founder": {"@type": "Person", "name": SITE["ejer"]},
       "sameAs": [f"https://datacvr.virk.dk/enhed/virksomhed/{SITE['cvr']}"]}
PERSON = {"@type": "Person", "@id": BASE + "/om-siden/#emil", "name": SITE["ejer"], "url": BASE + "/om-siden/#emil",
          "worksFor": {"@type": "Organization", "name": SITE["firma"]}}


VD_IKON = {
    "hast": '<path d="M12 14l4-4"/><path d="M3.3 19a10 10 0 1 1 17.4 0"/>',
    "net": '<circle cx="12" cy="5" r="2"/><circle cx="5" cy="19" r="2"/><circle cx="19" cy="19" r="2"/><path d="M12 7v5M12 12l-6 5M12 12l6 5"/>',
    "kal": '<rect x="3" y="4" width="18" height="17" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>',
    "laas": '<rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
    "kvit": '<path d="M6 2h12v20l-3-2-3 2-3-2-3 2z"/><path d="M9 7h6M9 11h6M9 15h4"/>',
    "hus": '<path d="M3 11 12 3l9 8"/><path d="M5 10v10h14V10"/><path d="M10 20v-5h4v5"/>',
    "kort": '<path d="M9 3 3 6v15l6-3 6 3 6-3V3l-6 3z"/><path d="M9 3v15M15 6v15"/>',
    "skovl": '<path d="M14 4l6 6"/><path d="M17 7 8 16"/><path d="M5 13l6 6-3 3-6-6z"/>',
    "pil": '<path d="M4 7h13l-3-3M20 17H7l3 3"/>',
    "boks": '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>',
}


def vd(id_, ik, titel, teaser, tal, indhold, kilder):
    """Videns-dropdown: svar i første linje, data og kilder. Ikke FAQ."""
    return (f'<details class="vd" id="{id_}"><summary class="vd-s"><span class="vd-ik" aria-hidden="true"><svg viewBox="0 0 24 24" width="22" height="22" fill="none" '
            f'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{VD_IKON[ik]}</svg></span>'
            f'<span class="vd-t"><b>{titel}</b><span>{teaser}</span></span><span class="vd-tal tal">{tal}</span><span class="vd-pil" aria-hidden="true"></span></summary>'
            f'<div class="vd-in">{indhold}<p class="vd-k">Kilder: {kilder}</p></div></details>')


def minificer_css():
    """Fjerner kommentarer og unødvendige mellemrum. Kilden er stadig site.css."""
    s = open(os.path.join(ROD, "assets", "css", "site.css"), encoding="utf-8").read()
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"\s*([{};,>])\s*", r"\1", s)
    s = s.replace(";}", "}")
    open(os.path.join(ROD, "assets", "css", "site.min.css"), "w", encoding="utf-8").write(s.strip())


def delebillede(navn, toplinje, titel, stor, bundlinje):
    """Billede til deling (1200 x 630), bygget med dagens tal. Uden Pillow bygges det ikke."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return None
    F = lambda w, s: ImageFont.truetype(os.path.join(ROD, "_build", "fonte", f"InterTight-{w}.ttf"), s)
    im = Image.new("RGB", (1200, 630), "#312e81")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 1200, 630), fill="#312e81")
    d.rounded_rectangle((72, 60, 132, 120), 16, fill="#4338ca")
    d.ellipse((82, 70, 112, 100), outline="#ffffff", width=6)
    d.line((109, 97, 123, 111), fill="#ffffff", width=7)
    for x, h in ((90, 4), (97, 9), (104, 14)):
        d.line((x, 92, x, 92 - h), fill="#ff8a5c", width=4)
    d.text((148, 70), "5g", font=F(700, 36), fill="#ffffff")
    w = d.textlength("5g", font=F(700, 36))
    d.text((148 + w, 70), "overblik", font=F(700, 36), fill="#c7d2fe")
    d.text((72, 168), toplinje, font=F(600, 28), fill="#c7d2fe")
    d.text((72, 222), titel, font=F(700, 72), fill="#ffffff")
    d.text((66, 308), stor, font=F(700, 132), fill="#ffb08f")
    d.text((72, 540), bundlinje, font=F(500, 28), fill="#e0e7ff")
    os.makedirs(os.path.join(ROD, "assets", "og"), exist_ok=True)
    im.save(os.path.join(ROD, "assets", "og", navn))
    return f"/assets/og/{navn}"


def byline():
    return (f'<p class="byline">Af <a href="/om-siden/#emil">{e(SITE["ejer"])}</a> · Opdateret '
            f'<time datetime="{I_DAG_ISO}">{dato(I_DAG_ISO)}</time> · Priserne opdateres to gange i døgnet · '
            f'<a href="/om-siden/#metode">Metode</a></p>')


def kildeliste(html_):
    """Alle primærkilder, siden linker til, samlet nederst. Partnerlinks tæller ikke."""
    set_ = []
    for m in re.finditer(r'<a href="(https?://[^"]+)" rel="noopener"[^>]*>', html_):
        u = html.unescape(m.group(1))
        # Egne søstersider er ikke kilder
        if u not in set_ and u not in SITE["soestersider"].values():
            set_.append(u)
    if not set_:
        return ""
    li = "".join(f'<li><a href="{e(u)}" rel="noopener" target="_blank">{e(u.split("//")[1].split("?")[0].rstrip("/"))}</a></li>'
                 for u in set_)
    return (f'<aside class="kilder" data-fast aria-labelledby="kilder-h"><h2 id="kilder-h">Kilder på siden</h2>'
            f'<p>Tallene ovenfor er aflæst på disse adresser eller hentet fra selskabernes datafeed hos Adtraction. '
            f'Jeg henviser kun til selskaberne selv og til offentlige kilder.</p><ul>{li}</ul></aside>')


CVR_URL = f"https://datacvr.virk.dk/enhed/virksomhed/{SITE['cvr']}"


def cvr_link():
    return f'<a href="{CVR_URL}" rel="noopener" target="_blank">CVR {SITE["cvr"]}</a>'


def forfatterboks(sti):
    soestre = f' Jeg står også bag {soester("bredbaand")} og {soester("fiber")}.' if sti == "/" else ""
    return (f'<aside class="forfatter" data-fast aria-label="Om forfatteren"><div class="forf-ikon" aria-hidden="true">ER</div>'
            f'<div><p class="forf-navn"><a href="/om-siden/#emil">{e(SITE["ejer"])}</a></p>'
            f'<p>Jeg driver 5goverblik gennem mit firma {e(SITE["firma"])}, {cvr_link()}.{soestre} '
            f'Hver pris på siden har en kilde og en dato, så du selv kan efterprøve den. Har jeg skrevet noget forkert, '
            f'så send en mail til {e(SITE["kontakt"])}.</p><p><a href="/om-siden/#metode">Metode</a> · <a href="/om-siden/#regler">Redaktionelle regler</a> · '
            f'<a href="/om-siden/#annoncer">Sådan tjener siden penge</a></p></div></aside>')


def brodkrumme(sti, navn):
    if sti == "/":
        return "", None
    ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Forside", "item": BASE + "/"},
        {"@type": "ListItem", "position": 2, "name": navn, "item": BASE + sti}]}
    return f'<nav class="krumme" aria-label="Brødkrumme"><a href="/">Forside</a> <span aria-hidden="true">/</span> {e(navn)}</nav>', ld


OG = {}


def shell(*, sti, titel, beskrivelse, h1, krumme, indhold, faq=None, noindex=False, js_adr=False, ekstra_ld=None, hero=None, og=None):
    css = f"/assets/css/site.min.css?v={filversion('assets/css/site.min.css')}"
    js = f"/assets/js/site.js?v={filversion('assets/js/site.js')}"
    ld = [{"@context": "https://schema.org", "@type": "WebPage", "name": titel, "url": BASE + sti,
           "inLanguage": "da-DK", "dateModified": I_DAG_ISO, "description": beskrivelse,
           "author": PERSON, "publisher": ORG}]
    kr_html, kr_ld = brodkrumme(sti, krumme)
    redaktionel = sti not in ("/404.html", "/privatliv/")
    if redaktionel:
        by = byline()
        if hero:
            hero = hero.replace('<!--byline-->', by)
        else:
            i = indhold.find('class="kort-svar"')
            j = indhold.find("</div>", i) + 6 if i >= 0 else 0
            indhold = indhold[:j] + by + indhold[j:]
        indhold = indhold + kildeliste(indhold) + forfatterboks(sti)
    if kr_ld:
        ld.append(kr_ld)
    if faq:
        ld.append(faq_jsonld(faq))
    if ekstra_ld:
        ld.extend(ekstra_ld)
    ldtxt = "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in ld)
    adr_js = (f'<script src="/assets/js/adressetjek.js?v={filversion("assets/js/adressetjek.js")}" defer></script>'
              if js_adr else "")
    robots = '<meta name="robots" content="noindex,follow">' if noindex else ""
    side = f"""<!DOCTYPE html>
<html lang="da" class="ingen-js">
<head>
<meta charset="utf-8">
<script>document.documentElement.classList.remove("ingen-js")</script>
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#141b33">
<title>{e(titel)}</title>
<meta name="description" content="{e(beskrivelse)}">
{'' if noindex else f'<link rel="canonical" href="{BASE}{sti}">'}
{robots}
<meta property="og:type" content="website">
<meta property="og:title" content="{e(titel)}">
<meta property="og:description" content="{e(beskrivelse)}">
<meta property="og:url" content="{BASE}{sti}">
<meta property="og:locale" content="da_DK">
{(f'<meta property="og:image" content="{BASE}{og or OG.get("std")}?v={I_DAG_ISO}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image">') if (og or OG.get("std")) else ""}
<meta property="article:modified_time" content="{I_DAG_ISO}">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/assets/ikon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="/assets/ikon-180.png">
<link rel="preload" href="/assets/fonts/inter-tight-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/assets/fonts/inter-tight-latin-600-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{css}">
{ldtxt}
</head>
<body>
<a class="spring" href="#indhold">Spring til indhold</a>
{header(sti)}
<main id="indhold">
<div class="w">
{kr_html}
{hero if hero else f'<h1 class="serif">{e(h1)}</h1>'}
{indhold}
</div>
</main>
{footer()}
<script src="{js}" defer></script>
{adr_js}
</body>
</html>
"""
    side = re.sub(r"\n\s*\n", "\n", side)
    if sti == "/404.html":
        maal = os.path.join(ROD, "404.html")
    else:
        mappe = os.path.join(ROD, sti.strip("/"))
        os.makedirs(mappe, exist_ok=True)
        maal = os.path.join(mappe, "index.html")
    with open(maal, "w", encoding="utf-8") as f:
        f.write(side)
    if not noindex and sti != "/404.html":
        SIDER.append(sti)


# ---------------------------------------------------------------- adressetjek

DAEKNING = laes("daekning.json") if os.path.exists(os.path.join(ROD, "data", "daekning.json")) else None


def pct(a, b):
    return f"{100 * a / b:.1f}".replace(".", ",") if b else "0"


def daekning_afsnit():
    """Mobilt bredbånd pr. postnummer på forsiden. Ét afsnit, ingen undersider pr. by.
    Række i pn: [postnr, kommune, adresser, mobil >= 100, mobil >= 500, uden fast net, højeste mobil, median mobil]"""
    if not DAEKNING or len(DAEKNING["pn"][0]) < 8:
        return "", None
    pn = DAEKNING["pn"]
    T = sum(x[2] for x in pn); M1 = sum(x[3] for x in pn); M5 = sum(x[4] for x in pn); U = sum(x[5] for x in pn)
    store = [x for x in pn if x[2] >= 2000]
    lav = sorted(store, key=lambda x: (x[3] / x[2], x[7]))[:10]
    H = sum(x[8] for x in pn) if len(pn[0]) > 8 else 0
    slaar = sorted([x for x in store if len(x) > 8], key=lambda x: -x[8] / x[2])[:10]
    rk2 = "".join(f'<tr><th scope="row">{x[0]} {e(x[1])}</th><td class="tal">{kr(x[8])}</td>'
                  f'<td><span class="dk-bj" aria-hidden="true"><i style="width:{min(100, 100 * x[8] / x[2] * 2):.0f}%"></i></span><span class="tal">{pct(x[8], x[2])} %</span></td></tr>' for x in slaar)
    rk = "".join(f'<tr><th scope="row">{x[0]} {e(x[1])}</th><td class="tal">{kr(x[2])}</td>'
                 f'<td><span class="dk-bj" aria-hidden="true"><i style="width:{100 * x[3] / x[2]:.0f}%"></i></span><span class="tal">{pct(x[3], x[2])} %</span></td>'
                 f'<td class="tal">{kr(x[7])} Mbit/s</td></tr>' for x in lav)
    html_ = f"""<section class="boks-hvid daekning" id="daekning" aria-labelledby="dk-h">
 <h2 id="dk-h">5G-dækning og mobilt bredbånd pr. postnummer</h2>
 <p class="tab-under">Mine beregninger på {e(SITE['bbk']['kilde'])}: {kr(T)} adresser i {len(pn)} postnumre.</p>
 <div class="dk-kpi"><div><b class="tal">{pct(M1, T)} %</b>af adresserne har mobilt bredbånd på mindst 100 Mbit/s</div><div><b class="tal">{pct(M5, T)} %</b>har mindst 500 Mbit/s</div><div><b class="tal">{kr(H)}</b>adresser kan få hurtigere mobilt bredbånd end nogen fast forbindelse</div></div>
 <div class="dk-g">
  <div>
   <div class="dk-felt"><label for="dk-s" class="sr">Postnummer</label><input id="dk-s" type="text" inputmode="numeric" maxlength="4" autocomplete="off" placeholder="Postnummer, fx 7100"><button type="button" class="adr-knap">Vis tal</button></div>
   <div class="dk-res" aria-live="polite"><p class="dk-tom">Skriv fire cifre, så ser du mobilhastighederne i postnummeret.</p></div>
   <p class="dk-n">Tallene dækker hele postnummeret. Din egen adresse slår du op i <a href="#dk-adr">feltet øverst på siden</a>.</p>
  </div>
  <div>
   <h3>Postnumre med lavest andel over 100 Mbit/s (over 2.000 adresser)</h3>
   <table class="enkel dk-t"><thead><tr><th scope="col">Postnummer</th><th scope="col">Adresser</th><th scope="col">Mindst 100 Mbit/s</th><th scope="col">Median</th></tr></thead><tbody>{rk}</tbody></table>
  </div>
 </div>
 {f"""<h3 id="mobil-hurtigst">Her er mobilt bredbånd hurtigere end kablet</h3>
 <p>På {kr(H)} adresser ({pct(H, T)} %) giver kortlægningen en højere hastighed for mobilt bredbånd end for den hurtigste faste forbindelse. {kr(U)} af dem har slet ingen fast forbindelse registreret. Andelen er størst i postnumrene herunder.</p>
 <table class="enkel dk-t"><thead><tr><th scope="col">Postnummer</th><th scope="col">Adresser</th><th scope="col">Andel hvor mobil er hurtigst</th></tr></thead><tbody>{rk2}</tbody></table>""" if H else ""}
 <h3>Hvordan tallene er regnet</h3>
 <p>Kortlægningen giver hver adresse en højeste hastighed for mobilt bredbånd, som teleselskaberne har beregnet til udendørs brug. Den skiller ikke 4G og 5G ad, så tallene gælder mobilt bredbånd samlet. Indendørs kan hastigheden være lavere. Kommunenavnet er den kommune, hvor de fleste adresser i postnummeret ligger.</p>
 <div class="dk-dl"><a class="knap knap-alm" href="/assets/mobilt-bredbaand-postnumre.csv" download>Hent alle {len(pn)} postnumre som CSV</a>
 <p class="dk-cit" id="daekning-brug"><b>Må tallene bruges?</b> Ja, også i artikler, når du skriver »Kilde: 5goverblik.dk på baggrund af Digitaliseringsstyrelsens Bredbåndskortlægning« og linker hertil.</p></div>
</section>"""
    ld = {"@context": "https://schema.org", "@type": "Dataset", "name": "Mobilt bredbånd pr. postnummer i Danmark",
          "description": f"Andel af adresser med mobilt bredbånd på mindst 100 og 500 Mbit/s, medianhastighed og antal adresser, hvor mobilt bredbånd er hurtigere end fast net, i {len(pn)} postnumre. Regnet ud fra Bredbåndskortlægningen.",
          "url": BASE + "/5g-daekning/", "creator": ORG, "isBasedOn": "https://tjekditnet.dk/",
          "spatialCoverage": "Danmark", "dateModified": I_DAG_ISO,
          "license": {"@type": "CreativeWork", "name": "Fri brug med kildehenvisning til 5goverblik.dk og Digitaliseringsstyrelsens Bredbåndskortlægning",
                      "url": BASE + "/5g-daekning/#daekning-brug"},
          "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": BASE + "/assets/mobilt-bredbaand-postnumre.csv"}]}
    return html_, ld


def skriv_daekning():
    if not DAEKNING or len(DAEKNING["pn"][0]) < 8:
        return
    pn = DAEKNING["pn"]
    with open(os.path.join(ROD, "assets", "daekning.json"), "w", encoding="utf-8") as f:
        json.dump({x[0]: x[1:] for x in pn}, f, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(ROD, "assets", "mobilt-bredbaand-postnumre.csv"), "w", encoding="utf-8-sig") as f:
        f.write("postnummer;kommune;adresser;mindst_100_mbit;andel_100_pct;mindst_500_mbit;andel_500_pct;uden_fast_net;hoejeste_mobil_mbit;median_mobil_mbit;mobil_hurtigere_end_fast;andel_mobil_hurtigst_pct\n")
        for x in pn:
            h = x[8] if len(x) > 8 else 0
            f.write(f"{x[0]};{x[1]};{x[2]};{x[3]};{pct(x[3], x[2])};{x[4]};{pct(x[4], x[2])};{x[5]};{x[6]};{x[7]};{h};{pct(h, x[2])}\n")


def adr_felt(fid, eks=None, knap="Tjek adressen"):
    ek = f" data-eksempler='{e(eks)}'" if eks else ""
    return f"""<div class="adr-felt">
   <label for="{fid}" class="sr">Skriv din adresse</label>
   <input id="{fid}" type="text" autocomplete="off" spellcheck="false" inputmode="search"
    role="combobox" aria-expanded="false" aria-controls="{fid}-l" aria-autocomplete="list"
    placeholder="Fx Vestergade 12, 7100 Vejle"{ek}>
   <button type="button" class="adr-knap">{knap}</button>
   <ul id="{fid}-l" role="listbox" hidden></ul>
  </div>"""


def tabel_adr(fid, tekst="Se mobilhastigheden på din adresse", knap="Tjek"):
    lbl = f'<span class="tab-adr-l">{tekst}</span>' if tekst else ""
    return (f'<div class="adr tab-adr" data-mode="tabel">{lbl}{adr_felt(fid, knap=knap)}'
            f'<p class="tab-adr-res" aria-live="polite" hidden></p></div>')


def adressetjek(h1, kort_svar_tekst):
    """Forsidens hero (designforslag D): centreret overskrift, adressefelt, nøgletal og udbydernes logoer.
    Resultatkortet står skjult under heroen, til en adresse er valgt."""
    eks = json.dumps(["Vestergade 12, 7100 Vejle", "Søndergade 5, 6200 Aabenraa"], ensure_ascii=False)
    api = "1" if SITE.get("tjekditnet_api") else "0"
    n_fri = sum(1 for a in TILBUD if a.get("data") == "fri")
    n_ub = sum(1 for a in TILBUD if not a.get("binding"))
    lav = min((a.get("intro_pris") or a["pris"]) for a in TILBUD)
    uden = json.dumps([{"n": x["navn"], "u": x["url"]} for x in UDEN_PRIS], ensure_ascii=False)
    h1_html = e(h1).replace("5G-internet", '<span class="grad">5G-internet</span>', 1)
    slugs = sorted({a["udbyder"] for a in TILBUD}, key=lambda u: min(x["aar1"] for x in TILBUD if x["udbyder"] == u))
    lg = "".join((f'<a href="/{u}-5g-internet/" aria-label="{e(SELSKABER[u]["navn"])} 5G-internet">{logo(u, 20)}</a>' if SELSKABER[u].get("side")
                  else f'<span aria-label="{e(SELSKABER[u]["navn"])}">{logo(u, 20)}</span>') for u in slugs if logo(u, 20))
    return f"""<section class="adr hero hero-d" aria-label="Adressetjek" data-api="{api}" data-uden='{e(uden)}'>
 <div class="hd-c">
  <p class="eyebrow">Priser tjekket {dato(I_DAG_ISO)}</p>
  <h1 class="serif">{h1_html}</h1>
  {kort_svar(kort_svar_tekst)}
  {adr_felt("adr-felt", eks, "Tjek dækning")}
  <!--byline-->
  <div class="hd-strip"><div>Tilbud<b class="tal">{len(TILBUD)}</b></div><div>Fra pr. md.<b class="tal">{kr(lav)} kr.</b></div><div>Med fri data<b class="tal">{n_fri}</b></div><div>Uden binding<b class="tal">{n_ub}</b></div></div>
  <div class="hd-logoer" aria-label="Udbydere i sammenligningen">{lg}</div>
 </div>
 <div class="hero-h adr-resultat" aria-live="polite" hidden></div>
</section>
<div class="hd-boelge" aria-hidden="true"></div>"""


# ---------------------------------------------------------------- hjælpere til tal i tekst

def billigst(liste, felt="aar1"):
    return min(liste, key=lambda a: (a[felt], 0 if a.get("provision", True) else 1)) if liste else None


def selskabsnavne(liste):
    n = sorted({a.get("udbyder_navn") or SELSKABER[a["udbyder"]]["navn"] for a in liste}, key=str.lower)
    return ", ".join(n[:-1]) + " og " + n[-1] if len(n) > 1 else (n[0] if n else "")


# ---------------------------------------------------------------- sider

def main():
    for f in ("assets/css/site.css", "assets/js/site.js", "assets/js/adressetjek.js"):
        if not os.path.exists(os.path.join(ROD, f)):
            raise SystemExit(f"Mangler {f}")
    ctx = {
        "TILBUD": TILBUD, "SELSKABER": SELSKABER, "UDEN_PRIS": UDEN_PRIS,
        "SITE": SITE, "FEED": FEED, "kr": kr, "dato": dato, "e": e, "kilde": kilde,
        "logo": logo, "billigst": billigst, "selskabsnavne": selskabsnavne, "tilbudstabel": tilbudstabel,
        "kort_svar": kort_svar, "faqblok": faqblok, "adressetjek": adressetjek, "shell": shell,
        "binding_tekst": binding_tekst, "gen": gen, "maaned": maaned, "BASE": BASE, "HIST": HIST, "aendringer": aendringer,
        "kort_dato": kort_dato, "kampagne_slut": kampagne_slut, "vinderkort": vinderkort, "BILLIGST": BILLIGST,
        "BILLIGST_UB": BILLIGST_UB, "BILLIGST_FRI": BILLIGST_FRI, "I_DAG_ISO": I_DAG_ISO, "knap_html": knap_html,
        "annonce": annonce, "tabel_adr": tabel_adr, "aar1_hist": aar1_hist, "mindstepris": mindstepris, "I_DAG": I_DAG,
        "daekning_afsnit": daekning_afsnit, "DAEKNING": DAEKNING, "vd": vd, "egenskaber": egenskaber, "pct": pct,
        "kampagne_slut_kort": kampagne_slut_kort, "data_tekst": data_tekst, "ORG": ORG, "PERSON": PERSON,
    }
    minificer_css()
    lav = min((a.get("intro_pris") or a["pris"]) for a in TILBUD)
    n_sel = len({a["udbyder"] for a in TILBUD})
    OG["std"] = delebillede("5goverblik.png", f"Opdateret {dato(I_DAG_ISO)}", "Sammenlign 5G-internet",
                            f"{len(TILBUD)} tilbud", f"{n_sel} udbydere · pris med kilde og dato · 5goverblik.dk")
    navne_b = " og ".join(sorted({(a.get('udbyder_navn') or SELSKABER[a['udbyder']]['navn']) for a in TILBUD if a['aar1'] == BILLIGST['aar1']}))
    OG["billigste"] = delebillede("billigste-5g-internet.png", f"Opdateret {dato(I_DAG_ISO)}", "Billigste 5G-internet",
                                  f"fra {kr(lav)} kr./md.", f"{navne_b} · {kr(BILLIGST['aar1'])} kr. første år · {len(TILBUD)} tilbud")
    ctx["OG"] = OG
    T.byg(ctx)
    skriv_filer()
    skriv_daekning()
    print(f"Bygget {len(SIDER)} indekserbare sider, {len(TILBUD)} 5G-tilbud fra "
          f"{len(SELSKABER_MED_TILBUD)} selskaber.")


IKON_SVG = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="16" fill="#4338ca"/>'
            '<circle cx="28" cy="28" r="14" fill="none" stroke="#fff" stroke-width="5.5"/><path d="M38.5 38.5L50 50" stroke="#fff" '
            'stroke-width="6" stroke-linecap="round"/><path d="M22 33v-4M28 33v-9M34 33v-14" stroke="#ff8a5c" stroke-width="4" '
            'stroke-linecap="round"/></svg>')


def skriv_filer():
    sm = "".join(f"<url><loc>{BASE}{s}</loc><lastmod>{I_DAG_ISO}</lastmod></url>" for s in sorted(SIDER))
    with open(os.path.join(ROD, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>\n')
    with open(os.path.join(ROD, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(f"User-agent: *\nDisallow: /api/\nSitemap: {BASE}/sitemap.xml\n")
    with open(os.path.join(ROD, ".htaccess"), "w", encoding="utf-8") as f:
        f.write(f"""# Bygget af _build/build.py
RewriteEngine On
RewriteCond %{{HTTPS}} off [OR]
RewriteCond %{{HTTP_HOST}} ^www\\. [NC]
RewriteRule ^ https://{DOM}%{{REQUEST_URI}} [L,R=301]
ErrorDocument 404 /404.html
# Gamle adresser lægges her som Redirect 301, hvis en side skifter adresse
<IfModule mod_headers.c>
 <FilesMatch "\\.(css|js|woff2|svg|webp|png)$">
  Header set Cache-Control "public, max-age=31536000, immutable"
 </FilesMatch>
 <FilesMatch "\\.json$">
  Header set Cache-Control "public, max-age=86400"
 </FilesMatch>
 Header always set X-Content-Type-Options "nosniff"
 Header always set Referrer-Policy "strict-origin-when-cross-origin"
</IfModule>
<IfModule mod_deflate.c>
 AddOutputFilterByType DEFLATE text/html text/css application/javascript application/json image/svg+xml
</IfModule>
""")
    with open(os.path.join(ROD, "favicon.svg"), "w", encoding="utf-8") as f:
        f.write(IKON_SVG)
    with open(os.path.join(ROD, "data", "_faq.json"), "w", encoding="utf-8") as f:
        json.dump(FAQ_SET, f, ensure_ascii=False)
    with open(os.path.join(ROD, "data", "_tilbud.json"), "w", encoding="utf-8") as f:
        json.dump(TILBUD, f, ensure_ascii=False, indent=0)


if __name__ == "__main__":
    main()

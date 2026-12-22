# -*- coding: utf-8 -*-
"""Teksten til 5goverblik.dk, side for side. Alle tal kommer fra data/, aldrig fra hukommelsen.

Sprog: du-form og jeg-form (vi kun i privatlivspolitikken), ingen lange tankestreger,
ingen af ordene på listen FORBUDT i validate.py, og ingen sætning over 70 tegn må stå
på to sider. Teksten er skrevet til 5goverblik og er ikke kopieret fra andre sider.
"""
import datetime as _dt


def byg(c):
    for f in (forside, billigste, uden_binding, udbydere, selskabssider, router, hastighed, daekning, sommerhus,
              mod_fiber, om_siden, privatliv, side404):
        f(c)


def _p(*afsnit):
    return "".join(f"<p>{a}</p>" for a in afsnit)


def _nv(c, a):
    return a.get("udbyder_navn") or c["SELSKABER"][a["udbyder"]]["navn"]


def _pct(a, b):
    return f"{100 * a / b:.1f}".replace(".", ",") if b else "0"


def _bind(a):
    return "ingen binding" if not a.get("binding") else f"{a['binding']} mdr. binding"


def _md(c, a):
    kr = c["kr"]
    if a.get("intro_pris"):
        return f"{kr(a['intro_pris'])} kr./md. i {a['intro_mdr']} mdr., derefter {kr(a['pris'])} kr."
    return f"{kr(a['pris'])} kr./md. uden kampagne"


def _datatal(c):
    T = c["TILBUD"]
    fri = [a for a in T if a.get("data") == "fri"]
    gb = [a for a in T if isinstance(a.get("data"), int)]
    ukendt = [a for a in T if a.get("data") is None]
    return fri, gb, ukendt


def _produkt_ld(c, liste, navn):
    kr = c["kr"]

    def besk(a):
        intro = f"{kr(a['intro_pris'])} kr./md. i {a['intro_mdr']} mdr., derefter " if a.get("intro_pris") else ""
        d = c["data_tekst"](a.get("data")) or "datagrænse ikke oplyst"
        return (f"5G-internet op til {kr(a['ned'])}/{kr(a['op'])} Mbit/s fra {_nv(c, a)} med {d}: {intro}{kr(a['pris'])} kr./md. "
                f"{_bind(a).capitalize()}, oprettelse {kr(a.get('oprettelse') or 0)} kr. Første år i alt {kr(a['aar1'])} kr.")

    def pnavn(a):
        return f"{_nv(c, a)} {a['navn']}"
    return {"@context": "https://schema.org", "@type": "ItemList", "name": navn,
            "itemListElement": [{"@type": "ListItem", "position": i, "item": {
                "@type": "Product", "name": pnavn(a), "description": besk(a),
                "image": f"{c['BASE']}/assets/logo/png/{a['udbyder']}.png",
                "brand": {"@type": "Brand", "name": _nv(c, a)},
                "offers": {"@type": "Offer", "price": a["pris"], "priceCurrency": "DKK",
                           "priceSpecification": {"@type": "UnitPriceSpecification", "price": a["pris"], "priceCurrency": "DKK",
                                                  "referenceQuantity": {"@type": "QuantitativeValue", "value": 1, "unitCode": "MON"}}}}}
                for i, a in enumerate(liste[:10], 1)]}


def _kompakt(c, liste, kolonner, titel, under=""):
    """Kort tabel uden detaljepaneler, så samme kort ikke står på flere sider.
    kolonner: [(overskrift, funktion(a) -> html)]"""
    e = c["e"]
    hd = "".join(f'<th scope="col">{h}</th>' for h, _ in kolonner)
    rk = "".join(f'<tr><th scope="row">{e(_nv(c, a))} <small>{e(a["navn"])}</small></th>' + "".join(f"<td>{f(a)}</td>" for _, f in kolonner)
                 + f'<td>{c["knap_html"](a, kort=True)}</td></tr>' for a in liste)
    return (f'<section class="boks-hvid"><h2>{titel}</h2>' + (f'<p class="tab-under">{under}</p>' if under else "") + c["annonce"]() +
            f'<div class="rul"><table class="enkel kompakt"><thead><tr><th scope="col">Tilbud</th>{hd}<th scope="col"><span class="sr">Bestil</span></th></tr></thead>'
            f'<tbody>{rk}</tbody></table></div></section>')


# ------------------------------------------------------------------ forside

def forside(c):
    kr, e, T, S, vd = c["kr"], c["e"], c["TILBUD"], c["SELSKABER"], c["vd"]
    b = c["BILLIGST"]
    fri, gb, ukendt = _datatal(c)
    bf = c["BILLIGST_FRI"]
    n_s = len({a["udbyder"] for a in T})
    ks = (f"Skriv adressen, og se hvor hurtigt mobilt bredbånd er hos dig. "
          f"Billigst af {len(T)} 5G-tilbud er {e(_nv(c, b))} {e(b['navn'])} med {kr(b['aar1'])} kr. det første år"
          + (f", og med fri data starter det ved {e(_nv(c, bf))} med {kr(bf['aar1'])} kr." if bf and bf is not b else "."))
    hero = c["adressetjek"]("Sammenlign 5G-internet på din adresse", ks)
    D = c["DAEKNING"]
    if D:
        t0 = D["tot"]
        dk_html = ('<section class="boks-hvid"><h2>5G-dækning i tal</h2><div class="dk-kpi">'
                   f'<div><b class="tal">{_pct(t0["mobil_100"], t0["adresser"])} %</b>af adresserne har mobilt bredbånd på mindst 100 Mbit/s</div>'
                   f'<div><b class="tal">{kr(t0["median_mobil"])} Mbit/s</b>er medianen for mobilt bredbånd på en dansk adresse</div>'
                   f'<div><b class="tal">{kr(t0.get("mobil_hurtigst", 0))}</b>adresser får hurtigere internet trådløst end gennem et kabel</div></div>'
                   '<p>Tallene kommer fra Bredbåndskortlægningen. Se dit postnummer, alle kommuner og hvor mobilt bredbånd slår kablet på '
                   '<a href="/5g-daekning/">siden om 5G-dækning</a>.</p></section>')
    else:
        dk_html = ""

    # videns-dropdowns, 6 stk., overordnede
    v1 = vd("viden-data", "boks", "Fri data eller en grænse i GB?", "Hvor mange tilbud har fri data, og hvor meget en husstand bruger",
            f"{len(fri)} af {len(T)}",
            f'<p class="vd-lead">{len(fri)} af de {len(T)} 5G-tilbud har fri data. {len(gb)} har en fast grænse i GB, '
            f'og ved {len(ukendt)} skriver selskabet ikke grænsen på den side, jeg har aflæst.</p>'
            f'<table class="enkel"><thead><tr><th scope="col">Datagrænse</th><th scope="col">Tilbud</th><th scope="col">Billigst første år</th></tr></thead><tbody>'
            + "".join(f'<tr><th scope="row">{lbl}</th><td class="tal">{len(g)}</td><td class="tal">{(kr(min(x["aar1"] for x in g)) + " kr.") if g else "-"}</td></tr>'
                      for lbl, g in (("Fri data", fri), ("Fast grænse i GB", gb), ("Ikke oplyst", ukendt))) +
            '</tbody></table><p>Call me har lavet en tommelfingerregel: 300 GB om måneden svarer til 60-100 timers HD-streaming, '
            'og 1.000 GB til 200-330 timer. Streamer flere i husstanden hver aften, er fri data det sikre valg.</p>',
            c["kilde"]("https://www.callme.dk/abonnementer/bredbaand/", "callme.dk") + ", aflæst 21. december 2026, og tabellen på siden.")
    if D:
        t = D["tot"]
        v2 = vd("viden-daekning", "kort", "Er der 5G-dækning på min adresse?", "Hvad Bredbåndskortlægningen siger om mobilt bredbånd",
                f"{_pct(t['mobil_100'], t['adresser'])} %",
                f'<p class="vd-lead">Næsten helt sikkert noget, men hastigheden svinger. Ifølge kortlægningen har {_pct(t["mobil_100"], t["adresser"])} % af '
                f'{kr(t["adresser"])} adresser mobilt bredbånd på mindst 100 Mbit/s, og medianen er {kr(t["median_mobil"])} Mbit/s.</p>'
                f'<div class="vd-kpi"><div><b class="tal">{kr(t["mobil_500"])}</b>adresser med mindst 500 Mbit/s</div>'
                f'<div><b class="tal">{kr(t["mobil_hast"]["under_100"])}</b>adresser under 100 Mbit/s</div>'
                f'<div><b class="tal">{kr(t["uden_fast"])}</b>adresser uden fast net</div></div>'
                '<p>Tallene er teleselskabernes egne beregninger for udendørs brug, og kortlægningen skiller ikke 4G og 5G ad. '
                'Slå din egen adresse op øverst på siden, eller se <a href="/5g-daekning/">5G-dækningen i dit postnummer</a>.</p>',
                "Digitaliseringsstyrelsen, Bredbåndskortlægningen 2026, mine beregninger.")
    else:
        v2 = ""
    v3 = vd("viden-hastighed", "hast", "Hvor hurtigt er 5G-internet i praksis?", "Det selskaberne selv skriver om forventet hastighed",
            "25-954",
            '<p class="vd-lead">Oister og 3 skriver begge, at du kan forvente 25-954 Mbit/s ned og 23-94 Mbit/s op ved udendørs brug. '
            'Inde i huset er det typisk mindre, fordi vægge og vinduer dæmper signalet.</p>'
            '<p>Læg mærke til uploaden: den er en tiendedel af downloaden eller mindre. Det betyder noget, hvis du sender store filer '
            'eller holder mange videomøder. Mere om det på siden om <a href="/5g-hastighed/">5G-hastighed</a>.</p>',
            c["kilde"]("https://www.oister.dk/internet/5g/", "oister.dk") + " og " + c["kilde"]("https://www.3.dk/internet/3internet/kampagne", "3.dk") + ", aflæst 21. december 2026.")
    n_r = sum(1 for a in T if c["egenskaber"](a)["gratis_router"])
    v4 = vd("viden-router", "hus", "Får jeg en router med?", "Lånerouter, returnering og placering",
            f"{n_r} af {len(T)}",
            f'<p class="vd-lead">Ja, i {n_r} af {len(T)} tilbud står en router med i prisen, næsten altid som lånerouter. '
            'Oister skriver, at routeren skal sendes tilbage med strømforsyning og kabler, når du opsiger.</p>'
            '<p>Placeringen tæller mere end modellen. Se <a href="/5g-router/">hvad hvert selskab giver med, og hvor routeren skal stå</a>.</p>',
            c["kilde"]("https://www.oister.dk/internet/5g/", "oister.dk") + ", aflæst 21. december 2026, og tabellen på siden.")
    ub = [a for a in T if not a.get("binding")]
    mp = [(c["mindstepris"](a), a) for a in T if c["mindstepris"](a) is not None]
    mpm = min(mp, key=lambda x: x[0]) if mp else None
    v5 = vd("viden-binding", "laas", "Hvor længe er jeg bundet?", "Binding, mindstepris og opsigelse",
            f"{len(ub)} uden",
            f'<p class="vd-lead">{len(T) - len(ub)} af {len(T)} tilbud har 6 måneders binding. {len(ub)} kan opsiges løbende.</p>'
            + (f'<p>Med binding betaler du alle månederne i perioden. Det laveste, et tilbud med binding kan koste dig, er {kr(mpm[0])} kr. hos {e(_nv(c, mpm[1]))}, '
               'oprettelse regnet med.</p>' if mpm else "") +
            '<p>Se de tilbud, du kan opsige når som helst, på <a href="/5g-internet-uden-binding/">5G-internet uden binding</a>.</p>',
            "Tabellen på siden og selskabernes egne sider.")
    v6 = vd("viden-fast", "pil", "Er 5G godt nok som eneste internet?", "Hvornår 5G er nok, og hvornår et kabel er bedre",
            "Upload",
            '<p class="vd-lead">Til streaming og surf ja, hvis signalet er godt. Uploaden er lav, og hastigheden svinger med signalet, '
            'så arbejder du hjemme med store filer, er en fast forbindelse mere stabil.</p>'
            '<p>Se forskellene punkt for punkt på <a href="/5g-eller-fibernet/">5G eller kabel</a>.</p>',
            "Selskabernes egne oplysninger om hastighed.")
    viden = ('<section class="boks-hvid viden" aria-labelledby="vd-h"><h2 id="vd-h">Det skal du vide om 5G-internet</h2>'
             f'<p class="tab-under">Seks spørgsmål med svar fra tabellen og selskabernes egne sider. Opdateret {c["dato"](c["I_DAG_ISO"])}.</p>'
             f'<div class="vd-g">{v1}{v2}{v3}{v4}{v5}{v6}</div></section>')

    lav = min((a.get("intro_pris") or a["pris"]) for a in T)
    faq = [
        ("Hvad er 5G-internet til hjemmet?",
         "En router med SIM-kort, der henter internettet fra mobilnettet og laver wifi i huset. Det er trådløst internet uden kabel: "
         "der skal ikke graves, og der kommer ingen tekniker, så du sætter selv routeren i stikkontakten."),
        ("Hvad koster 5G-internet om måneden?",
         f"I kampagnerne starter det ved {kr(lav)} kr./md. Efter introprisen ligger tilbuddene på "
         f"{kr(min(a['pris'] for a in T))}-{kr(max(a['pris'] for a in T))} kr./md. Første år koster fra {kr(b['aar1'])} kr. i alt."),
        ("Kan jeg tage 5G-routeren med i sommerhuset?",
         "Call me skriver direkte, at du kan tage den trådløse router med i sommerhuset, og 3 skriver, at abonnementet kun kan bruges i Danmark. "
         'Hastigheden afhænger af dækningen dér. Læs mere om <a href="/5g-internet-sommerhus/">5G-internet i sommerhuset</a>.'),
        ("Hvorfor er min 5G langsommere end tilbuddets »op til«?",
         "»Op til« er det højeste, nettet kan give under gode forhold udendørs. Afstand til masten, vægge og antallet af brugere i området "
         "trækker ned. Flyt routeren tættere på et vindue, og slå adressen op her for at se, hvad kortlægningen siger."),
    ]
    il = _produkt_ld(c, T, "5G-internet sorteret efter pris første år")
    ind = (c["vinderkort"]() +
           c["tilbudstabel"](T, "Alle 5G-tilbud efter pris første år", "/", synlige=8,
                             undertekst="Introrabat og oprettelse er regnet med. Klik »Detaljer« for router, data og vilkår.") +
           '<section class="boks-hvid"><h2>Sådan finder du det rigtige 5G-internet</h2><ol class="trin">'
           "<li><strong>Tjek signalet først.</strong> Skriv adressen i feltet øverst. Er der under 100 Mbit/s, så overvej et alternativ.</li>"
           "<li><strong>Vælg datagrænse.</strong> Streamer I hver dag, så tag fri data. Til mail og nyheder rækker en grænse i GB.</li>"
           "<li><strong>Regn hele året.</strong> Introprisen holder kun nogle måneder. Kolonnen »Første år« viser, hvad det koster i alt.</li>"
           '<li><strong>Læs bindingen.</strong> Vil du kunne fortryde efter en måned, så se <a href="/5g-internet-uden-binding/">tilbuddene uden binding</a>.</li>'
           "</ol></section>" +
           viden + dk_html +
           '<section class="boks-hvid"><h2>Mere om 5G til hjemmet</h2>'
           + _p("5G-internet kaldes også 5G-bredbånd, trådløst internet eller mobilt bredbånd til hjemmet. Det er det samme: et abonnement med SIM-kort i en router. "
                f"{len(fri)} af tilbuddene har ubegrænset data, så du kan bruge det som eneste internet i huset.",
                'Er prisen det vigtigste, så har <a href="/billigste-5g-internet/">billigste 5G-internet</a> en top 5, der regner med, hvor længe du beholder abonnementet. '
                'Vil du kende selskaberne bag, så se <a href="/5g-udbydere/">alle udbydere af 5G-internet</a> med router, data og binding side om side.',
                'Bor du på landet eller i en gammel ejendom, kan signalet være svagere inde end ude. Læs <a href="/5g-router/">om routeren og placeringen</a>, '
                'og se på <a href="/5g-hastighed/">5G-hastighed</a>, hvad selskaberne selv lover.') + "</section>" +
           c["faqblok"](faq, "/"))
    titel = "5G-internet og 5G-bredbånd: sammenlign på din adresse"
    besk = (f"Sammenlign {len(T)} tilbud på 5G-internet til hjemmet fra {n_s} udbydere. Tjek mobilhastigheden på din adresse, "
            f"og se pris med data og router.")
    c["shell"](sti="/", titel=titel, beskrivelse=besk, h1="Sammenlign 5G-internet på din adresse", krumme="Forside",
               indhold=ind, faq=faq, js_adr=True, hero=hero, ekstra_ld=[il])


# ------------------------------------------------------------------ billigste

def billigste(c):
    kr, e, T, S, vd = c["kr"], c["e"], c["TILBUD"], c["SELSKABER"], c["vd"]
    nv = lambda a: _nv(c, a)
    efter = sorted(T, key=lambda a: (a["pris"], -a["ned"]))
    b1, b2 = c["billigst"](T), efter[0]
    lav = min((a.get("intro_pris") or a["pris"]) for a in T)
    lige = [a for a in T if a["aar1"] == b1["aar1"]]
    foerst = (" og ".join(e(nv(a)) for a in lige) + " deler førstepladsen" if len(lige) > 1 else f"Billigst de første 12 måneder er {e(nv(b1))} {e(b1['navn'])}")
    ks = (f"{foerst} med {kr(b1['aar1'])} kr. i alt. Den laveste månedspris i en kampagne er {kr(lav)} kr. "
          f"Når introprisen er brugt op, er {e(nv(b2))} billigst med {kr(b2['pris'])} kr./md. Priserne er tjekket {c['dato'](c['I_DAG_ISO'])}.")
    kn = lambda a: c["knap_html"](a, kort=True)
    top_h = "".join(
        f'<li><span class="hb-nr tal">{i}</span><span class="hb-logo">{c["logo"](a["udbyder"], 22) or "<b>" + e(nv(a)) + "</b>"}</span>'
        f'<span class="hb-t">{e(a["navn"])}<small>{e(c["data_tekst"](a.get("data")) or "Datagrænse ikke oplyst")} · {_bind(a)}</small></span>'
        f'<span class="hb-p"><b class="tal">{kr(a["aar1"])} kr.</b><small>første år</small></span><span class="hb-k">{kn(a)}</span></li>'
        for i, a in enumerate(T[:5], 1))
    # prishistorik
    H = c["HIST"]["maalinger"]
    navne = sorted({tid for m in H for tid in m["priser"]})
    alle_ae = []
    for tid in navne:
        ae = c["aendringer"](tid)
        for i in range(1, len(ae)):
            alle_ae.append((ae[i][0], tid, ae[i - 1][1], ae[i][1]))
    alle_ae.sort(reverse=True)
    n_ae = len(alle_ae)
    if H and n_ae:
        start = c["dato"](H[0]["dato"])
        rk_ae = []
        for d, tid, (p0, i0, m0), (p1, i1, m1) in alle_ae[:12]:
            udb = next((m["priser"][tid]["udbyder"] for m in H if tid in m["priser"]), "")
            navn = S.get(udb, {}).get("navn", udb)
            if p0 != p1:
                rk_ae.append(f'<li><time>{c["kort_dato"](d)}</time> {e(navn)}: normalprisen gik fra {kr(p0)} til {kr(p1)} kr./md.</li>')
            else:
                rk_ae.append(f'<li><time>{c["kort_dato"](d)}</time> {e(navn)}: kampagnen blev ændret til {(kr(i1) + " kr. i " + str(m1) + " mdr.") if i1 else "ingen intropris"}.</li>')
        pa_html = (f'<section class="boks-hvid" id="prisaendringer" aria-labelledby="pa-h"><h2 id="pa-h">Seneste prisændringer</h2>'
                   f'<p class="tab-under">Siden {start} har jeg gemt de viste 5G-priser hver dag, og {n_ae} {"ændring er" if n_ae == 1 else "ændringer er"} registreret.</p>'
                   + (f'<ul class="aendr">{"".join(rk_ae)}</ul>' if rk_ae else '<p>Ingen ændringer endnu. Listen fylder sig selv, når et selskab ændrer pris eller kampagne.</p>')
                   + "</section>")
    else:
        pa_html = ""

    def ik(d_, f):
        return f'<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="{f}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{d_}</svg>'
    fri, gb, ukendt = _datatal(c)
    # kort pr. datagrænse
    grupper = [("Fri data", fri), ("Grænse i GB", gb), ("Grænse ikke oplyst", ukendt)]
    kort = "".join(
        f'<div class="bk"><p class="bk-l">{lbl}</p><div class="bk-logo">{c["logo"](m1["udbyder"], 22) or "<b>" + e(nv(m1)) + "</b>"}</div>'
        f'<p class="bk-p"><b class="tal">{kr(m1["aar1"])} kr.</b> første år</p>'
        f'<p class="bk-u">{e(m1["navn"])} · {_bind(m1)}<br>{len(g)} {"tilbud" if len(g) != 1 else "tilbud"} i gruppen</p>{kn(m1)}</div>'
        for lbl, g in grupper if g for m1 in [c["billigst"](g)])
    andre = []
    ub = [a for a in T if not a.get("binding")]
    if ub:
        andre.append(("Billigst uden binding", c["billigst"](ub), "kan opsiges løbende"))
    u0 = [a for a in T if not a.get("oprettelse")]
    if u0:
        andre.append(("Billigst uden oprettelse", c["billigst"](u0), "0 kr. i oprettelse"))
    andre.append(("Billigst efter kampagnen", b2, f"{kr(b2['pris'])} kr./md. uden intropris"))
    kort2 = "".join(f'<div class="bk bk2"><p class="bk-l">{l}</p><div class="bk-logo">{c["logo"](a["udbyder"], 22) or "<b>" + e(nv(a)) + "</b>"}</div>'
                    f'<p class="bk-p"><b class="tal">{kr(a["aar1"])} kr.</b> første år</p><p class="bk-u">{e(a["navn"])} · {u}</p>{kn(a)}</div>'
                    for l, a, u in andre)
    bk_html = (f'<section class="boks-hvid" aria-labelledby="bk-h"><h2 id="bk-h">Billigste 5G-internet pr. datagrænse</h2>'
               f'<p class="tab-under">Hvert kort viser det tilbud i gruppen, der koster mindst de første 12 måneder.</p>'
               f'<div class="bk-g">{kort}</div><h3 class="bk-h3">Billigst målt på andre måder</h3><div class="bk-g">{kort2}</div></section>')
    opt = "".join(f'<option value="{e(nv(a))}|{a["ned"]}|{e(a["navn"])}">{e(nv(a))} {e(a["navn"])} · {kr(a["pris"])} kr./md.</option>' for a in sorted(T, key=lambda a: (nv(a), a["navn"])))
    sk_html = (f'<section class="boks-hvid skift" id="skift" aria-labelledby="sk-h"><h2 id="sk-h">Skifteberegner: hvad sparer du, når din kampagne udløber?</h2>'
               f'<p class="tab-under">Vælg dit nuværende 5G-abonnement. Beregneren sætter 12 måneder til normalpris op mod det billigste første år hos de andre.</p>'
               f'<div class="sk-g"><div class="sk-f">'
               f'<label for="sk-nu">Dit abonnement i dag</label><select id="sk-nu"><option value="">Vælg abonnement</option>{opt}<option value="anden">Et andet, jeg skriver selv prisen</option></select>'
               f'<div class="sk-anden" hidden><label for="sk-pris">Din månedspris</label><input id="sk-pris" type="number" inputmode="numeric" min="0" placeholder="Fx 299"></div>'
               f'<label for="sk-ned">Krav til det nye</label><select id="sk-ned"><option value="alle">Ingen krav</option><option value="fri">Skal have fri data</option></select>'
               f'</div><div class="sk-res" aria-live="polite"><p class="sk-tom">Når du har valgt, ser du forskellen for de næste 12 måneder her.</p></div></div>'
               f'<p class="lille">Husk at tjekke, hvornår din binding udløber. Ellers betaler du for to abonnementer på samme tid.</p></section>')
    mp_l = [(c["mindstepris"](a), a) for a in T if c["mindstepris"](a) is not None]
    mp_min = min(mp_l, key=lambda x: x[0]) if mp_l else None
    spaend = (min(a["pris"] for a in T), max(a["pris"] for a in T))
    tk = [
        (ik('<rect x="3" y="4" width="18" height="17" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>', "#8a6a2a"),
         "Mindste beløb med binding", "Så meget kan det billigste tilbud med binding højst koste dig, hvis du opsiger, så snart du må.",
         (f"{kr(mp_min[0])} kr." if mp_min else "-"), (f"{e(nv(mp_min[1]))}, {mp_min[1]['binding']} mdr. med oprettelse" if mp_min else ""), "#t1", "Se tabellen"),
        (ik('<path d="M3 3v18h18"/><path d="m7 15 4-4 3 3 5-6"/>', "#4338ca"),
         "Spændet efter kampagnen", "Når introprisen slutter, skilles selskaberne. Forskellen mellem billigste og dyreste normalpris er stor.",
         f"{kr(spaend[0])}-{kr(spaend[1])} kr.", "normalpris pr. md.", "#t1", "Sortér tabellen efter pris efter kampagnen"),
        (ik('<path d="M12 2v20M2 12h20"/>', "#c2410c"),
         "Tilbud med fri data", "Med fri data slipper du for at holde øje med forbruget, når familien streamer.",
         f"{len(fri)} af {len(T)}", "tilbud i tabellen", "#bk-h", "Se billigste pr. datagrænse"),
    ]
    tk_html = ('<section class="boks-hvid tk-s" aria-labelledby="tk-h"><h2 id="tk-h">Tre tal om prisen på 5G-internet</h2><div class="tk-g">' +
               "".join(f'<div class="tk"><div class="tk-ik">{i}</div><p class="tk-l">{h}</p><p class="tk-tal tal">{tal}</p><p class="tk-u">{u}</p><p>{t}</p><a href="{l}">{lt}</a></div>'
                       for i, h, t, tal, u, l, lt in tk) + "</div></section>")
    # 6 videns-dropdowns om pris
    intro = [a for a in T if a.get("intro_pris")]
    lang = max(intro, key=lambda a: a["intro_mdr"]) if intro else None
    vA = vd("viden-intro", "kvit", "Hvor længe holder introprisen?", "Kampagnernes længde fra selskab til selskab",
            (f"{min(a['intro_mdr'] for a in intro)}-{max(a['intro_mdr'] for a in intro)} mdr." if intro else "-"),
            (f'<p class="vd-lead">Fra {min(a["intro_mdr"] for a in intro)} til {max(a["intro_mdr"] for a in intro)} måneder. '
             f'Længst er {e(nv(lang))} med {lang["intro_mdr"]} måneder til {kr(lang["intro_pris"])} kr.</p>' if lang else "<p>Ingen tilbud har intropris i dag.</p>") +
            '<table class="enkel"><thead><tr><th scope="col">Tilbud</th><th scope="col">Intropris</th><th scope="col">Derefter</th></tr></thead><tbody>' +
            "".join(f'<tr><th scope="row">{e(nv(a))} {e(a["navn"])}</th><td class="tal">{kr(a["intro_pris"])} kr. i {a["intro_mdr"]} mdr.</td><td class="tal">{kr(a["pris"])} kr.</td></tr>'
                    for a in sorted(intro, key=lambda a: -a["intro_mdr"])) + "</tbody></table>",
            "Tabellen på siden, aflæst hos selskaberne og i feedet.")
    vB = vd("viden-mindstepris", "laas", "Hvad er mindsteprisen?", "Det, du skal betale, selv om du fortryder",
            (f"{kr(mp_min[0])} kr." if mp_min else "-"),
            '<p class="vd-lead">Mindsteprisen er alle månederne i bindingsperioden plus oprettelse. Den skal selskabet oplyse, og du betaler den, '
            'selv om du opsiger tidligt.</p>' +
            (f'<p>Lavest blandt tilbuddene med binding er {e(nv(mp_min[1]))} med {kr(mp_min[0])} kr. Klik »Detaljer« i tabellen for at se tallet for de andre.</p>' if mp_min else ""),
            "Mine beregninger ud fra priserne i tabellen.")
    vC = vd("viden-normalpris", "hast", "Hvad koster det efter kampagnen?", "Normalprisen, du ender med at betale",
            f"{kr(spaend[0])}-{kr(spaend[1])} kr.",
            f'<p class="vd-lead">Mellem {kr(spaend[0])} og {kr(spaend[1])} kr. om måneden. Billigst er {e(nv(b2))} {e(b2["navn"])}.</p>'
            '<p>Beholder du abonnementet i flere år, vejer normalprisen tungere end introprisen. Brug skyderen i toppen af siden til at se, '
            'hvem der er billigst over 24 eller 36 måneder.</p>',
            "Tabellen på siden.")
    n_opr = [a for a in T if a.get("oprettelse")]
    vD = vd("viden-oprettelse", "boks", "Koster det noget at komme i gang?", "Oprettelse, fragt og router",
            f"{len(T) - len(n_opr)} gratis",
            f'<p class="vd-lead">{len(T) - len(n_opr)} af {len(T)} tilbud har gratis oprettelse. '
            + (f'Oprettelse koster noget hos {", ".join(e(nv(a)) for a in n_opr)}.' if n_opr else "") + '</p>'
            '<p>Hiper skriver, at både oprettelse og forsendelse er 0 kr. Oister betaler returfragten, når routeren skal sendes tilbage.</p>',
            c["kilde"]("https://www.hiper.dk/bredbaand", "hiper.dk") + " og " + c["kilde"]("https://www.oister.dk/internet/5g/", "oister.dk") + ", aflæst 21. december 2026.")
    vE = vd("viden-samlerabat", "net", "Kan jeg få rabat med mit mobilabonnement?", "Samlerabat hos Norlys og Call me",
            "30 kr./md.",
            '<p class="vd-lead">Ja, hos nogle. Norlys og Call me giver begge 30 kr. om måneden i rabat på 5G-internettet, når du også har mobil hos dem.</p>'
            '<p>Rabatten er ikke regnet med i tabellen, fordi den kræver et andet abonnement. Over et år er den 360 kr. værd.</p>',
            c["kilde"]("https://shop.norlys.dk/internet/5g-internet/", "shop.norlys.dk") + " og " + c["kilde"]("https://www.callme.dk/abonnementer/bredbaand/", "callme.dk") + ", aflæst 21. december 2026.")
    vF = vd("viden-slutdato", "kal", "Hvornår slutter tilbuddene?", "Kampagner med en fast sidste dag",
            "3 datoer",
            '<p class="vd-lead">Tre selskaber skriver en sidste bestillingsdag: 3 til og med 27. december 2026, Oister til og med 4. januar 2027 '
            'og Norlys til og med 31. januar 2027.</p><p>Bestiller du efter datoen, kan prisen være en anden. Ved hvert tilbud står også, '
            'hvornår introprisen ca. slutter, hvis du bestiller i dag.</p>',
            c["kilde"]("https://www.3.dk/internet/3internet/kampagne", "3.dk") + ", " + c["kilde"]("https://www.oister.dk/internet/5g/", "oister.dk") + " og " +
            c["kilde"]("https://shop.norlys.dk/internet/5g-internet/", "shop.norlys.dk") + ", aflæst 21. december 2026.")
    viden1 = ('<section class="boks-hvid viden" aria-labelledby="vd1-h"><h2 id="vd1-h">Sådan hænger prisen sammen</h2>'
              f'<p class="tab-under">Introprisen, mindsteprisen og normalprisen. Klik for at folde ud.</p><div class="vd-g">{vA}{vB}{vC}</div></section>')
    viden2 = ('<section class="boks-hvid viden" aria-labelledby="vd2-h"><h2 id="vd2-h">Små ting, der flytter prisen</h2>'
              '<p class="tab-under">Oprettelse, samlerabat og sidste bestillingsdag.</p>'
              f'<div class="vd-g">{vD}{vE}{vF}</div></section>')
    hero = f"""<section class="hero hero-b" aria-label="Billigste 5G-internet lige nu">
 <div class="hero-v">
  <p class="eyebrow">Priser tjekket {c['dato'](c['I_DAG_ISO'])}</p>
  <h1 class="serif">Billigste <em>5G-internet</em> lige nu</h1>
  {c["kort_svar"](ks)}
  {c["tabel_adr"]("hb-adr", "", "Tjek adressen")}
  <div class="hb-kpi"><div>Laveste månedspris<b class="tal">{kr(lav)} kr.</b><span>i en kampagne</span></div>
   <div>Billigst efter kampagnen<b class="tal">{kr(b2['pris'])} kr.</b><span>pr. md., {e(nv(b2))}</span></div>
   <div>{"Prisændringer" if n_ae else "Med fri data"}<b class="tal">{n_ae if n_ae else len([a for a in T if a.get("data") == "fri"])}</b><span>{"siden målingen startede" if n_ae else "af " + str(len(T)) + " tilbud"}</span></div></div>
  <div class="hb-cta"><a class="knap" href="#t1">Se alle {len(T)} tilbud</a><a class="knap knap-alm" href="#skift">Regn på et skift</a></div>
  <!--byline-->
 </div>
 <div class="hero-h hb-kort" id="top5">
  <h2>Top 5 billigste 5G-internet i {c['maaned']()}</h2>
  <div class="hb-sl"><div class="hb-sl-v"><label for="hb-mdr">Hvor mange måneder beholder du det?</label><b><span class="hb-n tal">12</span> mdr.</b></div>
   <input id="hb-mdr" type="range" min="1" max="36" value="12" step="1" aria-describedby="hb-besked">
   <div class="hb-sl-p" role="group" aria-label="Vælg periode"><button type="button" data-m="6">6 mdr.</button><button type="button" data-m="12" class="on">1 år</button><button type="button" data-m="24">2 år</button><button type="button" data-m="36">3 år</button></div></div>
  <p class="hb-besked" id="hb-besked">Listen viser samlet pris for 12 måneder med oprettelse. Flyt skyderen, og se om førstepladsen skifter, når du regner længere frem.</p>
  <ol class="hb-liste">{top_h}</ol>
  <p class="hb-ann">Annoncelinks giver mig provision. Listen er sorteret efter pris, og ved lige pris står annoncøren først. Normalprisen regnes som uændret efter kampagnen.</p>
 </div>
</section>"""
    faq = [
        ("Hvad er det billigste 5G-internet lige nu?",
         f"Målt på de første 12 måneder er det {nv(b1)} {b1['navn']} med {kr(b1['aar1'])} kr. i alt. Efter kampagnen er {nv(b2)} billigst med {kr(b2['pris'])} kr./md."),
        ("Er 5G-internet billigere end fast bredbånd?",
         "Ofte i starten, fordi kampagnerne er lave, og ingen af tilbuddene her tager betaling for oprettelse. "
         "Efter kampagnen koster 5G-internet "
         f"{kr(min(a['pris'] for a in T))}-{kr(max(a['pris'] for a in T))} kr./md., så regn hele perioden med, før du vælger."),
        ("Hvorfor står det billigste tilbud ikke øverst efter kampagnen?",
         "Tabellen sorterer efter prisen det første år. Et tilbud med lang og lav intropris kan vinde det første år og tabe bagefter. "
         "Skift sortering til »Pris efter kampagnen«, eller se den anden tabel længere nede."),
    ]
    ind = (c["tilbudstabel"](T, "Alle 5G-tilbud, billigst først", "/billigste-5g-internet/", synlige=6, adresse=True,
                             undertekst="Skift mellem 6, 12 og 24 måneder for at se rækkefølgen ændre sig.") +
           pa_html + viden1 + bk_html + sk_html + viden2 +
           _kompakt(c, efter, [("Normalpris", lambda a: f'<b class="tal">{kr(a["pris"])} kr./md.</b>'),
                               ("Pris pr. Mbit", lambda a: f'{a["pris"] / a["ned"]:.2f}'.replace(".", ",") + " kr."),
                               ("Data", lambda a: e(c["data_tekst"](a.get("data")) or "Ikke oplyst")),
                               ("Over 24 mdr.", lambda a: f'{kr((a.get("intro_pris") or 0) * min(a.get("intro_mdr") or 0, 24) + a["pris"] * (24 - min(a.get("intro_mdr") or 0, 24)) + (a.get("oprettelse") or 0))} kr.')],
                    "Billigst, når introprisen er slut", "Sorteret efter normalprisen. Pris pr. Mbit er normalprisen delt med den lovede downloadhastighed.") +
           tk_html +
           '<section class="boks-hvid"><h2>Sådan holder du prisen nede</h2><ol class="trin">'
           "<li><strong>Notér slutdatoen.</strong> Under hvert tilbud står, hvornår introprisen ca. udløber.</li>"
           "<li><strong>Vent på bindingen.</strong> Skift, når bindingen er slut, så du ikke betaler dobbelt.</li>"
           '<li><strong>Tjek igen.</strong> Kom tilbage hertil, når kampagnen slutter, eller brug <a href="#skift">skifteberegneren</a>.</li>'
           "</ol>" + _p('Vil du helst ikke være bundet, så starter du på <a href="/5g-internet-uden-binding/">5G-internet uden binding</a>. '
                        'Vil du først se, om signalet holder, så slå adressen op på <a href="/">forsiden</a>.') + "</section>" +
           c["faqblok"](faq, "/billigste-5g-internet/"))
    il = _produkt_ld(c, T, f"Billigste 5G-internet i {c['maaned']()}")
    c["shell"](sti="/billigste-5g-internet/", titel=f"Billigste 5G-internet {c['maaned']()}: fra {kr(lav)} kr./md.",
               beskrivelse=(f"Det billigste 5G-internet til hjemmet: fra {kr(lav)} kr./md. og {kr(b1['aar1'])} kr. for første år. "
                            "Top 5, pris efter kampagnen og prisændringer."),
               h1="Billigste 5G-internet lige nu", krumme="Billigste 5G-internet", indhold=ind, faq=faq, ekstra_ld=[il], hero=hero,
               js_adr=True, og=c["OG"].get("billigste"))


# ------------------------------------------------------------------ uden binding

def uden_binding(c):
    kr, e, T = c["kr"], c["e"], c["TILBUD"]
    ub = [a for a in T if not a.get("binding")]
    mb = [a for a in T if a.get("binding")]
    b = c["billigst"](ub) if ub else None
    mb_b = c["billigst"](mb) if mb else None
    if b:
        ks = (f"{len(ub)} af {len(T)} 5G-tilbud kan opsiges løbende. Billigst af dem er {e(_nv(c, b))} {e(b['navn'])} med "
              f"{kr(b['aar1'])} kr. det første år og {e((c['data_tekst'](b.get('data')) or 'datagrænse ikke oplyst').lower())}. "
              f"Med 6 måneders binding kan du komme ned på {kr(mb_b['aar1'])} kr. det første år.")
    else:
        ks = "Lige nu har ingen af tilbuddene i tabellen en pris uden binding."
    ind = (c["kort_svar"](ks) +
           (c["tilbudstabel"](ub, "5G-internet du kan opsige når som helst", "/5g-internet-uden-binding/", synlige=10, filtre=False,
                              undertekst="Kun tilbud uden binding, sorteret efter pris første år.") if ub else "") +
           '<section class="boks-hvid"><h2>Hvornår betaler binding sig?</h2>' +
           _p(f"{len(mb)} af {len(T)} 5G-tilbud kræver 6 måneders binding til gengæld for en lavere intropris. Af dem "
              f"er {e(_nv(c, mb_b))} billigst med {kr(mb_b['aar1'])} kr. det første år." if mb_b else "",
              (f"Uden binding går normalprisen fra {kr(min(a['pris'] for a in ub))} til {kr(max(a['pris'] for a in ub))} kr./md., mens tilbuddene med binding ligger på "
               f"{kr(min(a['pris'] for a in mb))}-{kr(max(a['pris'] for a in mb))} kr. efter kampagnen. Friheden koster altså ikke nødvendigvis ekstra. " if ub and mb else "")
              + "Fordelen er, at du kan stoppe, hvis signalet skuffer, og ved 5G ved du først, hvor godt det virker, når routeren står i stuen.",
              'Vil du prøve et tilbud med binding, så se efter garantier: 3 skriver, at de giver 30 dages tilfredshedsgaranti. '
              'Se alle vilkår på <a href="/5g-udbydere/">siden om udbyderne</a>.') +
           "</section>" +
           '<section class="boks-hvid"><h2>Før du bestiller uden binding</h2><ol class="trin">'
           "<li><strong>Tjek opsigelsen.</strong> Ingen binding er ikke det samme som ingen opsigelse. Se feltet »Opsigelse« under »Detaljer«.</li>"
           "<li><strong>Tjek routeren.</strong> Duka skriver ikke, at en router følger med, så regn med at skaffe en selv.</li>"
           '<li><strong>Slå adressen op.</strong> Brug <a href="/">adressetjekket</a> for at se, om signalet er stærkt nok, før du skifter.</li>'
           "</ol>" + _p('Er prisen vigtigere end friheden, så sammenlign med <a href="/billigste-5g-internet/">det billigste 5G-internet</a> med binding.') + "</section>")
    faq_ub = [
        ("Kan jeg opsige 5G-internet uden binding med det samme?",
         "Uden binding er der ingen mindsteperiode, men der kan stadig være et opsigelsesvarsel. Klik »Detaljer« i tabellen, og se feltet »Opsigelse«."),
        ("Skal routeren retur, når jeg stopper?",
         "Er det en lånerouter, ja. Oister skriver fx, at routeren skal sendes tilbage med strømforsyning og kabler. Duka skriver ikke, at en router følger med."),
        ("Hvad er bedst til sommerhus eller kortvarig brug?",
         'Et tilbud uden binding, så du kun betaler for de måneder, du bruger det. Se beregningen på <a href="/5g-internet-sommerhus/">5G-internet i sommerhuset</a>.'),
    ]
    t = (f"5G-internet uden binding: {len(ub)} tilbud" if ub else "5G-internet uden binding")
    titel = t + " sammenlignet" if len(t) + 13 <= 62 else t
    c["shell"](sti="/5g-internet-uden-binding/", titel=titel,
               beskrivelse=(f"5G-internet til hjemmet uden binding, som du kan opsige løbende. Se pris første år, datagrænse og router, "
                            f"og hvornår binding kan betale sig."),
               h1="5G-internet uden binding", krumme="5G-internet uden binding", indhold=ind + c["faqblok"](faq_ub, "/5g-internet-uden-binding/"), faq=faq_ub,
               ekstra_ld=[_produkt_ld(c, ub, "5G-internet uden binding")] if ub else None)


# ------------------------------------------------------------------ udbydere

def udbydere(c):
    kr, e, T, S = c["kr"], c["e"], c["TILBUD"], c["SELSKABER"]
    pr = {}
    for a in T:
        pr.setdefault(a["udbyder"], []).append(a)
    orden = sorted(pr, key=lambda u: min(x["aar1"] for x in pr[u]))
    rk = []
    for u in orden:
        s = S.get(u, {})
        m = min(pr[u], key=lambda a: a["aar1"])
        g = c["egenskaber"](m)
        io = lambda x: e(x) if x else '<span class="io">Ikke oplyst</span>'
        navn = e(s.get("navn", u))
        lnk = f'<a href="/{u}-5g-internet/">{navn}</a>' if s.get("side") else navn
        rk.append(f'<tr><th scope="row">{lnk}</th><td class="tal">{kr(m["aar1"])} kr.</td><td>{io(g["data"])}</td><td>{io(g["router"])}</td>'
                  f'<td>{_bind(m)}</td><td class="tal">{kr(m["ned"])}/{kr(m["op"])}</td></tr>')
    tab = ('<section class="boks-hvid"><h2>Udbyderne side om side</h2><p class="tab-under">Hvert selskabs billigste 5G-tilbud målt på første år. '
           'Klik på navnet for at læse mere om selskabet.</p><div class="rul"><table class="enkel"><thead><tr><th scope="col">Udbyder</th>'
           '<th scope="col">Første år fra</th><th scope="col">Data</th><th scope="col">Router</th><th scope="col">Binding</th><th scope="col">Mbit/s op til</th>'
           f'</tr></thead><tbody>{"".join(rk)}</tbody></table></div></section>')
    net = [s for s in S.values() if s.get("net")]
    ks = (f"{len(orden)} selskaber sælger 5G-internet til hjemmet i tabellen her. Billigst det første år er {e(S[orden[0]]['navn'])}, "
          f"og dyrest er {e(S[orden[-1]]['navn'])}. Router, datagrænse og binding varierer, så tjek de tre kolonner, før du vælger.")
    ind = (c["kort_svar"](ks) + tab +
           '<section class="boks-hvid"><h2>Hvilket mobilnet bruger selskaberne?</h2>' +
           _p("Det betyder noget, fordi dækningen kan være forskellig fra net til net på samme adresse. "
              + (" og ".join(e(s["navn"]) for s in net) + f" skriver selv, at de bruger {e(net[0]['net'])}. " if net else "")
              + "De andre selskaber skriver det ikke på den side, jeg har aflæst, så her står »Ikke oplyst«.",
              "Vil du vide, hvilket net der er bedst hos dig, så se de enkelte selskabers dækningskort. Kortlægningen fra Digitaliseringsstyrelsen "
              "viser kun den højeste hastighed på adressen, ikke hvilket net den kommer fra.") + "</section>" +
           '<section class="boks-hvid"><h2>Garantier og særlige vilkår</h2><ul>' +
           "".join(f'<li><strong>{e(s["navn"])}:</strong> {e(s["fakta"]["ekstra"])}.</li>' for s in sorted(S.values(), key=lambda s: s["navn"]) if s.get("fakta", {}).get("ekstra")) +
           '</ul><p class="lille">Aflæst på selskabernes egne sider 21. december 2026.</p>' +
           _p('Alle tilbud med pris, data og router står i <a href="/#t1">tabellen på forsiden</a>.') + "</section>")
    c["shell"](sti="/5g-udbydere/", titel=f"5G-udbydere: {len(orden)} selskaber med 5G-internet",
               beskrivelse=("Alle udbydere af 5G-internet til hjemmet side om side: pris første år, datagrænse, router, binding og hastighed. "
                            "Med kilde ved hvert tal."),
               h1="Udbydere af 5G-internet", krumme="5G-udbydere", indhold=ind)


def selskabssider(c):
    kr, e, T, S = c["kr"], c["e"], c["TILBUD"], c["SELSKABER"]
    for slug, s in S.items():
        if not s.get("side"):
            continue
        L = [a for a in T if a["udbyder"] == slug]
        if not L:
            continue
        n = s["navn"]
        m = c["billigst"](L)
        g = c["egenskaber"](m)
        f = s.get("fakta", {})
        plads = sorted(T, key=lambda a: a["aar1"]).index(m) + 1
        ks = (f"{e(n)} sælger {len(L)} {'tilbud' if len(L) != 1 else 'tilbud'} på 5G-internet. Det billigste koster {kr(m['aar1'])} kr. det første år "
              f"({_md(c, m)}) og ligger nr. {plads} af {len(T)} i min sammenligning. "
              f"{e(n)} oplyser {e((g['data'] or 'ingen datagrænse').lower())} og {e((g['router'] or 'ingen router').lower())}.")
        felter = [("Datagrænse", g["data"]), ("Router", g["router"]), ("Hastighed", f.get("hastighed")), ("Opsigelse", f.get("opsigelse")),
                  ("Levering", f.get("levering")), ("Mobilnet", s.get("net")), ("Bemærk", f.get("ekstra"))]
        dl = "".join(f"<dt>{k}</dt><dd>{e(v) if v else '<span class=\"io\">Ikke oplyst</span>'}</dd>" for k, v in felter)
        src = f'{c["kilde"](s["fakta_url"], s["fakta_url"].split("/")[2].replace("www.", ""))}, aflæst {c["dato"](s["fakta_aflaest"])}' if s.get("fakta_url") else "feedet"
        andre = sorted([a for a in T if a["udbyder"] != slug], key=lambda a: a["aar1"])

        # Unikke tal for selskabet: samlet pris over tid og placering på flere mål
        def tot(a, n):
            mm = min(a.get("intro_mdr") or 0, n) if a.get("intro_pris") else 0
            return (a.get("intro_pris") or 0) * mm + a["pris"] * (n - mm) + (a.get("oprettelse") or 0)
        def plads(a, noegle):
            return sorted(T, key=noegle).index(a) + 1
        tid_rk = "".join(
            f'<tr><th scope="row">{e(a["navn"])}</th>' + "".join(f'<td class="tal">{kr(tot(a, n))} kr.</td>' for n in (6, 12, 24, 36)) + "</tr>" for a in L)
        tid = (f'<section class="boks-hvid"><h2>Hvad koster {e(n)} 5G-internet over tid?</h2>'
               f'<p class="tab-under">Det betaler du i alt hos {e(n)} med intropris og oprettelse. Normalprisen er regnet som uændret.</p>'
               f'<div class="rul"><table class="enkel"><thead><tr><th scope="col">Tilbud</th><th scope="col">6 mdr.</th><th scope="col">12 mdr.</th>'
               f'<th scope="col">24 mdr.</th><th scope="col">36 mdr.</th></tr></thead><tbody>{tid_rk}</tbody></table></div>'
               + (f'<p>På de tre år koster {e(n)}s billigste tilbud {kr(tot(m, 36))} kr., {kr(tot(m, 36) - tot(min(T, key=lambda a: tot(a, 36)), 36))} kr. mere end '
                f'det billigste over 36 måneder ({e(_nv(c, min(T, key=lambda a: tot(a, 36))))}, {kr(tot(min(T, key=lambda a: tot(a, 36)), 36))} kr.).</p>'
                if min(T, key=lambda a: tot(a, 36))["udbyder"] != slug else
                f'<p>Over tre år er {e(n)} {e(min(L, key=lambda a: tot(a, 36))["navn"])} det billigste i hele sammenligningen med {kr(min(tot(a, 36) for a in L))} kr.</p>')
               + '</section>')
        maal = [("Pris første år", plads(m, lambda a: a["aar1"])), ("Pris efter kampagnen", plads(m, lambda a: (a["pris"], a["aar1"]))),
                ("Pris over 36 mdr.", plads(m, lambda a: tot(a, 36))), ("Hastighed (download)", plads(m, lambda a: -a["ned"]))]
        rang = (f'<section class="boks-hvid"><h2>{e(n)}s placering blandt {len(T)} tilbud</h2><div class="hd-strip" style="margin:8px 0 0;max-width:none">'
                + "".join(f'<div>{l}<b class="tal">nr. {r}</b></div>' for l, r in maal) +
                f'</div><p class="lille">Placeringen gælder {e(n)}s billigste tilbud ({e(m["navn"])}). Ved lige tal afgør næste kriterium.</p></section>')
        samme = [a for a in andre if (a.get("data") == "fri") == (m.get("data") == "fri")]
        alt2 = samme[0] if samme else None
        alt_html = ""
        if alt2:
            dt = "fri data" if m.get("data") == "fri" else "en datagrænse eller uoplyst data"
            alt_html = (f'<section class="boks-hvid"><h2>Alternativet til {e(n)}</h2>'
                        + _p(f"Blandt de andre tilbud med {dt} er {e(_nv(c, alt2))} {e(alt2['navn'])} billigst det første år med {kr(alt2['aar1'])} kr. "
                             f"Det er {kr(abs(alt2['aar1'] - m['aar1']))} kr. {'mindre' if alt2['aar1'] < m['aar1'] else 'mere'} end {e(n)}. "
                             f"Efter kampagnen koster {e(_nv(c, alt2))} {kr(alt2['pris'])} kr./md. mod {kr(m['pris'])} kr./md. hos {e(n)}.")
                        + "</section>")
        alt = andre[0] if andre else None
        ind = (c["kort_svar"](ks) +
               f'<section class="boks-hvid"><h2>Fakta om {e(n)} 5G-internet</h2><dl class="fakta">{dl}</dl>'
               f'<p class="lille">Kilde: {src}. »Ikke oplyst« står, hvor {e(n)} ikke skriver det på sin side.</p></section>' +
               c["tilbudstabel"](L, f"{e(n)}s 5G-tilbud" if not n.endswith("s") else f"{e(n)}' 5G-tilbud", f"/{slug}-5g-internet/", synlige=5, filtre=False,
                                 undertekst=f"Pris for {e(n)} med kilde og dato.") +
               rang + tid + alt_html +
               f'<section class="boks-hvid"><h2>Sådan klarer {e(n)} sig mod de andre</h2>' +
               _p(f"Billigste tilbud fra {e(n)} koster {kr(m['aar1'])} kr. det første år og {kr(m['pris'])} kr./md. efter kampagnen.",
                  (f"Det er {kr(m['aar1'] - alt['aar1'])} kr. mere end {e(_nv(c, alt))} {e(alt['navn'])}, som er billigst det første år. "
                   if alt and alt["aar1"] < m["aar1"] else f"Ingen andre i sammenligningen er billigere end {e(n)} det første år. ") +
                  f'Sæt {e(n)} op mod de andre på <a href="/5g-udbydere/">udbydersiden</a>, og tjek signalet hos dig med <a href="/">adressetjekket</a>, før du bestiller hos {e(n)}.') +
               "</section>")
        fq = [(f"Hvad koster {n} 5G-internet?",
               f"Fra {_md(c, m)} Det første år koster {e(m['navn'])} {kr(m['aar1'])} kr. med oprettelse."),
              (f"Har {n} 5G-internet binding?",
               (f"Nej, {n} har ingen binding på {e(m['navn'])}." if not m.get("binding") else f"Ja, {m['binding']} måneder. Mindsteprisen er {kr(c['mindstepris'](m))} kr.")
               + (f" Opsigelse: {e(f['opsigelse'])}." if f.get("opsigelse") else "")),
              (f"Får jeg en router med hos {n}?",
               (f"{n} skriver: {e(g['router'])}." if g["router"] else f"{n} skriver ikke på sin side, at der følger en router med."))]
        if s.get("net"):
            fq.append((f"Hvilket mobilnet bruger {n}?", f"{n} skriver selv, at abonnementet kører på {e(s['net'])}."))
        ind += c["faqblok"](fq, f"/{slug}-5g-internet/")
        titel = f"{n} 5G-internet: pris, data og router"
        if len(titel) < 30:
            titel = f"{n} 5G-internet til hjemmet: pris, data og router"
        c["shell"](sti=f"/{slug}-5g-internet/", titel=titel,
                   beskrivelse=(f"{n} 5G-internet til hjemmet: {len(L)} {'tilbud' if len(L) != 1 else 'tilbud'} fra {kr(m['aar1'])} kr. første år. "
                                f"Se datagrænse, router, binding og pris efter kampagnen."),
                   h1=f"{n} 5G-internet", krumme=f"{n} 5G-internet", indhold=ind, faq=fq,
                   ekstra_ld=[_produkt_ld(c, L, f"{n} 5G-internet")])


# ------------------------------------------------------------------ router

def router(c):
    kr, e, T, S = c["kr"], c["e"], c["TILBUD"], c["SELSKABER"]
    rk = []
    set_ = set()
    for a in sorted(T, key=lambda a: _nv(c, a)):
        if a["udbyder"] in set_:
            continue
        set_.add(a["udbyder"])
        s = S.get(a["udbyder"], {})
        g = c["egenskaber"](a)
        rk.append(f'<tr><th scope="row">{e(s.get("navn", a["udbyder"]))}</th><td>{e(g["router"]) if g["router"] else "<span class=\"io\">Ikke oplyst</span>"}</td>'
                  f'<td>{"Ja" if g["gratis_router"] else "Ikke oplyst"}</td>'
                  f'<td>{e(s.get("fakta", {}).get("levering")) if s.get("fakta", {}).get("levering") else "<span class=\"io\">Ikke oplyst</span>"}</td></tr>')
    n_r = sum(1 for a in T if c["egenskaber"](a)["gratis_router"])
    ks = (f"I {n_r} af {len(T)} 5G-tilbud følger der en router med uden ekstra betaling, oftest som lånerouter, du sender retur, når du stopper. "
          "Ingen af selskaberne skriver routermodellen på den side, jeg har aflæst, så den står ikke her. "
          "Placeringen ved et vindue tæller mere for hastigheden end modellen.")
    faq_r = [
        ("Kan jeg bruge min egen 5G-router?",
         "Det kræver en router, der kan tage et SIM-kort og bruge 5G. Duka skriver ikke, at der følger en router med, så regn med selv at skaffe en."),
        ("Hvor skal 5G-routeren stå?",
         "Højt og ved et vindue, helst i den side af huset, der vender mod nærmeste mast. Prøv flere steder, og se signalstyrken i routerens app eller lys."),
        ("Hvad sker der med lånerouteren, når jeg opsiger?",
         "Den skal sendes retur. Oister skriver, at den skal returneres i god stand med strømforsyning og kabler, og at de betaler fragten."),
    ]
    ind = (c["kort_svar"](ks) +
           '<section class="boks-hvid"><h2>Router hos hvert selskab</h2><p class="tab-under">Aflæst på selskabernes egne sider og i feedet.</p>'
           f'<div class="rul"><table class="enkel"><thead><tr><th scope="col">Selskab</th><th scope="col">Router</th><th scope="col">Uden ekstra betaling</th><th scope="col">Levering og retur</th></tr></thead>'
           f'<tbody>{"".join(rk)}</tbody></table></div></section>' +
           '<section class="boks-hvid"><h2>Hvor skal 5G-routeren stå?</h2>' +
           _p("Hiper skriver, at hastigheden på 5G bygger på udendørs dækning og påvirkes af terræn og bebyggelse. Inde i huset skal signalet "
              "igennem vægge og vinduer, og det koster hastighed.",
              "Derfor giver det mening at prøve routeren flere steder: højt oppe, ved et vindue og helst i den side af huset, der vender mod nærmeste mast. "
              "De fleste routere viser signalstyrken i en app eller med lys, så du kan se forskellen med det samme.",
              'Kommer du ikke over 100 Mbit/s nogen steder, så se om kortlægningen viser noget bedre på adressen med <a href="/">adressetjekket</a>, '
              'eller læs om <a href="/5g-eller-fibernet/">alternativet med et kabel</a>.') + "</section>" +
           '<section class="boks-hvid"><h2>Lånerouter eller din egen?</h2>' +
           _p("En lånerouter er det nemmeste: den er sat op til selskabets net, og du betaler ikke for den. Til gengæld skal den retur. "
              "Oister skriver, at den skal sendes tilbage i god stand sammen med strømforsyning og kabler.",
              'Duka skriver ikke, at der følger en router med deres 5G-abonnement. Vælger du det, skal du selv købe en router, der kan tage et SIM-kort og bruge 5G. '
              'Se prisen på Dukas abonnement i <a href="/5g-internet-uden-binding/">tabellen over tilbud uden binding</a>.') + "</section>" +
           _kompakt(c, [a for a in sorted(T, key=lambda a: a["aar1"]) if c["egenskaber"](a)["gratis_router"]],
                    [("Router", lambda a: e(c["egenskaber"](a)["router"])), ("Første år", lambda a: f'<b class="tal">{kr(a["aar1"])} kr.</b>')],
                    "Billigste 5G-internet med router", "Kun tilbud, hvor en router følger med uden ekstra betaling.") +
           c["faqblok"](faq_r, "/5g-router/"))
    c["shell"](sti="/5g-router/", titel="5G-router: hvem giver den med, og hvor skal den stå?",
               beskrivelse=(f"Se hvilke af {len(T)} tilbud på 5G-internet der har router med, om den skal returneres, "
                            "og hvor du skal placere den for at få bedst signal."),
               h1="5G-router til hjemmet", krumme="5G-router", indhold=ind, faq=faq_r)


# ------------------------------------------------------------------ hastighed

def hastighed(c):
    kr, e, T, S = c["kr"], c["e"], c["TILBUD"], c["SELSKABER"]
    D = c["DAEKNING"]
    rk = "".join(f'<tr><th scope="row">{e(s["navn"])}</th><td>{e(s["fakta"]["hastighed"])}</td></tr>'
                 for s in sorted(S.values(), key=lambda s: s["navn"]) if s.get("fakta", {}).get("hastighed"))
    fri, gb, ukendt = _datatal(c)
    if D:
        t = D["tot"]
        mh = t["mobil_hast"]
        fordeling = ("<h3>Hastighed for mobilt bredbånd på adresserne</h3>"
                     '<div class="rul"><table class="enkel"><thead><tr><th scope="col">Højeste hastighed</th><th scope="col">Adresser</th><th scope="col">Andel</th></tr></thead><tbody>' +
                     "".join(f'<tr><th scope="row">{l}</th><td class="tal">{kr(mh[k])}</td><td class="tal">{_pct(mh[k], t["adresser"])} %</td></tr>'
                             for k, l in (("under_100", "Under 100 Mbit/s"), ("100_299", "100-299 Mbit/s"), ("300_499", "300-499 Mbit/s"),
                                          ("500_999", "500-999 Mbit/s"), ("1000_plus", "1.000 Mbit/s eller mere")) if mh[k]) +
                     "</tbody></table></div>"
                     f'<p class="lille">Kilde: Digitaliseringsstyrelsen, Bredbåndskortlægningen 2026, {kr(t["adresser"])} adresser. Mine beregninger. '
                     "Tallene er selskabernes beregnede udendørs hastighed og gælder 4G og 5G samlet.</p>")
        ks = (f"Selskaberne lover op til 700-1.000 Mbit/s, men Oister og 3 skriver, at du kan forvente 25-954 Mbit/s ned og 23-94 Mbit/s op udendørs. "
              f"I Bredbåndskortlægningen er medianen for mobilt bredbånd {kr(t['median_mobil'])} Mbit/s, "
              f"og {_pct(mh['under_100'], t['adresser'])} % af adresserne ligger under 100 Mbit/s.")
    else:
        fordeling = ""
        ks = ("Selskaberne lover op til 700-1.000 Mbit/s, men Oister og 3 skriver, at du kan forvente 25-954 Mbit/s ned og 23-94 Mbit/s op udendørs. "
              "Indendørs er det typisk lavere.")
    ind = (c["kort_svar"](ks) +
           '<section class="boks-hvid"><h2>Hvad selskaberne selv skriver om hastigheden</h2>'
           f'<div class="rul"><table class="enkel"><thead><tr><th scope="col">Selskab</th><th scope="col">Hastighed ifølge selskabet</th></tr></thead><tbody>{rk}</tbody></table></div>'
           '<p class="lille">Aflæst på selskabernes egne sider 21. december 2026.</p>' + fordeling + "</section>" +
           '<section class="boks-hvid"><h2>Upload er 5G-internettets svage punkt</h2>' +
           _p(f"I tabellen ligger uploaden på {kr(min(a['op'] for a in T))}-{kr(max(a['op'] for a in T))} Mbit/s, mens downloaden lover op til "
              f"{kr(min(a['ned'] for a in T))}-{kr(max(a['ned'] for a in T))} Mbit/s. Til streaming og nettet i almindelighed betyder upload ikke meget.",
              "Holder du mange videomøder, sender store filer til arbejdet eller tager backup af billeder i skyen, så mærker du den lave upload. "
              'Her kan en fast forbindelse være bedre. Se <a href="/5g-eller-fibernet/">forskellen på 5G og fibernet</a>.') + "</section>" +
           '<section class="boks-hvid"><h2>Datagrænse: hvor meget er nok?</h2>' +
           _p(f"{len(fri)} af {len(T)} tilbud har fri data. Hos Call me kan du vælge 500 eller 1.000 GB, og Call me regner selv med, at "
              "300 GB rækker til almindelig brug for 1-2 personer, mens 1.000 GB svarer til 200-330 timers HD-streaming.",
              'Er I flere, der streamer, så sæt flueben ved »Fri data« i <a href="/billigste-5g-internet/">prisoversigten</a>.') + "</section>" +
           '<section class="boks-hvid"><h2>4G eller 5G: hvor stor er forskellen?</h2>' +
           _p("Oister skriver, at 5G-nettet giver op til 5 gange højere hastigheder end 4G. Alle tilbud i min sammenligning er 5G-abonnementer, "
              "men routeren falder tilbage til 4G, hvor der ikke er 5G-signal. Derfor kan to naboer med samme abonnement få forskellig hastighed.") + "</section>" +
           '<section class="boks-hvid"><h2>Hvorfor er mit 5G-internet langsomt?</h2><ul>'
           "<li><strong>Afstand til masten.</strong> Signalet bliver svagere, jo længere væk du er.</li>"
           "<li><strong>Vægge og vinduer.</strong> Selskaberne opgiver udendørs hastighed. Energiruder og beton dæmper signalet inde.</li>"
           "<li><strong>Mange brugere.</strong> Masten deles med alle i området, så aftenen er ofte langsommere end formiddagen.</li>"
           "<li><strong>4G i stedet for 5G.</strong> Viser routeren 4G, er du uden for 5G-dækningen eller tæt på kanten af den.</li></ul>"
           + _p('Se kortlægningens tal for dit postnummer på <a href="/5g-daekning/">5G-dækning</a>.') + "</section>" +
           '<section class="boks-hvid"><h2>Få mest ud af signalet</h2><ol class="trin">'
           '<li><strong>Slå adressen op.</strong> <a href="/">Adressetjekket</a> viser kortlægningens højeste hastighed hos dig.</li>'
           '<li><strong>Flyt routeren.</strong> Prøv flere vinduer og etager. Læs mere om <a href="/5g-router/">placering af routeren</a>.</li>'
           "<li><strong>Mål om aftenen.</strong> Hastigheden falder, når mange i området er på nettet samtidig.</li></ol></section>")
    faq_h = [
        ("Hvor hurtigt er 5G-internet?",
         "Selskaberne lover op til 700-1.000 Mbit/s ned. Oister og 3 skriver, at du kan forvente 25-954 Mbit/s ned og 23-94 Mbit/s op ved udendørs brug."),
        ("Er 5G hurtigt nok til gaming og hjemmearbejde?",
         "Download er sjældent problemet. Uploaden på under 100 Mbit/s og svingende hastighed om aftenen er det, du mærker ved store filer og mange videomøder."),
        ("Hvordan måler jeg min 5G-hastighed?",
         "Mål tæt på routeren med kabel eller stærkt wifi, og mål flere gange på forskellige tidspunkter. Sammenlign med kortlægningens tal for adressen."),
    ]
    ind += c["faqblok"](faq_h, "/5g-hastighed/")
    c["shell"](sti="/5g-hastighed/", faq=faq_h, titel="5G-hastighed: hvor hurtigt er 5G-internet hjemme?",
               beskrivelse=("Hvor hurtigt er 5G-internet til hjemmet i praksis? Selskabernes egne tal for download og upload, "
                            "mobilhastigheden i Danmark og hvor meget data du skal bruge."),
               h1="Hvor hurtigt er 5G-internet?", krumme="5G-hastighed", indhold=ind)


# ------------------------------------------------------------------ 5G eller fibernet

def mod_fiber(c):
    kr, e, T = c["kr"], c["e"], c["TILBUD"]
    D = c["DAEKNING"]
    fib = c["SITE"].get("soestersider", {}).get("fiber", "https://fibernetoverblik.dk/")
    lav = min((a.get("intro_pris") or a["pris"]) for a in T)
    ks = ("Vælg 5G, hvis du vil i gang i morgen uden gravearbejde, gerne vil kunne flytte forbindelsen, eller ikke kan få fibernet. "
          "Vælg fibernet, hvis det ligger på adressen, og du har brug for høj upload og stabil hastighed om aftenen. "
          f"5G-internet starter ved {kr(lav)} kr./md. i en kampagne.")
    rk = [("Etablering", "Router i stikkontakten, ingen tekniker", "Kræver stik i boligen, evt. gravning"),
          ("Upload", f"{kr(min(a['op'] for a in T))}-{kr(max(a['op'] for a in T))} Mbit/s i tilbuddene", "Typisk samme som download"),
          ("Stabilitet", "Afhænger af signal og antal brugere", "Påvirkes ikke af vejr og mast"),
          ("Kan flyttes", "Ja, routeren kan følge med", "Nej, forbindelsen hører til adressen"),
          ("Datagrænse", "Fri data eller grænse i GB", "Ingen grænse")]
    tab = ('<div class="rul"><table class="enkel"><thead><tr><th scope="col"></th><th scope="col">5G-internet</th><th scope="col">Fibernet</th></tr></thead><tbody>' +
           "".join(f'<tr><th scope="row">{a}</th><td>{b}</td><td>{f}</td></tr>' for a, b, f in rk) + "</tbody></table></div>")
    uf = ""
    if D:
        t = D["tot"]
        uf = _p(f"Ifølge Bredbåndskortlægningen har {kr(t['uden_fast'])} adresser hverken fiber, kabel-tv-net eller kobber. "
                "Her er mobilt bredbånd tit det eneste valg, og 5G er den hurtigste udgave af det.")
    ind = (c["kort_svar"](ks) +
           '<section class="boks-hvid"><h2>5G og fibernet side om side</h2>' + tab +
           '<p class="lille">5G-tallene er fra tabellen på 5goverblik. Beskrivelsen af fibernet er generel.</p></section>' +
           '<section class="boks-hvid"><h2>Når 5G er det rigtige valg</h2>' +
           _p("5G passer til lejligheder og huse, hvor der ikke ligger et kabel, til dig der flytter ofte, og til sommerhuset. "
              "Det passer også, hvis du mest streamer og surfer, fordi downloaden er høj, når signalet er godt.") + uf +
           _p('Start med at <a href="/">slå din adresse op</a>, så du ved, hvad mobilnettet kan levere hos dig.') + "</section>" +
           '<section class="boks-hvid"><h2>Når fibernet er bedre</h2>' +
           _p("Har du fiberstik i boligen, er det svært at slå på stabilitet og upload. Arbejder du hjemme med store filer eller mange videomøder, "
              "eller spiller du online, er den faste forbindelse det tryggeste valg.",
              f'Fibernet sammenligner jeg på søstersiden <a href="{e(fib)}" rel="noopener" target="_blank">fibernetoverblik.dk</a>, '
              "hvor du kan se priserne på din adresse.",
              f'Er du i tvivl om typen, kan du sammenligne fiber, kabel og 5G samlet på <a href="{e(c["SITE"]["soestersider"]["bredbaand"])}" rel="noopener">bredbaandoverblik.dk</a>. '
              "Den side ejer jeg også.") + "</section>" +
           '<section class="boks-hvid"><h2>Kan jeg have begge dele?</h2>' +
           _p("Ja. Nogle beholder 5G som reserve eller i sommerhuset og har fibernet derhjemme. "
              'Vælg i så fald et 5G-tilbud uden binding, så du kan stoppe, når du vil. Se <a href="/5g-internet-uden-binding/">dem her</a>.') + "</section>")
    c["shell"](sti="/5g-eller-fibernet/", titel="5G eller fibernet: hvad skal du vælge hjemme?",
               beskrivelse=("5G-internet eller fibernet? Forskellene på pris, upload, stabilitet og etablering, og hvornår det ene "
                            "er bedre end det andet. Neutral sammenligning."),
               h1="5G eller fibernet?", krumme="5G eller fibernet", indhold=ind)


# ------------------------------------------------------------------ om siden

def om_siden(c):
    e, T, S, SITE = c["e"], c["TILBUD"], c["SELSKABER"], c["SITE"]
    n_s = len({a["udbyder"] for a in T})
    ks = (f"5goverblik sammenligner kun 5G-internet til hjemmet. Siden ejes af {e(SITE['firma'])}, CVR {SITE['cvr']}, og drives af mig, "
          f"{e(SITE['ejer'])}. Lige nu er {len(T)} tilbud fra {n_s} selskaber med, og hver pris har en kilde og en dato.")
    ind = (c["kort_svar"](ks) +
           '<section class="boks-hvid" id="metode"><h2>Metode trin for trin</h2><ol class="trin">'
           "<li><strong>Feedet.</strong> To gange i døgnet henter siden selskabernes priser fra Adtraction, som er det netværk, annoncørerne bruger. Kun 5G-tilbud gemmes.</li>"
           "<li><strong>Kontrol på selskabets side.</strong> Jeg læser prisen på selskabets egen side. Står der noget andet end i feedet, retter jeg tallet og skriver kilden og datoen ved tilbuddet.</li>"
           "<li><strong>Prisrobot.</strong> Hver nat ser en robot efter, om de rettede priser stadig står på selskabets side. Gør de ikke, forsvinder rettelsen efter 14 dage.</li>"
           "<li><strong>Prishistorik.</strong> Dagens priser gemmes hver dag, så du kan se, hvornår et tilbud har ændret sig.</li>"
           "<li><strong>Adressen.</strong> Hastigheden pr. adresse kommer fra Digitaliseringsstyrelsens Bredbåndskortlægning. Opslaget sker i din browser.</li>"
           "<li><strong>Validering.</strong> Før siden går live, tjekker et program blandt andet titler, kilder og annoncelinks. Fejler noget, bliver siden ikke opdateret.</li>"
           "</ol></section>" +
           '<section class="boks-hvid" id="regler"><h2>Redaktionelle regler</h2><ul>'
           "<li>Jeg skriver kun tal, der står på selskabets egen side, i feedet eller i en offentlig kilde.</li>"
           "<li>Kan noget ikke dokumenteres, står der »Ikke oplyst«.</li>"
           "<li>Jeg linker ikke til andre sammenligningssider.</li>"
           "<li>Jeg skriver ikke anmeldelser eller tests, jeg ikke selv har lavet.</li></ul></section>" +
           '<section class="boks-hvid" id="annoncer"><h2>Sådan tjener siden penge</h2>' +
           _p("Når du klikker på en knap mærket »Annoncelink« og bestiller, får jeg provision fra selskabet gennem Adtraction. Det koster ikke dig noget ekstra.",
              "Rækkefølgen i tabellerne er efter pris. Koster to tilbud præcis det samme, står annoncøren først. Det er den eneste fordel, en annoncør får.",
              "Selskaber, jeg ikke får provision fra, får et almindeligt link og teksten »Jeg får ikke provision fra« ved tilbuddet.") + "</section>" +
           f'<section class="boks-hvid" id="emil"><h2>Om {e(SITE["ejer"])}</h2>' +
           _p(f"Jeg driver 5goverblik gennem {e(SITE['firma'])}. Jeg står også bag fibernetoverblik.dk og telemobil.dk, som er bygget på samme måde.",
              f'Finder du en fejl, så skriv til {e(SITE["kontakt"])}. Jeg retter den hurtigst muligt.') + "</section>")
    c["shell"](sti="/om-siden/", titel="Om 5goverblik: metode, regler og annoncer",
               beskrivelse=("Sådan sammenligner 5goverblik 5G-internet: hvor priserne kommer fra, hvordan de kontrolleres, "
                            "de redaktionelle regler og hvordan siden tjener penge."),
               h1="Om 5goverblik", krumme="Om siden", indhold=ind,
               ekstra_ld=[{"@context": "https://schema.org", "@type": "AboutPage", "url": c["BASE"] + "/om-siden/", "name": "Om 5goverblik",
                           "author": c["PERSON"], "publisher": c["ORG"]}])


def privatliv(c):
    e, SITE = c["e"], c["SITE"]
    ind = (c["kort_svar"]("5goverblik sætter ingen cookies til statistik eller annoncer. Klikker du på et annoncelink, kan Adtraction og selskabet sætte cookies på deres egne sider.") +
           '<section class="boks-hvid">' +
           _p(f"Dataansvarlig er {e(SITE['firma'])}, CVR {SITE['cvr']}. Du kan kontakte os på {e(SITE['kontakt'])}.",
              "Adressen, du skriver, bliver slået op i din egen browser i filer fra vores server. Adressen sendes ikke til os. "
              "Deler du et resultat, står adressen efter # i linket, og den del sendes heller ikke til serveren.",
              "Hvis opslaget af selskaber på adressen er slået til, sender vi adressens id til Digitaliseringsstyrelsen. "
              "For at begrænse misbrug tæller vi opslag pr. IP-adresse i ét minut, og IP-adressen gemmes kun som en hash.",
              "Vores webhotel, Simply, fører almindelige serverlogs til drift og sikkerhed.",
              "Annoncelinks går gennem Adtraction. Når du klikker, gælder Adtractions og selskabets egne regler for cookies.") +
           "</section>")
    c["shell"](sti="/privatliv/", titel="Privatliv og cookies på 5goverblik.dk",
               beskrivelse="Hvilke oplysninger 5goverblik.dk behandler, hvordan adresseopslaget virker, og hvilke cookies der kan blive sat, når du klikker på et annoncelink.",
               h1="Privatliv og cookies", krumme="Privatliv", indhold=ind)


def side404(c):
    ind = (c["kort_svar"]('Siden findes ikke. Gå til <a href="/">forsiden</a> og sammenlign 5G-internet, eller se <a href="/billigste-5g-internet/">det billigste 5G-internet</a>.'))
    c["shell"](sti="/404.html", titel="Siden blev ikke fundet | 5goverblik", beskrivelse="Siden findes ikke på 5goverblik.dk. Gå til forsiden og sammenlign 5G-internet til hjemmet, eller se de billigste tilbud.",
               h1="Siden blev ikke fundet", krumme="404", indhold=ind, noindex=True)


# ------------------------------------------------------------------ 5G-dækning

def daekning(c):
    kr, e, D = c["kr"], c["e"], c["DAEKNING"]
    if not D:
        return
    t = D["tot"]
    pn = D["pn"]
    dk_html, dk_ld = c["daekning_afsnit"]()
    # kommuner samlet (ét afsnit, ingen sider pr. by)
    kom = {}
    for x in pn:
        k = kom.setdefault(x[1] or "Ukendt", [0, 0, 0, 0])
        k[0] += x[2]; k[1] += x[3]; k[2] += x[4]; k[3] += x[8] if len(x) > 8 else 0
    kl = sorted(((n, v) for n, v in kom.items() if v[0] >= 1000), key=lambda kv: kv[1][1] / kv[1][0])
    rk = "".join(f'<tr><th scope="row">{e(n)}</th><td class="tal">{kr(v[0])}</td><td class="tal">{_pct(v[1], v[0])} %</td>'
                 f'<td class="tal">{_pct(v[2], v[0])} %</td><td class="tal">{_pct(v[3], v[0])} %</td></tr>' for n, v in kl)
    svagest, bedst = kl[0], kl[-1]
    mh = t["mobil_hast"]
    ks = (f"Ifølge Bredbåndskortlægningen kan {_pct(t['mobil_100'], t['adresser'])} % af {kr(t['adresser'])} danske adresser få mobilt bredbånd på mindst 100 Mbit/s, "
          f"og medianen er {kr(t['median_mobil'])} Mbit/s. Kortlægningen skiller ikke 4G og 5G ad. "
          f"Laveste andel over 100 Mbit/s har {e(svagest[0])} med {_pct(svagest[1][1], svagest[1][0])} %.")
    faq = [
        ("Hvordan ser jeg 5G-dækningen på min adresse?",
         "Skriv adressen i feltet øverst. Du får den højeste mobilhastighed, selskaberne har beregnet for adressen udendørs. Tjek også dit selskabs eget dækningskort."),
        ("Viser tallene 5G eller 4G?",
         "Begge dele. Bredbåndskortlægningen har ét samlet tal for mobilt bredbånd og skelner ikke mellem 4G og 5G. Derfor skriver jeg »mobilt bredbånd op til X Mbit/s«."),
        ("Hvorfor får jeg mindre, end kortet viser?",
         "Tallet er beregnet til udendørs brug med et godt signal. Inde dæmper vægge og vinduer signalet, og hastigheden deles med andre brugere på masten."),
    ]
    ind = (c["kort_svar"](ks) +
           '<div id="dk-adr">' + c["tabel_adr"]("dk-adr-felt", "Slå mobilhastigheden op på din adresse", "Tjek") + "</div>" +
           dk_html +
           f'<section class="boks-hvid"><h2>Mobilt bredbånd i alle kommuner</h2><p class="tab-under">{len(kl)} kommuner med mindst 1.000 adresser, '
           'sorteret med den laveste andel over 100 Mbit/s først. Kommunen er den, hvor flest af postnummerets adresser ligger.</p>'
           '<div class="rul"><table class="enkel"><thead><tr><th scope="col">Kommune</th><th scope="col">Adresser</th><th scope="col">Mindst 100 Mbit/s</th>'
           f'<th scope="col">Mindst 500 Mbit/s</th><th scope="col">Mobil hurtigere end kabel</th></tr></thead><tbody>{rk}</tbody></table></div>'
           f'<p>Højest ligger {e(bedst[0])}, hvor {_pct(bedst[1][1], bedst[1][0])} % af adresserne har mindst 100 Mbit/s.</p></section>'
           '<section class="boks-hvid"><h2>Hastigheden fordelt på adresser</h2><div class="rul"><table class="enkel"><thead><tr><th scope="col">Mobilt bredbånd op til</th>'
           '<th scope="col">Adresser</th><th scope="col">Andel</th></tr></thead><tbody>' +
           "".join(f'<tr><th scope="row">{l}</th><td class="tal">{kr(mh[k])}</td><td class="tal">{_pct(mh[k], t["adresser"])} %</td></tr>'
                   for k, l in (("under_100", "Under 100 Mbit/s"), ("100_299", "100-299 Mbit/s"), ("300_499", "300-499 Mbit/s"),
                                ("500_999", "500-999 Mbit/s"), ("1000_plus", "1.000 Mbit/s")) if mh[k]) +
           "</tbody></table></div>" +
           _p(f"{kr(t['fwa'])} adresser kan desuden få fast trådløst bredbånd, som er en antenne på huset i stedet for et SIM-kort i en router.",
              'Har du dækning, så se de billigste abonnementer i <a href="/billigste-5g-internet/">prisoversigten</a>, eller læs '
              '<a href="/5g-hastighed/">hvad selskaberne selv lover om hastigheden</a>.') + "</section>" +
           c["faqblok"](faq, "/5g-daekning/"))
    c["shell"](sti="/5g-daekning/", titel="5G-dækning i Danmark: mobilt bredbånd pr. postnummer",
               beskrivelse=(f"5G-dækning og mobilt bredbånd på din adresse, i dit postnummer og din kommune. {_pct(t['mobil_100'], t['adresser'])} % af adresserne "
                            "har mindst 100 Mbit/s ifølge Bredbåndskortlægningen."),
               h1="5G-dækning i Danmark", krumme="5G-dækning", indhold=ind, faq=faq, js_adr=True, ekstra_ld=[dk_ld] if dk_ld else None)


# ------------------------------------------------------------------ sommerhus

def sommerhus(c):
    kr, e, T = c["kr"], c["e"], c["TILBUD"]

    def tot(a, n):
        mm = min(a.get("intro_mdr") or 0, n) if a.get("intro_pris") else 0
        b = a.get("binding") or 0
        n2 = max(n, b)
        mm = min(a.get("intro_mdr") or 0, n2) if a.get("intro_pris") else 0
        return (a.get("intro_pris") or 0) * mm + a["pris"] * (n2 - mm) + (a.get("oprettelse") or 0)
    liste = sorted(T, key=lambda a: tot(a, 4))
    b4 = liste[0]
    ub = [a for a in T if not a.get("binding")]
    ks = (f"Bruger du sommerhuset nogle måneder om året, er et 5G-abonnement uden binding det fleksible valg. "
          f"Regnet over en sæson på 4 måneder er {e(_nv(c, b4))} {e(b4['navn'])} billigst med {kr(tot(b4, 4))} kr., "
          "hvor bindingen er regnet med. Call me skriver, at du kan tage den trådløse router med i sommerhuset.")
    rk = "".join(f'<tr><th scope="row">{e(_nv(c, a))} <small>{e(a["navn"])}</small></th>'
                 + "".join(f'<td class="tal">{kr(tot(a, n))} kr.</td>' for n in (3, 4, 6, 12))
                 + f'<td>{"Ingen" if not a.get("binding") else str(a["binding"]) + " mdr."}</td><td>{c["knap_html"](a, kort=True)}</td></tr>' for a in liste)
    faq = [
        ("Kan jeg tage min 5G-router med i sommerhuset?",
         "Call me skriver, at du kan tage den trådløse router med i sommerhuset. 3 skriver, at abonnementet kun kan bruges i Danmark. Tjek dit eget selskabs vilkår."),
        ("Kan jeg sætte abonnementet på pause om vinteren?",
         "Ingen af selskaberne skriver om pause på de sider, jeg har aflæst. Uden binding kan du i stedet opsige og bestille igen til foråret."),
        ("Er der 5G-dækning ved mit sommerhus?",
         'Slå sommerhusets adresse op på <a href="/5g-daekning/">siden om 5G-dækning</a>. Der står den højeste mobilhastighed, kortlægningen har for adressen.'),
    ]
    ind = (c["kort_svar"](ks) +
           '<section class="boks-hvid"><h2>Hvad koster 5G-internet i en sæson?</h2>'
           '<p class="tab-under">Samlet pris, hvis du har abonnementet i 3, 4, 6 eller 12 måneder. Har tilbuddet binding, betaler du mindst for bindingsperioden. '
           'Intropris og oprettelse er regnet med.</p>' + c["annonce"]() +
           '<div class="rul"><table class="enkel kompakt"><thead><tr><th scope="col">Tilbud</th><th scope="col">3 mdr.</th><th scope="col">4 mdr.</th>'
           f'<th scope="col">6 mdr.</th><th scope="col">12 mdr.</th><th scope="col">Binding</th><th scope="col"><span class="sr">Bestil</span></th></tr></thead><tbody>{rk}</tbody></table></div></section>' +
           '<section class="boks-hvid"><h2>Sådan får du internet i sommerhuset</h2><ol class="trin">'
           '<li><strong>Tjek signalet.</strong> Slå adressen op på <a href="/5g-daekning/">5G-dækning</a>. Sommerhuse ligger ofte langt fra masterne.</li>'
           f'<li><strong>Vælg binding efter sæsonen.</strong> {len(ub)} tilbud har ingen binding. Med 6 måneders binding betaler du mindst et halvt år.</li>'
           "<li><strong>Tag routeren med.</strong> Har du 5G-internet derhjemme, kan det være nok at tage routeren med, hvis selskabet tillader det.</li>"
           '<li><strong>Placér den ved et vindue.</strong> Læs om <a href="/5g-router/">placering af 5G-routeren</a>.</li></ol></section>' +
           c["faqblok"](faq, "/5g-internet-sommerhus/"))
    c["shell"](sti="/5g-internet-sommerhus/", titel="5G-internet i sommerhuset: pris for en sæson",
               beskrivelse=(f"5G-internet til sommerhuset: se hvad {len(T)} abonnementer koster for 3, 4, 6 og 12 måneder, hvilke der er uden binding, "
                            "og om du kan tage routeren med."),
               h1="5G-internet i sommerhuset", krumme="5G-internet i sommerhus", indhold=ind, faq=faq)

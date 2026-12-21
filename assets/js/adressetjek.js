/* 5goverblik.dk, adressetjek (samme motor som fibernetoverblik.dk og telemobil.dk).
   1) Mobilhastigheden pr. adresse: Bredbåndskortlægningen, delt op pr. postnummer
      (/assets/adr/p/) med et vejindeks pr. to bogstaver (/assets/adr/v/).
   2) Selskaber på adressen (når data-api="1"): adressens id fra /assets/adr/i/
      sendes til /api/udbydere.php, som spørger Digitaliseringsstyrelsens
      officielle API ét opslag ad gangen. Ingen scraping.
   Alt hentes først, når brugeren skriver. */
(function () {
var cache = {};
var instanser = [];
function init(rod) {
  var felt = rod.querySelector(".adr-felt input");
  if (!felt) return;
  var liste = rod.querySelector(".adr-felt ul");
  var tabel = rod.getAttribute("data-mode") === "tabel";
  var res = tabel ? rod.querySelector(".tab-adr-res") : rod.querySelector(".adr-resultat");
  var knap = rod.querySelector(".adr-knap");
  var api = rod.getAttribute("data-api") === "1";
  var valgt = null, aktiv = -1, forslag = [], forslagId = 0, opslagId = 0;

  function hent(url) {
    if (!cache[url]) {
      cache[url] = fetch(url).then(function (r) {
        if (r.status === 404) return null;
        if (!r.ok) { delete cache[url]; throw new Error(r.status); }
        return r.json();
      });
    }
    return cache[url];
  }
  function noegle(s) {
    s = s.toLowerCase().replace(/æ/g, "ae").replace(/ø/g, "oe").replace(/å/g, "aa")
      .replace(/é/g, "e").replace(/ü/g, "u").replace(/ö/g, "oe").replace(/ä/g, "ae").replace(/[^a-z0-9]/g, "");
    return (s.slice(0, 2) + "__").slice(0, 2);
  }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function kr(n) { return String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, "."); }
  function naturlig(a, b) { return a.localeCompare(b, "da", { numeric: true }); }
  function navnNoegle(s) { return String(s).toLowerCase().replace(/[^a-z0-9æøå]/g, ""); }

  function vis(items) {
    forslag = items; aktiv = -1;
    if (!items.length) { liste.hidden = true; felt.setAttribute("aria-expanded", "false"); return; }
    liste.removeAttribute("data-hint");
    liste.innerHTML = items.map(function (x, i) { return '<li role="option" id="adr-o' + i + '" data-i="' + i + '">' + x.html + "</li>"; }).join("");
    liste.hidden = false; felt.setAttribute("aria-expanded", "true");
  }
  function vaelgFoerste() {
    if (!forslag.length) return false;
    var ps = {}; forslag.forEach(function (x) { ps[x.p || (valgt && valgt.p)] = 1; });
    if (forslag.length > 1 && Object.keys(ps).length > 1) {
      liste.setAttribute("data-hint", "Vejen findes flere steder. Vælg dit postnummer:");
      liste.hidden = false; felt.focus(); return true;
    }
    vaelg(forslag[0]); return true;
  }
  function marker(i) {
    aktiv = i;
    liste.querySelectorAll("li").forEach(function (li, j) { li.classList.toggle("on", j === i); });
    if (i >= 0) felt.setAttribute("aria-activedescendant", "adr-o" + i); else felt.removeAttribute("aria-activedescendant");
  }
  function besked(html) { res.innerHTML = '<p class="svar-k" style="font-size:15px">' + html + "</p>"; res.hidden = false; }
  function fejl() {
    vis([]);
    besked('Adressedata kunne ikke hentes lige nu. Prøv igen om lidt, eller slå adressen op på ' +
      '<a href="https://tjekditnet.dk/" target="_blank" rel="noopener">tjekditnet.dk</a>.');
  }

  /* Husnummer og evt. etage/dør. Kortlægningen gælder hele opgangen, så etagen bruges kun i visningen. */
  var HUS = /^\s*(\d+)\s?([A-Za-zÆØÅæøå](?![A-Za-zÆØÅæøå]))?/;
  /* Etage kræver punktum eller side ("2. tv", "2 tv", "st."), så et halvt skrevet postnummer som "71" ikke læses som etage */
  var ETAGE = /^[\s,]*((?:st|kl)\.?(?:\s*(?:th|tv|mf|\d{1,3})\.?)?|\d{1,2}\.\s*(?:th|tv|mf|\d{1,3})?\.?|\d{1,2}\s+(?:th|tv|mf)\.?)(?=[\s,]|$)/i;
  var etage = "", auto = false;
  function husDel(rest) {
    var m = rest.match(HUS);
    if (!m) { etage = ""; return null; }
    var e2 = rest.slice(m[0].length).replace(/\b\d{4}\b.*$/, "").match(ETAGE);
    etage = e2 ? e2[1].replace(/\s+/g, " ").trim() : "";
    return (m[1] + (m[2] || "")).toUpperCase();
  }
  function adrTekst(vej, hus, p, k) { return vej + " " + hus + (etage ? ", " + etage : "") + ", " + p + " " + k; }

  function vejForslag(tekst) {
    var del = tekst.replace(/,.*$/, "").replace(/\s+\d.*$/, "").trim();
    if (del.length < 2) return vis([]);
    var pnr = (tekst.match(/\b(\d{4})\b/) || [])[1];
    /* Et halvt skrevet postnummer sidst ("..., 71") indsnævrer byerne */
    var delPnr = pnr ? "" : ((tekst.match(/,\s*(\d{1,3})\s*$/) || [])[1] || "");
    var hus = husDel(tekst.replace(/^[^\d]*/, "").length ? tekst.slice(tekst.indexOf(del) + del.length) : "");
    var mit = ++forslagId;
    hent("/assets/adr/v/" + noegle(del) + ".json").then(function (veje) {
      if (mit !== forslagId) return;
      var l = del.toLowerCase(), ud = [];
      (veje || []).forEach(function (v) {
        var navn = v[0].toLowerCase();
        if (navn.indexOf(l) !== 0) return;
        v[1].forEach(function (pk) {
          if (pnr && pk[0] !== pnr) return;
          if (delPnr && pk[0].indexOf(delPnr) !== 0) return;
          ud.push({ type: "vej", vej: v[0], p: pk[0], k: pk[1], eksakt: navn === l, html: "<b>" + esc(v[0]) + "</b><span>" + pk[0] + " " + esc(pk[1]) + "</span>" });
        });
      });
      ud.sort(function (a, b) { return (b.eksakt - a.eksakt) || a.vej.length - b.vej.length || naturlig(a.vej, b.vej) || naturlig(a.p, b.p); });
      if (!ud.length) { vis([]); return besked("Jeg fandt ingen vej, der starter med »" + esc(del) + "«. Tjek stavningen, eller skriv vejnavnet uden husnummer."); }
      if (!hus) return vis(ud.slice(0, 8));
      // Husnummer skrevet: vis hele adresser i hvert postnummer, hvor nummeret findes
      var kand = ud.filter(function (x) { return x.eksakt; }); if (!kand.length) kand = ud;
      var lt = tekst.toLowerCase();
      var by = kand.filter(function (x) { return lt.indexOf(x.k.toLowerCase()) > del.length; });
      if (by.length) kand = by;
      kand = kand.slice(0, 8);
      Promise.all(kand.map(function (x) {
        return hent("/assets/adr/p/" + x.p + ".json").then(function (d) {
          var hl = d ? husListe(d, x.vej) : [];
          return hl.filter(function (h) { return h.hus.toUpperCase() === hus; }).concat(
                 hl.filter(function (h) { return h.hus.toUpperCase() !== hus && h.hus.toUpperCase().indexOf(hus) === 0; })).slice(0, 3)
            .map(function (h) { return { type: "hus", vej: x.vej, p: x.p, k: x.k, h: h,
              html: "<b>" + esc(x.vej) + " " + esc(h.hus) + (etage ? ", " + esc(etage) : "") + "</b><span>" + x.p + " " + esc(x.k) + "</span>" }; });
        }).catch(function () { return []; });
      })).then(function (lister) {
        if (mit !== forslagId) return;
        var alle = [].concat.apply([], lister);
        if (auto) { auto = false; if (alle.length) return vaelg(alle[0]); }
        vis(alle.length ? alle.slice(0, 8) : ud.slice(0, 8));
        if (!alle.length) besked("<b>" + esc(del) + " " + esc(hus) + "</b> står ikke i Bredbåndskortlægningen. Vælg vejen på listen, eller slå adressen op på " +
          '<a href="https://tjekditnet.dk/" target="_blank" rel="noopener">tjekditnet.dk</a>.');
      });
    }).catch(fejl);
  }
  function husListe(d, vejnavn) {
    var v = d.v.filter(function (x) { return x[0] === (vejnavn || valgt.vej); })[0];
    if (!v) return [];
    return v[1].split(" ").map(function (h, i) { var j = h.lastIndexOf(":"); return { hus: h.slice(0, j), prof: +h.slice(j + 1), i: i }; });
  }
  function husForslag(tekst) {
    var rest = husDel(tekst.slice(valgt.vej.length)) || "";
    var mit = ++forslagId;
    hent("/assets/adr/p/" + valgt.p + ".json").then(function (d) {
      if (mit !== forslagId) return;
      var hus = husListe(d).sort(function (a, b) { return naturlig(a.hus, b.hus); });
      var lig = hus.filter(function (h) { return h.hus.toUpperCase() === rest; });
      var ud = lig.concat(hus.filter(function (h) { return !rest || (h.hus.toUpperCase() !== rest && h.hus.toUpperCase().indexOf(rest) === 0); })).slice(0, 8).map(function (h) {
        return { type: "hus", h: h, html: "<b>" + esc(valgt.vej) + " " + esc(h.hus) + (etage ? ", " + esc(etage) : "") + "</b><span>" + valgt.p + " " + esc(valgt.k) + "</span>" };
      });
      vis(ud);
      if (!ud.length && rest) {
        besked("<b>" + esc(valgt.vej) + " " + esc(rest) + ", " + valgt.p + "</b> står ikke i Bredbåndskortlægningen. " +
          "Der kan godt være dækning alligevel. Slå adressen op på " +
          '<a href="https://tjekditnet.dk/" target="_blank" rel="noopener">tjekditnet.dk</a>, eller se selskabets dækningskort.');
      }
    }).catch(fejl);
  }
  function opdater() {
    var t = felt.value;
    if (valgt && t.indexOf(valgt.vej) === 0 && (!/\b\d{4}\b/.test(t) || t.indexOf(valgt.p) >= 0)) return husForslag(t);
    valgt = null; vejForslag(t);
  }
  function faerdig() {
    forslagId++; vis([]);
    rod.querySelector(".adr-felt").classList.add("valgt");
    felt.blur();
    if (!tabel && window.innerWidth < 980) setTimeout(function () { res.scrollIntoView({ behavior: "smooth", block: "start" }); }, 60);
  }
  function vaelg(x) {
    if (!x) return;
    if (x.type === "vej") {
      var skrevet = felt.value.replace(/\b\d{4}\b.*$/, "");
      var hus = husDel(skrevet.replace(/,\s*$/, "").slice(skrevet.toLowerCase().indexOf(x.vej.toLowerCase()) >= 0 ? x.vej.length : skrevet.replace(/\s+\d.*$/, "").length));
      valgt = { vej: x.vej, p: x.p, k: x.k };
      felt.value = x.vej + " " + (hus || ""); felt.focus();
      if (!hus) return husForslag(felt.value);
      hent("/assets/adr/p/" + valgt.p + ".json").then(function (d) {
        var h = husListe(d).filter(function (y) { return y.hus.toUpperCase() === hus; })[0];
        if (h) { felt.value = adrTekst(valgt.vej, h.hus, valgt.p, valgt.k); faerdig(); resultat(d.f[h.prof], h, d); }
        else husForslag(felt.value);
      }).catch(fejl);
    } else {
      if (x.vej) valgt = { vej: x.vej, p: x.p, k: x.k };
      felt.value = adrTekst(valgt.vej, x.h.hus, valgt.p, valgt.k);
      faerdig();
      hent("/assets/adr/p/" + valgt.p + ".json").then(function (d) { resultat(d.f[x.h.prof], x.h, d); }).catch(fejl);
    }
  }

  function kortAdr(tekst) { return '<p class="svar-a">' + esc(felt.value) + "<i>" + tekst + "</i></p>"; }

  /* Tal for vejen og postnummeret, regnet ud fra samme kortlægning (felt 5 = mobil ned) */
  function statistik(d) {
    var vej = { alle: 0, m100: 0, maks: 0 }, pn = { alle: 0, m100: 0, maks: 0, v: [] };
    d.v.forEach(function (v) {
      v[1].split(" ").forEach(function (hs) {
        var f = d.f[+hs.slice(hs.lastIndexOf(":") + 1)], m = f[5] || 0;
        pn.alle++; pn.v.push(m); if (m >= 100) pn.m100++; if (m > pn.maks) pn.maks = m;
        if (v[0] === valgt.vej) { vej.alle++; if (m >= 100) vej.m100++; if (m > vej.maks) vej.maks = m; }
      });
    });
    pn.v.sort(function (a, b) { return a - b; });
    pn.median = pn.v.length ? pn.v[Math.floor(pn.v.length / 2)] : 0;
    return { vej: vej, pn: pn };
  }
  function pct(a, b) { return b ? Math.round(100 * a / b) : 0; }

  var uden = [];
  try { uden = JSON.parse(rod.getAttribute("data-uden") || "[]"); } catch (e) {}
  var reduceretBev = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* Behov: "fri" giver kun tilbud med fri data */
  function filtrer(r, krav) {
    if (!r || krav !== "fri") return r;
    var u = { n: 0, alle: r.alle, billigst: null, ub: 0, rader: [], alleRader: r.alleRader };
    r.rader.forEach(function (x) {
      if (x.getAttribute("data-fridata") !== "1") return;
      u.n++; u.rader.push(x); if (+x.getAttribute("data-binding") === 0) u.ub++;
      if (!u.billigst || +x.getAttribute("data-aar") < +u.billigst.getAttribute("data-aar")) u.billigst = x;
    });
    return u;
  }

  /* Én linje pr. udbyder med det billigste tilbud det første år */
  function udbydere(r, krav) {
    var m = {}, orden = [];
    r.alleRader.forEach(function (x) {
      var u = x.getAttribute("data-udbyder");
      if (!m[u]) { m[u] = { navn: u, rk: x, n: 0, bedst: null }; orden.push(u); }
    });
    r.rader.forEach(function (x) {
      var o = m[x.getAttribute("data-udbyder")]; o.n++;
      if (!o.bedst || +x.getAttribute("data-aar") < +o.bedst.getAttribute("data-aar")) o.bedst = x;
    });
    var l = orden.map(function (u) { return m[u]; });
    l.sort(function (a, b) {
      if (!a.bedst || !b.bedst) return (a.bedst ? -1 : 1) - (b.bedst ? -1 : 1) || 0;
      return +a.bedst.getAttribute("data-aar") - +b.bedst.getAttribute("data-aar") || (+b.bedst.getAttribute("data-prov")) - (+a.bedst.getAttribute("data-prov"));
    });
    var grund = krav === "fri" ? "Ingen tilbud med fri data" : "Intet tilbud";
    return l.map(function (o) {
      var kilde = o.bedst || o.rk;
      var lg = kilde.querySelector(".r-logo img");
      var hh = lg ? Math.round((+lg.getAttribute("height") || 22) * 0.86) : 0;
      var logo = lg ? '<img src="' + lg.getAttribute("src") + '" alt="' + esc(o.navn) + '" style="height:' + hh + 'px;width:auto">' : "<b>" + esc(o.navn) + "</b>";
      if (!o.bedst) return '<li class="ud-nej"><span class="ud-ik" aria-hidden="true"></span><span class="ud-l">' + logo + '</span><span class="ud-t">' + grund + "</span></li>";
      var a = o.bedst.querySelector(".r-knap a");
      var lnk = a ? a.cloneNode(true) : null;
      if (lnk) { lnk.textContent = lnk.classList.contains("knap-alm") ? "Gå til " + o.navn : "Se tilbud"; }
      return '<li><span class="ud-ik" aria-hidden="true"></span><span class="ud-l">' + logo + '</span><span class="ud-t"><b>' +
        kr(+o.bedst.getAttribute("data-aar")) + " kr.</b> første år<small>" + esc(o.bedst.getAttribute("data-navn")) +
        " · " + esc(o.bedst.getAttribute("data-data")) + "</small></span>" + (lnk ? '<span class="ud-k">' + lnk.outerHTML + "</span>" : "") + "</li>";
    }).join("") + uden.map(function (x) {
      return '<li class="ud-nej"><span class="ud-ik" aria-hidden="true"></span><span class="ud-l"><b>' + esc(x.n) + '</b></span><span class="ud-t">Prisen står først efter en adresse. <a href="' +
        esc(x.u) + '" target="_blank" rel="noopener">Se hos ' + esc(x.n) + "</a></span></li>";
    }).join("");
  }
  function udbyderBoks(r, krav) {
    var antal = r.alleRader.length ? new Set(r.alleRader.map(function (x) { return x.getAttribute("data-udbyder"); })).size : 0;
    return '<div class="ud"><p class="ud-h"><span class="ud-status">Gennemgår ' + (antal + uden.length) + ' udbydere …</span></p>' +
      '<ol class="ud-liste">' + udbydere(r, krav) + "</ol>" +
      '<p class="ud-n">Alle 5G-tilbud virker, hvor der er mobildækning, så listen viser hvert selskabs billigste tilbud det første år. Hvor hurtigt det bliver, afhænger af signalet hos dig.</p></div>';
  }
  function gennemgaa(boks, n) {
    var li = boks.querySelectorAll(".ud-liste li"), st = boks.querySelector(".ud-status");
    var tekst = n + " udbydere gennemgået";
    if (reduceretBev) { li.forEach(function (x) { x.classList.add("ok"); }); st.textContent = tekst; boks.classList.add("faerdig"); return; }
    li.forEach(function (x, i) { setTimeout(function () { x.classList.add("ok"); }, 260 + i * 170); });
    setTimeout(function () { st.textContent = tekst; boks.classList.add("faerdig"); }, 260 + li.length * 170);
  }

  function resultat(f, h, d, stille) {
    if (!stille) instanser.forEach(function (x) { if (x.felt !== felt) x.modtag(felt.value, valgt, f, h, d); });
    if (tabel) return tabelResultat(f);
    var id = ++opslagId;
    var ned = f[5] || 0, op = f[6] || 0, fwa = f[7] || 0;
    var r = window.fnoSaetMaks ? window.fnoSaetMaks(0) : null;
    var st = d ? statistik(d) : null;
    var b = r && r.billigst;
    var alt = [];
    if (f[0] > 0) alt.push('fibernet op til ' + kr(f[0]) + "/" + kr(f[1]) + " Mbit/s");
    if (f[2] > 0) alt.push("kabel-tv-net op til " + kr(f[2]) + "/" + kr(f[3]) + " Mbit/s");
    if (fwa > 0) alt.push("fast trådløst bredbånd op til " + kr(fwa) + " Mbit/s");
    var html;
    if (ned > 0) {
      html = kortAdr(ned >= 100 ? "Mobilt bredbånd udbydes" : "Lav hastighed i kortlægningen") +
        '<p class="svar-t serif' + (ned < 100 ? " nej" : "") + '">Mobilt bredbånd op til ' + kr(ned) + (op ? "/" + kr(op) : "") + " Mbit/s</p>" +
        '<p class="svar-k" style="font-size:14.5px;color:var(--blaek)">Det er den højeste udendørs hastighed, selskaberne har beregnet for adressen. 5G-tilbuddene lover op til 700-1.000 Mbit/s, men hos dig sætter signalet loftet.</p>' +
        (r ? '<div class="kpi"><div>5G-tilbud<b>' + r.n + "</b></div><div>Billigst første år<b>" +
          (b ? kr(+b.getAttribute("data-aar")) + " kr." : "-") + "</b></div><div>Uden binding<b>" + r.ub + "</b></div></div>" : "") +
        udbyderBoks(r, "alle") +
        '<div class="behov"><p>Hvor meget bruger I nettet?</p><div class="behov-k">' +
        '<button type="button" data-krav="alle" class="on">Almindeligt brug</button><button type="button" data-krav="fri">Meget streaming</button></div>' +
        '<p class="behov-n">Streamer I meget, så vælg fri data. Call me regner med, at 1.000 GB svarer til 200-330 timers HD-streaming om måneden.</p></div>' +
        (st ? '<p class="nabo">På ' + esc(valgt.vej) + " har " + st.vej.m100 + " af " + st.vej.alle + " adresser mobilt bredbånd på mindst 100 Mbit/s. I " + valgt.p +
          " er medianen " + kr(st.pn.median) + " Mbit/s, og " + pct(st.pn.m100, st.pn.alle) + " % af " + kr(st.pn.alle) + " adresser når 100 Mbit/s.</p>" : "") +
        (ned < 100 || alt.length ? '<p class="svar-k" style="font-size:14.5px;color:var(--blaek)">' + (alt.length ? "Kortlægningen viser også " + alt.join(", ") + " på adressen. " : "") +
          (ned < 100 ? 'Med under 100 Mbit/s kan en fast forbindelse være et bedre valg. <a href="/5g-eller-fibernet/">Sammenlign 5G og fibernet</a>.' : '<a href="/5g-eller-fibernet/">Hvornår 5G er nok, og hvornår fibernet er bedre</a>.') + "</p>" : "") +
        '<p class="svar-k">Kilde: Digitaliseringsstyrelsen, Bredbåndskortlægningen. Den skelner ikke mellem 4G og 5G. ' + (etage ? "Etage og dør ændrer ikke tallet, for kortlægningen gælder hele opgangen. " : "") + "Tjek også selskabets eget dækningskort.</p>" +
        '<div class="res-knap"><a class="knap knap-alm" href="#t1">Se alle ' + (r ? r.n : "") + " 5G-tilbud</a>" +
        '<button type="button" class="knap knap-alm del-knap">Del resultat</button></div><div class="del-boks" hidden></div>' +
        '<div class="adr-selsk"></div>';
      visStik(r ? r.n : 0, ned);
    } else {
      html = kortAdr("Intet mobilt bredbånd registreret") +
        '<p class="svar-t serif nej">Ingen mobilhastighed i kortlægningen</p>' +
        (alt.length ? '<p class="svar-k" style="font-size:15px;color:var(--blaek)">Kortlægningen viser i stedet ' + alt.join(" og ") + ".</p>" : "") +
        '<p class="svar-k">Tjek selskabernes egne dækningskort, eller læs <a href="/5g-eller-fibernet/">om alternativerne til 5G</a>.</p>';
    }
    res.innerHTML = html; res.hidden = false;
    res.classList.remove("ny"); void res.offsetWidth; res.classList.add("ny");
    var ub = res.querySelector(".ud"); if (ub) gennemgaa(ub, ub.querySelectorAll(".ud-liste li").length);
    if (!tabel) {
      try { history.replaceState(null, "", "#adr=" + encodeURIComponent(felt.value)); } catch (e) {}
      var dk = res.querySelector(".del-knap"); if (dk) dk.addEventListener("click", function () { del(ned, op, r ? r.n : 0, b); });
    }
    res.querySelectorAll(".behov-k button").forEach(function (bt) {
      bt.addEventListener("click", function () {
        res.querySelectorAll(".behov-k button").forEach(function (x) { x.classList.toggle("on", x === bt); });
        var krav = bt.getAttribute("data-krav");
        var r2 = filtrer(window.fnoSaetMaks(0), krav);
        var kp = res.querySelectorAll(".kpi b");
        if (kp.length === 3 && r2) { kp[0].textContent = r2.n; kp[1].textContent = r2.billigst ? kr(+r2.billigst.getAttribute("data-aar")) + " kr." : "-"; kp[2].textContent = r2.ub; }
        var ol = res.querySelector(".ud-liste"); if (ol && r2) { ol.innerHTML = udbydere(r2, krav); ol.querySelectorAll("li").forEach(function (x) { x.classList.add("ok"); }); }
      });
    });
    if (api && ned > 0) selskaber(id, h);
  }

  function tabelTekst(tekst, f) {
    var ned = f[5] || 0;
    return "<b>" + esc(tekst) + "</b>: " + (ned > 0 ? "mobilt bredbånd op til " + kr(ned) + " Mbit/s udendørs ifølge kortlægningen." +
      (ned < 100 ? ' <a href="/5g-eller-fibernet/">Se alternativerne</a>.' : " Alle 5G-tilbud i tabellen kan bruges dér.") : "ingen mobilhastighed registreret.");
  }
  function tabelResultat(f) {
    if (window.fnoSaetMaks) window.fnoSaetMaks(0);
    res.innerHTML = tabelTekst(felt.value, f);
    res.classList.toggle("nej", !((f[5] || 0) >= 100));
    res.hidden = false;
  }
  instanser.push({
    felt: felt,
    modtag: function (tekst, v, f, h, d) {
      felt.value = tekst; valgt = v; vis([]);
      rod.querySelector(".adr-felt").classList.add("valgt");
      if (tabel) {
        res.innerHTML = tabelTekst(tekst, f);
        res.classList.toggle("nej", !((f[5] || 0) >= 100)); res.hidden = false;
      } else resultat(f, h, d, true);
    }
  });

  /* Del resultatet: adressen står efter # og sendes derfor ikke til serveren. */
  function del(ned, op, n, b) {
    var url = location.origin + "/#adr=" + encodeURIComponent(felt.value);
    var titel = "Mobilt bredbånd op til " + kr(ned) + " Mbit/s på " + felt.value.replace(/,.*$/, "");
    var tekst = titel + ". " + n + " 5G-tilbud sammenlignet" + (b ? ", billigst " + kr(+b.getAttribute("data-aar")) + " kr. første år" : "") + ".";
    if (navigator.share && window.matchMedia("(pointer:coarse)").matches) {
      navigator.share({ title: titel, text: tekst, url: url }).catch(function () {});
      return;
    }
    var boks = res.querySelector(".del-boks");
    boks.innerHTML = '<p class="del-h">Del opslaget</p><div class="del-lnk"><input type="text" readonly value="' + esc(url) + '" aria-label="Link til opslaget"><button type="button" class="knap del-kop">Kopiér</button></div>' +
      '<div class="del-k"><a href="sms:?&body=' + encodeURIComponent(tekst + " " + url) + '">SMS</a><a href="mailto:?subject=' + encodeURIComponent(titel) + "&body=" + encodeURIComponent(tekst + "\n\n" + url) + '">Mail</a></div>' +
      '<div class="del-prev"><b>' + esc(titel) + "</b><span>" + esc(tekst) + " · 5goverblik.dk</span></div>" +
      '<p class="svar-k">Adressen ligger efter # i linket. Den del sender browseren ikke til serveren, og opslaget kører igen, når linket åbnes.</p>';
    boks.hidden = false;
    boks.querySelector(".del-kop").addEventListener("click", function () {
      var i = boks.querySelector("input"), k = this;
      (navigator.clipboard ? navigator.clipboard.writeText(url) : Promise.reject()).catch(function () { i.select(); document.execCommand("copy"); })
        .then(function () { k.textContent = "Kopieret ✓"; });
    });
  }

  var stik = null;
  function visStik(n, ned) {
    if (tabel) return;
    if (!stik) {
      stik = document.createElement("div"); stik.className = "stik";
      document.body.appendChild(stik); document.body.classList.add("har-stik");
      if ("IntersectionObserver" in window) {
        var synlige = new Set();
        var io = new IntersectionObserver(function (es) {
          es.forEach(function (x) { if (x.isIntersecting) synlige.add(x.target); else synlige.delete(x.target); });
          stik.classList.toggle("skjul", synlige.size > 0);
        });
        io.observe(res);
        var t = document.getElementById("t1"); if (t) io.observe(t);
      }
    }
    stik.innerHTML = "<span>Mobilt bredbånd op til " + kr(ned) + " Mbit/s</span><a href=\"#t1\">Se " + n + " tilbud</a>";
    stik.classList.add("on");
  }

  function selskaber(id, h) {
    var boks = res.querySelector(".adr-selsk");
    boks.innerHTML = "<p>Henter selskaberne på adressen hos Digitaliseringsstyrelsen …</p>";
    hent("/assets/adr/i/" + valgt.p + ".json").then(function (ids) {
      var linje = ids && ids[valgt.vej];
      var aid = linje ? linje.split(" ")[h.i] : null;
      if (!aid) throw new Error("id");
      if (aid.length === 32) aid = aid.slice(0, 8) + "-" + aid.slice(8, 12) + "-" + aid.slice(12, 16) + "-" + aid.slice(16, 20) + "-" + aid.slice(20);
      return fetch("/api/udbydere.php?id=" + encodeURIComponent(aid)).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); });
    }).then(function (d) {
      if (id !== opslagId) return;
      var navne = (d && d.mobil) || [];
      if (!navne.length) { boks.innerHTML = "<p>Digitaliseringsstyrelsen har ingen selskaber med mobilt bredbånd til private registreret på adressen.</p>"; return; }
      boks.innerHTML = "<p><b>" + navne.length + " selskaber har mobilt bredbånd til private på adressen:</b></p><ul class=\"adr-sel\">" +
        navne.map(function (n) { return "<li>" + esc(n) + "</li>"; }).join("") + "</ul><p>Kilde: Digitaliseringsstyrelsen, tjekditnet.dk, opslag " + esc(d.dato || "") + ".</p>";
    }).catch(function () {
      if (id === opslagId) boks.innerHTML = '<p>Selskaberne på adressen kunne ikke hentes lige nu. Du kan slå dem op på <a href="https://tjekditnet.dk/" target="_blank" rel="noopener">tjekditnet.dk</a>.</p>';
    });
  }

  /* Skrivemaskine i feltet, så det er tydeligt, hvad man skal gøre */
  var eks = [];
  try { eks = JSON.parse(felt.getAttribute("data-eksempler")); } catch (e) {}
  var stop = false;
  function skriv(i, pos, slet) {
    if (stop || felt.value) return;
    var t = eks[i % eks.length];
    if (!slet) {
      felt.setAttribute("placeholder", t.slice(0, pos + 1));
      if (pos + 1 < t.length) return setTimeout(function () { skriv(i, pos + 1, false); }, 60);
      return setTimeout(function () { skriv(i, t.length, true); }, 1600);
    }
    felt.setAttribute("placeholder", t.slice(0, pos - 1));
    if (pos - 1 > 0) return setTimeout(function () { skriv(i, pos - 1, true); }, 25);
    setTimeout(function () { skriv(i + 1, 0, false); }, 300);
  }
  var reduceret = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (!tabel && eks.length && !reduceret) setTimeout(function () { skriv(0, 0, false); }, 700);
  felt.addEventListener("focus", function () { stop = true; felt.setAttribute("placeholder", "Fx Mejsevej 6, 8370 Hadsten"); });

  felt.addEventListener("input", function () { rod.querySelector(".adr-felt").classList.remove("valgt"); opdater(); });
  felt.addEventListener("keydown", function (e) {
    if (liste.hidden) { if (e.key === "Enter") { e.preventDefault(); opdater(); } return; }
    if (e.key === "ArrowDown") { e.preventDefault(); marker(Math.min(aktiv + 1, forslag.length - 1)); }
    else if (e.key === "ArrowUp") { e.preventDefault(); marker(Math.max(aktiv - 1, 0)); }
    else if (e.key === "Enter") { e.preventDefault(); if (aktiv >= 0) vaelg(forslag[aktiv]); else vaelgFoerste(); }
    else if (e.key === "Escape") vis([]);
  });
  liste.addEventListener("mousedown", function (e) { var li = e.target.closest("li"); if (!li) return; e.preventDefault(); vaelg(forslag[+li.getAttribute("data-i")]); });
  knap.addEventListener("click", function () { if (aktiv >= 0) return vaelg(forslag[aktiv]); if (vaelgFoerste()) return; felt.focus(); opdater(); });
  document.addEventListener("click", function (e) { if (!rod.querySelector(".adr-felt").contains(e.target)) vis([]); });
  function fraLink() {
    if (!/^#adr=/.test(location.hash)) return;
    try {
      var t = decodeURIComponent(location.hash.slice(5));
      if (t === felt.value && rod.querySelector(".adr-felt").classList.contains("valgt")) return;
      felt.value = t; auto = true; stop = true; valgt = null; vejForslag(t);
    } catch (e) {}
  }
  if (!tabel) { fraLink(); window.addEventListener("hashchange", fraLink); }
}
document.querySelectorAll(".adr").forEach(init);
})();

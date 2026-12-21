/* 5goverblik.dk: filtre, sortering, sammenligning og beregnere.
   Alle tilbud står i HTML'en fra start. Her sættes og fjernes kun hidden. Intet hentes. */
(function () {
  document.documentElement.classList.remove("ingen-js");
  var mk = document.querySelector(".menu-knap");
  if (mk) mk.addEventListener("click", function () {
    var top = mk.closest(".top"), aaben = top.classList.toggle("aaben");
    mk.setAttribute("aria-expanded", aaben);
  });
  var tilstand = { maks: 0, min: 0 };   // sat af adressetjek.js (5G-tilbud filtreres ikke efter adresse)

  function foelge(r) {
    var ud = [], n = r.nextElementSibling;
    while (n && !n.hasAttribute("data-tilbud")) { ud.push(n); n = n.nextElementSibling; }
    return ud;
  }
  function saet(r, synlig) {
    r.hidden = !synlig;
    foelge(r).forEach(function (n) {
      if (n.classList.contains("r-kilde")) n.hidden = !synlig;
      else if (n.classList.contains("r-det") && !synlig) { n.hidden = true; var b = r.querySelector(".det-knap"); if (b) b.setAttribute("aria-expanded", "false"); }
    });
  }
  function passer(r, f) {
    var ned = +r.getAttribute("data-ned"), b = +r.getAttribute("data-binding");
    if (tilstand.maks && ned > tilstand.maks) return false;
    if (tilstand.min && ned < tilstand.min) return false;
    if (r._vk) for (var i = 0; i < r._vk.length; i++) {
      var v = r._vk[i];
      if (v === "opr0" ? +r.getAttribute("data-opr") !== 0 : r.getAttribute("data-" + v) !== "1") return false;
    }
    if (f === "ub") return b === 0;
    if (f && f.indexOf("ned:") === 0) return ned === +f.slice(4);
    return true;
  }
  function anvend(sek) {
    var on = sek.querySelector(".chips button.on");
    var f = on ? on.getAttribute("data-f") : "alle";
    var alle = sek.hasAttribute("data-alle") || f !== "alle" || tilstand.maks;
    var vis = sek.querySelector(".vis-alle");
    var rk = sek.querySelectorAll("tr[data-tilbud]"), n = 0, synlige = 0;
    var vk = Array.prototype.map.call(sek.querySelectorAll(".vis-kun input:checked"), function (i) { return i.getAttribute("data-v"); });
    rk.forEach(function (r) { r._vk = vk; });
    rk.forEach(function (r, i) {
      var ok = passer(r, f);
      if (ok) n++;
      var s = ok && (alle || i < +(sek.getAttribute("data-start") || 1e9));
      saet(r, s);
      if (s) synlige++;
    });
    if (vis) vis.parentNode.hidden = !!alle || synlige >= n;
    var nr = 0;
    rk.forEach(function (r) { if (!r.hidden) { var c = r.querySelector(".r-n .nr"); if (c) c.textContent = ++nr; } });
    return n;
  }
  document.querySelectorAll(".sammenligning").forEach(function (sek) {
    var rk = sek.querySelectorAll("tr[data-tilbud]");
    var start = 0;
    rk.forEach(function (r) { if (!r.hidden) start++; });
    sek.setAttribute("data-start", start);
    sek.querySelectorAll(".chips button").forEach(function (b) {
      b.addEventListener("click", function () {
        sek.querySelectorAll(".chips button").forEach(function (x) { x.classList.toggle("on", x === b); x.setAttribute("aria-pressed", x === b); });
        anvend(sek);
      });
    });
    var vis = sek.querySelector(".vis-alle");
    if (vis) vis.addEventListener("click", function () { sek.setAttribute("data-alle", ""); anvend(sek); });
  });

  /* Pris over 6, 12 eller 24 måneder: intropris i kampagnemånederne, normalpris resten og oprettelse.
     Tallene ligger i rækkernes data-attributter; intet hentes. */
  function total(r, n) {
    var intro = +r.getAttribute("data-intro"), mdr = Math.min(+r.getAttribute("data-mdr"), n),
      pris = +r.getAttribute("data-pris"), opr = +r.getAttribute("data-opr");
    return (intro ? intro * mdr : 0) + pris * (n - (intro ? mdr : 0)) + opr;
  }
  function kr(n) { return String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, "."); }
  function noegle(r, s, n) {
    var pris = +r.getAttribute("data-pris"), ned = +r.getAttribute("data-ned");
    if (s === "min") return +r.getAttribute("data-min");
    if (s === "pris") return pris;
    if (s === "t24") return total(r, 24);
    if (s === "ppm") return pris / ned;
    if (s === "ned") return -ned;
    if (s === "bind") return +r.getAttribute("data-binding") * 1e5 + r._t;
    return r._t;
  }
  function ordne(sek) {
    var n = +(sek.getAttribute("data-p") || 12), s = sek.getAttribute("data-s") || "aar";
    var tb = sek.querySelector("tbody");
    var rk = Array.prototype.slice.call(sek.querySelectorAll("tr[data-tilbud]"));
    var maks = 0;
    rk.forEach(function (r) { r._t = total(r, n); if (r._t > maks) maks = r._t; });
    rk.forEach(function (r) { r._k = noegle(r, s, n); });
    rk.sort(function (a, b) { return a._k - b._k || a._t - b._t || (+b.getAttribute("data-prov")) - (+a.getAttribute("data-prov")); });
    rk.forEach(function (r, i) {
      var f = foelge(r);
      var mb = r.querySelector(".mb i"), aar = r.querySelector(".aar");
      if (mb) mb.style.width = Math.max(8, Math.round(100 * r._t / maks)) + "%";
      if (aar) aar.textContent = kr(r._t) + " kr.";
      r.classList.toggle("foerst", i === 0);
      tb.appendChild(r); f.forEach(function (x) { tb.appendChild(x); });
    });
    var h = sek.querySelector(".aar-h"); if (h) h.textContent = n === 12 ? "Første år" : "Første " + n + " mdr.";
    anvend(sek);
  }
  function periode(sek, n) { sek.setAttribute("data-p", n); ordne(sek); }
  window.fnoPeriode = periode;
  document.querySelectorAll(".sorter").forEach(function (sel) {
    sel.addEventListener("change", function () { var sek = sel.closest(".sammenligning"); sek.setAttribute("data-s", sel.value); ordne(sek); });
  });
  document.querySelectorAll(".vis-kun input").forEach(function (i) {
    i.addEventListener("change", function () { var sek = i.closest(".sammenligning"); sek.setAttribute("data-alle", ""); anvend(sek); });
  });
  document.addEventListener("click", function (e) {
    var b = e.target.closest(".det-knap"); if (!b) return;
    var r = b.closest("tr"), d = foelge(r).filter(function (x) { return x.classList.contains("r-det"); })[0];
    if (!d) return;
    d.hidden = !d.hidden; b.setAttribute("aria-expanded", !d.hidden); b.textContent = d.hidden ? "Detaljer" : "Skjul detaljer";
  });
  document.querySelectorAll(".periode button").forEach(function (b) {
    b.addEventListener("click", function () {
      var sek = b.closest(".sammenligning");
      sek.querySelectorAll(".periode button").forEach(function (x) { x.classList.toggle("on", x === b); x.setAttribute("aria-pressed", x === b); });
      periode(sek, +b.getAttribute("data-p"));
    });
  });

  /* Kaldes af adressetjekket. Returnerer antal tilbud, der passer, og den billigste række. */
  window.fnoSaetMaks = function (maks, min) {
    tilstand.maks = maks || 0;
    tilstand.min = min || 0;
    var res = { n: 0, alle: 0, billigst: null, ub: 0, rader: [], alleRader: [] };
    document.querySelectorAll(".sammenligning").forEach(function (sek, i) {
      var n = anvend(sek);
      if (i === 0) {
        sek.querySelectorAll("tr[data-tilbud]").forEach(function (r) {
          res.alle++; res.alleRader.push(r);
          if (!passer(r, "alle")) return;
          res.n++; res.rader.push(r);
          if (+r.getAttribute("data-binding") === 0) res.ub++;
          if (!res.billigst || +r.getAttribute("data-aar") < +res.billigst.getAttribute("data-aar")) res.billigst = r;
        });
      }
      var bj = sek.querySelector(".adr-bjaelke");
      if (!bj) return;
      if (!maks) { bj.hidden = true; return; }
      var tot = sek.querySelectorAll("tr[data-tilbud]").length;
      if (n === tot) { bj.hidden = true; return; }
      bj.innerHTML = "<span><b>" + n + " af " + tot + "</b> tilbud har en hastighed, der udbydes på adressen</span>" +
        '<button type="button">Vis alle ' + tot + "</button>";
      bj.hidden = false;
      bj.querySelector("button").onclick = function () { tilstand.maks = 0; sek.setAttribute("data-alle", ""); anvend(sek); bj.hidden = true; };
    });
    return res;
  };

  /* Sammenlign op til tre tilbud side om side. Alle tal kommer fra rækkernes data-attributter. */
  var valgte = [], bar = null, skuffe = null;
  function attr(r, n) { return r.getAttribute(n); }
  function tegnBar() {
    if (!bar) {
      bar = document.createElement("div"); bar.className = "sml-bar"; bar.hidden = true;
      bar.innerHTML = '<span class="sml-t"></span><span class="sml-k"><button type="button" class="sml-ryd">Ryd</button><button type="button" class="knap sml-go">Sammenlign</button></span>';
      document.body.appendChild(bar);
      bar.querySelector(".sml-ryd").onclick = function () { valgte.slice().forEach(function (r) { slaa(r, false); }); };
      bar.querySelector(".sml-go").onclick = aabn;
    }
    bar.hidden = !valgte.length;
    document.body.classList.toggle("har-sml", valgte.length > 0);
    bar.querySelector(".sml-t").innerHTML = "<b>" + valgte.length + " valgt</b> · " + (valgte.length < 2 ? "vælg mindst 2" : "op til 3");
    bar.querySelector(".sml-go").disabled = valgte.length < 2;
    document.querySelectorAll(".sml-v input").forEach(function (i) {
      var r = i.closest("tr"); i.disabled = valgte.length >= 3 && valgte.indexOf(r) < 0;
    });
  }
  function slaa(r, til) {
    var i = valgte.indexOf(r);
    if (til && i < 0) valgte.push(r); if (!til && i >= 0) valgte.splice(i, 1);
    var cb = r.querySelector(".sml-v input"); if (cb) cb.checked = til;
    r.classList.toggle("sml-on", til);
    tegnBar();
  }
  document.querySelectorAll(".sml-v input").forEach(function (i) {
    i.addEventListener("change", function () { slaa(i.closest("tr"), i.checked); });
  });
  function aabn() {
    if (!skuffe) {
      skuffe = document.createElement("dialog"); skuffe.className = "sml-skuffe";
      document.body.appendChild(skuffe);
      skuffe.addEventListener("click", function (e) { if (e.target === skuffe || e.target.closest(".sml-luk")) skuffe.close(); });
    }
    var d = valgte.map(function (r) {
      var intro = +attr(r, "data-intro"), mdr = +attr(r, "data-mdr");
      return { r: r, ned: +attr(r, "data-ned"), op: +attr(r, "data-op"), intro: intro, mdr: mdr, pris: +attr(r, "data-pris"),
        opr: +attr(r, "data-opr"), bind: +attr(r, "data-binding"), a12: total(r, 12), a24: total(r, 24), slut: attr(r, "data-slut"), data: attr(r, "data-data"), fri: +attr(r, "data-fridata") };
    });
    function bedst(f, maks) {
      var v = d.map(f), m = maks ? Math.max.apply(null, v) : Math.min.apply(null, v);
      return function (i) { return v[i] === m && v.filter(function (x) { return x === m; }).length < d.length ? " class=\"bedst\"" : ""; };
    }
    var rk = [
      ["Hastighed", function (x) { return kr(x.ned) + "/" + kr(x.op) + " Mbit/s"; }, bedst(function (x) { return x.ned; }, true)],
      ["Datagrænse", function (x) { return x.data; }, bedst(function (x) { return x.fri; }, true)],
      ["Pris i kampagnen", function (x) { return x.intro ? kr(x.intro) + " kr./md. i " + x.mdr + " mdr." : "Ingen kampagne"; }, bedst(function (x) { return x.intro || x.pris; })],
      ["Pris efter kampagnen", function (x) { return kr(x.pris) + " kr./md."; }, bedst(function (x) { return x.pris; })],
      ["Oprettelse", function (x) { return kr(x.opr) + " kr."; }, bedst(function (x) { return x.opr; })],
      ["Binding", function (x) { return x.bind ? x.bind + " mdr." : "Ingen"; }, bedst(function (x) { return x.bind; })],
      ["Første år i alt", function (x) { return "<b>" + kr(x.a12) + " kr.</b>"; }, bedst(function (x) { return x.a12; })],
      ["Over 24 mdr. i alt", function (x) { return kr(x.a24) + " kr."; }, bedst(function (x) { return x.a24; })],
      ["Kampagnen slutter", function (x) { return x.slut; }, function () { return ""; }]
    ];
    var hoved = d.map(function (x) {
      var lg = x.r.querySelector(".r-logo img");
      return "<th scope=\"col\">" + (lg ? '<img src="' + lg.getAttribute("src") + '" alt="' + attr(x.r, "data-udbyder") + '" style="height:' + Math.round((+lg.getAttribute("height") || 22) * 1.1) + 'px;width:auto">' : "<b>" + attr(x.r, "data-udbyder") + "</b>") +
        "<span>" + attr(x.r, "data-navn") + "</span></th>";
    }).join("");
    var krop = rk.map(function (l) {
      return "<tr><th scope=\"row\">" + l[0] + "</th>" + d.map(function (x, i) { return "<td" + l[2](i) + ">" + l[1](x) + "</td>"; }).join("") + "</tr>";
    }).join("");
    var knapper = "<tr><th></th>" + d.map(function (x) {
      var a = x.r.querySelector(".r-knap a"), s = x.r.querySelector(".r-knap small");
      return "<td>" + (a ? a.outerHTML : "") + (s ? "<small>" + s.textContent + "</small>" : "") + "</td>";
    }).join("") + "</tr>";
    skuffe.innerHTML = '<div class="sml-in"><div class="sml-h"><h2>Sammenligning</h2><button type="button" class="sml-luk" aria-label="Luk">Luk ✕</button></div>' +
      '<p class="sml-u">Det bedste tal i hver række er markeret. Tallene kommer fra tabellen.</p>' +
      '<div class="sml-rul"><table class="sml-tab"><thead><tr><th></th>' + hoved + "</tr></thead><tbody>" + krop + knapper + "</tbody></table></div></div>";
    if (skuffe.showModal) skuffe.showModal(); else skuffe.setAttribute("open", "");
  }

  /* Mobilt bredbånd pr. postnummer. Filen hentes først, når man skriver. */
  var dk = document.getElementById("dk-s");
  if (dk) {
    var dkData = null, dkRes = document.querySelector(".dk-res");
    function pct(a, b) { return b ? (Math.round(1000 * a / b) / 10).toFixed(1).replace(".", ",") : "0"; }
    function visDk() {
      var p = dk.value.replace(/\D/g, "");
      if (p.length < 4) return;
      (dkData ? Promise.resolve(dkData) : fetch("/assets/daekning.json").then(function (r) { return r.json(); })).then(function (d) {
        dkData = d; var x = d[p];
        if (!x) { dkRes.innerHTML = '<p class="dk-tom">Postnummer ' + p + " står ikke i kortlægningen.</p>"; return; }
        dkRes.innerHTML = "<h3>" + p + " " + x[0] + "</h3><div class=\"dk-r\"><div>Adresser<b>" + kr(x[1]) + "</b></div><div>Mindst 100 Mbit/s<b>" + pct(x[2], x[1]) +
          " %</b></div><div>Mindst 500 Mbit/s<b>" + pct(x[3], x[1]) + " %</b></div><div>Median mobilt bredbånd<b>" + kr(x[6]) + " Mbit/s</b></div></div>";
      }).catch(function () { dkRes.innerHTML = '<p class="dk-tom">Tallene kunne ikke hentes lige nu.</p>'; });
    }
    dk.addEventListener("input", function () { if (dk.value.replace(/\D/g, "").length === 4) visDk(); });
    dk.addEventListener("keydown", function (e) { if (e.key === "Enter") { e.preventDefault(); visDk(); } });
    dk.parentNode.querySelector("button").addEventListener("click", visDk);
  }

  /* Billigste-siden: top 5 over 1–36 måneder. Regnes ud fra rækkerne i den første tabel. */
  var sl = document.getElementById("hb-mdr");
  if (sl) {
    var t1 = document.getElementById("t1"), ol = document.querySelector("#top5 .hb-liste"), besked = document.getElementById("hb-besked");
    var rader = Array.prototype.slice.call(t1.querySelectorAll("tr[data-tilbud]"));
    function rang(n) {
      return rader.map(function (r) { return { r: r, t: total(r, n) }; })
        .sort(function (a, b) { return a.t - b.t || (+b.r.getAttribute("data-prov")) - (+a.r.getAttribute("data-prov")); });
    }
    var leder12 = rang(12)[0].r;
    function navnPaa(r) { return r.getAttribute("data-udbyder") + " " + r.getAttribute("data-navn"); }
    function tegn(n) {
      document.querySelector("#top5 .hb-n").textContent = n;
      document.querySelectorAll("#top5 .hb-sl-p button").forEach(function (b) { b.classList.toggle("on", +b.getAttribute("data-m") === n); });
      var l = rang(n);
      ol.innerHTML = l.slice(0, 5).map(function (x, i) {
        var r = x.r, lg = r.querySelector(".r-logo img"), a = r.querySelector(".r-knap a"), b = +r.getAttribute("data-binding");
        var k = a ? a.cloneNode(true) : null; if (k && k.classList.contains("knap-alm")) k.textContent = "Gå til " + r.getAttribute("data-udbyder");
        return '<li><span class="hb-nr tal">' + (i + 1) + '</span><span class="hb-logo">' + (lg ? lg.outerHTML : "") + '</span><span class="hb-t">' + r.getAttribute("data-navn") +
          "<small>" + r.getAttribute("data-data") + " · " + (b ? b + " mdr. binding" : "ingen binding") + "</small></span>" +
          '<span class="hb-p"><b class="tal">' + kr(x.t) + " kr.</b><small>" + (n === 12 ? "første år" : n + " mdr. i alt") + "</small></span>" +
          '<span class="hb-k">' + (k ? k.outerHTML : "") + "</span></li>";
      }).join("");
      var f = l[0], lige = l.filter(function (x) { return x.t === f.t; });
      var t;
      if (lige.length > 1) t = "Ved " + n + " mdr. koster " + lige.map(function (x) { return navnPaa(x.r); }).join(" og ") + " det samme: " + kr(f.t) + " kr.";
      else if (f.r !== leder12) t = "Ved " + n + " mdr. er " + navnPaa(f.r) + " billigst med " + kr(f.t) + " kr. i alt. Det første år er det " + navnPaa(leder12) + ".";
      else t = "Ved " + n + " mdr. er " + navnPaa(f.r) + " billigst med " + kr(f.t) + " kr. i alt, oprettelse regnet med.";
      besked.textContent = t;
      besked.classList.toggle("skift-paa", lige.length > 1 || f.r !== leder12);
    }
    var vent = null;
    sl.addEventListener("input", function () { tegn(+sl.value); clearTimeout(vent); vent = setTimeout(function () { if (window.fnoPeriode) window.fnoPeriode(t1, +sl.value); t1.querySelectorAll(".periode button").forEach(function (b) { b.classList.toggle("on", +b.getAttribute("data-p") === +sl.value); }); }, 250); });
    document.querySelectorAll("#top5 .hb-sl-p button").forEach(function (b) {
      b.addEventListener("click", function () { sl.value = b.getAttribute("data-m"); sl.dispatchEvent(new Event("input")); });
    });
  }

  /* Skifteberegner: din normalpris i 12 mdr. mod det billigste første år med oprettelse. */
  var skNu = document.getElementById("sk-nu");
  if (skNu) {
    var tA = document.getElementById("t1"), alle = Array.prototype.slice.call(tA.querySelectorAll("tr[data-tilbud]"));
    function find(v) { var d = v.split("|"); return alle.filter(function (r) { return r.getAttribute("data-udbyder") === d[0] && r.getAttribute("data-ned") === d[1] && r.getAttribute("data-navn") === d[2]; })[0]; }
    var skNed = document.getElementById("sk-ned"), skPris = document.getElementById("sk-pris"), skAnd = document.querySelector(".sk-anden"), skRes = document.querySelector(".sk-res");
    function beregn() {
      var v = skNu.value; skAnd.hidden = v !== "anden";
      if (!v) return;
      var nu = null, pris;
      if (v === "anden") { pris = +skPris.value; if (!pris) { skRes.innerHTML = '<p class="sk-tom">Skriv, hvad du betaler om måneden.</p>'; return; } }
      else { nu = find(v); if (!nu) return; pris = +nu.getAttribute("data-pris"); }
      var krav = skNed.value;
      var bedst = alle.filter(function (r) { return (krav !== "fri" || r.getAttribute("data-fridata") === "1") && r !== nu; })
        .map(function (r) { return { r: r, t: total(r, 12) }; })
        .sort(function (a, b) { return a.t - b.t || (+b.r.getAttribute("data-prov")) - (+a.r.getAttribute("data-prov")); })[0];
      var nuTot = pris * 12;
      if (!bedst) { skRes.innerHTML = '<p class="sk-tom">Ingen andre tilbud opfylder kravet.</p>'; return; }
      var spar = nuTot - bedst.t, r = bedst.r, a = r.querySelector(".r-knap a"), s = r.querySelector(".r-knap small"), lg = r.querySelector(".r-logo img");
      skRes.innerHTML = '<p class="sk-l">De næste 12 måneder</p>' +
        (spar > 0 ? '<p class="sk-big">Spar ' + kr(spar) + " kr.</p>" : '<p class="sk-big sk-ingen">Dit nuværende er billigst</p>') +
        '<table class="sk-t"><tr><td>' + (nu ? nu.getAttribute("data-udbyder") + " " + nu.getAttribute("data-navn") : "Din pris") + ", 12 × " + kr(pris) + " kr.</td><td>" + kr(nuTot) + " kr.</td></tr>" +
        "<tr><td>" + r.getAttribute("data-udbyder") + " " + r.getAttribute("data-navn") + ", første år med oprettelse</td><td>" + kr(bedst.t) + " kr.</td></tr></table>" +
        (spar > 0 ? '<div class="sk-alt">' + (lg ? lg.outerHTML : "") + (a ? a.outerHTML : "") + "</div>" + (s ? '<small class="sk-s">' + s.textContent + "</small>" : "") : "");
    }
    [skNu, skNed].forEach(function (x) { x.addEventListener("change", beregn); });
    skPris.addEventListener("input", beregn);
    skNu.addEventListener("change", function () {
      if (skNu.value && skNu.value !== "anden") { var x = find(skNu.value); if (x && x.getAttribute("data-fridata") === "1") skNed.value = "fri"; }
      beregn();
    });
  }

  /* Mobil: fast bjælke på billigste-siden med det billigste tilbud, når heroen er rullet væk */
  var t5 = document.getElementById("top5"), tb1 = document.getElementById("t1");
  if (t5 && tb1 && "IntersectionObserver" in window && !document.querySelector(".adr-resultat")) {
    var bar2 = document.createElement("div"); bar2.className = "stik stik-b";
    document.body.appendChild(bar2);
    function fyld() {
      var r = tb1.querySelector("tr[data-tilbud]:not([hidden])"); if (!r) return;
      var a = r.querySelector(".r-knap a"), k = a ? a.cloneNode(true) : null;
      if (k) { k.className = "stik-k"; if (a.classList.contains("knap-alm")) k.textContent = "Gå til"; }
      bar2.innerHTML = "<span>Billigst: <b>" + r.getAttribute("data-udbyder") + "</b> " + r.querySelector(".aar").textContent + "</span>" + (k ? k.outerHTML : "");
    }
    fyld();
    var synl = new Set();
    var io2 = new IntersectionObserver(function (es) {
      es.forEach(function (x) { if (x.isIntersecting) synl.add(x.target); else synl.delete(x.target); });
      fyld(); bar2.classList.toggle("on", synl.size === 0 && window.scrollY > 300);
    });
    io2.observe(t5); io2.observe(tb1);
    document.body.classList.add("har-stik");
  }
})();

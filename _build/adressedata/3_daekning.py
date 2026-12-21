"""Mobilt bredbånd pr. postnummer, regnet ud fra adressedata i assets/adr (Bredbåndskortlægningen).
Skriver data/daekning.json, som build.py bruger til afsnittet på forsiden og til CSV-filen.

    python3 _build/adressedata/3_daekning.py assets/adr data/daekning.json

Profilen pr. adresse er [fiber ned, fiber op, kabel ned, kabel op, xDSL ned,
mobil ned, mobil op, fast trådløst ned] i Mbit/s. Kortlægningen skelner ikke
mellem 4G og 5G, så alt her hedder mobilt bredbånd.

Række pr. postnummer: [postnr, kommune, adresser, mobil >= 100, mobil >= 500,
uden fast net, højeste mobil, median mobil, mobil hurtigere end fast net].
"Mobil hurtigere end fast net" er adresser, hvor mobil ned er højere end den
hurtigste af fiber, kabel og xDSL (også hvor der slet ikke er fast net).
"""
import glob, json, os, statistics, sys

adr, ud = sys.argv[1], sys.argv[2]
navn = {}
for f in glob.glob(os.path.join(adr, "v", "*.json")):
    for v in json.load(open(f, encoding="utf-8")):
        for p, k in v[1]:
            navn[p] = k
pn = []
tot = {"mobil_hurtigst": 0, "adresser": 0, "mobil": 0, "mobil_100": 0, "mobil_500": 0, "fwa": 0, "uden_fast": 0,
       "mobil_hast": {"under_100": 0, "100_299": 0, "300_499": 0, "500_999": 0, "1000_plus": 0}}
alle_mobil = []
for f in sorted(glob.glob(os.path.join(adr, "p", "*.json"))):
    p = os.path.basename(f)[:4]
    d = json.load(open(f, encoding="utf-8"))
    t = m1 = m5 = uf = mx = hurt = 0
    vaerdier = []
    for v in d["v"]:
        for h in v[1].split(" "):
            pr = d["f"][int(h[h.rfind(":") + 1:])]
            mob = pr[5] if len(pr) > 5 else 0
            t += 1
            tot["adresser"] += 1
            vaerdier.append(mob)
            if mob > 0:
                tot["mobil"] += 1
            if mob >= 100:
                m1 += 1
            if mob >= 500:
                m5 += 1
            mx = max(mx, mob)
            mh = tot["mobil_hast"]
            mh["under_100" if mob < 100 else "100_299" if mob < 300 else "300_499" if mob < 500 else "500_999" if mob < 1000 else "1000_plus"] += 1
            if len(pr) > 7 and pr[7] > 0:
                tot["fwa"] += 1
            if pr[0] <= 0 and pr[2] <= 0 and pr[4] <= 0:
                uf += 1
            if mob > max(pr[0], pr[2], pr[4]):
                hurt += 1
    tot["mobil_100"] += m1
    tot["mobil_500"] += m5
    tot["uden_fast"] += uf
    tot["mobil_hurtigst"] += hurt
    alle_mobil.extend(vaerdier)
    pn.append([p, navn.get(p, ""), t, m1, m5, uf, mx, int(statistics.median(vaerdier)) if vaerdier else 0, hurt])
tot["median_mobil"] = int(statistics.median(alle_mobil)) if alle_mobil else 0
json.dump({"kilde": "Digitaliseringsstyrelsen, Bredbåndskortlægningen", "tot": tot, "pn": pn},
          open(ud, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print(len(pn), "postnumre,", sum(x[2] for x in pn), "adresser, median mobil", tot["median_mobil"], "Mbit/s")

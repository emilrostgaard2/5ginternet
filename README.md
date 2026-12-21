# 5goverblik.dk

Dansk sammenligning af 5G-internet til hjemmet. Samme motor som fibernetoverblik.dk og telemobil.dk:
Python bygger statisk HTML, GitHub Actions henter priser, bygger, validerer og uploader til Simply
med FTP to gange i døgnet.

## Byg lokalt

```bash
python3 _build/bredbaand.py       # 5G-tilbud fra Adtraction (kræver ADTRACTION_CHANNEL_ID)
python3 _build/build.py           # alle sider, sitemap, robots, .htaccess, delebilleder
python3 _build/validate.py        # skal sige "Validering OK"
python3 _build/prisrobot.py --test
python3 _build/hent_logoer.py     # logoer fra selskabernes egne sider + PNG til schema
```

## Feedet

Adtractions broadband-feed (`/v3/public/data/dk/broadband`). Teknologien står i feltet
`connection`. Den 21. december 2026 havde det værdierne `5G`, `5G internet`, `4G internet`,
`Fiber`, `Coax` og `Kabel (COAX)`. Kun 5G gemmes. Datagrænsen har intet eget felt; den læses fra
`usp1`-`usp3` og `campaign` ("Fri data", "Ubegrænset data", "1000 GB").
Uden `ADTRACTION_CHANNEL_ID` bruges den sidst gemte `data/bredbaand.json`, og knapperne bliver
almindelige links uden provision, indtil feedet giver sporingslinks.

## Data

| Fil | Indhold |
|---|---|
| `data/bredbaand.json` | 5G-tilbud fra feedet. Skrives af `bredbaand.py`. |
| `data/manuelle_priser.json` | `tilbud` (selskaber uden feed) og `rettelser` (når selskabets side siger noget andet end feedet). Kilde, url, aflæst, udløb (14 dage) og robot_tekst. `"skjul": true` i `saet` fjerner et tilbud. |
| `data/selskaber.json` | Selskaber, logo og logokilde, fakta fra selskabets egen side med url og dato. |
| `data/prishistorik.json` | Én måling pr. dag, flettes i deploy. |
| `data/daekning.json` | Mobilt bredbånd pr. postnummer fra Bredbåndskortlægningen. |
| `data/site.json` | Domæne, ejer, CVR, `tjekditnet_api`. |

## Adresse og dækning
Bredbåndskortlægningen pr. adresse (`assets/adr/`, ikke i git), bygget af `adressedata.yml`.
Profilen er `[fiber ned, fiber op, kabel ned, kabel op, xDSL ned, mobil ned, mobil op, fast trådløst ned]`.
Kortlægningen har ét samlet felt for mobilt bredbånd og skelner ikke 4G fra 5G, så siden skriver
»mobilt bredbånd op til X Mbit/s«. Tjekditnet.dk må ikke scrapes; selskaber pr. adresse kræver
bruger-id fra tjekditnet@digst.dk (secret `TJEKDITNET_UID` og `"tjekditnet_api": true`).

## Secrets i GitHub
`FTP_SERVER`, `FTP_USERNAME`, `FTP_PASSWORD`, `ADTRACTION_CHANNEL_ID`, `TJEKDITNET_UID`.

# La carta del cielo -- contratto

Una carta sola per il Planner e per la Carta del cielo (passo 45): il cielo fotografato sotto, i
nostri disegni sopra. Spostata qui da `planner.md` il 6/12/2026 (Planner Deep sky senza carta,
passo 44.3: lo schema al suo posto sta in `planner.md`, *La carta*).

## Le decisioni

- **Aladin Lite v3, versione stabile 3.8.1**, LGPL-3.0-or-later (ADR 0005); la beta 3.9.0 non
  aggiunge il supporto ai telefoni, che il README dice non finito: si prova su tablet e telefono
  prima del disegno definitivo. Scartati: Stellarium Web Engine (AGPL, nessuna release), <!-- software-ok -->
  d3-celestial (fermo dal 2022), VirtualSky (non open source).
- **Logo di Aladin visibile** («please leave the Aladin logo and link intact») e credito «CDS
  Aladin Sky Atlas, Unistra/CNRS · {mappa}»; con NSNS anche «Northern Sky Narrowband Survey, S.
  Ziegenbalg, CC BY-NC-SA».
- **Mappe a scelta** (Marco), dal registro HiPS del CDS (MocServer, 18/10/2026):

| mappa | ID HiPS | cielo | copyright |
|---|---|---|---|
| DSS2 colore (partenza) | CDS/P/DSS2/color | 100% | STScI/NASA, CDS |
| PanSTARRS colore | CDS/P/PanSTARRS/DR1/color-i-r-g | 76% | PS1 Science Consortium |
| Hα | simg.de/P/NSNS/DR0_2/halpha8 | 65% (nord) | Ziegenbalg, CC-BY-NC-SA 4.0 |
| OIII | simg.de/P/NSNS/DR0_2/oiii8 | 65% (nord) | idem |
| SII | simg.de/P/NSNS/DR0_2/sii8 | 65% (nord) | idem |
| OIII · Hα · SII | simg.de/P/NSNS/DR0_2/ohs8 | 65% (nord) | idem |
| Hα sud | CDS/P/SHASSA/H | 100% | Swarthmore College |

- NSNS e' non commerciale: mai nel pacchetto, ammessa solo scaricata in cache, col credito
  accanto alla carta (Marco, 24/10/2026; ADR 0003). Fuori Mellinger («All rights reserved»).
  «DSS2 Hα» non esiste. La copertura delle mappe del nord la da' il MOC della mappa; fuori, la
  carta lo dice (proposta: «Mappa non disponibile in questa zona del cielo») invece di restare nera.
- **Solo cache, nessun pulsante «scarica il cielo»** (ADR 0006): le tessere passano dal nostro
  server, che le tiene. Senza rete: stelle vettoriali HYG fino a mag 6.5 (ADR 0005) e una riga
  (proposta: «Cielo fotografico non disponibile senza rete»). Nessuno spinner sulla carta intera.
- Sopra la carta, nostri: rettangolo del campo (poligono coi vertici dal backend), mirino
  dell'oggetto (non un'ellisse), griglia dei pannelli, orizzonte del sito. Trascinare sposta
  l'inquadratura; centro in RA/Dec con la virgola come ogni decimale («RA 10,68 Dec 41,27»;
  glossario, Marco 6/11/2026). La carta occupa la maggior parte della pagina (Marco).

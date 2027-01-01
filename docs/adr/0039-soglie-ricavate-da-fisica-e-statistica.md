# 0039 -- Le soglie deboli ricavate da fisica e statistica, o tarate su ogni utente

**Stato:** in vigore in parte; accettata, 24/10/2026; superata da ADR 0059 per le soglie fra frame (Qn, eccentricita', segnale basso); supera in parte ADR 0022, 0034, 0036, 0037. Costruiti: Qn, oggetto basso, solito del sito, Bortle, condensa, le raffiche a 25 km/h di ADR 0034, il tempo di ASTAP (`pipeline/timeouts.py`); raffiche per setup scritte (`pipeline/setup_gusts.py`), il giudizio non le legge ancora.
Fase 2b del registro (Marco: "portare dentro la nostra esperienza matematica, fisica, statistica";
"i miei dati sono solo miei").

## Contesto

Dopo la fase 2 restavano numeri appoggiati a un forum, a un solo operatore o al solo archivio di
Marco. Regola (CLAUDE.md): un numero vale se si tara da se' sui dati di ogni utente, se lo regge un
argomento indipendente, o se diventa Impostazione. Due ricerche con conti e simulazioni (script
nella scratchpad della sessione, cartella fase2b). Il criterio unico per altezza, seeing e vento
e' il **tempo doppio**: lo stesso del punteggio della notte (ADR 0034), la luce persa costa tempo
di posa.

## Decisione

| regola | oggi | ora | fonte |
|---|---|---|---|
| rischio rugiada | T - Td sotto 3 °C | modello di Beysens con nuvole, vento e quota: sereno e calmo fino a ~5 °C, coperto o vento oltre 4,4 m/s quasi mai | Beysens 2016, Atmos. Res. 167:146 (codice NREL pvdeg); bilancio radiativo verificato (Clark-Allen, Walton, Duffie-Beckman, Chadwick 2013) |
| oggetto basso | sotto 30° | ~~esteso sotto 30°, stella sotto 45°~~ corretto il 10/12/2026 (Marco, Issue #141): un'altezza minima sola per l'app, l'Impostazione `planner_alt_deg` (di fabbrica 30°, massa d'aria 2), anche per la riga Altezza della Selezione | Target Scheduler: un'altezza minima per progetto, i frame giudicati sulle misure; AAVSO, IRAF (massa d'aria 2) |
| seeing | 2" / 4" fissi | rispetto al pavimento del setup F (diffrazione, pixel 0,68 p): incerto da seeing = F (tempo x2 per le stelle), niente da seeing = 1,73 F (FWHM doppia); senza setup 2"/4" | Airy 1,029 lambda/D; pixel p^2/12; equazione CCD |
| raffiche | 25 km/h (costruito) | resta finche' i frame non bastano, poi tarata per setup: FWHM^2 = calma^2 + c v^4, soglia dove la FWHM cresce come per il seeing | pressione 1/2 rho v^2; nessuna rigidezza universale (LX200 30-60"/kg, LOLAS-2) |
| scarto dei frame | mediana +- 2,5 MAD | mediana +- 2,5 **Qn**, minimo 10 frame | Rousseeuw & Croux 1993; simulazione: con la MAD a 10 frame falsi allarmi 3x il nominale, con Qn 1,7x |
| eccentricita' | 0,45 / 0,71 / 0,6 fissi | scarto relativo al setup (una coda, Qn); avviso "stelle allungate" se la mediana del setup supera b/a 0,8 (e 0,6) | carte di controllo (Montgomery: limiti di controllo e di specifica sono due cose); 0,8 usanza di forum |
| solito del sito | 120 notti | 250 notti | quantili distribution-free (Conover); notti autocorrelate rho 0,46-0,67 misurato su 4 siti |
| tempo di ASTAP | 60 s | limite di previsione 99,9% sui log dei tempi riusciti, per macchina e per modo, dopo 20 riusciti; tetto il cieco fallito misurato li'; minimo 30 s; prima 60 s | intervallo di previsione lognormale; RFC 6298 respinto (ritrasmissioni a costo zero) |
| Bortle del sito | 6 mesi qualunque su 12 | almeno 4 mesi, nessun buco oltre 3, livello annuo da fit armonico (regola e parole in `domini/sito.md`) | Posch et al. 2018 (stagionalita' del cielo, senza fit); onda annua di Shah et al. 2025 (arXiv 2507.11343, App. F) senza tendenza; "6 mesi" distorce fino a 0,13 mag |

- Il seeing rispetto al setup (costruito 24/11/2026, passo 14): un "setup di casa" non c'e';
  Marco ha scelto **per ogni setup**, nella carta Campionamento del Meteo, e la carta Seeing resta
  2"/4". F a 551 nm (banda V), confrontato al decimo come si legge; l'ora peggiore, come la carta.
- La rugiada si giudica per vetro esposto (lente, lastra): e' il caso peggiore; uno specchio
  alluminato resta piu' caldo (Chadwick 2013).
- Qn verificato su robustbase 0.99-7 (`R/qnsn.R`, `man/Qn.Rd`): costante 2,21914, il 2,2219 dei
  primi lavori e' un refuso; i fattori di piccolo campione sono quelli di robustbase, non i 1992
  che vanno col refuso (`domini/misure.md`). Beysens verificato sull'originale (24/11/2026, passo
  15): Eq. 25 a p. 12 della copia d'autore hal-04005956 stampa "18.0132 - 1.04963H + 0.21891H^2",
  H lineare; il 1.04963*H**2 di NREL pvdeg e' un refuso (lo ristampano cosi' anche Minonzio,
  Aguilera, Beysens 2024, Ingeniare 32:42, Eq. 1). Costruito in `weather/dew.py`. Hahn & Meeker verificato tramite NIST Dataplot
  (PREDICTION LIMITS, cita Hahn & Meeker 1991 pp. 61-62); t di Student da Abramowitz & Stegun
  26.7.3-4, provata sulla loro tavola. Il modo e' quello dell'ultimo lancio (indizio o cieco).

## Conseguenze

- Nel registro questi numeri prendono il tipo D (metodo) al posto di U.
- Il venv del backend non ha scipy: Qn e il limite di previsione si scrivono in numpy o stdlib.
- Quota del sito, apertura e scala del setup diventano ingressi del meteo: arrivano dal setup
  di casa (ADR 0021).

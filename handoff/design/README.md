# AstroLog

Il design dell'app nel linguaggio «bento», versione v93.2 (8/12/2026). E' la fonte del porting: Claude Code la mette in `handoff/design/` al posto della v84.

| dove | cos'e' |
|---|---|
| `pagine/*.dc.html` | le pagine vere, desktop e telefono nello stesso file (formato automatico, oppure `?formato=telefono`) |
| `pagine/* stati.dc.html` | gli stati difficili di ogni pagina, desktop e telefono |
| `pagine/Torre di controllo.dc.html` | le postazioni dal vivo e il diario della notte (v92–v93) |
| `pagine/Planner Cielo senza carta.dc.html` | il Planner quando la carta del cielo non si apre (v93) |
| `pagine/* NINA *.dc.html`, `Opzioni NINA.dc.html` | il plugin Astrolog per N.I.N.A. (solo scuro, WPF): vanno alla chat del plugin |
| `pagine/Sistema.dc.html` | token, telaio e mattoni |
| `pagine/componenti/` | i componenti (`.dc.html`) e i dati simulati e i calcoli (`.js`) |
| `pagine/astrolog.css` | il foglio unico: token, componenti, pagine |
| `docs/DECISIONI.md` | cosa si e' deciso e perche' |
| `docs/CHANGELOG.md` | cosa e' cambiato |
| `docs/per-claude-code-porting.md` | la consegna per Claude Code; le sezioni «Da v92 a v93» e «Da v85 a v92» dicono dove sta ogni voce della coda |
| `docs/COMPONENTI.md` | l'elenco dei componenti |
| `pagine/Mappa del transito.html` | la mappa dei posti per i transiti (Leaflet, aperta dal Planner degli Eventi) |
| `docs/archivio/` | brief e note gia' chiusi, e i testi di partenza (`testi/`) |
| `LEGGIMI.md` | come si usa la consegna |
| `CLAUDE.md` | come si lavora |

Tutti i dati a schermo sono simulati.

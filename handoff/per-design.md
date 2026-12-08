# Per Claude Design -- la coda

Ogni richiesta per Design entra qui nel momento in cui nasce, mai solo in chat (Marco, 6/11/2026).
All'avvio di ogni sessione `tools/stato.py` conta le voci e dice se in `handoff/design/` c'e' una
consegna nuova.

**Come si usa.** Qui sta solo cio' che a Design manca (Marco, 8/12). Marco incolla a Design le voci
`[da dare]` e dice «dato»: diventano `[data]`. Alla consegna nuova Claude Code controlla ogni voce
`[data]` sulle tavole: una voce fatta **si cancella subito**; di una fatta a meta' resta solo
cio' che manca, di nuovo `[da dare]`. Il testo lungo di un brief sta nel suo file accanto.

Consegna controllata: 167f125b (v93.1, 8/12, zip di Marco), in `handoff/design/` al posto della v93:
fatta la voce dell'avviso nella Torre, tolto l'ultimo programma non verificato dalla Ricerca.

**Dal 6/12 (Marco) Design lavora in un artefatto di claude.ai**, non piu' nel progetto Design (che
chiude): la consegna nuova arriva come link a un artefatto o come zip in chat. Claude Code la
copia in `handoff/design/` e controlla le voci `[data]` come sopra. `tools/stato.py` non vede
l'artefatto: la consegna la annuncia Marco.

## Da dare

- [da dare 8/12] Impostazioni › N.I.N.A. (v93): mancano gli stati della sezione nella tavola
  «Impostazioni stati»: caricamento delle camere, camere non disponibili (errore con Riprova),
  nessuna camera in Attrezzatura (oggi la tabella resta con le sole intestazioni). L'app usa per
  ora Scheletro e Avviso come Servizi. Nella Torre (v92, DECISIONI.md:40) «Aggiungi una
  postazione» porta a Impostazioni › Servizi: dalla v93 le postazioni stanno in › N.I.N.A.
- [da dare 8/12] Dithering: la partenza e' 1, come N.I.N.A. («Dither after exposures»), non 3;
  e il Planner nomina i filtri veri delle stelle («Stelle · R, G, B» dai nomi di Attrezzatura;
  con un filtro solo niente «col filtro a colori della camera»). Da riportare nelle tavole.

## Date, da controllare alla consegna

- [data 6/12, da portare dopo le pagine desktop] Telefono come app, 6/12 (Marco: «portarla a
  livello di applicazione stile iPhone / Android»; `docs/idee.md`): oggi alcune pagine sul
  telefono sono la pagina desktop impilata. L'app installata (PWA a tutto schermo) deve sembrare
  un'app, non un sito. 1) Prima le regole, in Sistema: navigazione a pila (elenco, dettaglio con
  «indietro» e gesto dal bordo), barra in basso a 4-5 schede, fogli dal basso al posto di modali
  e menu, testata fissa col titolo grande che si riduce scorrendo, aree sicure (notch, barra
  Home), bersagli da 44 px, liste a righe piene al posto di carte su carte, un'azione principale
  per schermata. 2) Poi ogni pagina con le regole, segnando cosa cambia: nessun dato nuovo, solo
  la forma. 3) Stati: vuoto, caricamento, errore, offline (il server non risponde da fuori casa).
  4) Prima Dashboard, Notti, Progetti, Meteo (le pagine della sera al telescopio), poi il resto.
  5) Icona e schermata d'avvio per l'installazione. Una consegna sola, portata in un passo suo.

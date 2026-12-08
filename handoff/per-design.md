# Per Claude Design -- la coda

Ogni richiesta per Design entra qui nel momento in cui nasce, mai solo in chat (Marco, 6/11/2026).
All'avvio di ogni sessione `tools/stato.py` conta le voci e dice se in `handoff/design/` c'e' una
consegna nuova.

**Come si usa.** Qui sta solo cio' che a Design manca (Marco, 8/12). Marco incolla a Design le voci
`[da dare]` e dice «dato»: diventano `[data]`. Alla consegna nuova Claude Code controlla ogni voce
`[data]` sulle tavole: una voce fatta **si cancella subito**; di una fatta a meta' resta solo
cio' che manca, di nuovo `[da dare]`. Il testo lungo di un brief sta nel suo file accanto.

Consegna controllata: 4cf0475d (v92, 8/12, zip di Marco dall'artefatto «Astrolog v2»), in `handoff/design/` al posto della v84.

**Dal 6/12 (Marco) Design lavora in un artefatto di claude.ai**, non piu' nel progetto Design (che
chiude): la consegna nuova arriva come link a un artefatto o come zip in chat. Claude Code la
copia in `handoff/design/` e controlla le voci `[data]` come sopra. `tools/stato.py` non vede
l'artefatto: la consegna la annuncia Marco.

## Da dare

- [da dare] Niente SharpCap, da nessuna parte (Marco 7/12; `piano-della-notte.md`, ADR 0029), non <!-- software-ok -->
  fatta nella v92: togliere ogni export e sequenza per SharpCap in `Piano della notte` (333, 636, <!-- software-ok -->
  726: «Esporta per SharpCap», la riga «Un file di sequenza per SharpCap Pro…», i due avvisi, lo <!-- software-ok -->
  stato «esportato»), `componenti/PlannerSolare2` (68, 145, 577-578), `componenti/PlannerEventi2`
  (54, 114, 304-305) e `Sistema` (339, 346); la linguetta Sistema solare per ora non esporta. Gli
  «Eventi di stanotte» sono solo informazione: non si trascinano sulla linea del tempo, niente
  blocco ne' lucchetto.

- [da dare] Planner › Crea (Marco 7/12; `planner.md`, «Crea»), non fatta nella v92: (a) ogni riga di
  filtro porta, oltre a ore e posa, gain, offset e binning, partenza da Impostazioni › N.I.N.A.,
  cambiabili qui; (b) la spunta «Frame per le stelle» apre una riga sotto i filtri con filtri,
  posa, totale, gain, offset, binning propri: camera a colori un filtro (es. L-Pro, 30 s, 1 h), mono
  R, G, B in parti uguali (1 h: 20 min per canale); (c) la sezione Impostazioni › N.I.N.A.:
  «dithering ogni N frame» (i frame di fila prima di riscegliere il filtro), una tabella con una
  riga per camera di Attrezzatura, colonne banda larga e banda stretta, ognuna gain, offset,
  binning di partenza; le postazioni del plugin: nome, ultima volta sentita, chiave vista una volta
  sola poi «…a3f9», «Nuova chiave», «Spegni». Filtro dell'autofocus e offset di fuoco restano in
  N.I.N.A. Al telefono le righe non scorrono di lato.

- [da dare] Planner, modo Cielo senza carta (7/12), non fatto nella v92 (lo «senza carta» della
  v83 e' solo del Cielo profondo da un progetto): fino al passo 45 il modo Cielo ha ricerca,
  Criteri, lista e scheda dell'oggetto su un fondo senza cielo, e le righe dicono il punto piu'
  alto della notte al posto della pillola «alle {hh}». Disegnarlo, desktop e telefono. Anche:
  «Confronta col campo di, tratteggiato» (Planner 198) e' mutila; `basso.testo` non lo mostra
  nessun nodo; mancano le parole per lista in preparazione o vecchia, ricerca online senza rete,
  setup senza campo (camera o focale mancanti), seeing senza previsione, oggetto non trovato.

- [da dare] Torre di controllo, cio' che manca nella v92 (plugin 8/12, coi dati che N.I.N.A. 3.2 da'):
  istogramma dell'ultima posa (100 classi) e mediana dell'ADU; la curva dell'ultimo autofocus
  (punti posizione-HFR, il fit, la posizione scelta, R²); il blocco «Ultimo errore» (testo, da
  N.I.N.A. o dal plugin); nell'Attrezzatura lato del pilastro e rugiada della stazione meteo; la
  miniatura dell'ultima posa (512 px, stirata come N.I.N.A.); «stella persa» nella guida; gli stati
  «tutte fuori linea» e «giorno» (nessuna notte in corso).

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

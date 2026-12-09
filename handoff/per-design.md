# Per Claude Design -- la coda

Ogni richiesta per Design entra qui nel momento in cui nasce, mai solo in chat (Marco, 6/11/2026).
All'avvio di ogni sessione `tools/stato.py` conta le voci e dice se in `handoff/design/` c'e' una
consegna nuova.

**Come si usa.** Qui sta solo cio' che a Design manca (Marco, 8/12). Marco incolla a Design le voci
`[da dare]` e dice «dato»: diventano `[data]`. Alla consegna nuova Claude Code controlla ogni voce
`[data]` sulle tavole: una voce fatta **si cancella subito**; di una fatta a meta' resta solo
cio' che manca, di nuovo `[da dare]`. Il testo lungo di un brief sta nel suo file accanto.

Consegna controllata: 53058df9 (v94, 9/12, zip di Marco), in `handoff/design/` al posto della v93.2: fatta
la voce del Planner v84 nel foglio (classi `al-plan__` e `al-imp__nina-`, style= solo coi dati).

**Dal 6/12 (Marco) Design lavora in un artefatto di claude.ai**, non piu' nel progetto Design (che
chiude): la consegna nuova arriva come link a un artefatto o come zip in chat. Claude Code la
copia in `handoff/design/` e controlla le voci `[data]` come sopra. `tools/stato.py` non vede
l'artefatto: la consegna la annuncia Marco.

## Da dare

- [data 9/12] Planner: 90 stili fissi che il foglio v94 non copre (9/12/2026, passo 44.3.1, Issue
  #139). Brief completo in `handoff/planner-stili-v95.md`: elementi in due forme (desktop e
  telefono), stati, elementi che la tavola non ha, classi che differiscono di una dichiarazione.
  Serve una classe del foglio per ognuno, in una sezione v95; in linea solo i valori dai dati.

- [da dare] Tempi della notte per postazione (Marco, 9/12/2026). Oggi Impostazioni › Piano della
  notte ha un gruppo solo «Tempi della notte» per tutta l'app; diventano **per postazione**, come
  il Flip e l'Automazione che lo sono gia': montatura, focheggiatore, ruota e tetto sono della
  postazione, quindi puntamento e centratura, autofocus, cambio filtro, flip, avvio e chiusura
  cambiano con lei. Serve: dove si scelgono (la postazione in cima alla carta, o i tempi dentro
  la carta della postazione accanto al Flip); la postazione senza tempi scritti (la riga «Scrivi
  i tempi in Impostazioni: {mancanti}.» del Piano della notte nomina la postazione); con una
  postazione sola nessuna scelta in piu' a schermo. Stesse righe, unita', fonte «nessuna
  convenzione: scegli tu» e «Scrivi tempi larghi: il margine sta dentro il numero.». Le righe non
  sono piu' un elenco fisso: sono i passi che il plugin N.I.N.A. dice di eseguire (Marco, 9/12),
  quindi la carta regge un passo in piu' o in meno e il caso «plugin mai collegato» (righe di
  partenza di oggi). Accanto a ogni campo il valore misurato dal plugin nelle ultime notti
  («misurato: 4 min, ultime 5 notti») con un gesto per usarlo; senza misure, niente. Conflitto nuovo per le visite della Ricerca: «Arrivi a {oggetto} con {n} min
  di margine.», accanto a quello del transito e del minimo. Desktop e telefono.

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

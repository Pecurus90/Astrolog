# Per Claude Design -- la coda

Ogni richiesta per Design entra qui nel momento in cui nasce, mai solo in chat (Marco, 6/11/2026).
All'avvio di ogni sessione `tools/stato.py` conta le voci e dice se in `handoff/design/` c'e' una
consegna nuova.

**Come si usa.** Qui sta solo cio' che a Design manca (Marco, 8/12). Marco incolla a Design le voci
`[da dare]` e dice «dato»: diventano `[data]`. Alla consegna nuova Claude Code controlla ogni voce
`[data]` sulle tavole: una voce fatta **si cancella subito**; di una fatta a meta' resta solo
cio' che manca, di nuovo `[da dare]`. Il testo lungo di un brief sta nel suo file accanto.

Consegna controllata: c879762e (v93.2, 8/12, zip di Marco), in `handoff/design/` al posto della v93.1:
fatte le due voci del C6e (stati delle camere N.I.N.A., dithering da 1, nomi veri delle stelle).

**Dal 6/12 (Marco) Design lavora in un artefatto di claude.ai**, non piu' nel progetto Design (che
chiude): la consegna nuova arriva come link a un artefatto o come zip in chat. Claude Code la
copia in `handoff/design/` e controlla le voci `[data]` come sopra. `tools/stato.py` non vede
l'artefatto: la consegna la annuncia Marco.

## Da dare

- [da dare 9/12] Il Planner v84 nel foglio, come le altre pagine. Le altre pagine portano lo stile
  nel foglio `astrolog.css` con le classi di pagina (`al-arch__`, `al-conf__`, `al-prog__`...); in
  linea (`style=`) restano solo i valori che vengono dai dati. Il Planner v84 no: `Planner.dc.html`
  ha 299 `style=` fissi, `CieloCriteri`, `CieloLista` e `CieloNotte` altri 60, e le classi
  `al-plan__` del foglio sono ancora quelle del Planner v32. Nell'app sono diventati 422 stili in
  linea in una ventina di file. Chiedo: le classi `al-plan__` del Planner v84 nel foglio, al posto
  di quelle v32, per Cielo (ricerca, liste, Criteri, scheda, notte e anno), Inquadratura desktop
  (colonna, schema, Setup, Mosaico, Pose, Frame per le stelle, Salva) e telefono (foglio dal basso, <!-- glossario-ok -->
  righello, barra), Impostazioni > N.I.N.A.; nella tavola lo `style=` solo per i valori dai dati
  (larghezze delle barre, posizioni sulla curva, colori dei filtri). Nessun cambio di aspetto:
  stesse misure e colori di oggi, solo spostati nel foglio.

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

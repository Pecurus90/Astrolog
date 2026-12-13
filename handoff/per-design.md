# Per Claude Design -- la coda

**Chiusa il 13/12 notte (Marco): con Design non si torna.** Il foglio v139, pulito in
`handoff/desktop/`, e' la base di tutto; le tavole le disegna Claude Code (telefono: passo
44.3.2.11). Le voci qui sotto restano come brief del lavoro nostro, nei passi che le citano;
nessuna si da' piu' a Design.

Ogni richiesta per Design entra qui nel momento in cui nasce, mai solo in chat (Marco, 6/11/2026).
All'avvio di ogni sessione `tools/stato.py` conta le voci e dice se in `handoff/design/` c'e' una
consegna nuova.

**Come si usa.** Qui sta solo cio' che a Design manca (Marco, 8/12). Marco incolla a Design le voci
`[da dare]` e dice «dato»: diventano `[data]`. Alla consegna nuova Claude Code controlla ogni voce
`[data]` sulle tavole: una voce fatta **si cancella subito**; di una fatta a meta' resta solo
cio' che manca, di nuovo `[da dare]`. Il testo lungo di un brief sta nel suo file accanto.

Consegna controllata: dfd24d1e (v97 del 12/12; la riga apre con l'hash del commit che la porta) (zip di Marco, comprende la v96), in `handoff/design/` al posto della v95: fatte le voci «Ore provvisorie e margine» (v96, tranne la formula, di nuovo da dare) e «Planner, gli ultimi valori fissi» (v97, tranne le fasce di Cielo, di nuovo da dare); tabelle in «Da v95 a v96» e «Da v96 a v97».

**Dal 6/12 (Marco) Design lavora in un artefatto di claude.ai**, «Astrolog v2» (slug
`7bb3dd62-a575-411f-a18e-db3980ef90c6`). **Dal 12/12 (Marco) l'artefatto e' la casella**: Claude Code
legge le consegne direttamente dai suoi file `project/` (niente zip) e le copia in `handoff/design/`;
scrive richieste e risposte solo in `project/docs/da-claude-code.md` (riscritto a ogni giro) e nei
file `project/docs/da-claude-code-*`, mai nelle tavole. Una voce `[da dare]` e' «data» quando e'
pubblicata li': Marco dice a Design «leggi da-claude-code.md», e a Claude Code «leggi» a consegna
fatta. `tools/stato.py` non vede l'artefatto.

## Da dare

(nessuna)

## Date, da controllare alla consegna

- [data 12/12] Piano della notte e Impostazioni, il plugin N.I.N.A. e' ripartito (Marco, 12/12/2026;
  `docs/domini/notte-col-plugin.md` riscritto). Il plugin ora fa una cosa: al clic su «Genera
  sequenza» (N.I.N.A., scheda Plugin › Astrolog) legge il piano una volta e ne fa una sequenza di
  N.I.N.A.; il piano lo cambia solo AstroLog. **Corregge tre voci date il 12/12 qui sotto**: (a)
  «Flat e stelle», punto (3): niente «Pausa meteo» ne' «Stanotte niente piano: il meteo non e'
  adatto.» (il meteo non cambia il piano: col tetto decide il sensore); punto (1): nel piano i
  flat sono solo si'/no, numero e dark-flat li prende il plugin dal profilo di N.I.N.A. (via «Flat
  per set» e «Dark-flat» dalle Impostazioni); restano (2) «Stelle» e (4). (b) «Tempi della notte
  per setup»: i tempi e i tre numeri del Flip **li scrive l'utente** per setup, come prima; niente
  sola lettura «dal profilo di N.I.N.A.», niente «Collega il plugin N.I.N.A. per vederli.», niente
  passi variabili ne' «misurato: 4 min, ultime 5 notti»; l'attrezzatura (tetto, sensore, pannello)
  non si mostra: i tempi di apertura e chiusura a 0 quando non c'e'. (c) Gain e offset per camera
  e per riga non vanno piu' al piano (li da' la camera in N.I.N.A.); «Dithering ogni» resta solo
  per il conto del blocco. **Righe nuove del Piano della notte (Deep sky)**: nella carta «Totali
  ed export» al posto di «Esporta per N.I.N.A.», «Esportato alle» e della conferma «{n} conflitti:
  esporto lo stesso?» la riga «N.I.N.A. legge questo piano col pulsante Genera sequenza del
  plugin. Se lo cambi dopo, rigenera la sequenza.» (Marco); nell'editor del blocco i **frame per
  giro** per filtro («per giro: L 3 · R 1 · G 1 · B 1», ricavate dalle ore da riprendere,
  ritoccabili per stanotte con − / +; Marco); la «postazione» diventa il **setup** (tendina gia'
  c'e'), via automazione e flat di cielo dalla linea del tempo; stati che mancano alla tavola:
  caricamento (Scheletro) ed errore (Avviso). Desktop; telefono al passo 48.

- [data 12/12] v96, ore da riprendere (Marco col plugin N.I.N.A., 12/12/2026): la formula della tavola,
  (obiettivo − fatte − provvisorie) × (1 + margine), cambia in quella del contratto
  (`docs/domini/notte-col-plugin.md`, «Ore da riprendere»): **(obiettivo − confermate) × (1 +
  margine) − provvisorie, mai sotto zero**. Il margine copre anche le provvisorie, che possono
  ancora finire scartate; senza scansione e' il throttle di Target Scheduler (Desired × 1,25 −
  Acquired). Esempio: obiettivo 10 h, confermate 4 h, provvisorie 2 h, margine 25 %: 5,5 h (non
  5 h). «Mancano» = obiettivo − confermate, come nella tavola. Il resto delle domande della v96 e
  delle altre voci ha risposta in un file accanto, alla consegna v97.

- [data 12/12] Fasce di Cielo, le dichiarazioni (passo 44.3.1, resto della voce v97; `CieloFasce.tsx`).
  Sopra la curva del cielo, il contenitore delle lettere delle fasce: `position: absolute; top: 0;
  height: 34px; pointer-events: none`, con `left` e `right` dai margini del grafico (dati). Ogni
  lettera: `position: absolute; transform: translateX(-50%); font-size: 11px; color:
  var(--prot-tenue); white-space: nowrap`; peso 600 sui confini forti (alba e tramonto
  astronomici), 400 sugli altri; righe alterne a `top: 0` e `top: 17px` perche' due confini
  vicini non si coprano; `left` in % dall'ora (dati). La scala a sinistra (alto, mezzo, pavimento):
  `position: absolute; left: 0; transform: translateY(-50%); font-size: 11px; color:
  var(--prot-tenue)`, `top` a 5 %, 51,25 % e 97,5 %. Nel grafico svg la fascia: `fill:
  var(--banda-colore)` con `fill-opacity: var(--banda-<livello>)`. Servono le classi; restano in
  linea solo `left`, `right` e `top` che vengono dai dati.

- [data 12/12] Il foglio della consegna descritto e senza doppioni (Marco, 10/12/2026; passo
  44.3.2.2.1). Da oggi ogni regola dei fogli entra nel catalogo del codice con la sua descrizione,
  e due regole con le stesse dichiarazioni sono un doppione. Il foglio della consegna
  (`consegna/astrolog.css`, v95) non lo tocchiamo noi; misura del 12/12: 3921 regole, 3756 senza
  un commento sopra che dica cosa vestono; 399 gruppi di regole con dichiarazioni identiche (1653
  regole: per esempio 42 regole che dicono solo `display: contents`); 5062 coppie quasi uguali
  (tre quarti delle dichiarazioni in comune, almeno tre). Serve (1) un commento sopra ogni regola,
  una riga, cosa veste; (2) i gruppi identici uniti in una classe sola o in un selettore solo;
  (3) le quasi uguali ridotte a una base e varianti. L'elenco intero lo stampa
  `python tools/catalogo_css.py --design`: Marco lo allega alla richiesta.

- [data 12/12] Archivio › **Ricerca** accanto a Deep sky (Marco, 9/12 e 11/12/2026; passo 44.6.1). Oggi
  l'Archivio mostra le foto finite con le metriche (Deep sky). Ricerca mostra invece la lista degli
  oggetti fatti per la ricerca coi loro dati: curva di luce dove c'e' (variabili, transiti, minimi),
  misure astrometriche e MPEC per comete e asteroidi, citazioni (cos'era, chi altro, cosa hai
  aggiunto). Serve anche dove l'utente scrive il suo codice d'osservatorio MPC e vede le
  importazioni dai servizi (MPC, AAVSO, ExoClock, TNS): cosa e' arrivato e quando. Pieno, vuoto
  (nessun oggetto di ricerca, nessun codice), telefono dopo.

- [data 12/12] Flat e stelle (Marco, 9/12/2026, `docs/domini/notte-col-plugin.md`). (1) Impostazioni ›
  Piano della notte, Flat: restano solo i flat col pannello a fine notte, dei soli set usati
  (filtro + gain + offset + binning), «Flat per set» 25 e «Dark-flat» Si'/No; via la riga
  Automazione «Flat di cielo», la «Finestra dei flat di cielo» e «Quando» (ogni notte / ogni n
  giorni / a fine progetto): la chiusura li fa ogni notte se c'e' il pannello. Sulla linea del
  tempo «Flat · Hα OIII · 25 + 25» diventa una parte della chiusura (park, tetto, flat,
  riscaldamento), non un blocco suo, senza la variante del crepuscolo. (2) Nel
  progetto (Planner, Crea e Modifica) un interruttore «Stelle» Si'/No: con Si' il Piano della notte
  mette blocchi brevi «Stelle · R G B» nel crepuscolo; serve come si vede il blocco sulla linea del
  tempo e il suo perche' («stelle nel crepuscolo nautico, 05:10»). (3) Setup senza sensore di
  sicurezza (Marco 9/12, D6): le ore «non adatte» del Meteo restano senza riprese; sulla linea del
  tempo un blocco «Pausa meteo» (park, tetto chiuso, riapre alle {ora}) e, se la notte e' tutta
  non adatta, lo stato «Stanotte niente piano: il meteo non e' adatto.» (proposta di testo).
  (4) Nessun progetto fuori dall'orizzonte in tutta la notte: accanto a «Nessun progetto alto piu'
  di {n} gradi stanotte.» la notte in cui il primo torna su. Desktop e telefono.

- [data 12/12] Tempi della notte per setup (Marco, 9/12/2026: il **setup** sostituisce la postazione;
  il plugin tiene setup e sito nel profilo di N.I.N.A.). Oggi Impostazioni › Piano della notte ha
  un gruppo solo «Tempi della notte» per tutta l'app; diventano **per setup**. Cambia anche la
  carta accanto: i tre numeri del Flip e l'attrezzatura (tetto o cupola, sensore di sicurezza,
  pannello) non si scrivono piu': li legge il plugin dal profilo di N.I.N.A. e li manda, la carta
  li mostra in sola lettura «dal profilo di N.I.N.A.» (via le spunte dell'Automazione; resta
  «Flip durante le serie di Ricerca» Si'/No); senza plugin mai collegato, «Collega il plugin
  N.I.N.A. per vederli.» (proposta). La carta «Postazioni» di Impostazioni › N.I.N.A. (chiavi)
  diventa per **computer col plugin**, non per postazione: nome della carta da proporre a Marco,
  e per ogni riga il setup e il sito che usa. Serve: dove si sceglie il setup (in cima alla carta,
  o i tempi dentro la carta del setup); il setup senza tempi scritti (la riga «Scrivi i tempi in
  Impostazioni: {mancanti}.» del Piano della notte nomina il setup); con un setup solo nessuna
  scelta in piu' a schermo. Stesse righe, unita', fonte «nessuna
  convenzione: scegli tu» e «Scrivi tempi larghi: il margine sta dentro il numero.». Le righe non
  sono piu' un elenco fisso: sono i passi che il plugin N.I.N.A. dice di eseguire (Marco, 9/12),
  quindi la carta regge un passo in piu' o in meno e il caso «plugin mai collegato» (righe di
  partenza di oggi). Accanto a ogni campo il valore misurato dal plugin nelle ultime notti
  («misurato: 4 min, ultime 5 notti») con un gesto per usarlo; senza misure, niente. Conflitto nuovo per le visite della Ricerca: «Arrivi a {oggetto} con {n} min
  di margine.», accanto a quello del transito e del minimo. Desktop e telefono.

- [data 12/12] Orizzonte con bordo basso e alto, correzione (Marco 11/12, passo 44.5.1): la voce data il
  12/12 faceva segnare i punti al plugin; vale invece `handoff/risposte-design-v97.md` § 6:
  l'orizzonte e' tutto di AstroLog (.hrz e tabella di punti col bordo basso e alto), il plugin
  non segna ne' manda niente.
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

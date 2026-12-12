# Per Claude Design -- la coda

Ogni richiesta per Design entra qui nel momento in cui nasce, mai solo in chat (Marco, 6/11/2026).
All'avvio di ogni sessione `tools/stato.py` conta le voci e dice se in `handoff/design/` c'e' una
consegna nuova.

**Come si usa.** Qui sta solo cio' che a Design manca (Marco, 8/12). Marco incolla a Design le voci
`[da dare]` e dice «dato»: diventano `[data]`. Alla consegna nuova Claude Code controlla ogni voce
`[data]` sulle tavole: una voce fatta **si cancella subito**; di una fatta a meta' resta solo
cio' che manca, di nuovo `[da dare]`. Il testo lungo di un brief sta nel suo file accanto.

Consegna controllata: 0de5e4c3 (v95, 9/12, zip di Marco; la riga apre con l'hash di
`git log -1 --format=%h -- handoff/design`, mai col nome della versione), in `handoff/design/` al posto della v94: fatta la
voce dei 90 stili fissi del Planner (sezione «v95» del foglio, tabella in «Da v94 a v95»).

**Dal 6/12 (Marco) Design lavora in un artefatto di claude.ai**, non piu' nel progetto Design (che
chiude): la consegna nuova arriva come link a un artefatto o come zip in chat. Claude Code la
copia in `handoff/design/` e controlla le voci `[data]` come sopra. `tools/stato.py` non vede
l'artefatto: la consegna la annuncia Marco.

## Da dare

- [da dare] v96, ore da riprendere (Marco col plugin N.I.N.A., 12/12/2026): la formula della tavola,
  (obiettivo − fatte − provvisorie) × (1 + margine), cambia in quella del contratto
  (`docs/domini/notte-col-plugin.md`, «Ore da riprendere»): **(obiettivo − confermate) × (1 +
  margine) − provvisorie, mai sotto zero**. Il margine copre anche le provvisorie, che possono
  ancora finire scartate; senza scansione e' il throttle di Target Scheduler (Desired × 1,25 −
  Acquired). Esempio: obiettivo 10 h, confermate 4 h, provvisorie 2 h, margine 25 %: 5,5 h (non
  5 h). «Mancano» = obiettivo − confermate, come nella tavola. Il resto delle domande della v96 e
  delle altre voci ha risposta in un file accanto, alla consegna v97.

## Date, da controllare alla consegna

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

- [data 12/12] Ore provvisorie e margine per gli scarti (Marco, 9/12/2026, col plugin N.I.N.A.).
  (1) Le ore di un progetto diventano **due cifre separate, mai sommate**: provvisorie, dai frame
  che il plugin annuncia subito dopo la notte, e confermate, dai frame della scansione (rimasti e non
  scartati). Dove oggi si scrive «{ore} fatte · mancano {ore}» (Planner, carta Crea; Progetti,
  scheda e lista; Dashboard › Progetti in corso) serve come si mostrano le provvisorie accanto
  alle fatte, e il caso «provvisorie che la scansione non ha trovato» (file spostati o scartati).
  (2) **Margine per gli scarti**: Impostazione in percentuale (esempio: obiettivo 20 h, +20%: se ne
  pianificano 24), con dove sta (Impostazioni › Planner accanto a Progetto nuovo, o Piano della
  notte), partenza 25% (fonte: Exposure Throttle 125% di Target Scheduler), uno per tutta l'app e
  applicato a ogni filtro, e come il Planner e il Piano della notte dicono che le ore da
  riprendere includono il margine. Desktop e telefono.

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

- [data 12/12] Orizzonte con bordo basso e alto (Marco, 9/12/2026; passo 44.5.1). Chi riprende da un
  terrazzo con la pompeiana vede il cielo in una **finestra**: sotto il parapetto, sopra il tetto.
  Il plugin N.I.N.A. segna i punti col telescopio («Segna bordo basso» / «Segna bordo alto») e li
  manda al sito. Serve: nella carta dell'orizzonte del sito (Impostazioni › Siti, disegno a 360°)
  la finestra fra i due bordi, con i punti segnati e la loro data; una direzione senza bordo alto
  e' libera fino allo zenit; il caso «solo .hrz importato, nessun punto»; dove si cancella un
  punto sbagliato. Nel Planner e nel Piano della notte le ore che la finestra toglie si vedono come
  quelle dell'orizzonte di oggi. Desktop e telefono.

- [data 12/12] Planner, gli ultimi valori fissi senza classe (passo 44.3.1, 10/12/2026). L'app li
  porta in linea perche' nel foglio v95 non c'e' la regola; servono come classi (o si dice che
  vanno tolti): `PlannerInquadra` la riga di «Adatta» (`al-plan__riga-31`) con `margin-left:
  auto`, il piano a destra (`al-plan__strato-46`) con `overflow: auto`, il bottone del setup
  (`al-plan__riga-4`) con `min-width: 0` e `height: 44px` al telefono; i comandi sul cielo
  (`al-plan__strato-66`) con `z-index: 5`; i risultati di Trova (`al-plan__colonna-2`) con
  `overflow: auto`, e al telefono `max-height: 56vh` sulla stessa classe (la tavola usa
  `al-plan__colonna-37`, ombra 20/50 invece di 24/60), righe a una colonna (la tavola
  `al-plan__griglia-1` ne ha due, con l'altezza che l'app non scrive); le linguette del foglio
  (`al-plan__blocco-33`) con `min-width: 44px`; il nome sotto la stagione (`al-plan__testo-89`)
  con `max-width: 100%`; la nota del setup (`al-plan__testo-53`) con `padding: 2px 10px 6px`;
  il riquadro del Setup virtuale a `top 112, left 16, width 420, padding 16, radius 24, gap 12`;
  le etichette dei criteri (`al-plan__colonna-58`, `-59`) con `text-wrap: pretty`; in
  Impostazioni › N.I.N.A. la cella col nome della camera (`font-weight: 600`, al telefono `grid-column: 1 /
  -1`). Le fasce di Cielo (`CieloFasce.tsx`, lettere e tacche sopra la curva) non hanno tavola:
  tutte in linea.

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

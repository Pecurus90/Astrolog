# Differenze fra le tavole e l'app

Cosa l'app fa diverso dalla tavola congelata, e perche' (Marco, 8/11/2026: a ogni lavoro chiuso
su una superficie, nello stesso commit; ricetta `/porta-tavola`, punto 8). Una voce per
differenza: **tavola** (file e riga in `handoff/design/pagine/`), **app**, **perche'**: una
convenzione pubblica, una decisione di Marco piu' recente, un dato che l'app non ha, o un passo
dopo. Quando la tavola si allinea o l'app la raggiunge, la voce esce.

Tavola: v79 (10/11). Le differenze delle pagine portate prima dell'8/11 sono nelle voci di
`per-design.md`; da qui in poi stanno qui.

## Menu nuovo e Ricerca (tavola del passo 44.6.9, Marco 24/12)

Tavola: `handoff/desktop/pagine/componenti/Telaio.dc.html`, `Menu.dc.html`, `Ricerca.dc.html`.
- **Altro acceso.** Tavola: solo Pianifica si accende sulle sue pagine. App: anche Altro. Perche':
  con Archivio e Statistiche li' dentro la testa non direbbe dove sei.
- **Crediti** (`SezioneCrediti.dc.html`). Tavola: anche d3-celestial, LROC, SDO, GONG,
  TNS, NOAA, three.js, Leaflet; AAVSO per «variabili e campagne». App: solo cio' che usa gia', con VizieR,
  Stellarium, DE421, Gaia DR3 (come il README), Kreiner (Cracovia), GCVS, ExoClock, NASA Exoplanet Archive e
  Skyfield in piu', e dal 45.0.1.3 «New planetary nebulae» (Le Dû 2022), «New supernova remnants» (Fesen 2024,
  Drechsler 2023), «Open cluster census» (Hunt e Reffert 2024) e «Galactic supernova remnants» (Green 2024);
  AAVSO per «le variabili pulsanti e le campagne», col VSX e il Target Tool. Perche': un
  credito a una fonte mai letta e' falso; le altre entrano col passo che le usa.
- **Crediti, testi legati alle fonti in uso.** Tavola: «I dati, le immagini e i programmi», «Il cielo
  e le immagini»; OpenStreetMap per «le mappe»; Open-Meteo per «le previsioni del meteo». App: «I
  dati e i programmi», «Il cielo e i cataloghi»; «OpenStreetMap, Nominatim» per «la ricerca di un
  sito per nome»; Open-Meteo «... e l'altitudine dei siti». Perche': niente immagini ne' mappe da
  fuori, per ora; il credito dice l'uso vero.
- **Crediti, OpenNGC.** Tavola: «Mattia Verga», «i 22 080 oggetti del catalogo, Sh2 compreso». App:
  anche la licenza, «gli oggetti del catalogo». Perche': il numero invecchia, e una parte viene da
  VizieR.
- **Crediti, nomi e diciture.** Tavola: in italiano («Sesame e SIMBAD» di «CDS, Strasburgo», «Unione
  Astronomica Internazionale», «© i contributori di OpenStreetMap»). App: «Sesame, SIMBAD» con la
  frase inglese per SIMBAD, «International Astronomical Union», «© OpenStreetMap contributors».
  Perche': la dicitura della fonte non si traduce, uguale in ogni lingua.
- **Crediti sul telefono, fino al passo 48.** Tavola: tre colonne anche a 390 px, coi testi uno
  sull'altro. App: una colonna (`vecchio/telefono.css`). Perche': difetto della tavola corretto.
- **Ricerca sul telefono.** Tavola: nessuna voce nel menu Altro del telefono. App: uguale, la pagina
  si apre dal suo indirizzo. Perche': il telefono e' il passo 48.
- **Torre di controllo.** Tavola: tondo nella testa, Cerca con la sola lente. App: uguale; senza un
  computer col plugin niente tondo e Cerca con la parola, come la tavola con `torre: false`.

## Torre di controllo (passo 44.7.2, tavola `Torre di controllo.dc.html`, 26/12)

- **Fondo.** Tavola: istogramma dell'ultima posa. App: la mediana frame per frame. Perche': N.I.N.A. non da'
  l'istogramma (chat del plugin 26/12).
- **Fuoco.** Tavola: curva adattata e nove punti. App: i punti uniti, la posizione scelta e R² di N.I.N.A.
  Perche': il plugin manda i punti, non la curva; adattarne una nostra direbbe un altro minimo.
- **Attrezzatura.** Tavola: fascia anticondensa, «senza tetto», flip accanto al lato. App: assenti; un dispositivo
  che non c'e' non ha riga. Disco e rugiada: segnati per i frame ancora in piano e per la soglia del Meteo,
  non a 100 GB e 2,5 gradi.
- **Guida.** Tavola: un punto per ogni stato, vento e pause segnati. App: il numero e' di adesso, il
  grafico un punto per frame, RA e Dec (Marco 26/12).
- **Fuori linea.** Tavola: scheda attenuata. App: bordo a linea e avviso, testi a piena tinta. Perche': attenuati
  non si leggono di notte. Un plugin senza stato dal vivo dice ancora «nessuna notizia da».
- **Frame della notte.** Tavola: solo nel blocco. App: anche una riga, «12 frame · ultimo alle 23:37».
- **Notti, il diario.** Tavola: assente in Notti. App: una carta in fondo a «Tutto della notte», solo se il plugin
  ha detto qualcosa. Perche': la v92 dice che il diario resta nella notte salvata.
- **Setup.** Tavola: «postazione» con un nome suo. App: il setup, col suo sito (Marco 9/12).
- **Avanzamento.** Tavola: anello «delle ore». App: «del blocco». Perche' sono i frame del blocco.
- **Di giorno.** Tavola: «Buio alle 17:52». App: solo «Nessuna notte in corso.»; il buio lo dice Stanotte.
- **Grafici.** Tavola: disegno largo 320. App: 440. Perche': con due schede le parole uscivano doppie.
- **Sul telefono** la pagina dice che arriva: passo 48.

## Ricerca, la scheda Oggetti (passo 44.6.1.3, tavola `Ricerca.dc.html`, scelte di Claude 26/12)

- **Filtro.** Tavola: stazione e setup. App: la stazione, solo se ce n'e' piu' d'una. Perche': un file di misure
  non dice con quale setup sono fatte.
- **Tipi.** Tavola: sei. App: Asteroidi, Comete, Stelle. Perche': un file AAVSO non dice che stella e'.
- **Misure.** Tavola: «3 minimi», «1 transito». App: il numero delle misure. Perche': come sopra.
- **Qualita'.** App: solo per chi ha un'orbita e almeno 3 residui; per le stelle la casella resta vuota.
- **Vuoto.** Tavola: «Vai a Stanotte». App: «Importa», anche accanto alla ricerca. Perche': un oggetto nasce da un file.
- **Finestra, asteroidi e comete.** Tavola: il Sistema solare, spostabile solo per le orbite chiuse, pianeti su cerchi. App:
  per tutte, pianeti sulle orbite vere, e la curva di luce a un tocco. Il modello
  sotto i punti e i punti degli altri osservatori: assenti, nessuna fonte ancora.
- **Finestra, dati.** Tavola: O-C, periodo, orbita. App: altri nomi, magnitudine, stato, dove pubblicate, perche' rifiutate; per
  asteroidi e comete anche l'orbita.
- **Unione.** Tavola: la propone lei. App: si sceglie l'altro oggetto da un elenco. Perche': nessuna fonte lo dice.
- **Le sue misure, I suoi invii.** App: assenti; le schede hanno il loro filtro.
- **Importa.** Tavola: anche residui, tabelle di testo, immagini. App: i quattro formati del registro, e i file gia'
  importati con «Togli».

## Ricerca, la scheda Panoramica (passo 44.6.1.6, tavola `Ricerca.dc.html`, scelte di Claude 26/12)

- **Scheda che si apre.** Tavola: Panoramica. App: Stanotte, con Panoramica prima fra le linguette. Perche': vi portano il menu
  e il Piano della notte, che parlano di stanotte.
- **«Fatte nel 2026», «ripresi nel 2026».** App: tutto il registro. Perche': il 1 gennaio la carta sarebbe vuota.
- **Da osservare.** Tavola: quando si vede stanotte, o il prossimo minimo. App: l'ultima notte misurata. Perche': il cielo di
  stanotte si calcola nella scheda Stanotte, solo per i suoi elenchi.
- **Ultime notti.** Tavola: il setup, e il nome apre Notti. App: la stazione. Perche': un file di misure non dice il setup.
- **In piu'**: «Mostra gli archiviati» in Oggetti.

## Statistiche (passo 46, tavola `Statistiche.dc.html` v139, scelte di Claude 28/12)

- **Senza aerosol.** Tavola: scritto nel riquadro di alcune notti. App: una riga sola sotto il calendario, «Trasparenza media della
  notte, senza aerosol.», e nel sottotitolo delle Stagioni. Perche': lo storico non ha mai l'aerosol, vale per tutte le notti.
- **Notte persa.** Tavola: ogni notte buona senza il setup scelto. App: solo se non c'e' un frame da nessuna parte; altrimenti «ripresa
  con un altro setup», «ripresa in un altro sito». Perche': quella notte eri fuori.
- **Meteo che manca.** Tavola: «Meteo storico in arrivo», tutto o niente. App: anche «Mancano N notti», coi numeri di quelle che ci sono.
- **Resa del buio.** Tavola: il buio una volta per notte. App: una volta per notte e setup. Perche': due setup insieme passerebbero il 100%.
- **Medie di notti e ore.** Tavola: anche il mese in corso. App: solo mesi e stagioni finiti, se ce ne sono. Perche': un mese a meta' le abbassa.
- **Luna fra -5 gradi e l'orizzonte.** App: in nessuna delle due linee dello SQM. Perche': non e' ne' sotto -5 ne' su.
- **Ore della notte dello SQM.** Tavola: sempre dalle 21 alle 05. App: le ore che i frame hanno. Perche': dipendono da sito e stagione.
- **Cumulato.** Tavola: una linea fra i giorni, fino a oggi anche per un anno finito. App: a scalini, e un anno finito si confronta intero.
- **Assi e pile.** Tavola: decimali fissi, «4 h 38» sopra le pile. App: il numero intero dell'asse (21,25 e non 21,3), «4,6» sopra le pile.
  Perche': un asse arrotondato mente, e in una colonna stretta il testo andava a capo.
- **Bortle proposto.** Tavola: «Senza cielo: si propone Bortle N.» per il sito senza cielo. App: «In Impostazioni si propone Bortle N»,
  anche quando il sito ha un'altra classe. Perche': e' la regola del sito (sito.md).
- **Parole.** Tutti gli anni: «Volumi negli anni» (tavola «nell'anno»). Cielo misurato ma vuoto: «Nessun SQM in questo periodo». Sotto Capacita'
  due setup: senza «In ″ si confronta fra setup diversi». Meteo in arrivo: il titolo resta «notti buone sfruttate». Mesi del cielo maiuscoli.
- **Setup oltre il quarto.** Tavola: quattro. App: i colori tornano con un altro segno.
- **Nessun frame.** Tavola: il sito sotto il titolo, «Scansiona». App: il titolo solo, «Aggiungi cartelle», come Notti e Archivio.
  Perche': la pagina conosce solo i siti con notti, e senza cartelle non c'e' niente da scansionare.
- **Telefono.** App: «sta arrivando». Perche': passo 48.

## Ricerca, la scheda Statistiche (passo 44.6.1.6, tavola `Ricerca.dc.html`, scelte di Claude 26/12)

- **Per tipo.** App: Asteroidi, Comete, Stelle, coi loro oggetti. Perche': un file AAVSO non dice che stella e'.
- **Da cosa dipende la qualita'.** App: anche l'altezza; fasce ai valori dell'utente, e la frase solo se la differenza e' sicura.
- **Il tuo posto.** Tavola: anche le variabili, e «Italia». App: solo asteroidi e comete, «Nel tuo paese». Perche': l'AAVSO
  rifiuta i programmi; il nome del paese la fonte lo da' in inglese.
- **Report.** Tavola: setup, usate/al limite/scartate, «meglio di 7 su 10», caratteri Outfit, Space Grotesk, Work Sans, carta da 5
  colonne. App: senza, Outfit, Plus Jakarta Sans e uno con le grazie, carta intera, e il nome in testa si scrive. Perche': un file di
  misure non dice il setup, nessuna fonte da' la qualita' degli altri, i caratteri sono quelli che l'app ha gia'.
  Rivista per i soci (44.6.1.9, scelta di Marco 26/12): copertina, disegni, protagonisti e parti da togliere, che la tavola non ha.
  Foglio: `al-stampa`, le classi `al-ric__` del report e le regole di stampa sono nostre, nella tavola e nell'app.

## Ricerca, la scheda Invii (passo 44.6.1.5, tavola `Ricerca.dc.html`, scelte di Claude 26/12)

- **«Ricevute» e «Importa una ricevuta».** App: «Invii», senza importare. Perche': il Minor Planet Center dice da se' a quale
  invio appartiene ogni misura.
- **Gli enti.** Tavola: sei. App: Minor Planet Center, JPL Horizons, AAVSO («si segna a mano»). Perche': gli altri non si
  leggono, o chiedono una chiave.
- **Invii all'AAVSO.** Tavola: una data. App: il nome del file. Perche': la data dell'invio non la sa nessuno.
- **In piu'**: «N misure non risultano inviate», «Togli il segno».

## Ricerca, la scheda Misure (passo 44.6.1.4, tavola `Ricerca.dc.html`, scelte di Claude 26/12)

- **Colonna Orbita e «usate nell'orbita, scartate».** App: assenti; il bersaglio dice «entro un secondo d'arco» e «oltre».
  Perche': JPL Horizons non dice quali misure ha usato.
- **«Residui da NEODyS e AstDyS».** App: «Orbite di JPL Horizons, chieste il ...», con «Chiedi ora». Perche': i due siti
  vietano i programmi automatici.
- **«Errore dei tempi».** App: «Ritardo dell'orologio». Perche': dice da che parte.
- **Periodo.** Tavola: «Tutto il 2026». App: ogni anno, o uno. **CSV**: sotto la tabella che esporta.
- **Curve di luce.** Tavola: risultato (minimo, meta' transito) e da dove. App: le magnitudini estreme. Perche': minimi e
  transiti non si calcolano, un file AAVSO non li dice.
- **Senza codice MPC.** Tavola: nessuno stato. App: dice dove scriverlo.

## Ricerca, la scheda Stanotte (passo 44.6.3, tavola `Ricerca.dc.html` righe 24-90)

- **Le sei linguette e «vale per tutte le schede e per il report».** App: tutte, senza la frase.
  Perche': la stazione si sceglie scheda per scheda.
- **La scelta dei tipi.** Tavola: sei, accesa la prima, un elenco solo. App: Binarie a eclisse, Esopianeti, Variabili
  pulsanti, Campagne AAVSO, Supernove, Asteroidi e comete, accese tutte, un elenco per tipo col suo ordine. Perche': gli altri tipi non hanno ancora una
  fonte, e ogni tipo ha una regola d'ordine sua.
- **NEO e comete sulla linea** senza lucchetto, si trascinano; tinte `--tipo-neo` e `--tipo-cometa`. Tavola:
  solo serie ferme. Perche': la loro ora non la decide il cielo (contratto ricerca.md).
- **Blocco stretto sulla linea** (un'ora o meno). Tavola: nome orizzontale e seconda riga («minimo 22:51»).
  App: nome in verticale, senza seconda riga; la curva dell'altezza puo' attraversare il nome. Le ore
  stanno nel suggerimento e nell'editor. Perche': in orizzontale il nome non ci sta. Sotto la mezz'ora circa: una
  barra di 10 px col solo nome, senza curva; barre che si toccherebbero stanno su righe diverse e si dividono l'altezza; un nome lungo finisce coi puntini,
  intero nel suggerimento (`data-corto`, `fileDeiCorti`, 44.6.5 e 44.6.6).
- **Editor di NEO e comete.** Tavola: la posa e la sua origine. App: una riga in piu', «Al massimo N s:
  oltre, l'oggetto lascia la scia o non ci stanno tre frame.». Perche': oltre, la posa e' rifiutata.
- **Segnaposto di «Aggiungi oggetto».** Tavola: «Algol, U Cep…». App: «Algol, HAT-P-32b, 29P…». Perche':
  trova anche esopianeti, NEO e comete.
- **Legenda della linea.** Tavola: «altezza sull'orizzonte», «minimo previsto», «Luna». App: una voce per
  ogni linea presente: coi transiti anche «transito previsto»; coi soli transiti l'altezza prende la
  loro tinta e «minimo previsto» manca; NEO e comete col loro nome. Perche': la tavola ha solo binarie.
- **Esopianeti**: riga con priorita', profondita' e le note di ExoClock (O-C, telescopio minimo), blocco in
  `--tipo-exo`. Tavola: solo binarie. Perche': i dati sono altri (44.6.4).
- **Variabili pulsanti**: riga con escursione, periodo, magnitudini fra cui sta stanotte, cadenza e ultima ripresa; blocco in
  `--tipo-var`, si trascina; editor con «Al massimo N s: oltre, nel blocco non ci stanno tre frame.» (veloci: «il ciclo
  ha troppo pochi punti»). Tavola: solo binarie. Perche': i dati sono altri (44.6.5).
- **Campagne AAVSO**: riga con filtri, cadenza, ultima osservazione di chiunque, nota e avviso; blocco in `--tipo-aavso`,
  si trascina. Senza chiave «Serve la chiave del Target Tool.» coi Servizi. In Impostazioni, Servizi, una carta in piu'.
  Tavola: solo binarie. Perche': i dati sono altri (44.6.6).
- **Supernove**: riga con tipo, galassia, ultima magnitudine col giorno, massimo, scheda del TNS; blocco in `--tipo-sn`, si
  trascina. Fonte Bright Supernova e non TNS, che non dice quanto e' luminosa adesso. Tavola: solo binarie (44.6.7).
- **Luna in Impostazioni.** Tavola: tre righe. App: anche la distanza dalla Luna di NEO e comete.
- **Il codice accanto alla stazione** («Cima Ekar · QA7»). App: il nome solo. Perche': il codice MPC
  non e' ancora nello schema (44.6.1).
- **Il verdetto in testa.** Tavola: «buio 18:23–05:58». App: le ore di posa sulle ore di buio, come
  il Piano della notte. Perche': stessa riga, un pezzo solo; il buio si vede sulla linea.
- **«Stanotte questo setup ha anche un piano...».** App: «Questa notte il setup ha anche...».
  Perche': la striscia va avanti di sei notti.
- **La linea del tempo**: la testata, il «adesso», la fase della Luna e i tempi da scrivere sono
  quelli del Piano della notte, tavola v100. Perche': la stessa notte, disegnata in un modo solo.
- **«Annulla»** dopo Rifai e Completa. Tavola: non c'e'. App: c'e'. Perche': come il Piano della notte.
- **Il pulsante del plugin.** Tavola: «Genera sequenza». App: «Genera sequenza Ricerca». Perche': i
  pulsanti del plugin sono due (`docs/domini/notte-col-plugin.md`).
- **Il conto della serie.** Tavola: il plurale di posa. App: «256 frame in V». Perche': glossario,
  una posa e' una durata.
- **La riga sotto la posa** cambia con la sua origine (frame misurati, di partenza, scritta a mano).
  Tavola: solo la prima. Perche': senza frame misurati la frase sarebbe falsa.
- **La risposta di «Aggiungi oggetto»**: le parole della tavola per «gia' fatta» e la sovrapposizione,
  piu' un perche' per ogni altro caso e «nei prossimi dodici mesi nessuno». Tavola: testo nudo.
  App: la riga di `Avviso`, «✓» se e' nel piano, «?» altrimenti. Perche': un avviso ha un pezzo solo.
- **Tempi del setup.** Tavola: minuti. App: secondi, anche nel conto del blocco («autofocus 1 × 180 s»); in minuti solo i
  tre numeri del meridiano, come N.I.N.A. Perche': un unpark dura secondi (Marco 25/12).
- **Setup in Impostazioni, N.I.N.A.** Tavola `Impostazioni` v139: niente Ricerca. App: gruppo *Ricerca* con
  scia ammessa, parte del campo e flip nelle serie. Perche': i numeri del setup stanno in un posto (Marco 7/12).
- **Limite della guida in Impostazioni, N.I.N.A.** Tavola: non c'e'. App: gruppo con «Stelle più larghe, al massimo»
  e «RMS che ferma il frame». Perche': lo decide AstroLog per setup (Marco 31/12).
- **Stati che la tavola non ha**: senza filtro adatto, posto della ruota da confermare, senza setup,
  scarico non riuscito, minimi tolti, notte senza minimi. Per NEO e comete: «Mancano NEO e comete.» con lo
  scarico, filtro mancante, focale o camera mancanti, tolti dal piano («Tolti dal piano N fra NEO e comete»).
  Per le variabili: «Manca l'elenco delle variabili pulsanti.», «Tolte dal piano N variabili», «è già ripresa il...:
  torna utile dal...», «stanotte non si riprende».
- **Piano della notte**: «Ricerca in arrivo» tolta dai modi, avviso del piano di Ricerca. Perche': la
  Ricerca ha la sua pagina (Marco 24/12).

## Computer col plugin (passo 44.5, Marco 22/12)

Tavola: `handoff/desktop/pagine/componenti/SezioneServizi.dc.html` 33-39 (v99).
- **Righe Indirizzo.** Tavola: nessuna. App: l'indirizzo da scrivere nel plugin, rete di casa e
  Tailscale, con *Copia*. Perche': N.I.N.A. sta su un altro PC (Marco 13/12).
- **Il nome del computer.** Tavola: nasce «Computer 5». App: *Aggiungi un computer* chiede prima il
  nome. Perche': con due PC il nome dice quale chiave spegnere.
- **«In linea».** Tavola: «in linea · adesso» e la luce. App: «sentito 14 minuti fa», senza luce.
  Perche': il plugin chiama quando serve, non manda un battito; arriva con la Torre (44.7).
- **La nota sotto.** Tavola: nessuna. App: una chiave per PC e il permesso di rete di Windows; il
  plugin entra da qualunque rete, e su un indirizzo Internet si usa https perche' su http la chiave
  viaggia in chiaro (passo 44.8.1); sul NAS, che la chiave non serve (ADR 0055).
- **Dove si incolla la chiave** (riga 37). Tavola: «nelle impostazioni del plugin». App: «nella
  pagina Astrolog di N.I.N.A.». Perche': e' il nome che si legge in N.I.N.A.
- **Computer mai sentito.** Tavola (117): «setup e sito: arrivano alla prima chiamata». App:
  «arrivano al primo piano». Perche': li scrive il piano chiesto, non ogni chiamata.
- **Computer spento.** Tavola (108): «ultimo: Askar FRA400...». App: setup e sito senza «ultimo:».
  Perche': su ogni riga sono quelli dell'ultimo piano chiesto, spento o no.
- **Copia della chiave** (37, 116). Tavola: bottone pieno, poi «Copiata ✓». App: bottone tenue,
  poi «✓ Copiato». Perche': e' il pezzo *Copia* unico dell'app, come nel Planner.
- **La conferma di Nuova chiave e Spegni** (39). Tavola: dentro la riga, nella colonna del nome.
  App: sotto la riga, a tutta larghezza. Perche': in 240 px domanda e bottoni vanno a capo.
- **Telefono, fino al passo 48.** Tavola: solo desktop. App: etichetta sopra e valore sotto, come la
  v76. Perche': la colonna da 240 px mandava *Spegni* e l'indirizzo fuori dai 390.

## Un foglio solo sul desktop (passo 44.3.2.5, ultimo commit, Marco 20/12)

Tavola: `handoff/desktop/pagine/componenti/` a 18cc36c8. Tolti `stili/astrolog.css` (v37.3) e
`stili/app.css`; il desktop veste solo la consegna.
- **Il telefono, fino al passo 48.** Tavola v139: solo desktop. App: il telefono v76 tiene la
  copia vecchia (`stili/vecchio/consegna.css`) e le sue regole in `stili/vecchio/telefono.css`,
  fuori dal conto di purezza perche' file del telefono (`TELEFONO` in
  `tools/purezza_frontend.py`). Perche': Marco 20/12, scelta B; vanno via al passo 48.
- **Il corpo della pagina come la tavola.** Prima: le pagine portate stavano ancora nel corpo
  del vecchio telaio (15 px, interlinea del browser, schede impilate da `app.css`). Ora: dentro
  la colonna del telaio come nella tavola (`al-testo--testo`, 14 px e 1,45; schede impilate da
  `al-spazio-5`); il testo su piu' righe e' un po' piu' alto. Cattura prima/dopo: stesse
  posizioni, interlinea della tavola. La finestra del riepilogo sul telefono fa lo stesso.
- **I colori dei filtri.** Tavola: `tema.js` `FD` e `FC` (`--filtro-0` .. `--filtro-9`, strisce
  oblique da 3 px, l'ignoto trasparente col bordo tratteggiato, senza filtro `--tenue`). App: la
  stessa tabella in `FiltriUsati.tsx`; prima i colori nominati del v37.3. Nell'anello l'ignoto e'
  `--tenue`, come la tavola.
- **Finestra.** Come la tavola v139 (`al-finestra`, `al-pannello--sopra`, la croce del foglio);
  esce il fondo carta (`fondo="carta"`), che la tavola non ha.
- **Pagina che non c'e' e Presto.** Tavola: niente. App: un `Avviso` di tipo pagina col segno
  «?» e, nella prima, il ritorno alla Dashboard.
- **Contrasto.** Il foglio dichiara accanto ai token le sue coppie: `tools/controlli_contrasto.py`
  le misura in ogni modo e accento, anche un commento con due fondi e un fondo `col testo`
  (composto su carta, come la riga accesa), e dice un rapporto scritto in una forma che non legge.
  **Difetto della tavola corretto, a parole:** in chiaro/originale `--accento-14` diceva 14,2:1
  col testo e `--accento-tessera` 15,7:1; misurati col `--testo` dell'accento sono 13,3:1 e
  14,7:1 (ben sopra 4,5:1, a schermo non cambia niente). **Difetto della tavola corretto:** `--accento-50` (barra
  selezionata, e il bordo del mosaico in Progetti) stava sotto 3:1 su carta nel modo chiaro e in
  scuro/ambra (2,41-2,97:1; WCAG 2.2, 1.4.11 chiede 3:1 a un oggetto grafico). Nel foglio
  nuovo la trasparenza sale quanto basta: scuro/ambra .55 (3,3:1), chiaro ambra .55 (3,1:1),
  chiaro originale .65 (3,3:1), turchese .6 (3,3:1), corallo .65 (3,4:1), ghiaccio .6 (3,4:1);
  gli altri accenti scuri gia' a 3:1 restano .5. Commenti del foglio e impronta aggiornati;
  la stessa correzione nella copia della tavola (`handoff/desktop/pagine/astrolog.css`).

## Piano della notte per setup (passo 44.4.2.2, Marco 21/12)

- **Dove sta.** Tavola v139: carta «Tempi della notte» nella scheda Planner (Impostazioni 209-214).
  App: carta «Piano della notte» in testa alla scheda N.I.N.A. Perche': Marco 21/12, tutto cio'
  che entra nel piano del plugin in un posto solo.
- **Campi in piu'.** Tavola: tre gruppi di tempi, flip, «Flat a fine notte» con «Flat per
  filtro». App: in piu' il gruppo «Avvio e fine» (tendina dell'evento del Sole, vuoto «automatico
  (fine del civile · Sole −6°)», e ± minuti), «Sole per i flat al cielo» sotto i flat (vuoto
  «−10» in grigio, nota «automatico (−10) · …») col suggerimento per «Flat per filtro», e il gruppo «Temperatura della
  camera» (quattro stagioni). Perche': passi 44.4.4 e 44.4.5, accordo col plugin 14/12.
- **Flip.** Tavola: tre campi, senza nota. App: dopo la prima richiesta del plugin col profilo, i
  tre numeri in sola lettura («5 min», nota «dal profilo di N.I.N.A.», nessun campo); prima, tre
  campi con «li scrivi tu finché il plugin non li manda dal profilo di N.I.N.A.». Perche': Marco
  21/12, il flip lo esegue il profilo, si cambia la' (passo 44.4.2.3).
- **Campi vuoti col valore del profilo.** Tavola: «—», nessuna nota. App: per raffreddamento,
  riscaldamento, puntamento, autofocus, dither e le quattro stagioni il valore del profilo e' il
  segnaposto, con la nota «automatico (1,5) · dal profilo di N.I.N.A.» (puntamento e autofocus:
  «…, solo i frame»); con un numero scritto, «vuoto: automatico (1,5)». Senza il dato nel profilo
  resta «—». Perche': Marco 21/12, automatico e modificabile a mano; «solo i frame» perche' il
  conto non sa i movimenti di montatura e focheggiatore (passo 44.4.2.3).
- **Limiti.** Tavola: errore solo per un numero negativo. App: il limite della rotta, detto
  («da −20 a meno di 0»). Perche': i limiti escono dall'API.
- **Nota della carta vuota.** Tavola: «? Nessun tempo scritto per X.» in testo pieno. App: senza
  il «?», tenue, con la frase del contratto («nel piano valgono zero. Scrivi tempi larghi…»).
- **«Un autofocus ogni».** Tavola: unita' «ore, stima». App: «ore» accanto al campo, «stima» a
  destra come nota.
- **Flat mai scritto.** Tavola: ogni setup ha Si' o No. App: nessuno dei due scelto finche'
  l'utente non risponde (il backend tiene null distinto da No).
- **Unita' del gruppo «Durante i frame».** Tavola: «secondi, frame, ore». App: «secondi, minuti,
  ore». Perche': «Dither ogni» (frame) e' fuori dalla carta anche nella tavola.
- **Telefono, «Avvio» e «Fine».** Tavola: ogni riga etichetta e nota a sinistra, campo a destra
  (`al-imp__riga-41`). App: uguale, ma tendina e minuti vanno sotto l'etichetta. Perche': la
  tendina e i minuti non stanno a fianco in 390 (la tavola non ha queste righe).

## Telaio -- il desktop sul foglio v139 (passo 44.3.2.5 C2, tavola a 18cc36c8, 19/12)

Tavola: `handoff/desktop/pagine/componenti/telaio.js`, `menu.js`, `da-confermare.js`. Il telefono
resta v76 col foglio vecchio fino al passo 48 (solo cio' che si rompe).
- **"Modo automatico" senza sito.** Tavola: la voce sempre accesa, il clic non fa niente. App:
  senza sito predefinito la riga e' spenta (`al-riga-elenco--spenta`) e dice "Automatico ha
  bisogno di un sito di osservazione: tramonto e alba si calcolano da lì.", tagliata coi puntini
  dal foglio e intera nel title. Perche': stessa regola di `SceltaTema` (DECISIONI v82).
- **Il tondo del modo, salvataggio fallito.** Tavola: niente. App: il nome del tondo diventa
  "Passa al modo chiaro · Non salvato: AstroLog non risponde, riprova." e il modo resta. Perche':
  il modo si salva nelle impostazioni, e la testa non ha un avviso suo.
- **Le fasi della catena.** Tavola: cinque fasi, «Lettura dei file, Impronta, Cielo (plate
  solving), Oggetti, Notti» (Menu 37). App: le fasi che il lavoro fa davvero, coi loro nomi
  («Lettura dei file, Normalizzazione dei nomi, Identificazione degli oggetti, Raggruppamento in
  notti»). Perche': l'impronta non e' una fase dell'app, e il plate solving gira dietro, fuori
  dalla corsa (ADR 0030): una fase che non c'e' resterebbe «da fare» per sempre.
- **La catena delle fasi non e' un elenco per i lettori di schermo.** Tavola: `ol` con
  `aria-label`. App: `role="none"`, le parole si leggono come testo del riquadro. Perche': ARIA
  non ammette un elenco dentro un menu (axe, `aria-required-children`), come la barra.
- **I totali della ricevuta non sono un elenco per i lettori di schermo.** Tavola: `dl` coi suoi
  `dt` e `dd` (Menu 16). App: lo stesso `dl` con `role="none"`, letto come testo. Perche':
  stessa regola della catena (axe, `aria-required-children` sul menu).
- **Il percorso lungo di una cartella nella ricevuta.** Tavola: percorsi brevi, mai tagliati.
  App: una riga sola, tagliata coi puntini, intera nel title. Perche': un percorso senza spazi
  usciva dal pannello del menu e faceva scorrere la pagina di lato.
- **Il bottone che apre la ricevuta.** Tavola: `role="button"` con `aria-expanded` (Menu 15).
  App: `role="menuitem"` con `aria-expanded`. Perche': dentro un menu le frecce girano solo fra
  le voci del menu, e un bottone resterebbe fuori dal giro.
- **I saltati di una cartella.** Tavola: «8 saltati senza data» (Menu 50). App: «8 saltati».
  Perche': il motivo e' uno per file (calibrazione, gia' elaborato, programma non letto, ancora
  in scrittura, solo in rete); i motivi uno per uno li dice Impostazioni › Scansioni.
- **La barra della scansione non e' un `progressbar`.** Come la voce del passo 33 qui sotto.
- **Il nome del sito in Stanotte.** Tavola: in testa al pannello, a destra. App: come la tavola
  (prima non c'era).
- **Il conto di Da confermare a zero.** Tavola: sempre la pillola (`nDom`, 4 di prova). App:
  niente pillola a zero. Perche': una pillola «0» color «incerta» segnala cio' che non c'e'.
- **Il link "Vai al contenuto".** Tavola: non c'e'. App: resta sul desktop (WCAG 2.4.1), primo
  tasto del telaio verso `main#contenuto`; nascosto con `al-solo-voce`, col fuoco diventa
  `al-bottone al-bottone--pieno` (il foglio non ha una classe che si mostra col fuoco).
- **Le pagine non ancora portate** («Pagina non trovata» compresa). Restano sul foglio vecchio,
  carattere da 15 px e cifre proporzionali come prima; la testa nuova e' alta 48 px (prima 54).

## Telaio (passo 33, commit B, 10/11)

Fuori per ora (esiti della lista fissa):
- **Il tondo del modo e "Modo automatico".** Tavola: tondo chiaro/scuro nella testa (Telaio 33),
  "Modo automatico" nell'ingranaggio e "Passa al modo chiaro" in Altro del telefono (Menu 42, 45).
  App: niente. Perche': Marco 10/11, arrivano col passo Tema.
- **"dati simulati" in Stanotte.** Tavola: Telaio 26, 51. App: niente. Perche': i dati sono veri.
- **Il vetro accanto alla bolla.** Tavola: `vb.acc` (Telaio 60-63), spento (`CON=[]`). App: niente.
  Perche': Marco v50.
- **L'anteprima del telefono.** Tavola: telefono 390 x 844 in una finestra larga (Telaio 145).
  App: il telefono riempie la finestra. Perche': serve alla tavola, non a chi usa l'app.
- **Le strisce che scorrono non sfumano il bordo.** Tavola: `componenti/tema.js` 75-85 mette una
  sfumatura di 40 px sul bordo che continua a ogni elemento con `overflow-x: auto` (striscia delle
  notti a ogni larghezza dalla v79, e sul telefono). App: taglio netto. Perche': e' di tutte le
  strisce, non della v78 ne' della v79; va col passo che porta la prima striscia del telefono che ancora manca (piano, passo 33).
- **Gli stati dell'app (caricamento, errore).** Tavola: prop `app` del Telaio (Telaio 13, 38, 55).
  App: li disegna ogni pagina, come prima. Perche': la lista fissa li tiene nelle pagine.
- **Pieno (il Planner a tutto schermo).** Tavola: `pieno` (Telaio 104, Planner 969) anche coi modi
  Sistema solare ed Eventi. App: solo nell'Inquadratura. Perche': i due modi non ci sono ancora.

Scelte diverse dalla tavola:
- **La scelta del sito in Stanotte.** Tavola v67: i siti coi bottoni; v70: *Cambia ↗*. App: *Cambia ↗*
  verso Impostazioni › Sito. Perche': v70 vince. Il ricordo aperto/chiuso di Stanotte esce con lei.
- **La riga della scansione in corso senza la lettura dei file.** Tavola: sempre «file letti X su Y».
  App: in una fase dopo la lettura «{fatti} su {su}» della fase. Perche': i file letti esistono
  solo nella lettura.
- **Il perche' della scansione bloccata.** Tavola: sempre «Lettura di una cartella non completata».
  App: quella frase solo se la lettura e' caduta (`scan.state` error), altrimenti «Scansione
  interrotta da un errore.». Perche': il worker va in errore anche in solve, identify, db.
- **La barra della scansione non e' un `progressbar`.** Tavola: `role=progressbar` (Menu 13). App:
  disegno nascosto ai lettori; i numeri li dice la riga sotto. Perche': ARIA non ammette un
  progressbar dentro un menu (axe, `aria-required-children`).
- **Le schede nascoste della bolla.** Tavola: chiusa, le altre schede restano nel giro del
  tabulatore. App: `aria-hidden` e fuori dal giro; la scheda Altro dice `aria-haspopup` e
  `aria-expanded`, e porta il segno della scansione (la tavola lo calcola, `navTel`, e non lo
  disegna). Perche': un bottone invisibile non si raggiunge.
- **Il logo del telefono.** Tavola: `span aria-label` (Telaio 44). App: `role="img"`. Perche': axe
  rifiuta `aria-label` su un elemento senza ruolo.
- **Il titolo della pagina sul desktop.** Tavola: nessuno. App: un titolo nascosto in testa al
  corpo, e il link «Vai al contenuto». Perche': chi usa un lettore di schermo sa dove si trova.
- **Il verdetto di Stanotte senza «buona».** Tavola: solo «✓ notte buona». App: «! notte incerta»,
  «✕ notte non adatta», coi segni delle pillole; senza previsione «Previsione non disponibile.
  Dettagli nella pagina Meteo.». Perche': la tavola mostra un caso solo.
- **La pastiglia Stanotte larga al massimo 340 px, padding compreso.** Tavola v78: 340 piu' i 28 px
  di padding (368, `box-sizing: content-box`). App: 340 (`* { box-sizing: border-box }` del foglio
  dell'app). Perche': il brief v78 dice «al massimo 340»; 28 px di nome in meno.
- **Il menu Altro del telefono, l'ordine.** Tavola: Planner prima di Piano della notte (Menu 44), al
  contrario del desktop (46). App: come la tavola, ognuno il suo (`ALTRO_TELEFONO`).

## Cerca (passo 33, telaio commit D, 10/11; foglio nuovo 44.3.2.5, 19/12)

Tavola `componenti/Cerca` v139 (congelata a 18cc36c8): finestra al centro col velo sul desktop,
pagina intera sul telefono. Fuori:
- **Voci delle Impostazioni che Cerca non trova.** Tavola: Tetto e sicurezza (Cerca 87). App:
  niente. Perche': quell'impostazione non esiste ancora (44.5.2). «Tempi della notte» si trova e
  apre Impostazioni › N.I.N.A. (44.4.2.2).
- **«dati simulati» nel piede.** Tavola: Cerca 34-35. App: niente. Perche': i dati sono veri.

Scelte diverse dalla tavola:
- **Gli esempi di progetto, attrezzatura e sito nell'aiuto.** Tavola: «IC 1396, Luna», «zwo,
  FRA400», «Casa». App: il primo progetto della pagina Progetti, il pezzo con piu' ore e il sito
  predefinito di chi cerca, dalla rotta; senza, solo la parola. Perche': principio 1, sono i
  progetti, l'attrezzatura e il sito di Marco.
- **«Planner ↗» accanto all'oggetto e' solo per il mouse.** Tavola: un link come gli altri. App:
  `aria-hidden` e fuori dal Tab, il nome nel `title`; solo per gli oggetti del catalogo (il
  Planner si apre sulla sigla). Perche': axe rifiuta un link dentro un `listbox`
  (`aria-required-children`); la tastiera arriva al Planner dalla finestra dell'oggetto.
- **Un progetto dice il gruppo e le ore sull'obiettivo, accanto l'oggetto.** Tavola: «in corso ·
  14 h 20 di 20 h» per uno, il gruppo solo per gli altri (dati simulati). App: le ore solo con
  l'obiettivo; accanto il nome dell'oggetto, o il nome comune se il progetto non ha un nome suo.
- **Le voci delle Impostazioni portano alle sezioni dell'app.** Tavola: «Chiave Meteoblue» in
  Meteo, «Scansione» in Cartelle e scansione. App: Servizi (le chiavi stanno solo li', v68) e
  Scansioni; in piu' Servizi e Backup, che la tavola non elenca. «Percorso di ASTAP» si trova
  anche con D50 (Marco 6/11), non solo D80.
- **Un sito apre la sua sezione.** Tavola: un sito non apre niente (`href: null`, Cerca 116). App:
  Impostazioni › Siti su quel sito, come prima. Perche': la voce c'e', meglio che porti dove si legge.
- **Il telefono copre lo schermo con `position: fixed`.** Tavola: `absolute` e lo scorrimento in
  cima. App: fissa, la lista scorre dentro. Perche': stesso aspetto, senza spostare la pagina sotto.
- **La finestra chiusa col velo, Esc o Annulla riporta il fuoco al bottone Cerca; Tab gira dentro
  la finestra.** Tavola: non lo dice. Perche': finestra modale (`aria-modal`).
- **L'esempio delle notti senza anno.** Tavola: «25/9, settembre 2026». App: «25/9, settembre».
  Perche': Marco 10/11, un anno fisso invecchia; la ricerca capisce il mese senza anno.
- **Quale riga in testa quando ne valgono due.** Tavola: archivio vuoto, scansione, «Cerco…»,
  errore (un solo stato nei Tweaks). App: errore, «Cerco…», archivio vuoto, scansione. Perche'
  l'errore e l'attesa riguardano cio' che hai appena scritto; a scansione in corso, mentre scrivi,
  si legge «Cerco…».
- **Pezzi e siti col testo in qualunque punto del nome.** Tavola: il nome o una sua parola
  comincia col testo (`prende`, Cerca 94). App: come prima di questo commit, il frammento ovunque
  nel nome (con «m» anche «ASI2600MM Pro»); pagine e voci delle Impostazioni invece come la
  tavola. Perche': la regola dei pezzi e' quella dell'Archivio; cambiarla e' un altro passo.
- **Le righe sono `a role=option` fuori dal Tab.** Tavola: `a href="#"` (`RigaElenco`). App: la
  stessa riga con `tabindex=-1`, e i due contenitori attorno con `role=none`. Perche': un'opzione
  di un `combobox` non entra nel giro del tabulatore, il fuoco resta nel campo; axe vuole solo
  opzioni dentro il gruppo.
- **Sul telefono Annulla, non la pillola Esc.** Tavola v139: niente sul telefono (il telefono si
  rifa' al passo 48). App: il link Annulla di v76, come prima.

## Impostazioni -- il guscio e Generale (passo 33, Impostazioni commit B, 15/11)

Tavola v82 `Impostazioni.dc.html` (desktop 14-41, telefono 216-243, logica 441-473). Fuori:
- **Le linguette Meteo, Planner, Automazione, Diagnostica.** Tavola: `SEZ` (455). App: Generale,
  Siti, Cartelle e scansione, Meteo, ASTAP, Luna, Planner (44 C3c), Selezione dei frame (40.1 C4c), Servizi,
  Scansioni, Backup. Perche': Meteo arriva al commit D; le altre tre fuori dalla lista fissa del
  14/11.
- **Tema, «Automatico».** Tavola: scelta attiva (`SceltaTema`). App: spento (`aria-disabled`).
  Perche': Marco 15/11, arriva col passo Tema (serve l'ora del sole del sito).
- **Cartelle, ASTAP, Luna, Servizi, Scansioni, Backup col contenuto di prima.** Tavola: le
  sezioni ridisegnate. App: il contenuto vecchio a riga intera, col foglio vecchio, dentro il
  guscio nuovo. Perche': si portano ai commit D-E del passo 33 (Siti portata al commit C).
- **Modo chiaro con le parti vecchie.** Tavola: tutto chiaro. App: cornice e pagine portate
  chiare; Meteo, «in arrivo», la 404 e le sezioni vecchie qui sopra in un riquadro scuro col
  foglio vecchio (`.as-pagina`, `.app-vecchio`). Perche': Marco 15/11, finche' non sono portate.
- **Caricamento ed errore della pagina.** Tavola: li mostra il Telaio (`appSt`, 441-443). App: li
  mostra l'App (`AvvioInAttesa`, `AvvioNonRisponde` del Primo avvio) prima di montare le pagine. Perche': le impostazioni (lingua, tema)
  arrivano prima di ogni pagina.

## Impostazioni -- Siti (passo 33, Impostazioni commit C, 15/11)

Tavola v82 `Impostazioni.dc.html` (desktop 20 e 43-105, telefono 245-305, logica 475-545). Fuori:
- **«dalle coordinate nei frame»** (Passo Coe in `SITI0`). App: «dalla ricerca per nome» o
  «scritte a mano». Perche': nessun sito nasce dalle coordinate dei frame (`sito.md`).
- **Codice MPC**: una riga in piu' in fondo alla carta del sito, si scrive li'. Perche': le tavole della Ricerca mostrano il
  codice accanto alla stazione e dicono «Codici e chiavi in Impostazioni» (44.6.1.2).

Scelte diverse:
- **Una via si apre senza scrivere.** Tavola: toccare una via cambia subito «Ora» (anche a
  «nessuno»). App: «Ora» e' il cielo salvato; scrive il gesto che dice un cielo -- una classe, lo
  SQM all'uscita dal campo o con Invio, *Dalla mappa* con la chiave, *Dalle misure* quando bastano.
  Perche': aprire una via per guardarla cancellerebbe il cielo del sito. *Dalle misure* con
  misure scarse, su un sito che un cielo ce l'ha, non dice «il sito resta senza cielo».
- **Coordinate** «45,5455 N - 11,5354 E». Tavola: «45,85 N · 11,57 E». Perche': `coordinate()`
  scrive quattro decimali in tutta l'app (una decina di metri, `i18n/index.ts`).
- **Testi nuovi** (la tavola non ha il caso): altitudine «non disponibile · il modello del terreno non ha
  risposto»; «La mappa del servizio del cielo non ha risposto: il cielo resta com'era.»; la ricerca
  per nome che non si e' potuta fare, con l'avviso di prima («site.searchFailed»).
- **I 12 mesi** portano l'anno in ogni nome («gennaio 2026: nessuna notte»; tavola solo il primo e
  l'ultimo) e non ci sono finche' nessun frame conta (tavola: 12 tacche vuote): l'app non sa quali
  12 mesi siano.
- **Nessuna notte misurata per il bias** (passo 42.2, Marco 5/12). Tavola: tre frasi di *Le misure
  dei frame* (`mesiT`, 515). App: anche «Nessuna notte misurata: serve il bias della camera · Bias
  (ADU) in Attrezzatura.» quando i frame conterebbero col bias. Perche': la tavola non ha il caso.
- **Nuovo sito**: l'altitudine non e' obbligatoria (tavola: *Salva sito* spento senza); senza rete
  il sito si salva e l'altitudine resta «non disponibile». I risultati della ricerca col nome che il
  servizio da' (tavola: il nome lungo e un nome corto precompilato). Senza nessun sito la sezione
  apre *Nuovo sito* senza *Annulla* (la tavola non disegna il caso).
- **Le pillole** (siti, vie, classi, risultati) sono `a role="button"` con `aria-pressed`. Tavola:
  `a` con `aria-pressed`, che axe rifiuta su un link.
- **Gli errori sotto i campi e l'esito «✓»** si annunciano con `aria-live`, la conferma di Elimina e'
  un `alertdialog`. Tavola: `role="alert"` e `role="status"`. Perche': un avviso col suo ruolo passa
  da `Avviso` (`tools/controlli_veste.py`); qui il segno sta gia' nel testo.
- **Caricamento ed errore dei siti** nella sezione: `Scheletro` e `Avviso` con *Riprova* (la tavola
  li lascia al Telaio).

A Design: sul telefono le vie e le classi sono alte 36 px come nella tavola (`.al-imp__riga-18`),
sotto i 44 px (`per-design.md`).

## Impostazioni -- Cartelle e scansione, Meteo, ASTAP, Luna (passo 33, Impostazioni commit D, 15/11)

Tavola v82 `Impostazioni.dc.html` (desktop 108-189, telefono 307-398, logica 544-608). Fuori:
- **«Su questo computer / Sul NAS»** (`car.dove`). App: niente scelta; l'elenco da sfogliare c'e'
  quando l'app gira sul NAS (`data_root`). Perche': dove sono i file lo sa l'app, non si sceglie.
- **«il disco «Esterno» non risponde»** nella cartella non raggiungibile. App: «non raggiungibile ·
  1412 frame restano in archivio». Perche': il backend non conosce il nome del disco.
- **«Meteo apre su» si salva** (passo 46.11, 30/12/2026): Deep sky o Sole. Tavola: Sole spento, «non ancora attivo».

Scelte diverse:
- **Il numero della cartella**: «3180 frame in archivio». Tavola: «1240 file FITS». Perche': l'elenco
  sa i frame entrati; i file FITS li conta solo *Verifica*, senza registrare.
- **Conteggio parziale**: «Conteggio interrotto a N: potrebbero essercene altri.» Tavola:
  «interrotto a 5000». Perche': il conteggio si ferma dopo 10 s, non a un numero di file.
- **Verifica percorso di ASTAP scrive il percorso** (tavola: verifica e basta). Perche': il backend
  sa se il programma c'e' solo del percorso salvato; uno sbagliato resta scritto e l'esito lo dice.
- **L'esito di ASTAP** e' un avviso a blocco col percorso e da dove l'app l'ha preso («· PATH di
  sistema»); appare anche aprendo la sezione. Tavola: avviso di riga solo dopo *Verifica*. Perche':
  «trovato» senza da dove non si puo' smentire (`sito.md`).
- **ASTROLOG_ASTAP sbagliata** (tavola: non c'e'): senza percorso scritto, l'esito dice «ASTROLOG_ASTAP
  punta a un file che non esiste: ...» invece di «ASTAP non trovato.», e *Cercalo tu* la salta.
  Perche': la variabile ferma l'analisi e la pagina diceva un motivo falso (#86, Marco 16/11).
- **Cataloghi**: tutti quelli trovati vicino ad ASTAP, con la riga solo per D05, D50, D80 (tavola:
  solo quei tre). Chi non ha ASTAP non vede la riga dei cataloghi.
- **Scansione**: mai fatta dice «Nessuna scansione ancora · Scansiona legge le cartelle qui accanto.»
  (Marco 15/11); interrotta e bloccata coi testi del menu dell'ingranaggio (la tavola non le ha).
- **Luna**: le percentuali si salvano lasciando il campo o con Invio (tavola: a ogni tasto). Le
  altezze -5, 0, 5, 10 arrivano dall'API (`choices`).
- **Ruoli**: la domanda di *Togli* e' un `alertdialog`, gli errori sotto i campi `aria-live`
  (tavola: `role="alert"`), come in Siti. La classe `al-imp__cart` della tavola non c'e' nel foglio:
  la riga resta un `div` senza classe.
- **Caricamento ed errore** di cartelle e ASTAP: `Scheletro` e `Avviso` con *Riprova*.
- **Scansione mai fatta, telefono**: «...le cartelle qui sopra.» (desktop «qui accanto», Marco
  15/11). Perche': sul telefono la carta Cartelle sta sopra.
- **Ultima scansione** dice «oggi» e «ieri» solo con un sito di casa (il giorno e' quello del suo
  fuso); senza, la data.
- **Aggiungi su una cartella gia' nell'elenco**: «Cartella già registrata · {percorso} è già fra le
  cartelle qui sopra: i suoi file si leggono già.» La tavola ha il titolo per la cartella spostata.
- **Cartelle che si sovrappongono** (passo 38, 25/11, la tavola non le disegna): una dentro una
  gia' in elenco, «Già dentro una cartella in elenco · {percorso} sta dentro {dentro}: ...», senza
  tasto; una che ne contiene, «Contiene una cartella / cartelle già in elenco» con le cartelle e i
  loro frame in una frase e **Sostituisci** al posto di *Aggiungi cartella*. La schermata scelta da
  Marco ha anche *Annulla* e una cartella per riga: l'`Avviso` ha un'azione sola (`per-design.md`).
- **Verifica percorso di ASTAP**, subito dopo: «ASTAP trovato · Gli oggetti ripresi verranno
  identificati.» (tavola); riaprendo la sezione, il percorso e da dove viene.
- **Gli avvisi vanno a capo nelle parole lunghe** (un percorso senza spazi): `overflow-wrap:
  anywhere` inline in `Avviso`, e nella riga «Il nuovo percorso di ...». A Design per il foglio.

## Impostazioni -- Servizi, Scansioni, Backup (passo 33, Impostazioni commit E, 16/11)

Tavola v82 `componenti/SezioneServizi.dc.html` (Servizi 14-23, Scansioni 25-38, Backup 49-60,
logica 76-112). Fuori:
- **«Ultimo tentativo»** dei servizi e il suo avviso «per ora le righe sono simulate». Perche':
  lista fissa del 14/11, la tavola stessa la dice simulata.
- **AAVSO e TNS**. Perche': nessuna pagina legge quelle chiavi (Piano della notte › Ricerca non
  c'e'); entrano con la loro pagina.
- **Diagnostica**. Perche': simulata nella tavola (lista fissa del 14/11).
- **«Ho trovato le tue risposte del ...: le rimetto?» dentro Backup**. App: la proposta prende lo
  schermo prima di ogni pagina (`App.tsx`, `RipristinoProposto`), quindi in Backup non si vede mai.
  Perche': la tavola stessa la segna «Al primo avvio»; si porta col Primo avvio.
- **«da 1 min 20 s» e «ferma da 2 min»** sotto il titolo di una scansione in corso o bloccata.
  App: niente durata finche' la scansione non e' chiusa. Perche': la durata e' del backend, che la
  scrive a scansione chiusa; una che corre la dice «adesso» e la barra.
- **«Dettagli» della bloccata**: porta a Scansioni, dove si e' gia'.

Scelte diverse:
- **Le chiavi non escono dal computer «e non vanno nel file esportato»**. Tavola: «non vanno nel
  backup»; la nota di Backup «non porta le chiavi dei servizi né il percorso di ASTAP». App: il
  file accanto al database le porta (ADR 0017), Esporta no. Perche': Marco 16/11 (le chiavi
  tornano da sole dopo un database rovinato). A Design.
- **«la Ricerca»** tolta dall'intro di Servizi: senza AAVSO e TNS nessuna Ricerca legge le chiavi.
- **Verifica**: l'esito sotto la riga («✓ Chiave valida, salvata.», «✕ Chiave rifiutata: ...»,
  «! {servizio} non risponde ...», «! Risposta non valida ...»; per il cielo anche «! Il
  servizio del cielo ha finito le richieste di oggi ...», #104, Marco 22/11), al posto della
  riga Ultimo tentativo. «Cambia» apre il campo con *Annulla* (tavola: nessun campo dopo Cambia).
- **«4 doppioni dello stesso file»** diventa «4 duplicati»: `duplicato` e' la parola del
  glossario, «doppione» e' vietata.
- **Rimasti fuori**: i motivi dell'app (gia' in archivio, duplicati, calibrazione, immagini
  integrate, ancora in scrittura, solo online) e le cartelle lasciate fuori col percorso. «senza
  data nell'intestazione» non c'e': un frame senza data entra, e si risponde in Da confermare.
- **Non leggibili**: i motivi dell'app (file non apribile, non è un FITS o l'intestazione è
  rovinata, nome non valido, errore interno); i primi cinque, poi «Mostra tutti i N». Un elenco non
  piu' conservato lo dice, senza «Mostra tutti».
- **In corso**: «{letti} file letti su {totale}» della cartella che sta leggendo (tavola: di tutto
  il gesto, che l'app non conta prima di leggere).
- **Bloccata**: anche una scansione rimasta aperta da un AstroLog chiuso a meta' («AstroLog si è
  chiuso durante la lettura di ...»). *Riprova* solo sulla piu' recente, ed e' il gesto del menu
  dell'ingranaggio. Una cartella che non risponde quando parte Scansiona e' nella carta, bloccata
  col suo motivo; se non risponde nessuna non parte niente e non resta carta: lo dice subito
  Scansiona («Nessuna cartella raggiungibile»), come una corsa a vuoto non lascia ricevuta.
- **Il file illeggibile**: tavola «Scritto l'ultima volta» con la data; app senza quella riga (la
  data sta nel file che non si legge; l'Avviso sopra dice cosa succede). Esporta resta acceso:
  legge il database, non il file.
- **Mostra le scansioni precedenti** dopo 20 carte (la tavola ne disegna tre).
- **Le regioni** delle scansioni si chiamano col titolo e l'esito, la barra col suo esito: axe
  vuole nomi unici e una barra col nome.
- **Il file illeggibile** si nomina col percorso intero (tavola: «astrolog-risposte.json»); il file
  dell'app si chiama `risposte.json`.
- **Ripristino non riuscito** vale per Importa (Riprova rimanda lo stesso file).
- **Caricamento ed errore** di ogni sezione: `Scheletro` e `Avviso` con *Riprova*.
- **Verifica** spento col campo vuoto (tavola: acceso). Perche': una chiave vuota per la rotta
  vuol dire «togli», e per togliere c'e' *Togli*.
- **La fine della chiave** «...a3f9» con tre punti (tavola «…a3f9»): e' `config.hint`, la stessa
  in tutta l'app (anche in `GET /settings`).

## Impostazioni -- sul foglio nuovo (44.3.2.5, tavola v139 a 18cc36c8, 20/12)

Guscio, linguette e ogni sezione sul foglio della consegna (`Tema foglio="nuovo"`): carte,
righe con separatore, pillole a scelta (`PillolaScelta`), `Pillola` dei cataloghi, bottoni e
campi standard; N.I.N.A., Servizi, Scansioni e Backup come `SezioneServizi`. Restano diversi:
- **Sezioni che la tavola disegna e l'app non ha.** Diagnostica: simulata nella tavola (voce di
  Servizi, 14/11). Tempi della notte:
  nella scheda N.I.N.A., non nel Planner (44.4.2.2, voce sopra).
  **Codice MPC** del sito (tavola: campo «K99» fra Notti e Predefinito, «Per ritrovare le misure
  nelle MPEC.»): non e' nello schema; arriva con le importazioni MPC dell'Archivio › Ricerca,
  passo 44.6.1.
- **«Tempo minimo di ripresa» nel Planner** (tavola: 60 min accanto a «Durata minima sopra
  l'altezza»). App: un numero solo, `planner_min_min`, che il Planner usa per le notti buone e il
  Piano della notte come blocco minimo (`night_compose.py`, `_Run`); un `min_block_s` a parte
  (`notte-col-plugin.md` riga 58) non e' nello schema ne' nella carta «Piano della notte»
  (44.4.2.2, che porta solo i campi di `rig_night`): resta il numero del Planner.
- **Margine per gli scarti** nel Planner come la tavola (`planner_margin_pct`, 25 %, Target
  Scheduler), fra le soglie; «Rimetti i valori di partenza» rimette anche lui.
- **Orbite di comete e asteroidi** (Servizi, API del 41.4): interruttore `orbits_auto`, riga
  Stato/Ultimo con pillola, prossimo scaricamento, *Scarica ora*, fonte. Diversi: niente «in
  scaricamento» con la barra dei MB (l'API non dice un giro in corso); «mai scaricate» senza «Partono
  da sole stanotte alle 03:10» (acceso, il giro parte subito, non alle 03:10); il non riuscito dice
  quando e da quando restano le vecchie, non il motivo (l'API da' solo lo stato); la fonte e' quella
  dell'API, «Minor Planet Center», senza «(MPC)». L'interruttore e' `PillolaScelta` come nella
  `PillolaScelta` della tavola (binario, poi la parola in grassetto); `SezioneServizi` lo scrive a
  mano con la parola prima, piccola e tenue. Mentre `GET /orbits` carica la carta non c'e'.
- **Esito della chiave in Servizi.** Tavola: riga «Verifica» con pillola e quando. App: la frase
  sotto la carta, col suo segno. Perche': il quando della verifica non e' salvato.
- **Camere in N.I.N.A.** Tavola: solo «Camere», nessuna nota. App: sotto il titolo «Binning di
  partenza nel Planner; vuoto, quello del profilo di N.I.N.A.» (senza gain e offset la tendina non
  diceva cosa sceglie); sotto le righe resta «Una camera a
  colori ha una riga sola…». Perche': dice perche' una camera ha una banda e l'altra due.
- **Testi come la tavola v139 sul desktop**: niente riga sotto «Impostazioni» (`tabSub` vuoto),
  niente note sotto Nome utente, Lingua, Tema, Aggiungi una cartella (sul computer) e Scansione,
  niente riga di Luna sul cielo buio, niente intro di Servizi e Backup; «Sole: non ancora
  attivo», «Open-Meteo · Meteoblue per il seeing», «plate solving», «Percorso fino ad
  astap_cli.», «D50; D80 per campi stretti.», «hnsky.org ↗», «Come funzionano» a una riga per
  segno, N.I.N.A. «Conto dei blocchi» con «Come «Dither after exposures» in N.I.N.A.» (DECISIONI
  v100). Resta la riga sotto *Da dove viene* di ASTAP solo sul NAS («Qui non si cambia: lo decide
  la variabile ASTROLOG_ASTAP»), perche' la tavola non ha il caso (#95, Marco 19/11).
- **Telefono.** La tavola v139 e' solo desktop: l'indice e' una `Carta` con `RigaElenco`, il
  ritorno un bottone a testo allineato a sinistra (`al-bottone--a-sinistra` del foglio: nella
  colonna il bottone si stende e centrava la freccia), il resto le stesse carte coi testi di v82 (le note e le intro qui
  sopra restano sul telefono); si ridisegna col passo 48. In `vecchio/telefono.css`, fino al 48: una riga dei
  criteri di Selezione in una colonna, e il percorso di una cartella che va a capo dove capita.
- **Scheletro a tutta riga.** La regola in `app.css` e' tolta: lo scheletro sta in
  `al-imp__tutta`, che il foglio stende su tutte le colonne.

## Primo avvio -- Sito, Cartelle, Seeing e ASTAP (passo 33, Primo avvio commit C, 16/11; foglio nuovo 44.3.2.5, 19/12)

Tavola v82 `Primo avvio.dc.html` (`V.sito`, `V.pc`, `V.nas`, `V.seeing`, `V.astapNo`, `V.astapCat`).
Il riquadro scuro del foglio vecchio non c'e' piu'. Diverso dalla tavola:
- **Bortle da tastiera**: una fermata sola del tabulatore e le frecce che spostano la scelta senza
  uscire dalla scala. La tavola ha nove fermate e nessuna freccia. Perche': un gruppo di radio si
  attraversa cosi' (ARIA), ed era gia' la regola della scala di prima.
- **Numeri con la virgola**: segnaposto ed esempio dell'errore «46,4843 N», coordinate dei posti
  trovati scritte dall'app (`coordinate()`). Tavola «46.4843 N». Perche': virgola decimale, Marco 6/11.
- **Posto scelto dalla ricerca**: il nome del sito e' il nome intero che il servizio da'
  («Cima Ekar, Asiago, Vicenza, Veneto, 36012, Italia»), le coordinate con tutti i decimali e senza
  lettera. Tavola «Cima Ekar», «45.8486 N». Perche': l'API da' un nome solo, e tagliarlo nella
  pagina sarebbe un calcolo; il nome si corregge nel campo.
- **Trattino corto** in «1 - cielo buio», «Bortle 3 - …» e fra le coordinate dei posti trovati;
  tavola «–» e «·». Perche': testi gia' di tutta l'app (Impostazioni), cambiano insieme o niente.
- **Conteggio parziale**: «Conteggio interrotto a N: potrebbero essercene altri.», tavola «i file
  sono di più»; in Cartelle aggiunte «almeno N file FITS», tavola «oltre N». Perche': il conteggio
  si ferma anche quando una sottocartella non risponde, e allora non si sa se ce ne sono altri.
- **Cartelle aggiunte senza numero** quando l'app non l'ha contato in questa pagina (dopo un
  ricaricamento): il database conta i file solo dopo la scansione, e «0 file FITS» sarebbe falso.
- **Stesso percorso gia' registrato**: «Cartella già registrata» con «{percorso} è già fra le
  cartelle…», come nelle Impostazioni. La tavola usa quel titolo per la cartella spostata
  («Corrisponde a…», «Usa questo percorso»), che l'app ha uguale.
- **Cartelle che si sovrappongono** (passo 38, 25/11; foglio nuovo 19/12): il riquadro
  `al-avvio__sovra` della tavola v139, una cartella per riga coi suoi frame, **Sostituisci** e
  **Annulla** (chiude senza scrivere e svuota il campo, come la tavola). La cartella dentro una
  gia' in elenco come la tavola, senza tasti, col testo «{percorso} è dentro una cartella già
  letta.». In piu' della tavola: una cartella non ancora letta senza numero di frame (0 sarebbe
  falso).
- **Segno del riquadro delle cartelle sovrapposte**: `Pillola forma="segno"` col `fondo="carta"`,
  perche' col fondo di serie la Pillola mette `al-segno--neutra` (come la tavola, 20/12: prima
  `al-segno--carta-2`, un tondo invisibile su `al-interno`) e il tondo perderebbe il fondo
  dell'avviso.
- **Elenco del NAS che cade sotto la cartella dei dati**: l'avviso porta «Cartella dei dati» per
  tornare su; la tavola disegna solo l'elenco che non arriva affatto, senza gesto.
- **Seleziona la cartella spento** mentre arriva l'elenco della cartella appena aperta: si
  registrerebbe quella di prima.
- **Verifica o aggiunta non riuscite** (rete, app ferma): avviso «Verifica non riuscita» o
  «Cartella non aggiunta». La tavola non le disegna.
- **Chiave Meteoblue che non parte** (app ferma): riga «Invio della chiave non riuscito».
- **Link di Meteoblue**: la pagina italiana in ogni lingua, lo stesso delle Impostazioni (un
  indirizzo, una casa).
- **Percorso di ASTAP**: segnaposto del sistema (Windows «C:\Program Files\astap\astap_cli.exe»,
  tavola «/opt/astap/astap_cli»); si salva anche lasciando il campo, non solo con Verifica
  percorso. Perche': un percorso battuto a mano e perso perche' non si e' premuto il tasto.
- **Scrittura del percorso non riuscita**: avviso «Salvataggio non riuscito».
- **Escono** (non sono nella tavola): «Il percorso viene verificato subito.», «Serve anche il
  catalogo stellare…», Riprova dentro la ricerca caduta e nell'elenco del NAS, le briciole del
  percorso del NAS, il catalogo da SourceForge (ora hnsky.org come la tavola), «circa 870 MB» del D50.

## Primo avvio -- il guscio, Nome, Tema, chiusura e backup (passo 33, Primo avvio commit B, 16/11; foglio nuovo 44.3.2.5, 19/12)

Tavola v82 `Primo avvio.dc.html` (markup 14-103, logica 106-318). Diverso dalla tavola:
- **«Caricamento…» e «AstroLog non risponde, riprova.»** si vedono all'apertura dell'app
  anche a chi il primo avvio l'ha gia' fatto. Perche': finche' le impostazioni non si leggono
  l'app non sa se mostrare il primo avvio o le pagine (`App.tsx`); dal 11/12 dice «Caricamento…» come ogni attesa (Issue #141),
  anche contro il testo della tavola v139 per questa attesa: la scelta di Marco dell'11/12 e' piu'
  recente del testo della tavola.
- **Backup trovato**: se Ripristina o Inizia da zero non riescono, un avviso di blocco col perche'
  sotto i bottoni. La tavola non lo disegna; tacerlo lascerebbe credere fatto un ripristino che
  non c'e'. Senza la data dell'ultimo backup la riga sotto il titolo non c'e'.
- **«fatto» e «saltato» dei passi** li decide cio' che l'API ha quando si va avanti (nome salvato,
  sito salvato, cartelle registrate, chiave salvata, ASTAP pronto), non cio' che la pagina
  simula; Tema e' sempre «fatto», come nella tavola.
- **Salta** timbra il primo avvio ed entra nell'app (la tavola apre la Dashboard): stesso esito.
- **Sito dopo un ricaricamento a meta'**: nella lista di lato resta «saltato» finche' non si
  arriva alla chiusura, che lo rilegge dal database e lo segna «fatto». Perche': prima di Fine
  l'app sa solo del sito salvato in questa pagina.
- **«Ultimo backup: 16 nov 2026, 17:37.»** col mese corto; la tavola «12 ottobre 2026, 22:14».
  Perche': la data viene da `giorno()`, lo stesso formato di tutta l'app.

## Notti -- la pagina fra 700 e 1000 px e il sito lungo (v78, 10/11)


## Notti -- Tutto della notte (passo 33, commit B, 8/11)

- **Tilt, soglie del giudizio.** Tavola: incerto fino a 20% compreso (`soglie.js` 106). App:
  incerto da 10 a sotto 20, non adatto da 20. Perche': manuale di ASTAP, "equal or more than 20%
  ... tilt problem" (`pipeline/inspection.py`).
- **Il tilt giudicato sulla mediana.** Tavola: la soglia del frame sulla mediana calcolata dalla
  pagina. App: lo stesso giudizio, scritto dal backend (`night_measures.verdict`). A schermo uguale.
- **Eccentricita', l'asse.** Tavola: «in AR» o «in Dec» solo da 0,40 in su (MisureFrame 242,
  355). App: l'asse quando il frame ne ha uno (stelle non tonde e risolte). Perche': ADR 0039 ha
  tolto le soglie fisse dell'eccentricita'.
- **Luminosita' del cielo senza valore.** Tavola: «nessun frame L o a colori in questa notte» o
  «serve il bias della camera» (235). App: le stesse frasi (Issue #75, 14/11); nella finestra
  dell'oggetto «nessun frame L o a colori», senza «in questa notte»; «non c'e' per questi frame»
  quando i frame misurati dicono motivi diversi o qualcuno e' ancora da misurare.
- **SQM col Bortle.** Tavola: «come / piu' chiaro del Bortle del sito» (242, 262, 358). App: lo
  stesso, classi di ASTAP (Issue #71, 14/11); nella finestra dell'oggetto niente giudizio ne'
  «senza Bortle del sito», perche' le sue notti possono avere siti diversi.
- **Nomi delle misure.** Tavola: in italiano («Fondo cielo», «Massa d'aria», «Gradiente del
  fondo», «Peso del segnale · PSF Signal Weight»). App: il nome tecnico inglese dei programmi,
  uguale in ogni lingua («Background», «Airmass», «Gradient», «PSF Signal Weight»). Perche':
  Marco 9/11, nessun riferimento italiano (la documentazione italiana di Siril le lascia in <!-- software-ok -->
  inglese); contratto `misure.md`.
- **Altre misure.** Tavola: tutte le colonne (passo 32.1, Marco 6/11). App: anche stelle usate,
  scie, tetto, angoli della forma, PSF SNR, altezza, calibrazione dello SQM. Restano fuori il bias
  (della camera, non del frame), la scala di luminosita' (serve la trasparenza di serie, passo
  40) e zenit, angoli, centro, tilt e curvatura dalla FWHM, curvatura in ″ (gia' in Frame per frame,
  Il frame e Tilt e curvatura).
- **Trasparenza, Nuvole.** Tavola: fra le Altre misure. App: assenti. Perche': nella tavola le
  stima la serie dei frame (`serie: 1`, 208), come la trasparenza del passo 40; entrano insieme li'
  (Marco 14/11, Issue #74). Il CLOUDCVR del file e' un'altra misura: N.I.N.A. lo scrive solo con un
  sensore di nuvole collegato.
- **Lato del pilastro.** Tavola: «a ovest N di M frame, prima del meridiano» (248), tessera che
  entra nei grafici. App: «a ovest N di M frame»; la tessera non si sceglie per i grafici ne' per A
  confronto. Perche': e' il `PIERSIDE` dell'header, un fatto e non una misura; ovest non vuol dire
  prima del meridiano per ogni montatura (ASCOM `SideOfPier`).
- **SNR dei pixel.** Tavola: fra le Altre misure, accanto alla tessera SNR. App: e' la tessera SNR
  (`snr`, ImageAnalysis eq. 16), non ripetuta fra le Altre misure. Perche': l'SNR della tessera
  della tavola non ha una misura sua (Issue #73).
- **Setup, titolo.** Tavola: «Setup» o «Due setup». App: anche «Tre setup»... «Nove setup», poi
  «10 setup». Perche': la tavola non dice il caso; in lettere fino a nove, Marco 9/11.
- **Setup, «simulato».** Tavola: «simulato» accanto al titolo. App: assente; niente e' simulato.
- **↗ Progetti accanto all'oggetto (44.3.2.5, 19/12).** Tavola: un ↗ verso
  `Progetti.dc.html?oggetto=` sugli oggetti che hanno un progetto. App: lo stesso ↗, sul primo
  progetto dell'oggetto (`project_id` della notte, `/progetti?p=`), come gli esempi di Cerca.
- **«e N altri oggetti».** Tavola: «dal catalogo · e 2 altri oggetti» (simulato: la notte disegna
  solo alcuni oggetti). App: assente; la carta mostra tutti gli oggetti della notte.
- **Foglio nuovo (44.3.2.5, 19/12).** La finestra e' rifatta dalla tavola v139 coi pezzi standard
  (`al-finestra--larga`, Pillola, Tessera, Carta); le misure dei frame restano sul foglio vecchio
  finche' non tocca alla loro pagina.
- **Telefono, una colonna.** Tavola: le carte impilate a tutta larghezza, ma il foglio v139 non ha
  regola del telefono per `al-c-riepilogo__centro-1` (12 colonne). App: una colonna sotto
  `data-formato="telefono"` (`vecchio/telefono.css`), come la tavola la mostra.
- **Frame scelto all'apertura.** Tavola: il sesto misurato (368). App: il primo misurato.
  Perche': il sesto e' una scelta della dimostrazione.

## Notti -- Tutto della notte, Frame per frame e Tilt e curvatura (passo 33, commit C, 8/11)

- **Ordine «per ora».** Tavola: gli oggetti uno dopo l'altro (MisureFrame 275, `u.g - w.g`). App:
  l'ordine di ripresa, un separatore a ogni cambio di oggetto. Perche': la didascalia della tavola
  dice «nell'ordine di ripresa»; con oggetti alternati nella notte i due ordini divergono.
- **Nota della luminosita' del cielo nel grafico.** Tavola: «c'e' solo con L, nessun filtro e a
  colori» o «serve il bias della camera» (310). App: le stesse frasi (Issue #75, 14/11); «non c'e'
  per questi frame» con motivi diversi o frame ancora da misurare.
- **Tilt e curvatura del sensore.** Tavola: ricalcolati dalle mediane di angoli e centro (339).
  App: la mediana del tilt dei frame (ASTAP, col giudizio) e quella dell'aberrazione fuori asse,
  in px e in ″. Perche': una lettura non calcola; sono le stesse misure delle tessere (ADR 0044).
- **Verso del sensore.** Tavola: non lo dice. App: la riga 1 del file in basso, come lo standard
  FITS; gli angoli sono ai pixel (1,1) (W,1) (W,H) (1,H).
- **«Stelle troppo piccole per una camera a colori».** Tavola: tilt e curvatura tacciono sotto 1,2
  superpixel (233, 358). App: assente; senza tilt la tessera dice «non c'e' per questi frame».
  Perche': la pipeline non ha questa regola (ADR 0044 dice solo le nove aree).
- **Nome dell'oggetto sotto il grafico, telefono.** Tavola: toglie la prima parola («1396» per IC
  1396, 282). App: il nome intero. Perche': tagliare un nome che non conosciamo puo' lasciarne
  solo un numero ambiguo (principio 1); quello che non ci sta salta, come sul desktop.
- **Bottoni degli oggetti sotto la finestra dei frame.** Tavola: uno per gruppo anche se il gruppo
  e' uno (302). App: solo con piu' di un oggetto. Perche': un bottone solo porta dove si e' gia'.

## Archivio -- La pagina (passo 33, tavola v78, 10/11)

- **Deep sky, Sole, Sistema solare e «+ Aggiungi oggetto».** Tavola: linguette in testa e la
  finestra Aggiungi oggetto (Archivio.dc.html 32, 86-94). App: assenti, la pagina e' il deep sky.
  Perche': annullati da Marco il 29/12/2026 (ADR 0019).
- **Anteprime da caricare.** Tavola: un tondo per produzione che aggiunge o cambia la foto (60),
  `accept="image/*"`, foto tenuta per la sessione. App (18/11, passo 33.2): lo stesso tondo, la
  foto salvata; `accept` solo JPEG, PNG e WebP (cio' che il backend legge: un HEIC o un TIFF
  scelto darebbe solo un rifiuto). Un rifiuto la tavola non lo disegna: l'app lo dice in un avviso
  riga dentro la carta, sotto i filtri, coi testi di Marco; finche' resta aperto la riga di carte
  si allunga (vista da Marco il 18/11: va bene). La carta dei frame senza oggetto non ha il tondo.
- **Tipo.** Tavola: la prima parola del tipo (139), quindi «ammasso di galassie» sta con gli
  ammassi. App: le famiglie galassia, nebulosa, ammasso, stella, altro, non si sa (archivio.md).
- **Catalogo.** Tavola: Messier, NGC, IC, Sharpless, altro (128). App: le sigle che il catalogo
  scrive (M, NGC, Sh2, LBN...). Perche': «altro» nasconderebbe quale catalogo; il nome e' un dato.
- **Campo di ricerca.** Tavola: «Cerca: M 31, Velo, Andromeda…» (39). App: «Cerca: M 31, NGC
  7000…». Perche': la ricerca guarda sigle e nomi dell'oggetto, non i nomi comuni (in inglese nel
  catalogo): «Velo» non troverebbe niente. A Design.
- **Nome comune.** Tavola: in italiano (catalogo.js). App: come lo scrive il catalogo, in inglese
  («Andromeda Galaxy»), come gia' la finestra dell'oggetto.
- **Carta dei frame senza oggetto.** Tavola: sotto il nome «un gruppo e 2 pannelli senza oggetti
  identificati» (172, simulato). App: su quella riga «restano qui finché ASTAP non c'è» o «frame
  senza oggetti identificati», le parole che la tavola mette accanto al nome (l'API non conta
  gruppi e pannelli); ore, frame e filtri sono quelli veri. La carta non si apre: quei frame si
  guardano in Da confermare.
- **Costellazioni.** Tavola: in italiano (Cefeo, Cigno, catalogo.js). App: il nome latino IAU
  (Cepheus, Cygnus), uguale in ogni lingua. Perche': decisione di Marco del 27/9, confermata il
  10/11. A Design.
- **Frame senza durata in una riga con ore.** Tavola: «senza durata» solo senza ore (167). App:
  «120 frame · 12 senza durata» (archivio.md, «non lo so» non e' zero).
- **Accanto alla ricerca e a «Mostra altri».** Tavola: «15 di 240» fisso (156, 229). App: le righe
  a schermo su quelle trovate; «Mostra altri N» dice le righe che restano, fino a 20.
- **Aperto dalla Ricerca (`?key=`).** Tavola: non c'e'. App: al posto della riga di ricerca
  «← Archivio completo» e «Risultato della ricerca: M 31» (contratto, ricerca.test.tsx).
- **La rete cade dopo una scelta.** Tavola: non c'e'. App: testa e criteri restano, sotto un avviso
  «Archivio non disponibile · Riprova» (archivio.md).
- **Elenco, la carta dei frame senza oggetto.** Riga senza comando e senza ↗: non apre niente.
- **Testa, frame che non sanno la notte.** Tavola: sempre «· 212 notti» (simulato). App: senza
  nessuna notte nota (frame letti senza un sito) le notti non si scrivono, come le ore a zero
  (archivio.md, «non lo so» non e' zero).
- **Carta dei frame senza oggetto, aperto dalla Ricerca (`?key=`).** Tavola: lo stato non c'e'.
  App: la carta manca, la pagina e' l'oggetto cercato; coi criteri resta in testa come in tavola.

## Archivio -- La pagina sul foglio nuovo (44.3.2.5, 20/12)

La pagina, le carte, l'elenco e la pillola del progetto finito vengono dalla tavola v139
(`Tema foglio="nuovo"`); BarraFiltri e Filtri hanno le misure della tavola. Restano diversi:
- **Linguette «Deep sky · Ricerca».** Tavola: in testa, la seconda porta ad Archivio Ricerca.
  App: assenti, come le linguette della v78 qui sopra: la pagina Ricerca (curve, misure,
  citazioni) nell'app non c'e'.
- **Testa sul telefono.** Tavola: il telefono non ha la testa (numero, ordine e vista stanno nel
  «⋯»). App: la stessa testa del desktop, che va a capo. Perche': il telefono si ridisegna col
  passo 48; fino ad allora non si perde l'ordine.
- **Regole del telefono in vecchio/telefono.css.** Tavola: il telefono dell'Archivio sta nella tabella `L`
  del suo codice (`L.grid` due colonne di carte, `L.lc` e `lD` l'elenco a nome e ore, `oreAl`
  le ore a destra); il foglio v139 e' solo desktop. App: quattro regole
  `[data-formato="telefono"]` in `stili/vecchio/telefono.css` con quei valori, piu' l'a-capo di ordine e
  vista. Restano fino al passo 48 (Marco 20/12: `app.css` tolto).
- **Carte/Elenco sul telefono.** Tavola v58: bottoni alti 44 px. App: la scelta segmentata del
  foglio, 32 px, anche sul telefono, fino al passo 48.
- **Difetto della tavola: telefono e stati non si aprono.** In `componenti/tema.js` v139
  `formatoScelto` torna sempre `'desktop'`, e `Archivio.dc.html` legge `p.stato` invece di
  `ALstato`: `?formato=telefono` disegna il desktop a 390 px e `?stato=` non cambia niente. Il
  confronto del telefono e degli stati si fa sul codice della tavola, non sulla sua cattura.
- **Sotto il nome della carta.** Tavola: tipo e costellazione. App: anche il nome comune o i
  pannelli del mosaico quando tipo e costellazione non ci sono (frame senza oggetto).
- **Barra dei filtri vuota.** Tavola: la barra vuota si presenta ai lettori di schermo come
  «Filtri: » e niente dopo. App: la barra vuota resta nascosta ai lettori di schermo e parla la
  riga sotto, «Filtri non disponibili». Difetto della tavola corretto, vale in ogni pagina.

## Archivio -- La finestra dell'oggetto (passo 33, commit B, 9/11)

- **Misure dei frame (commit C, 9/11).** Portate: MisureFrame tipo oggetto, gruppi le notti
  (*Mercoledì 16 settembre*, Riepilogo 121), «Le notti a confronto» con l'esito della notte accanto, tessere FWHM e SNR, le
  mediane in testa (Riepilogo 58, 165; MisureFrame 211, 326, 333). Differenze:
  - **Riga del seeing** «seeing previsto … · FWHM allo zenit …» (MisureFrame 332). App: assente.
    Perche': serve la previsione Meteoblue tenuta per le notti passate; arriva in un passo suo.
  - **Tessera della luminosita' del cielo** senza frame L o a colori (229): come nelle Notti, resta.
  - **FWHM in testa con piu' produzioni insieme** (un mosaico). Tavola: la FWHM sempre, l'SNR no
    (165). App: anche la FWHM solo in secondi d'arco; senza scala «—». Perche': i pixel di due
    camere non si confrontano (ADR 0022), come l'SNR.
  - **«misura in corso»** e lo stato «misure in calcolo»: gli stessi della notte, dall'API
    (`pending`), non simulati.
- **Mosaico, l'ordine dei pannelli.** Tavola: Pannello 1..N nell'ordine dei dati (116). App:
  l'ordine della carta, dal pannello con piu' ore; un pannello con piu' oggetti li dice tutti
  («LBN 796, Sh2 230»). Perche': lo stesso pannello porta lo stesso numero nella carta e nella
  finestra.
- **Mosaico con piu' produzioni.** Tavola: non lo mostra. App: solo le linguette dei pannelli, ogni
  pannello di tutte le produzioni (`?panel` con `?production` e' un 422). Perche': le misure di un
  pannello sono scritte solo cosi'; due righe di linguette non stanno nella testa.
- **In cielo, le righe sotto tipo e costellazione.** Tavola: «idrogeno ionizzato da stelle
  giovani», «alta d'estate e d'autunno» (156). App: vuote. Perche': testi simulati, il catalogo
  non li ha.
- **Setup, «simulato».** Tavola: 35. App: assente, come nelle Notti (sopra).
- **Le notti, riga senza Luna.** Tavola: sempre la Luna (121, simulata). App: la cella vuota quando
  la notte non sa la sua Luna; il cielo e' la frase corta delle Notti.
- **Pagina intera con «← Archivio».** Tavola: `contenitore="pagina"` (Riepilogo.dc.html). App:
  solo la finestra; sul telefono la finestra e' gia' a pagina intera.
- **Dalla notte.** Tavola: gli oggetti della notte non aprono niente (Riepilogo.dc.html 53). App:
  il nome apre la finestra dell'oggetto al posto di quella della notte. Perche': lista fissa di
  Marco, 9/11 (si apre da Archivio, Gli oggetti delle Notti, Ricerca).
- **«È un progetto in corso» senza la frase sotto.** Tavola: solo il bottone (Riepilogo 42). App
  (44.3.2.5, 19/12): lo stesso; la riga «Apre il Planner con questo setup…» e' tolta (testi lunghi
  tolti, Marco 13/12). Il bottone apre il Planner come prima, non Progetti.
- **Una Luna piena e mezza.** Tavola: «più di 1 Lune piene» da 1,5 a 2 Lune (132). App: «più di
  una Luna piena». Lo stesso giorno da due siti: tavola non lo dice; app «il 18 maggio 2024 · 2
  notti».

## Dashboard -- La pagina (passo 33, commit C, 11/11)

Fuori per ora (esiti della lista fissa):
- **Vista Progetti.** Tavola: la vista del grafico (Dashboard.dc.html 416-439). App: assente.
  Perche': il grafico per progetto; la carta «Progetti in corso» c'e' dal passo 44 (6/12), la
  carta «Prima scansione finita» dal 44.1 (vedi la sezione del 44.1).
- **Progetti in corso, finestra e tipo misto** (passo 44, 6/12). Tavola: «finestra 6 settimane»,
  tipi «banda stretta», «banda larga», «mosaico, 2 pannelli» (343-348). App: «finestra fino a
  {mese}», perche' i mesi buoni hanno la risoluzione del mese; un progetto con filtri larghi e
  stretti «banda larga e stretta». Perche': Marco, 6/12. Senza cielo (corpo mobile, sito senza
  fuso) le tre celle dicono «—», stato che la tavola non disegna.
- **Il Sole** (46.10, 30/12/2026). Tavola: il disco disegnato in testa, «112 macchie», la pillola
  «protuberanza al bordo ovest», il riquadro «Riprendere il Sole» col seeing, «vicino al centro» in
  parole. App: il disco e' la foto di oggi, grande accanto alle regioni, con la scelta «Luce bianca» o
  «Hα» e i numeri nel loro posto; le macchie contate, il numero di Wolf in una pillola; nessuna
  frase sulle protuberanze (Marco, 30/12: nessun servizio le elenca). La freccia va al Planner. Il
  riquadro del seeing: passo 46.11. Telefono: solo la Luna, fino al passo 48. Il resto:
  - orari: tavola «tramonta 19:11 · sorge domani 07:26»; app «sorge 07:53 · tramonta 16:39», i due di
    oggi in ordine d'ora, come dice la guida;
  - una pillola in piu', «in 7 regioni, il 29 dicembre»: NOAA conta a giorno chiuso, il numero ha la
    sua data;
  - regioni: tavola «grande e complessa», «media», «piccola»; app «6 macchie · semplice», perche' le
    macchie sono contate e per «media» non c'e' una soglia;
  - aurora: tavola «serve Kp 7», nota tenue; app «da qui serve Kp 8», testo pieno: il Kp si calcola
    dal sito (`docs/domini/sole.md`), ed e' la risposta del riquadro;
  - legenda del Kp: tavola «pieno = notte» accanto all'ultimo giorno e «scala NOAA SWPC» in fondo; app
    tutto nella riga sotto, «Pieno di notte, a righe di giorno · ! attivo, Kp da 4…»;
  - sotto le regioni, chi ha fatto la foto e quando: la tavola non ha foto.

Diverse dalla tavola:
- **Le sei carte del meteo restano le stesse anche a notte coperta.** Tavola: con la notte
  coperta Pioggia e Visibilità prendono il posto di Seeing e Aerosol (360-365). App: sempre
  Nuvole, Seeing, Jet stream, Vento, Condensa, Aerosol; Seeing e Aerosol senza ore dicono «non si
  misura» (stato della CardMeteo). Perche': nessun dato dice quando una notte e' «coperta» per
  cambiare le carte; sei carte al loro posto (Marco, 12/10). A Design.
- **«La prossima notte buona».** Tavola: a notte coperta la testa dice «coperto dalle 17, pioggia
  fino alle 04 · la prossima notte buona e' venerdi' 2, con 8,4 ore di posa» (427). App (18/11,
  passo 33.4): la stessa frase in testa alla riga di sempre, prima di buio, trasparenza, modelli e
  vento, solo a notte non adatta; senza le ore se quella notte e' di tendenza; niente se nessuna
  delle sette notti e' buona. In testa perche' la riga e' una sola e si taglia alla larghezza:
  in fondo non si vedeva. La causa in testa («coperto dalle 17») resta fuori: la riga dice gia'
  l'accordo dei modelli e le carte la causa. Sul telefono la riga mostra solo il primo pezzo, che
  a notte non adatta e' questa frase.
- **La Luna sopra le curvette delle prossime notti.** Tavola: «Luna 00:10» (523). App: «Luna sorge
  00:10», o «tramonta», «tutta la notte», «non sorge», e «5 h di buio senza Luna» sulla riga sotto
  (44.3.2.5, sotto); la linea
  tratteggiata come la tavola, ogni 15 minuti. Perche': l'ora sola non dice se sorge o tramonta, e le
  ore senza Luna contano per la banda larga (Marco, 13/11, #65).
- **La Ripresa delle prossime notti.** Tavola: dalla Luna ora per ora (509). App: dalle ore di
  posa divise per banda («3,1 in banda larga, 1,5 stretta»), che il backend scrive per notte.
- **Prossime notti senza previsione.** Tavola: le tre notti restano, con le ore di buio e la
  Ripresa dalla Luna (526). App: le tre notti restano col buio dal calendario della Luna, senza la
  Ripresa (13/11, #66). Perche': la Ripresa dell'app viene dalle ore di posa della previsione.
- **Da riprendere.** Tavola: le domande una per una («Due siti lo stesso giorno», «Filtro
  sconosciuto», 588). App: «Da confermare, N» con Rispondi e i frame fuori dai conti. Perche':
  l'elenco tipizzato delle domande arriva col passo 33.4.
- **Prima scansione.** Tavola: «in lettura: il 2024» (583). App: la cartella, file letti su quanti
  e quanto manca, senza l'anno. Perche': l'anno in lettura e' una scelta di prodotto (data del
  file o della ripresa), Issue #69.
- **Il dettaglio della Luna.** Tavola: «(le soglie stanno nelle Impostazioni, gruppo Luna)» (596).
  App: «(le soglie vengono dalla scala della Luna del Meteo)». Perche': i gradini 25/65 sono della
  scala del Meteo, fissa; le Impostazioni decidono solo la notte buona, che la Dashboard non
  mostra (Marco, 13/11, Issue #70). A Design.
- **Carta del meteo «Non disponibile».** Tavola: «Non tutti i modelli danno la visibilità.» App:
  «La previsione non la dà per stanotte.» per ogni misura senza ore (Marco, 11/11, Issue #59).
  Perche': la riga della tavola vale solo per la visibilità. A Design.
- **Seeing stimato dal jet con la chiave buona.** Tavola v59: la stima «scarso» solo accanto a
  «serve una chiave» o «chiave non valida». App (23/11): anche con la chiave buona, se Meteoblue
  non da' il numero (ultima notte oltre i suoi 7 giorni) la carta dice «scarso · stima dal vento
  in quota», senza frase sulla chiave; Meteo uguale, avviso d'attesa senza bottone. Perche': il
  backend stima ogni volta che il numero manca (ADR 0034). A Design.
- **Seeing stimato negli Altri fattori.** Tavola Meteo v82: la stima sta negli Altri fattori, in
  fondo, con la pillola «scarso · stima dal vento in quota» (Meteo.dc.html 413, 451-452). App
  (23/11): la stima non pesa, quindi non c'e' negli Altri fattori (c'e' gia' il jet, con le stesse
  ore); la dice la carta Seeing. Perche': la pagina di oggi mostra solo «non adatta», senza la
  pillola della stima; torna con /porta-tavola della pagina Meteo v82.
- **Il punto della Trasparenza sul cursore.** Tavola: punto e riquadro leggono lo stesso valore
  per passo (Dashboard.dc.html 454-456). App: il punto sta sulla linea disegnata fra i centri
  delle ore, il riquadro dice il valore dell'ora intera; fuori dalle :30 i due differiscono (a
  mezzanotte 55 contro 50). Perche': la previsione e' oraria e il cursore va a 15 minuti; un
  valore interpolato nel riquadro sarebbe un testo nuovo, da decidere (21/11).

## Dashboard -- Sul foglio nuovo (44.3.2.5, 20/12)

Dalla tavola `Dashboard.dc.html` (v139 a 18cc36c8), tutta la pagina desktop: la griglia, la
carta grande (Notte e Sistema solare, testa, grafico coi pezzi di `grafico.js`, striscia della
ripresa, ore, chiave delle fasce, legenda), la Luna col suo calendario (`CalendarioNotti`
`tipo="luna"`), Prima scansione finita, Da riprendere, Per cominciare, il 2026 vuoto, Meteo
della notte (`CardMeteo`), Progetti in corso (`RigaProgetto`, `Anello`, `Avviso` vuoto per uno
o due progetti), Le prossime 3 notti (curve coi pezzi del `Grafico`), Il 2026 (`Mesi`), Filtri
del 2026 (`Anello` grande a segmenti), l'anno che non risponde e lo Scheletro della tavola. La
Carta comune e' quella della tavola su tutte le pagine. Restano diversi:
- **«Seleziona il sito», «Seleziona la cartella delle riprese».** Tavola: «Scegli» davanti a
  sito e cartella. App: «Seleziona». Perche': il glossario di Marco (#141) vieta quel verbo per
  sito e cartella.
- **Le prossime notti, la voce della Luna.** Tavola: «Luna 00:10». App: «Luna sorge 00:10» o
  «Luna tramonta 00:10» a destra, come la tavola; le ore di buio senza Luna su una riga loro sotto
  la testa. Perche': l'ora sola non dice se la Luna arriva o se ne va; le ore senza Luna sono la
  risposta della carta (#141). Sotto e non accanto: a 1440 px le tre voci in una riga andavano a
  capo in tre colonne, col «·» appeso.
- **Il fuoco del cursore.** Tavola: lo disegna il foglio. App: lo stesso; il contorno in linea di
  prima (2 px `--prot-testo`) e' tolto.
- **Prima scansione finita** sta in `CartaPrimaLettura`, che serve anche Progetti: la forma della
  Dashboard e' quella della tavola, il file entra nella purezza con la pagina Progetti.
- **La chiave delle fasce** e' una sola con il Meteo (`chiaveDelleFasce`, 20/12) e mostra solo
  le fasce che la notte ha, come la tavola Meteo: senza buio dice «giorno, crepuscolo civile» e
  non piu' tutte e cinque le voci. Carta delle misure, fondo, linee, ore e scala del grafico sono
  gli stessi pezzi del Meteo (`CardMeteo`, `componenti/Grafico`).
- **Il telefono resta quello della v76** (`DashboardTelefono`, `DashboardNotteTelefono`,
  `DashboardLunaTelefono`, `AnnoTelefono`, `CardMeteoTelefono`): la tavola non apre il
  telefono (difetto di `tema.js`, vedi Archivio); il calendario della Luna e' gia' quello nuovo,
  a 390 px non si rompe, ma le ore lunghe («✓ 11 h 36») vanno su due righe: la regola a 9 px del
  #141 (`.app-luna-ore`) e' tolta col calendario vecchio. La riga della notte scelta tiene la sua
  griglia in linea della v76. Fino al passo 48.
- **Le schede Notte e Luna sul telefono** sono alte 44 px ma larghe 35 e 31 px, sotto i 44 px
  del bersaglio al tocco. Si rifanno al passo 48 col telefono.
- **Il segno della Pillola col fondo di serie** copre il colore dell'esito, come nella tavola: il
  fondo di serie mette `al-segno--neutra`, che nel foglio viene dopo le regole d'esito. Un segno
  con esito vuole `fondo="carta"`: da guardare portando le pagine che lo usano.
- **Carta su una pagina vecchia.** La carta e' del foglio nuovo, il suo dentro del vecchio
  (`useFoglio`): l'`argine` del foglio vecchio annulla le regole nuove, quindi senza i due buchi
  le pagine non portate perdevano fondo e spazi.
- **Il Sole e il Kp**: come sopra (passo 46.10).

## Dashboard -- Il 2026 e Filtri del 2026 (passo 33, commit D, 11/11)

Le differenze del commit D le ha disegnate la v80-v82 (4,6 con la virgola, «Filtro non
indicato», filtro a colori in tre fette, taglio a sei righe, stati I J K e P Q R H2 P0); portate
il 12/11. Restano diverse dalla tavola:
- **Notti al mese senza notti.** Tavola, stato J: «0» (Dashboard.dc.html 544). App: «0,0».
  Perche': lo stesso decimale fisso di «2,0» e «4,6» (tavola v76, `posaN`); un numero solo che
  cambia forma per lo zero e' un caso in piu'. Non a Design: differenza di una cifra.
- **Il quadretto per giorno** (tavola v37) esce: la v79 non lo disegna.

## Da confermare -- Il backend (passo 33, commit A e B, 12/11)

- **Montatura** (tavola v82, `Da confermare.dc.html` 220-222; DECISIONI 3.8): fuori. Tavola:
  «EQ6-R è la tua montatura? Sì, è la montatura · La montatura è un'altra». App: la sezione non
  c'e'. Perche': nessun header vero mostra lo stesso nome come telescopio e come montatura (in
  `tests/header/` l'ASIAIR scrive la montatura, N.I.N.A. l'ottica), e la tavola non dice cosa fa
  «La montatura è un'altra»; Marco, 12/11: «non saprei cosa fare qua». Entra quando un file vero
  porta il caso (Issue #24).
- **Progetti finiti** (tavola 232-245): portata nel passo 44.1 (vedi la sua sezione).
- **«Nessun filtro» c'era già**: tavola, esito di Applica; prima l'app rifiutava con un 409.
  Ora i frame passano alla riga che c'e' (contratto `docs/domini/spina.md`).

## Da confermare -- Il guscio (passo 33, commit D1, 12/11)

- **Rifiuto di Applica.** Tavola: esito `role="status"` (35). App: `role="alert"`. Perche': un
  rifiuto annulla tutte le risposte, si annuncia subito.
- **Guasto di lettura.** Prima: `alert`. App: `status`.
  Perche': passano dall'`Avviso` comune, che e' sempre `status`.
- **Stati vuoti** (caricamento, errore, zero frame, niente da confermare). Tavola: griglia a due
  colonne, colonna sinistra nascosta (`L.cols` resta `300px` tranne che in caricamento, 293). App:
  una colonna. Perche': l'avviso finirebbe nella cella da 300 px.
- **«La rielaborazione è in coda».** Tavola: con ogni frame da rifare (289). App: solo con frame da
  rifare e lavoro non partito. Perche': l'API manda `run_started` falso anche senza niente in coda,
  e con lavoro partito la coda non c'e'.
- **Pagina ferma durante Applica.** Tavola: opacita' .45 e niente clic su indice e sezioni (`fz`,
  181). App: in piu' `inert`, anche sui tipi del telefono. Perche': cosi' anche la tastiera non
  tocca risposte che andrebbero perse.

## Da confermare -- sul foglio nuovo (44.3.2.5, tavola v139 a 18cc36c8, 19/12)

Markup e classi della tavola v139 (`Da confermare.dc.html`), con Pillola, PillolaScelta, RigaElenco,
Avviso e Scheletro comuni; niente misure in linea. Restano diversi dalla tavola:
- **La regola sotto il conto** («Le risposte si salvano tutte insieme con Applica...») esce: la
  tavola v139 l'ha tolta. Testo tolto anche dalle traduzioni.
- **Una colonna senza la sinistra.** Tavola: `data-carica` solo in caricamento. App: anche negli
  stati vuoti (errore, zero frame, niente da confermare). Perche': la voce del guscio qui sopra.
- **Rifiuto di Applica.** Tavola: il tondo buono anche col «!». App: il Segno d'avviso del foglio
  (`al-segno--avviso`). Perche': un rifiuto col tondo verde direbbe il contrario.
- **Il segno della pillola si legge.** Tavola e app ora uguali: «○ senza risposta» in un testo solo
  (prima il segno era nascosto a chi ascolta).
- **Telefono, caso prima e dopo.** Tavola: «Caso prima», «Caso dopo». App: «Domanda prima»,
  «Domanda dopo» (glossario, voce piu' sotto).
- **Progetti finiti, «Decido dopo».** Tavola: il bottone solo. App: accanto la riga che spiega, o
  l'errore se non si scrive (voce dei Progetti dall'archivio).
- **Cerca online, campi e note** restano funzioni in piu' (voci del 41.5), coi testi del foglio.
- **Testi della v128.** Tavola e app ora uguali: perche' delle sezioni al dato (310-320), «Non
  ancora cercato», «Campo non riconosciuto», «Rielaborazione in coda.», rifiuti di Applica
  «... Niente salvato.» e «Dati non aggiornati: ricarica.» (372-373).
- **Filtri, la riga sotto le scelte** (200-202, 362). Tavola e app uguali per «uno dei tuoi
  filtri», «va in Attrezzatura» e la riga di ogni tuo filtro: bande e larghezza («Hα + OIII · 7 nm»;
  con due larghezze diverse ogni banda la sua, senza larghezza le bande sole; un filtro senza
  bande dichiarate non ha riga). Restano diversi: niente «stessa banda dei frame», niente
  «nessuno dei tuoi ha {banda}» ne' la nota «Nessuno dei tuoi filtri ha la banda X.»; senza filtri
  tuoi, «Filtro esistente» senza riga. Perche': il filtro chiesto ha banda ignota per definizione
  (`passband` UNKNOWN), e l'app non ne indovina una dai frame.

## Da confermare -- Un vocabolario dei filtri (passo 40.6, 28/11)

- **Modello da catalogo.** Tavola: tre strade, «Modello da catalogo» predefinita, con ricerca fra
  38 modelli e i suoi stati (`Da confermare.dc.html` 124-130, 190). App: due strade, «Filtro
  esistente» e «Nuovo filtro». Perche': ADR 0031 (il catalogo dei modelli esce), Marco 28/11
  «Esce ora»; brief in `per-design.md`.
- **Rifiuto `model_contradicts_bands`.** Tavola: «Il filtro scelto per «O3» ha la banda Hα...»
  (358). App: niente. Perche': senza modelli non c'e' cosa contraddire, l'API non lo manda piu'.

## Da confermare -- Le domande (passo 33, commit D2, 12/11)

Righe, domande, prove e parti sulle classi `al-conf__` (`Da confermare.dc.html` 46-78). Restano
diverse dalla tavola:
- **Strumenti duplicati, il titolo.** Tavola: il nome che resta («ZWO ASI2600MM Pro», 318). App: la
  grafia che se ne va, «Si', unisci a» quella che resta. Perche': la domanda e' su quella grafia;
  i frame della riga sono i suoi.
- **Filtri, la ricerca nel catalogo.** Tavola: il campo parte scritto («antlia oiii», `cerca0`,
  320). App: vuoto. Perche': nella tavola e' simulato; l'app non indovina la marca.
- **Attrezzatura, l'Ottica accanto ad «Altra camera».** Tavola: sempre (203), anche con la parte
  Ottica sotto. App: solo se la scheda non chiede l'ottica a parte. Perche': due campi per la
  stessa ottica, e non si saprebbe quale vale.
- **Attrezzatura, setup e ottica insieme.** Tavola: non lo dice. App: il setup parte per pezzi
  scritti (camera, focale, ottica), un Applica solo (Issue #20); un setup senza focale parte da
  solo, con la sua ottica.
- **Attrezzatura, scheda a meta'.** Tavola: «senza risposta» finche' tutte le parti non hanno una
  risposta (`stat`, 380). App: «da applicare» appena una parte e' in mano. Perche': e' lo stesso
  conto di tacche, indice e piede.
- **Oggetti, «Perche' l'app dubita».** Tavola: «metodo: nome nei file e plate solving», «fiducia
  media: il centro del campo cade fra...» (322). App: «metodo: plate solving», «nome nei file» o
  «nome storico nei file», e «fiducia bassa» o «alta» (Marco, 12/11). Perche': l'API non ha
  «media», e la frase dopo i due punti e' simulata. A Design.
- **Oggetti, «Altri frame».** Tavola: non c'e'. App: sotto «Oggetti nel campo», i frame senza
  oggetti identificati o non risolti, in Attrezzatura e Frame senza sito. Perche': «non lo so» non
  e' zero.
- **Oggetti identificati sul telefono.** Tavola: il caso solo, senza elenco (276). App: uguale;
  l'elenco c'e' solo se Oggetti non ha casi.
- **Oggetti identificati, l'ordine.** Tavola: per nome (IC 1396, M 31, M 33, 351). App: l'ordine
  dell'API, piu' frame prima (`review_page.py`). Perche': chi corregge cerca prima gli oggetti
  con piu' ore; l'ordine e' del backend, la pagina non riordina.
- **Oggetti identificati, «Vale per il frame».** Tavola: «Vale per tutti i 186 frame» (259). App:
  con un frame solo «Vale per il frame.».
- **Mosaici, l'aiuto del nome.** Tavola: «Nome proposto dall'app: l'oggetto con piu' frame nel
  campo» (228). App: «Nome proposto dall'app: Sadr.». Perche': il backend propone l'oggetto di
  catalogo al centro, o se non c'e' quello con piu' frame; il nome lo dice senza sbagliare il
  perche'.
- **Mosaici, il setup nella domanda** (passo 40.10, 29/11). Tavola: «{soggetti}, {dove}:
  mosaico?». App: «M 42, RA 83,8 Dec −5,4, con RedCat 51 · ASI2600MC: mosaico?». Senza setup
  noto resta la forma della tavola. Anche la riga sotto il nome apre col setup: «Il grande — 2
  pannelli · 2 frame · < 6 min», o «setup sconosciuto — …». Perche': due setup sugli stessi
  pannelli sono due mosaici, e senza setup erano due domande uguali, anche da chiuse (#15; Marco,
  29/11).
- **Frame senza data, sito non dichiarato.** Tavola: «sul sito di Casa» (224). App: senza sito
  «La notte comincia la sera di quel giorno.». Senza notti dello stesso setup «Scelgo una notte»
  e' spenta.

## Attrezzatura -- Il backend (passo 33, commit A, 12/11)

- **Luna piena del campo.** Tavola: 0,52° (`Attrezzatura.dc.html` 328). App: 0,527°
  (`moon_deg`). Perche': il diametro apparente medio della NASA, 1896″ (NSSDC Moon Fact Sheet);
  a schermo la Luna e' piu' larga di un pixel su 100.
- **«{n} frame da rielaborare» dopo sensore, risoluzione, focale o fattore.** Tavola (192,
  DECISIONI v66 10.3): dopo ognuna di queste modifiche. App: solo quando uno stadio rilegge
  davvero dei frame (colore e pixel della camera, banda del filtro, unione, parte scelta).
  Perche': nessuno stadio legge gli altri campi scritti da te.
- **Elimina l'ottica o la camera di un setup senza frame.** Tavola: non lo prevede (la sua ottica
  di un setup ha sempre frame). App: rifiutato (409 `in_rig`), il setup e' fatto di loro. Il testo
  a schermo arriva col commit D.

## Attrezzatura -- Il guscio (passo 33, commit B, 13/11)

Barra con «Aggiungi strumento», indice a carte (Setup e Componenti), riga dei frame da
rielaborare, Scheletro, Avviso, vuota, telefono indice e dettaglio con «← Attrezzatura», sulle
classi `al-attr__` (`Attrezzatura.dc.html` 19-49). Restano diverse dalla tavola:
- **Titolo di un setup senza nome.** Tavola: ottica e camera senza una marca di una lista fissa
  (ZWO, Askar, ...) e solo la prima parola, «RedCat · ASI2600MM» (`corto`, 444). App: il modello
  del pezzo se scritto, se no il nome senza la marca scritta sul pezzo, se no il nome intero,
  «FRA400 · ASI2600MM Pro» (`title` dall'API). Perche': una lista di marche vale per l'archivio di
  chi l'ha scritta (principio 1), e la prima parola fa uguali due ottiche diverse («EdgeHD 8» e
  «EdgeHD 11»). Il pezzo che manca resta «?» come nella tavola, «? · EOS 700D».
- **Il dettaglio sotto l'indice.** Tavola: carta del setup, Parti, Campo, Dati del setup, Filtri,
  Treno ottico; il gruppo a righe con Modifica (51-117). App: le righe di prima (`UnCorredo`,
  `UnPezzo`, `UnFiltro`) del setup o del gruppo scelto. Perche': arrivano coi commit C e D.
- **Il modulo di «Aggiungi strumento».** Tavola: il Modulo in testa con i tipi a icone (32). App:
  il modulo di prima. Perche': arriva col commit D. Fatto al passo 33, Sistema A (17/11): sotto.
- **Il titolo grande «Attrezzatura».** Tavola v139: un h1 visibile sul desktop
  (`al-titolo-pagina`). App: lo stesso titolo a schermo, nascosto a chi ascolta. Perche': l'h1
  lo porta gia' il telaio per chi legge con la voce, e due h1 per pagina confondono.

## Attrezzatura -- Il dettaglio del setup (passo 33, commit C1, 13/11)

Carta col nome e Rinomina, Parti con Seleziona, Campo col confronto e la Luna, Dati del setup,
anello dei Filtri, sulle classi `al-attr__` (`Attrezzatura.dc.html` 51-97) e sul Modulo comune.
Restano diverse dalla tavola:
- **Una parte scelta a mano e quelle dei file.** Tavola: la scelta sola, «(scelta a mano)»
  (`parte`, 305). App: la scelta e anche i pezzi che i file nominano, ognuno coi suoi frame.
  Perche': fuori dalla montatura la scelta vale solo dove il file non nomina niente, e i frame che
  nominano un altro pezzo restano suoi.
- **Programma di ripresa senza «Seleziona».** Tavola: Seleziona con N.I.N.A. e ASIAIR (320, 563).
  App: nessun bottone. Perche': il programma lo dicono solo i file e l'API non ha una scelta del
  programma; e' fuori.
- **Salva senza cambiare niente.** Tavola: scrive la stessa scelta. App: chiude il modulo senza
  scrivere. Perche': ogni scelta rimanda i frame del setup a rielaborare.
- **Cio' che manca a un conto.** Tavola: «manca il campionamento» nel rapporto guida/ripresa (353).
  App: il primo dato che manca, «manca il pixel della camera». Le frasi si compongono dal campo e
  dal pezzo che l'API nomina (`missing`), anche per casi che la tavola non scrive («manca la focale
  del setup»).
- **Dati del setup di un setup appena nato.** Tavola: sempre. App: la sezione non c'e' finche' i
  conti non sono scritti (`numbers` nullo, fine del giro).
- **Etichette del confronto dei campi.** Tavola: `corto` (444), il nome o le due parole senza una
  marca di una lista fissa (ZWO, Askar...), solo la prima parola («103APO · ASI2600MM»). App: il
  `title` dell'API, il nome o il modello del pezzo, altrimenti il nome senza la marca scritta sul
  pezzo, intero. Perche': niente lista di marche (principio 1). Un nome che non entra nel suo
  riquadro passa ai numeri con la legenda, come la tavola (`stretto`).
- **Numeri delle schede col punto.** Tavola: «pixel 3.76 µm», «backfocus 55 mm ± 1» (`vir`, 550).
  App: la virgola, «pixel 3,76 µm». Errore della tavola (virgola decimale, Marco 6/11): a Design.
- **Intervallo della scala di guida.** Tavola: «consigliata fra 0,5 e 4″/px» scritto nel testo
  (352). App: uguale a schermo, ma i due numeri arrivano dall'API (`range_from`, `range_to`), che
  ha la soglia con la sua fonte.

## Attrezzatura -- Il treno ottico (passo 33, commit C2, 14/11)

L'esploso dopo la carta del setup (`Attrezzatura.dc.html` 63-66, `treno` 447-548), con le
pillole sopra e sotto, i fili, la legenda numerata sul telefono; la geometria e' quella della
tavola, provata alla cifra su un rifrattore, un Newton e uno Schmidt-Cassegrain
(`tests/disegno-treno.test.ts`). Restano diverse dalla tavola:
- **Quali pezzi.** Tavola: `trenoDi` (332) prende il primo nome di ogni parte. App: i pezzi che i
  conti leggono, la parte scelta se no la piu' usata, dall'API (`pieces`). Perche': una regola
  sola fra Dati del setup e treno, e la pagina non sceglie.
- **Treno di un setup appena nato.** Tavola: sempre, con l'ottica. App: non c'e' finche' i conti
  non sono scritti (`pieces` nullo, fine del giro), come i Dati del setup.
- **Schema ottico non disegnato.** Tavola: cinque schemi, quello non scritto e' rifrattore. App:
  uguale; anche un obiettivo fotografico e «altro» si disegnano rifrattore. A Design.
- **Una pillola senza pezzo.** Tavola: `vaiComp` torna nullo se il nome non e' fra i componenti e
  la pillola non apre niente. App: ogni pezzo del treno e' fra gli strumenti (lo dice l'API per
  id), la pillola apre sempre.
- **Nomi che non entrano.** Tavola: le pillole coi nomi si spingono di lato; con nomi lunghi
  (driver ASCOM, «ASCOM ToupTek AAF») la prima esce a sinistra dal riquadro. App (Marco, 14/11):
  se i nomi di una riga non entrano, quel treno passa alle pillole col numero e alla legenda a
  due colonne, come il telefono; chi rinomina corto torna ai nomi. A Design.

## Attrezzatura -- Il gruppo e il modulo di un pezzo (passo 33, commit D, 14/11)

Il gruppo di un tipo (`grp`, 102-117) e il modulo di modifica (`modulo` k `mod`, 223-301, con
`componenti/Modulo`): righe con la scheda intera, ore e barra dall'API, Modifica nella riga, nome e
modello e dati tecnici, Unisci a, Elimina con la conferma. Restano diverse dalla tavola:
- **«N frame da rielaborare» prima di salvare.** Tavola (v66 10.3, `righe` 273): la riga
  «cambia il cielo dei frame» appena cambi sensore, pixel, risoluzione, focale, fattore o tipo.
  App: il numero arriva dopo Salva (`requeued`), e solo per cio' che uno stadio rilegge davvero
  (contratto attrezzatura.md): prima non si sa, e per sensore, risoluzione, focale e fattore
  sarebbe falso. Resta la riga dell'unione, «N frame da rielaborare: passano a X», che e' vera.
- **I calcolati nel modulo.** Tavola: rapporto focale, potere risolutore e sensore in mm cambiano
  mentre scrivi. App: li scrive il backend (`numbers`), si aggiornano dopo Salva; senza dati
  «servono apertura e focale». Perche': il frontend non calcola.
- **Il bias.** Tavola: un campo «Bias (ADU)». App (Marco, 14/11): uno per offset dei file,
  «Bias (ADU), offset 50»; con un offset solo resta «Bias (ADU)»; senza offset scritto «Bias
  (ADU), senza offset». Nella scheda «bias 500 ADU, offset 50». A Design.
- **Elimina dell'ottica o della camera di un setup senza frame.** Tavola: non c'e' il caso
  (`usato` guarda solo i frame). App (Marco, 14/11): spento con «Fa parte di {setup}: un setup è
  fatto della sua ottica e della sua camera.», il rifiuto `in_rig` del backend. A Design.
- **«dai file».** Tavola: anche sul Nome di una camera rilevata (`comp.da`). App: solo sui campi
  che i file dicono (`from_files`, il sensore della camera), come il contratto; il Nome non ha
  pillola, gli altri campi scritti «inserito».
- **Gli oggetti nella riga.** Prima del porting la riga diceva frame, notti e oggetti. App come la
  tavola: solo le ore con la barra.
- **«inserito manualmente» sui filtri.** Tavola: anche su un filtro scritto a mano (`man`). App:
  l'API non dice se un filtro e' nato dai file, la pillola sta solo sui pezzi. A Design se serve.
- **Scegliere o togliere un'unione** rimette il modulo com'era: una modifica nascosta dai campi
  che spariscono partirebbe senza vedersi. La tavola tiene i valori scritti.
- **I numeri della scheda** si scrivono come sono (`vir`: «pixel 3,8 µm», «riduzione 0,8×»);
  fino al commit C1 l'app li scriveva a due decimali («3,80»). Corretto qui.
- **Un filtro senza bande scritte** (riconosciuto dal nome, `Lum`): la riga mostra la banda che
  il nome da' (`passband`) senza larghezza, e il modulo parte da quella; parte solo se la cambi.
  La tavola non ha filtri senza bande.
- **Un pezzo senza frame** (scritto a mano, o un setup appena nato) dice «non indicato nei file»,
  come la tavola per un pezzo scritto a mano, invece di «< 6 min» con la barra al 3%. Una
  montatura scelta su un setup senza frame non dice piu' «non associata a un setup».
- **Il rifiuto di Elimina al gesto** (un pezzo non ancora contato) sta fra gli errori del modulo,
  col «!», come la tavola (`delErr`).
- **L'ordine dei campi della camera** e' quello della tavola (`TEC`: sensore, risoluzione, pixel,
  tipo, bit): l'API lo manda cosi' (`instrument_answer.CARD`).

## Sistema -- Token, telaio e mattoni (passo 33, 17/11)

`Sistema.dc.html` non e' una pagina dell'app: e' il catalogo dei token, del telaio e dei mattoni.
Il foglio e' gia' identico alla consegna, il telaio gia' portato, i mattoni stanno in
`frontend/src/componenti` con le classi `al-c-*`. Si porta come i componenti contro il catalogo.
- **Commit A, il Modulo coi tipi a tasselli** (`componenti/Modulo` 18-19): «Aggiungi strumento»
  dell'Attrezzatura sceglie il tipo a tasselli con l'icona, poi «Tipo: ... Cambia». Restano
  diversi: i calcolati del pezzo nuovo (rapporto focale, potere risolutore, sensore in mm) non ci
  sono, perche' li scrive il backend e un pezzo nuovo non ha ancora numeri; la bozza resta con
  «Cambia» solo fra i tipi di strumento (nome, marca, campi in comune), filtro e setup ripartono
  vuoti, come prima del porting. Il disco del filtro nuovo prende il colore delle bande dalla
  tabella `band_passbands` di `GET /gear`, la stessa regola della scrittura (`discoK` della
  tavola). «Quante bande» parte con «1» scelto (tavola: nessuna pillola scelta, ma una banda gia'
  in vista): la pillola dice quello che il modulo mostra. Fra i tasselli e Salva l'app non ha i
  18 px di un contenitore dei blocchi vuoto che la tavola disegna (`blocchi: []`): a Design.
- **Commit B, i mattoni comuni dove il telaio ridisegnava**: le righe di cio' che la scansione
  non ha potuto fare (un rifiuto, una cartella persa, le cartelle saltate) passano all'Avviso
  della consegna, tipo riga, col «!» e «Dettagli» come bottone; prima classi `as-avviso` e un
  link. Tutte annunciate come stato (`role="status"`, come l'Avviso della consegna): prima il
  rifiuto dopo un gesto interrompeva chi legge (`alert`). Il disco della Luna di Stanotte, rimasto
  senza utenti, esce.
- **Fuori, con la pagina Meteo** (dopo il passo 13): CardMeteo «telefono compatta», `anello` e la
  carta che si apre (`aperto`); il Meteo di oggi usa ancora i suoi mattoni vecchi.
- **Fuori, coi Planner** (passo 45): il vetro sul cielo, `PlannerSolare2`, `PlannerEventi2`.
- **SceltaTema senza sito**: Automatico resta spento finche' non arriva il passo Tema (Marco 15/11).

## Stanotte e Dashboard -- Il buio da mezzogiorno a mezzogiorno (passo 7, 19/11)

- **Un caso che le tavole non disegnano**: sopra gli 84 gradi il buio puo' coprire la notte intera.
  Dove la tavola scrive le ore del buio («buio 20:48-05:48»), l'app dice «buio tutta la notte»
  (Marco 19/11), e la legenda del grafico «Buio tutta la notte»; prima «12:00-12:00» (Issue #18).

## Notti e Dashboard -- Il buio nautico (passo 7, ADR 0035, 19/11)

- **Un terzo gradino che le tavole non disegnano**: senza buio astronomico la tavola ha un testo
  solo, «{sb} ore visibili col Sole sotto l'orizzonte», corto «{sb} ore visibili, senza buio»
  (Notti.dc.html riga 211). L'app ne ha due: col Sole sotto -12 «{n} ore visibili
  col Sole sotto −12°», corto «{n} ore visibili, Sole sotto −12°» (Marco 10/12, Issue #141: i gradi, «nautico» e' la fascia -6..-12); senza nemmeno quello il testo della
  tavola (Marco 19/11: tre gradini, testo nello stesso stampo).
- **Dashboard, le ore serene**: accanto a «di buio sereno» e «serene col Sole sotto l'orizzonte»
  l'app diceva «di buio nautico sereno»: testo tolto, e dal 10/12 (Issue #141) la parola e' «Sole sotto −12°».

## Tutte le pagine -- Il file della pagina che non arriva (passo 6.17.1, 21/11)

- **Uno stato che le tavole non disegnano**: una pagina si scarica quando la si apre (passo 6.17);
  se il suo file non arriva due volte nel minuto, al posto della pagina c'e' l'`Avviso` di pagina
  della v58 con segno «!», «Questa pagina non si è caricata», «Può succedere se la rete si è
  interrotta o l'app è stata aggiornata.» e «Riprova», che ricarica l'app (testo di Marco 21/11).
  Il telaio resta. Prima: pagina bianca.
- **La finestra dell'oggetto** (dalla ricerca e dagli oggetti di *Le notti*): se il suo file non
  arriva, gli stessi testi stanno in una `Finestra` della v58, stretta, col segno «!», la x e
  «Riprova», sopra la pagina; si chiude con la x, Esc o fuori. Prima: non succedeva nulla.
- **Il primo avvio** (il file del Wizard): senza telaio, lo stesso `Avviso` sta nella colonna del
  primo avvio, come «non risponde» (`appErr`, Primo avvio.dc.html). Prima: pagina bianca.

## Meteo -- Sul foglio nuovo (44.3.2.5, 20/12)

Dalla tavola `Meteo.dc.html` (v139 a 18cc36c8), tutta la pagina desktop: testa, menu del
modello, Aggiorna, La notte (grafico coi pezzi di `grafico.js`, legenda, scala), Come va, Le
misure con la `CardMeteo` della tavola, Altre misure, Campionamento, il racconto della notte con
`Eventi`, lo Scheletro. Testi come la tavola, al posto di quelli della v82: «Non valutabile:
nuvole incomplete.», «Tendenza: senza dettaglio orario.», «Niente buio: ore col Sole sotto
l'orizzonte.», «9 fattori, i più gravi prima», «16 eventi», «nel buio» sotto Le misure della
notte, «tendenza» sopra le notti di tendenza (anche nella `Striscia` delle altre pagine), la riga
della tendenza senza «Dalla quarta notte… meno affidabile». Restano diversi:
- **«ora locale del sito» nella riga della previsione.** Tavola: solo il modello e l'ora. App: in
  piu' «ora locale del sito». Perche': ogni ora della pagina e' nel fuso del sito, non in quello
  del computer (CLAUDE.md, «le date portano il fuso»): chi guarda un sito lontano lo deve sapere.
- **Le righe del racconto non sono link.** Tavola (`componenti/Eventi.dc.html` 15): ogni riga e'
  `<a href="#" role="listitem">`, un link che dice di essere una voce d'elenco. App: la riga e'
  una voce d'elenco senza `href`, premibile col suo gesto; con l'`href` la prova di
  accessibilita' fallisce (ruolo in conflitto). Una riga premibile si raggiunge col tasto Tab e si
  preme con Invio o Spazio, come farebbe il link. Difetto della tavola corretto.
- **Il piede con le fonti resta.** Tavola: nessun piede. App: le fonti col testo che i servizi
  chiedono (Open-Meteo CC BY 4.0, Meteoblue, Copernicus). Perche': la licenza CC BY obbliga a
  citare la fonte.
- **La riga sopra il grafico senza mouse.** Tavola: sempre «Passa sul grafico…». App: su uno
  schermo senza mouse, anche desktop, «Tocca il grafico o le barrette per vedere un'ora». Perche':
  senza mouse il passaggio non c'e'.
- **Il numero grande** ha sempre la misura della tavola (`al-testo--numero-enorme`): la
  differenza 64 / 44 px fra verdetto e parola sola e' tolta.
- **La chiave delle fasce** e' una sola con la Dashboard e mostra solo le fasce della notte, come
  la tavola Meteo.
- **La legenda** non disegna il riquadro della nota quando la voce non ne ha; la tavola lo lascia
  vuoto.
- **Il menu del modello** dice `aria-haspopup="true"`: le voci sono risposte (`radio`) della
  `PillolaScelta`, non un `menu` con `menuitem`.
- **Il telefono resta quello della v76** (`MeteoTelefono`, `MeteoNotteTelefono`,
  `MeteoMisureTelefono`, `MeteoCieloTelefono`, `MeteoEventiTelefono`, `CardMeteoTelefono`):
  stessi dati del desktop, fino al passo 48.

## Meteo -- La pagina (passo 13, tavola v82, 23/11)

- **Il racconto della notte** (Meteo.dc.html 61-66, 462-499): portato al passo 13.1, testi della
  tavola. Differenze: (1) i pianeti sono quelli veri dell'effemeride, non i quattro simulati;
  (2) la culminazione da 30 gradi e' una costante (`events.PLANET_TOP_MIN_DEG`), non
  l'Impostazione `planner.altS`, che non c'e' ancora; (3) la soglia della Luna dice i gradi
  dell'Impostazione «Luna sopra», 0 per l'orizzonte; (4) la pioggia e la condensa si cercano su
  tutte le ore disegnate, poi si tagliano dal tramonto all'alba, come la tavola; (5) senza
  racconto restano i fatti della riga 511: nella notte di tendenza solo «Buio», come la tavola
  (la Trasparenza della notte non c'e', la tendenza non legge le ore). Prima: niente fatti;
  (6) dove il Sole non tramonta o non sorge (oltre il circolo polare) la tavola non dice nulla: il
  racconto va da un capo all'altro delle ore disegnate, e puo' dire un pianeta che sorge di
  giorno; (7) toccare un evento accende solo quella riga, come la tavola (`hover === e.at`);
  raffiche intere, come le misure della tavola (`dec: 0`); la condensa col suo decimale (passo 15).
- **Il campionamento dei setup** (righe 80-83, 152, 440; passo 14, 24/11): portato con le scale
  vere dei setup, i piu' usati prima. In piu' della tavola, per decisione di Marco: la seconda
  pillola «seeing buono / incerto / non adatto» (rispetto al limite del setup, ADR 0039) e la nota
  «limite del setup {F}″», o «seeing: manca …» senza apertura; sul telefono il limite e' una riga
  sotto «scala · ottimo con seeing fra…» e le due pillole stanno una sopra l'altra (richiesta a Design in
  `per-design.md`). Il nome di un setup senza nome e' «ottica · camera», come la tavola.
- **Il Sole** (righe 98-101, 210-235; passo 46.11, 30/12/2026): i sette giorni ci sono, al posto di
  «Sole non disponibile». Diversi dalla tavola, per scelta di Marco: «di giorno», dall'alba al
  tramonto, al posto di «col Sole alto»; ore buone da 70 di Trasparenza, non da 60; il verdetto
  dell'ora migliore. Diversi per altro: «I prossimi giorni» in testa (la tavola lascia «Le prossime
  notti»); il primo giorno e' oggi finche' il Sole e' su; la linea della Trasparenza c'e'; il vento a
  700 hPa senza il confronto, che e' fatto di notti; nella tendenza niente riga «Sole» fra i fattori,
  ripeteva il fatto sotto; dove il Sole non tramonta o non sorge la scelta dell'obiettivo resta.
  A schermo, sulla stessa carta: (1) fra i fatti c'e' anche «Trasparenza del giorno 32/100», la media:
  il verdetto e' dell'ora migliore; (2) sopra il numero «Ore buone · giorno di giovedì 31», e in
  tendenza «Ore di Sole · giorno di …», non solo «Giorno di …»: dice cosa conta il numero; (3) la
  tendenza in ore e minuti, «8 h 48», non «11 ore»: e' una durata, non un conto di ore intere;
  (4) sotto il numero «dalle 08:00 alle 11:00» coi minuti e senza «6 ore», che ripeteva il numero;
  (5) la nuvoletta tiene la riga «Cielo» con la parola dell'ora; (6) la chiave delle fasce comincia
  dal giorno, come quella della notte, non dal crepuscolo nautico; (7) il grafico va dall'ora prima
  dell'alba civile a quella dopo il crepuscolo, non fisso 06-20: sotto, le ore pari che contiene
  (sul telefono ogni quattro), ognuna al suo posto. La notte di tendenza resta senza ore sotto il
  grafico: la previsione non le porta, e la notte non ha la curva del Sole da cui leggerle.
- **Il grafico a ore, non a quarti d'ora** (righe 337-338, 538): la tavola interpola le ore a 57
  punti; l'app disegna le ore che il backend scrive e il filo si sposta di un'ora (una lettura non
  calcola). Le fasce del crepuscolo invece sono al minuto, scritte con la previsione (`sky_bands`).
- **Il buio nautico** (riga 516, Oslo): dove manca il buio astronomico l'app conta le ore col
  Sole sotto -12 (ADR 0035, 19/11, piu' recente della tavola) e lo dice in gradi: «ore di posa col Sole sotto −12°»,
  nei fatti «Sole sotto −12° 22:10-03:20 · mai buio astronomico» (Marco 23/11 e 10/12, Issue #141). Senza nemmeno quello,
  il testo della tavola «col Sole sotto l'orizzonte», nei fatti «mai sotto −12°» (testo nuovo).
- **«decide il verdetto»** (righe 53-54, 119): blocco che la tavola non riempie mai (`verdict:
  null`, riga 448): non portato; il verdetto sta nel numero grande.
- **«Non disponibile» di una misura**: vale il testo della pagina (riga 416, «Il servizio non ha
  mandato questa misura per la notte: torna col prossimo aggiornamento.») su quello del componente
  (CardMeteo.dc.html 63, «Non tutti i modelli danno la visibilità.»).
- **La Luna negli altri fattori**: «Luna» e accanto «al 55% dalle 23:00 · banda larga fino alle
  23:00», senza ripetere «Luna»; sotto il numero grande la frase intera della tavola.
- **Le ore nel dettaglio del telefono** (riga 142, scritte a mano 18 21 01 05 07): cinque ore a
  passo uguale fra le ore disegnate della notte.
- **La frase Copernicus** in inglese come la tavola (riga 86); prima l'app la traduceva.
- **Errore dell'app**: «AstroLog non risponde, riprova» con Riprova nella pagina, non nel telaio.
- **Ore e picchi con i minuti** (righe 375, 384): la tavola scrive «picco 40% alle 05» e «dalle 04
  alle 06»; l'app «picco 54% tra le 19:00 e le 20:00» e «dalle 19:00 alle 21:00», come la carta
  della Dashboard (CardMeteo v79, «picco 40% tra le 05 e le 06») e il resto dell'app (l'ora del
  posto sempre con i minuti): una forma sola per Meteo e Dashboard.
- **Condensa e temperatura: la minima, non la media** (righe 383, 386): il backend scrive il
  valore piu' freddo della notte (contratto meteo, «il freddo al suo minimo»), perche' la condensa
  si decide sull'ora peggiore; la riga sotto lo dice («minimo di temperatura meno punto di
  rugiada», «minima nel buio»).
- **Condensa di Beysens** (passo 15, Marco 24/11): la tavola v82 ha la soglia fissa di 3 gradi;
  l'app ha una soglia per ora (nuvole, vento, quota). Lo scarto ha un decimale (la tavola
  interi), anche nell'evento del racconto; sotto il valore «sotto la soglia di 4,9 °C dalle 22:00» o «mai sotto la soglia, al
  più 4,9 °C»; senza quota del sito, accanto a «minimo di temperatura meno punto di rugiada»,
  «quota del sito non disponibile: soglia calcolata al livello del mare», senza il link alle
  Impostazioni del sito (chiesto a Design: la nota della carta e' solo testo). Con la condensa
  accesa a destra, la soglia e' una linea tratteggiata `--prot-tenue` «Soglia di rugiada», con la
  sua voce in legenda e la sua riga nel lettore dell'ora: la tavola non la disegna.
- **La barretta delle ore fuori dal buio nella notte scelta** della striscia: grigia come le altre
  (`--carta-2`), non `rgba(inchiostro,.25)`; minuzia del componente Striscia, a Design se conta.

## Difetti delle tavole corretti dopo l'audit (1/12)

- **Luna piena dell'oggetto.** Tavola: 31′ (`Riepilogo.dc.html` 132). App: la Luna del campo di
  Attrezzatura, 1896″ (`units.MOON_DIAMETER_DEG`): una Luna sola. Un oggetto di 28′ e' «meno della
  Luna piena», non «come».
- **Nuvole accanto alla parola del cielo.** Tavola: la media arrotondata (`soglie.js` 179,
  «Nuvole sparse, in media 0%» a 0,3%). App: il numero resta dal lato della sua classe WMO
  (`verdict.shown_cloud_pct`): 1% e 99%, 0 e 100 solo a cielo nudo o pieno.
- **Trasparenza della notte e dei tratti del verdetto.** Il verdetto legge il valore vero (69,97 e'
  «incerta», ADR 0034, come la tavola in `soglie.js` 194); il numero, intero come a schermo, resta
  dal suo lato: «69», non «70» (`score.shown_clarity`).

## Selezione dei frame -- La pagina senza anteprima (passo 40.1 C4, tavola v82, 1/12)

- **Anteprima del frame**: portata nel C5b, differenze nella sezione sotto.
- **Il calendario** va di mese in mese fra i mesi con frame (la tavola mostra un mese solo,
  frecce spente) e parte dall'ultima notte con frame.
- **Dispersione.** Tavola: 1,4826 MAD. App: Qn (ADR 0039), sempre «rispetto al gruppo» a schermo.
  Una riga dalla mediana tace anche coi valori tutti uguali, «tace: i frame del gruppo hanno tutti
  lo stesso valore» (Marco 1/12).
- **Il gruppo** porta anche offset e binning (ADR 0050): linguette «L · offset 30», «L · bin 2»
  quando un filtro ne ha due (chiesto a Design).
- **Le soglie della pagina** sono del gruppo del frame nel riquadro quando il suo setup e' quello
  scelto (tavola: il primo gruppo del setup): con due oggetti nella stessa linguetta, ognuno si
  cambia guardando un suo frame.
- **«scarta N» del titolo delle soglie** conta tutto il gruppo, ogni notte (la tavola le sole notti
  scelte): le soglie valgono per il gruppo intero.
- **Annulla** riprende le scelte a mano (Scarta, Tieni, Torna alle soglie) degli ultimi 30 gesti
  di questa visita; non disfa Applica ne' gli spostamenti, che hanno Riporta indietro.
- **Spostamento lento.** La barra c'e' quando i frame sono piu' di 10: avanza a lotti di 10; il
  testo non nomina la cartella lenta («Condivisa/Astro risponde piano» della tavola: l'app non sa
  quale disco e' lento).
- **Errori dei file.** Oltre ai tre della tavola (sola lettura, disco staccato, file aperto):
  «c'e' gia' un file», «altro disco», «file non piu' al suo posto», «cestino cambiato» (Marco 1/12).
  «Il disco … non risponde» nomina la cartella, non il nome del disco.
- **La formula** la legge il backend (`selection/formula.py`): le differenze di grammatica sono in
  `selezione.md` («La formula»).
- **«Dati simulati»** via dal sottotitolo.
- **SNR coi decimali.** Tavola: intero (393). App: l'SNR della PSF misurato sta sotto 1 (0,136):
  tre decimali sotto 10, uno fino a 100, intero oltre.
- **Cartelle col percorso intero** della radice (la tavola mostra nomi corti come «Esterno/Astro»):
  l'app non sa dare un nome corto a una cartella.
- **Formula che non si legge**: la bozza non la prende (contratto), quindi niente «! modifiche da
  applicare» finche' non si legge; l'errore a schermo e' quello della tavola.

## Selezione dei frame -- L'anteprima del frame (passo 40.1 C5b, tavola v82, 1/12)

Tavola `Selezione dei frame.dc.html` 108-115 (riquadro), 125-126 (stretch), 560-586 (schermo
intero e logica `PV`); ADR 0051.
- **L'immagine** e' il frame vero (WebP scritto da chi misura), non il cielo simulato: via
  l'etichetta «frame simulato» e il fondo calcolato dalla luminosita'. L'etichetta per chi ascolta
  e' «Anteprima di <file>» (la tavola contava stelle e fondo simulati).
- **La forma del riquadro** e' 3:2 come la tavola dal 20/12 (sezione «sul foglio nuovo»).
- **Centro e angoli** vengono da un foglio solo di nove ritagli al 100 % (ADR 0051): il centro e'
  la cella di mezzo. Esistono solo con lo stretch per frame (Marco 1/12): sceglierli passa a «Per
  frame», e «Stretch uguale per tutti» torna a «Intero».
- **Lo stretch** e' quello di Siril (`autostretch`, canali slegati, come lo STF; Marco 1/12). <!-- software-ok -->
- **Stati che la tavola non ha** (Marco 1/12): «Questo frame non ha anteprima: <motivo>. Si scarta
  e si tiene lo stesso.» (file compresso (.fz), colori non R G B, file illeggibile, file non
  trovato); lo stretch uguale non ancora scritto mette al posto del riquadro «L'anteprima con lo
  stretch uguale per tutti arriva a fine giro.», senza i tondi (centro e angoli vogliono «Per
  frame», che resta li' sotto). «L'anteprima del frame arriva dopo…» della tavola
  resta per il frame non ancora misurato, e per la foto che la riga dice scritta ma la rotta non
  da' (cartella delle anteprime svuotata, errore): il giro dopo la riscrive. Lo schermo intero,
  che nella tavola ha sempre la foto, dice gli stessi testi al posto della foto, senza i tondi.

## Impostazioni -- Selezione dei frame e ingresso dalle Notti (passo 40.1 C4c, tavola v82, 1/12)

Tavola `Impostazioni.dc.html` (desktop 151-172, telefono 360-381, logica 706-725), `soglie.js`
128-147; `componenti/MisureFrame.dc.html` 36 e `Riepilogo.dc.html` 188 per il tondo.
- **Altezza.** Tavola: fonte «massa d'aria 2 (AAVSO), come il Planner». App: «come il Planner (di
  fabbrica 30°, massa d'aria 2, AAVSO)»: la soglia segue l'Impostazione, e a 20° la massa d'aria
  e' 2,9 (Issue #141, 10/12/2026).
- **Confronti.** Tavola: le quattro voci in ogni riga. App: le quattro ci sono (stessa larghezza,
  stessa colonna), ma Eccentricita' ha spente `<` e `≤` (solo verso l'alto, DECISIONI v63 2.2).
- **Unita' nella fonte** senza spazio («< 30°», «> 65%»), come in italiano; la tavola «30 °».
- **Rimetti** riporta anche cio' che e' scritto e non salvato (una formula che non si legge).
- **Formula.** Tavola: parte con «FWHM / SNR > 0,012» spenta. App: vuota, la stessa frase come
  segnaposto: nessuna formula finche' l'utente non la scrive. Una formula che non si legge non si
  salva e dice perche', coi testi della Selezione (la tavola salvava tutto).
- **Il gruppo** porta offset e binning (ADR 0050): «(oggetto, tempo di posa, guadagno, offset e
  binning)» nel sotto-titolo e in «Come funzionano».
- **Fondo cielo.** Tavola: «…, spenta · spenta: cambia con la Luna». App: il secondo «spenta» via
  (errore evidente della tavola: la partenza lo dice gia').
- **Setup.** Tavola: nome corto nella tendina («FRA400 + 2600MM»), intero sotto. App: il nome
  del setup in tutti e due (l'app ne ha uno solo). I setup sono quelli con un gruppo della
  Selezione, cioe' con light originali (anche non ancora misurati); senza: «Nessun setup con
  frame misurati…» (Marco 1/12; la tavola non ha lo stato vuoto).
- **Valore lasciando il campo**: si salva quando si esce dal campo (la tavola a ogni tasto).
- **Il tondo ↗ accanto a «Frame per frame»** c'e' solo nella finestra della notte (come la tavola,
  `T.notte`) e porta la Selezione su quella notte.

## Da confermare -- La proposta dal nome del file (passo 41.1, 2/12)

- **Frame senza nome.** La tavola non ha voci da cliccare su questa scheda. Nell'app, se tutti i file
  del gruppo dicono nel nome lo stesso oggetto del catalogo (forma ASIAIR), la scheda lo propone
  come prima voce, con la nota «dal nome del file» (Marco 2/12). «Oggetti nel campo» resta
  «Nessun oggetto trovato», perche' la proposta non viene dal cielo.
- **Metodo.** C'e' una voce nuova: «metodo: nome del file» (Marco 2/12). La porta un oggetto mobile
  letto dal nome del file (`Light_12P_...`). Oggi non si vede: il metodo compare solo nelle schede
  in dubbio, e quell'oggetto ha fiducia alta. Si vedra' dove gli oggetti identificati mostreranno il
  metodo.

## Da confermare -- Un nome di due oggetti (passo 45.0.1.4, 28/12)

- **Le proposte.** Tavola: solo gli oggetti nel campo. App: senza cielo, un nome che vuol dire due
  oggetti (`Abell 31`) li propone tutti e due, con la nota «nebulosa planetaria, dal nome nei file».
  Perche': la sigla da sola non li distingue, il tipo si'.

## Da confermare -- La Luna e i pianeti nel campo (passo 41.3, 2/12)

- **Metodo.** C'e' una voce nuova: «metodo: plate solving ed effemeridi» (Marco 2/12). La porta un
  oggetto che e' la Luna o un pianeta, il cui centro cade nel campo risolto. Si vede sulla scheda
  quando l'app dubita: la Luna calcolata dalla casa, o un oggetto del catalogo anche lui nel campo.
- **Prima voce.** La tavola non ha un corpo del Sistema solare. Nell'app, sulla scheda in dubbio di
  un corpo, la prima voce e' il corpo stesso (*Luna*, «nell'inquadratura»), seguita dai candidati
  del catalogo. Il nome e' nella lingua dell'app (Marco 2/12).

## Da confermare -- Cerca online (passo 41.5, 3/12)

- **Il blocco non e' disegnato.** La tavola di Da confermare non ha la ricerca online: l'app la
  mette sopra le scelte della scheda di un nome fuori catalogo e senza cielo, col pulsante a testo
  delle altre pagine e le note della scheda (voce in `per-design.md`).
- **Parole dal Planner, riga piu' corta.** Le frasi vengono dalla tavola del Planner (727-729), ma
  la riga dei dettagli non ha costellazione ne' dimensioni («galassia · RA 22h 42m · Dec +20° 00′»):
  Sesame non le da'. Il nome e' quello della scheda seguito da quello di Sesame, non un nome proprio.
- **Testi nuovi** (Marco 3/12): «Cerca online», «Manda solo il nome al CDS di Strasburgo.», «Usa
  queste coordinate», «Senza rete: riprova più tardi.», «trovato online come …».

## Da confermare e Scansioni -- Frame senza file (passo 46.13.4, 1/1/2027)

- **Sezione in piu'.** Tavola: non c'e'. App (Marco 1/1/2027): «Frame senza file», prima dei Mosaici,
  coi pezzi delle altre domande: «12 frame di M 31 non ci sono più. Tolgo anche le loro ore?», Sì / No.
- **Riga in piu' nella carta di una scansione.** Tavola: non c'e'. App: «Non più nella cartella · 2 file»,
  solo quando ce ne sono.

## Da confermare -- Strumenti duplicati di ogni genere (passo 42.1, 5/12)

- **La prova, riga «Genere».** Tavola: tre righe, «Simile a», «Sensore», «Altri frame»
  (`Da confermare.dc.html` 318). App: in cima una quarta, «Genere» (es. «focheggiatore»); il
  «Sensore» solo per le camere. Perche': ora si chiedono anche ottiche, montature, ruote,
  focheggiatori e camere di guida, e due pezzi con lo stesso nome possono essere di generi diversi
  (Marco 5/12). Voce in `per-design.md`.
- **La frase della sezione.** Tavola: «Strumenti con nome simile e stesse caratteristiche: ...»
  (303). App: «Strumenti dello stesso genere con nome quasi uguale (e, per le camere, stesso
  sensore): possono essere lo stesso strumento rilevato da due programmi. L'unione non è
  reversibile.» (Marco 5/12). Perche': fuori dalle camere non c'e' un sensore che provi.

## Progetti -- La pagina (passo 44 C3b, tavola v82, 6/12)

Elenco a gruppi, scheda, Modifica, Elimina, mosaico, Le notti col calendario, Le misure, sulle
classi `al-prog__` (`Progetti.dc.html` 13-104). Restano diverse dalla tavola:
- **Il Piano della notte.** Tavola: «nel piano stanotte · {fascia}», riga «Stanotte», «Aggiungi al
  piano ↗», «Apri il piano ↗» (191, 233, 257). App: niente. Perche': il Piano non c'e' (44.2).
- **Reinquadra e «Apri il Planner».** Tavola: aprono il Planner coi parametri del progetto (234,
  23). App: `/planner?p={id}` e `/planner`, che dicono «in arrivo». Perche': il Planner e' 44.2.
- **La miniatura.** Tavola: immagine DSS2 da hips2fits col rettangolo del campo (225-229, 293).
  App (20/12): la foto dell'Archivio dello stesso oggetto con ottica e camera del setup
  (`picture` della scheda), se l'utente l'ha messa e il progetto e' finito (in corso l'oggetto
  esce dall'Archivio, e il suo posto foto non si legge); senza, il fondo del cielo; sopra la scritta
  «{c} × {r} · rotazione {rot}°». Perche': l'app non scarica immagini del cielo (nessuna rotta
  verso hips2fits nel backend) e la scheda non porta il campo del setup in gradi, che servirebbe
  al rettangolo.
- **Prima scansione.** Tavola: Finiti «dalla prima scansione · {mese anno}», «Finito · dalla prima
  scansione», nota dei Finiti «… o dalla prima scansione» (189, 191, 230). App: nota «segnati come
  finiti», nessun finito dalla prima scansione. Perche': Finito resta in Archivio e non diventa un
  progetto (DECISIONI 131, 286; Marco 6/12); la carta e «dalla prima scansione · obiettivo da
  scrivere» ci sono dal 44.1.
- **Ordine «Data».** Tavola: non ordina (`ordF` torna 0, 214), il commento dice «per data
  dell'ultima notte» (210). App: ultima notte piu' recente in cima. Errore della tavola: a Design.
- **Sottotitolo.** Tavola: «… del Sistema solare · ultima scansione oggi, 07:12» (308). App:
  «{n} progetti, {n} in corso». Perche': Sistema solare fuori; l'ultima scansione la dice gia' il
  telaio.
- **Le misure.** Tavola: «non giudicabile su questo setup», SQM contro il Bortle del sito (253,
  255). App: FWHM ″ e px col campionamento (ADR 0022), eccentricita', SQM, senza giudizio.
  Perche': niente giudizi FWHM (DECISIONI v77 n.11); le notti di un progetto possono essere di
  siti diversi, come la finestra dell'oggetto.
- **«con l'orizzonte di {sito}».** Tavola: sotto la prossima notte (259). App: niente. Perche':
  l'orizzonte del sito arriva col 44.2.
- **Testi che la tavola non ha** (Marco 6/12): «mai nei mesi buoni», «In attesa · mai nei mesi
  buoni», «Nessun mese buono»; «Nessun sito» · «Senza sito di casa i mesi buoni non si sanno:
  solo In corso e Finiti.» · «Aggiungi sito»; «Fermo da meno di un mese»; «nessuna entro un anno»
  per la prossima notte. Mio, da confermare a schermo: «Nessun frame misurato ancora.» quando le
  ore ci sono ma nessun frame ha misure (la tavola ha solo «Le misure arrivano con i primi frame.»).
- **Scheda sul telefono.** Tavola: «da scegliere» fra Com'era, A · Affiancata, B · Carosello
  (Progetti stati 21). App: A, la partenza della tavola.

## Impostazioni -- Planner (passo 44 C3c, tavola v82, 6/12)

Tavola `Impostazioni.dc.html` (desktop 191-212, telefono 400-421, logica 610-664). L'app porta le
quattro soglie, Luna per oggetto e il crepuscolo; partenze, misure e scelte dal backend
(`config.KEYS`, `SettingsOut.factory`). Restano diverse dalla tavola:
- **Righe fuori dalla carta Planner.** Tavola: altezza di pianeti, Luna e Sole, ADC, Macchia
  Rossa (tre righe). App: niente. Perche': le usa il Sistema solare (45.1), che non c'e'. Le tre
  righe Progetto nuovo ci sono dal 44.3 C6d.
- **Ore del progetto nuovo a mezz'ore** (44.3 C6d). Tavola: tiene il decimale scritto. App:
  10,3 h parte come 10,5 h e il campo lo mostra. Perche': Crea divide le ore a mezz'ore e il
  backend rifiuta un valore fuori passo (`config.STEPS`).
- **Carte Ricerca e Tempi della notte; Altezza massima e Pausa.** Tavola: ci sono. App: niente
  nel Planner. Perche': Ricerca e Altezza massima le legge solo cio' che non c'e' ancora; i tempi
  e la pausa del flip stanno nella carta «Piano della notte» di N.I.N.A. (44.4.2.2). Il sottotitolo della linguetta perde
  «e tempi della notte» («soglie, con la fonte»), quello della Notte del piano diventa
  «crepuscolo».
- **La curva della Luna per oggetto.** Tavola: distanza richiesta lungo il mese, «stanotte
  servono …» (dati simulati). App: niente. Perche': la distanza di stanotte deve arrivare
  dall'API (/tonight non la da' ancora), il componente non calcola.
- **Nota della Luna per oggetto.** Tavola: «Sotto −5° la Luna non conta.» fisso. App: l'altezza
  scelta in Impostazioni › Luna («Sotto l'orizzonte …»), che e' quella che il backend usa.
  Errore della tavola: a Design.
- **Errore dei campi della Luna.** Tavola: «Un numero.». App: «Un numero da 0 a 180.» / «da 1 a
  15», le misure del backend. A Design.
- **Ore in ore, salvate in minuti.** Durata minima e ore del 15 si scrivono in ore come la tavola
  (0,25-12 h) e partono in minuti, arrotondati al minuto (1,33 h sono 80 minuti).
- **Adatti al mio setup** (45.0.1.1). Tavola: niente. App: la riga «Adatti al mio setup: grandi almeno, sul
  lato corto del campo», di partenza 10 %. Perche': e' la soglia del filtro di «Cosa c'e' qui» (`carta.md`).
- **Valore lasciando il campo**: si salva uscendo dal campo o con Invio (la tavola a ogni tasto).

## Da confermare, Dashboard, Progetti -- Progetti dall'archivio (passo 44.1, tavola v72, 6/12)

- **«file letti».** Tavola Dashboard 22: «18 430 file letti, 212 notti», sempre. App: i file della
  ricevuta della prima lettura e le notti dell'archivio, solo finche' l'ultima lettura e' la prima;
  dopo una lettura nuova la riga tace (i file letti sarebbero quelli dell'ultima).
- **«Tutti finiti» in Dashboard e Progetti.** Tavola: chiude solo la carta (`fineDopo`, 620). App:
  scrive Finito su tutte le coppie senza risposta e la domanda si chiude, come dice il bottone.
- **«Decido dopo» in Da confermare.** Tavola v139: chiude la sezione nello stato della pagina; la
  sezione chiusa ha la pillola «○ decidi dopo» in forma «senza risposta» e l'indice dice «decidi
  dopo» (270, 288). App: lo scrive (`offers_later_at`, ADR 0052 del 6/12), cosi' vale anche per
  le carte e dopo un riavvio, con «Riapri». Pillola e indice come la tavola dal 19/12: la v128
  (13/12) e' piu' recente della decisione del 6/12, che riguarda dove si scrive, non come si
  mostra.
- **Telefono.** Tavola: la sezione fra i tipi, un caso alla volta. App: la sezione e' una domanda
  sola su tante righe, tutte insieme, senza «caso 1 di N».
- **Mosaici e corpi mobili.** Tavola: non li distingue. App: fuori dalla domanda (un campo solo
  dividerebbe i pannelli; un corpo mobile non ha un progetto fisso).
- **Gesto nell'Archivio.** Tavola: non c'e'. App: niente, chiesto a Design (per-design.md, 6/12).

## Impostazioni -- L'orizzonte del sito (passo 44.2, tavola v82, 6/12)

Tavola `Impostazioni.dc.html` (riga di *Il sito* 51-58 e 254-261, carta 79-90 e 282-288, logica
476-488 e 680-705).
- **Come si legge il file.** Tavola (`dati.js`, `leggiOrizzonte`): chiude il giro fra l'ultimo e
  il primo punto, la virgola separa, ogni numero passa. App: come N.I.N.A. (`CustomHorizon.cs`):
  senza 0 e 360 il punto piu' vicino a un bordo li chiude tutti e due; righe con NaN, azimut
  fuori da 0-360 o altezza fuori da ±90 saltate. Perche': principio 1, il programma che l'utente
  usa decide il formato.
- **«importato il 19 ottobre 2026».** App: il giorno breve dell'app («19 ott 2026»), e anche
  «importato ieri» oltre a «oggi».
- **File troppo grande** (oltre 256 KiB): tavola non lo prevede; app: lo stesso avviso del file che
  non si legge.
- **File che non si legge con un orizzonte gia' importato** (Sostituisci, poi un file rotto).
  Tavola: l'orizzonte sparisce, «Importa file» e «Nessun orizzonte…» nella carta. App: resta
  quello di prima e conta per i progetti, quindi la riga ne tiene nome e punti accanto all'avviso,
  con Sostituisci e Togli, e la carta ne disegna la sagoma. Perche': un import fallito non toglie
  cio' che c'era.
- **«Profilo d'esempio: dati simulati.»** fuori: il profilo e' quello del file.
- **Senza altezza minima letta** (Impostazioni non ancora arrivate): niente cerchio tratteggiato
  ne' tratto spesso finche' non arriva.

### Bordo basso e bordo alto (passo 44.5.1, tavola v139, 23/12)

Tavola `Impostazioni.dc.html` 52-66, 87-103, 280-310, 500-534; `dati.js` 68-84.
- **Arco del bordo alto.** Tavola: l'arco piu' corto che contiene i punti, il vuoto piu' largo e'
  libero. App: due punti si uniscono fino a mezzo giro. Perche': con la tavola un cortile misurato
  tutto intorno resta con un buco, e un balcone oltre 180° mette il tetto dalla parte opposta.
- **Bordo basso a cavallo del nord.** Tavola: come il `.hrz`. App: la retta fra l'ultimo e il primo
  punto. Perche': un parapetto a nord farebbe un gradino a 0°.
- **Margine e altezza minima nella lettura.** Tavola: il margine si somma anche all'altezza minima
  («va da 32°»), nei conti no. App: mai. Perche': la lettura dice cio' che i conti usano.
- **«· bordo basso» accanto a «righe · importato»** fuori: la riga sotto lo dice gia'. Tabella
  illeggibile: aggiunto «almeno due per bordo», il motivo piu' facile da sbagliare.
- **Riga della tabella importata.** Tavola: chiude con «· N in uso». App: con la data, «· importato
  oggi», come il `.hrz`. Perche': i punti di ogni bordo sono gia' scritti li' accanto.
- **Avviso della tabella illeggibile.** Tavola: testo rosso senza fondo, e via la nota «Solo .hrz:
  niente bordo alto.». App: il riquadro giallo del `.hrz` illeggibile, e la nota resta. Perche': lo
  stesso errore ha un aspetto solo, e il `.hrz` conta ancora da solo.
- **Margine fuori da 0-45°.** Tavola: nessun limite. App: «✕ Un numero da 0 a 45.» e non si salva.
  Perche': il limite e' in `sito.md`.
- **«segnato il {giorno}» di ogni punto** fuori: la tabella non porta la data.
- **Togli spento sugli ultimi due punti di un bordo**, col perche' nel titolo. Tavola: il bordo sparisce.
- **Nessun cielo utile** (bordo alto sotto il basso, o stipite a 90°): la tavola scrive un intervallo
  rovesciato, o «libero fino allo zenit».
- **Telefono**: gli stessi pezzi; la tavola v139 e' solo desktop.

## Planner -- la cupola (passo 45.0.3, tavola v139 `Planner` e `cupola.js`, 28/12)

Marco ha scelto il «dopo» su un confronto col disegno della tavola (28/12/2026). Contratto: `carta.md`, *A schermo*.
- **Cupola.** Tavola: trasparente, le due meta' sovrapposte, vista da sud. App: la meta' davanti aperta, voltata dove
  passano i pianeti o verso i primi della lista.
- **Scheda.** Tavola: sopra il cielo, accanto alla lista. App: al posto della lista, «← Lista» e «Pianifica» in testa.
- **«Stanotte · Le mie riprese».** Tavola: un comando sul cielo oltre alla lista. App: solo la lista.
- **Oggetto scelto.** Tavola: una linea dallo zenit all'orizzonte. App: il percorso della notte con le ore.
- **Altezza minima.** Tavola: non c'e'. App: un cerchio, che si spegne da «Mostra».
- **Numeri.** Tavola: su tutte le righe aperte, ammucchiati. App: sulle prime 12, un puntino dove si coprono.
- **Colori e legenda.** Tavola: sei tipi. App: i nove gruppi della foto (Marco 27/12), con «Quanti oggetti» e i
  cataloghi in «Mostra».
- **Lista e ricerca.** Tavola: aprono Aladin dopo il volo. App: aprono la scheda; volo e inquadratura sono di
  «Pianifica». Pianeti, stelle e costellazioni non si cercano ancora: Sistema solare e' il 45.1.
- **Righe della ricerca.** Tavola: l'altezza a destra. App: no, la dice la scheda.
- **Righe sotto l'orizzonte.** Tavola: spente. App: la pillola «sotto»; la riga si tocca.
- **Nomi di stelle da dentro.** Tavola: 65, tutti. App: 426, i piu' luminosi per primi, tutti solo da vicino.
- **Barra dell'ora.** Tavola: tagliata a 900 px di altezza. App: il cielo si accorcia e la barra si vede intera.

## Planner -- Cielo profondo, il modo Cielo senza carta (passo 44.3 C6b, tavola v84, 7/12)

Tavola `Planner.dc.html` (desktop 17-120 e 252-256, telefono 267-346), `CieloCriteri`,
`CieloLista` (`CieloNotte` tolto il 18/12, passo 44.3.2.8.2). Brief a Design: `per-design.md`, «Planner › Cielo profondo senza carta».
- **La carta del cielo, sul telefono.** Tavola: cupola, barra dell'ora, pillola «alle {hh}». App: il fondo del cielo
  vuoto con ricerca, lista e scheda, che dice il punto piu' alto della notte. Perche': il telefono e' il passo 44.3.2.11.
- **I modi.** Tavola: Cielo profondo, Sistema solare, Eventi. App: le tre voci, le ultime due
  spente sul telefono (passo 48); niente nota «il piano si apre sull'immagine di Aladin».
- **Criteri, la Luna.** Tavola: la Luna esclude l'oggetto, con la nota «Stanotte Luna al N%: oltre
  …» e il riassunto «, oltre N°». App: la Luna per banda del contratto (ore col buio senza Luna,
  `planner.md`, «Trova»), senza la nota e senza i gradi nel riassunto. Perche': il contratto vince
  sulla tavola (C3b, 7/12); i gradi per banda non sono nella risposta della lista.
- **Criteri, «Entra nel campo di {setup}».** App: non ancora; arriva col setup del piano (C6c).
- **Scheda dell'oggetto.** Tavola: pallino colorato del tipo; «Le mie riprese · dati simulati» con
  la barra dei filtri. App: niente pallino (l'API non dice il gruppo del tipo); le ore e i frame
  senza la barra (la lista non da' le ore per filtro). «Archivio ↗» apre l'Archivio cercando il
  nome. «Pianifica» apre il piano (C6c).
- **Testi nuovi** (la tavola non li ha): «Caricamento…»; «Il cielo di
  stanotte è in preparazione: le ore arrivano fra poco.» e «Soglie cambiate: le ore si stanno
  riscrivendo.» (lista in preparazione o vecchia); Sesame che non risponde; «AstroLog non risponde,
  riprova» come in Progetti. Chiesti a Design nello stesso brief.
- **Scheda che non arriva.** Tavola: nessuno stato. App: Avviso sotto il cielo con «Chiudi la
  scheda»; titolo «Oggetto non trovato» (dell'Archivio) se la chiave non c'e' (link `?sel=`
  vecchio), «AstroLog non risponde, riprova» altrimenti. Con le ore in riscrittura la scheda dice
  «—» invece di «resta sotto l'orizzonte» e «mai», e lista e scheda si rileggono ogni 15 s.
- **Colori dei sei tipi.** Presi da `cupola.js`: il foglio non ha token per i tipi.
- **Caricamento.** Tavola: «Preparo il cielo: 15 544 stelle…» al centro del cielo. App: «Leggo il
  cielo di stanotte…» al centro del cielo, non lo Scheletro: la pagina e' il cielo, come la tavola.
- **Scheda al telefono.** Tavola (267-346): titolo, altezza, Più alto, Sopra i 30°, Pianifica.
  App: anche la riga del catalogo e la curva della notte, come al desktop. Perche': senza la carta
  la scheda e' l'unico posto che dice come sale l'oggetto; a Design nello stesso brief.
- **«Soglie cambiate: le ore si stanno riscrivendo.»** compare per ogni riscrittura (anche dopo un
  oggetto aggiunto o un sito cambiato). Parola da rivedere con Design nel brief.
- **Testi senza la carta (#137, 10/12).** Tavola: «Liste pronte, coi numeri sulla carta», «Lista
  sulla carta», «Valgono per la lista e per i numeri sulla carta…». App: «Liste pronte», «Lista»,
  «Valgono per la lista; la ricerca per nome li ignora.» (Marco 10/12); tornano col passo 45.
  Segnaposto: tavola «Trova: M 31, Velo, Giove…», app «Trova: M 31, NGC 7000…» come l'Archivio
  (Velo non e' nel catalogo, Giove e' del Sistema solare). Legenda di Stanotte senza orizzonte
  del sito: «sopra i 30° col buio», senza «con l'orizzonte di {sito}».
- **Salvato (#137, 10/12).** Tavola: «✓ ✓ Salvato», l'icona e il segno del testo. App: l'icona e
  «Salvato» (anche «Aggiornato»). Difetto della tavola, corretto.
- **Telefono (#138, 10/12), difetti della tavola corretti.** Lista: tavola sotto il cielo, fuori
  schermo (`listaTel`); app la porta in vista sotto la testata. Luna nei Criteri: tavola quattro
  segmenti in fila che scorrono di lato a 390 px («Non c…»); app due per riga. Linguette sottili:
  tavola 44 px d'altezza, «Eventi» largo 42; app almeno 44 × 44 (WCAG 2.5.5), in ogni pagina.

## Planner -- Cielo profondo, il modo Inquadratura senza carta (passo 44.3 C6c1, tavola v84, 8/12)

Tavola `Planner.dc.html` desktop 143-249, script 907-1065. Si entra da «Pianifica» (`?piano=`), si
esce con «← Cielo» o Esc. Telefono (foglio a tre altezze, linguette, «Come si inquadra»): C6c3; per
ora al telefono «Pianifica» non cambia la pagina. La carta `Pose`, Salva, avvisi e ingressi da Progetti e
Archivio: C6c2.
- **Immagine di Aladin** (fatta sul computer, passo 45.0.1). Tavola: ritagli di hips2fits, senza logo e
  senza crediti (stanno nei Crediti). App: Aladin Lite, col suo logo in basso a
  sinistra, sopra il righello, e il credito della mappa in basso a destra (a finestra stretta sale sopra il
  righello). Perche': lo chiedono gli autori (`carta.md`); la cache serve anche spostandosi. La tavola
  distingue «Senza rete» da «Aladin non risponde»: l'app dice solo la seconda, perche' la rete e' del
  server, non della pagina.
- **Cosa c'e' qui** (passo 45.0.1.1). Tavola: niente. App: gli oggetti del catalogo sopra la foto, il pulsante
  «Oggetti» con la legenda che fa da filtro e il cursore «Quanti oggetti», il riquadro «Cosa c'e' qui» al tocco (`carta.md`). Perche': Marco, 27/12.
  Un'ottava mappa, «Polveri», e il cursore «DSS2» sotto la tendina, che sfuma la mappa scelta in DSS2 (45.0.1.2). Perche': Marco, 27/12.
  Nella legenda il gruppo «Scoperte recenti», verde lime (`--oggetti-recent`); nella scheda, nella ricerca e in
  «Cosa c'e' qui» il tipo di una scoperta non confermata dice «, candidata» (45.0.1.3). Perche': Marco, 27/12.
  Nel foglio: i nove colori `--oggetti-*`, il pezzo nuovo `al-cursore`, le sigle col bordo nero, i due riquadri, il bordo nero al credito, che nelle finestre strette sale
  sopra il righello. Zoom fino a 90° di cielo, dove la tavola si ferma a 4 volte il campo.
- **Spostare il centro** (fatto sul computer, 45.0.1). Tavola: «Adatta» rimette anche il centro
  sull'oggetto. App: solo la scala; il centro torna con «Rimetti al centro». Perche': il campo sta gia'
  sempre in mezzo, e un tasto dello zoom non deve perdere il centro di un progetto. Il pinch manca:
  sul telefono la foto arriva col 44.3.2.11, dove resta lo schema senza gesti.
- **«Copia» centro e rotazione per N.I.N.A. o ASIAIR** (C6c3a). Tavola: «RA … · Dec … · rotazione
  20°». App: «… · rotazione 20° da nord verso est» (Marco, 8/12/2026): N.I.N.A. dalla 3.0 misura
  come AstroLog, il verso di ASIAIR non ha una fonte ZWO. La pillola del centro e' quella della
  tavola, «00h 42m 43s · +41° 16′ 12″ · 20°».
- **Rotazione 0-179°.** Tavola: 0-359. App: 0-179, il contratto (`planner.md`, «La rotazione»,
  Marco): girato di mezzo giro il campo copre lo stesso cielo. La maniglia salta dall'altra parte
  passando i 180°.
- **La tacca del lato alto.** Tavola: una tacca accesa sul lato alto del campo. App: non c'e'. Perche':
  la rotazione va da 0 a 179°, e il campo girato di mezzo giro e' lo stesso.
- **Zoom.** Tavola: pinch e scala libera. App: rotella, + e − da tastiera attorno alla scala che fa stare
  il campo, «Adatta» la rimette; la scala non cambia ruotando (il raggio del disegno, non il suo
  ingombro).
- **Altezza adesso.** Tavola: «52° NE» nella pillola dell'oggetto. App: solo «52°». Perche': i punti
  del `track` hanno l'azimut ma non il settore (`toward`); campo da aggiungere all'API.
- **Setup ▾, campionamento.** Tavola: «2,6 px per stella, ideale · consiglio: dithering ogni pochi
  frame». App: le parole di Meteo («ottimo», «sottocampionato», «sovracampionato», `planner.md` «I
  giudizi») e i consigli approvati di `planner.md` («Bin 2 × 2 … con bin 2 × 2, {s}″/px», «Dithering
  e drizzle … pixel fino a {p} µm»); niente «px per stella» (non e' un campo) e nessun consiglio
  quando e' ottimo. A Design: le parole di Meteo anche qui.
- **Seeing.** Tavola: «Seeing tipico di Cima Ekar: 2,6″, dalle tue riprese (simulato)». App: il
  seeing previsto (media delle ore visibili stanotte, come Meteo: #141) e quattro frasi per quando manca: sito o
  cielo non pronto, nessuna ora visibile, chiave Meteoblue, nessuna previsione. Testi nuovi.
- **«Confronta col campo di, tratteggiato».** Frase monca della tavola (198): «Confronta col campo
  di un altro setup, tratteggiato». A Design.
- **Setup virtuale.** Tavola: sensore «{id} · {forma} · {µm} µm», campo con la focale risultante.
  App: «{nome} · {µm} µm» raggruppati per uso (Cielo profondo, Pianeti, Sole, Altri, come
  `planner.md` «Il setup»), campo «{W} × {H} · {s}″/px» senza la focale. Perche': l'API non da' la
  forma del sensore. La focale parte da quella del setup scelto; senza sensori «Elenco dei sensori
  vuoto.»
- **Setup senza campo.** Tavola: nessuno stato. App: la riga con «Campo sconosciuto: in
  Attrezzatura mancano la focale o il sensore.», non sceglibile; nessun setup in Attrezzatura: al
  centro «Il setup non ha un campo…» e resta «+ Setup virtuale».
- **Entra nel campo, senza dimensione.** Tavola: nessuno stato. App: «? dimensione sconosciuta»
  (Fit `unknown`).
- **Mesi buoni.** Tavola: «Più alta da {sito}», «Senza Luna», «Mesi buoni ancora per», «Inizia
  tra». App: niente; restano la pillola, il periodo, le barre, «Una notte di {mese}» (il mese
  migliore di Crea) e «Un altro sito». Perche': nessun campo (C3d parcheggiato); «non sale mai» e
  «resta sotto i 30°» sono una frase sola, «Da {sito} resta sotto i {alt}». Note senza «dati
  simulati».
- **Il riquadro libero, la scala.** Le misure del riquadro (246 px in alto, 186 in basso) sono
  quelle della tavola; il mosaico aperto non lo restringe.
- **Il telaio.** Tavola: telaio `pieno` (testa di 64 px, niente cornice, cielo alto `100vh − 80`).
  App: niente modi (Cielo profondo, Sistema solare, Eventi) come la tavola, ma cornice e testa del
  telaio restano; il cielo e' alto `100vh − 194` (minimo 560), cosi' righello e Mosaico stanno nella
  finestra. Perche': il telaio pieno e' del guscio (`Layout`), non della pagina.
- **Caricamento ed errori.** Tavola: nessuno stato. App: al centro lo `Scheletro` mentre si calcola,
  l'`Avviso` «!» con «Riprova» se AstroLog non risponde (anche l'elenco dei setup), «?» per oggetto
  sparito o setup senza campo.
- **Scelte piccole** (confronto, fattore, mono/colore, sovrapposizione). Tavola: `pillC`, la scelta
  con l'anello e senza fondo. App: le pillole comuni (`PillolaScelta`), la scelta piena.
- **La pillola «Inquadratura dai tuoi frame».** Tavola: `role="status"` (160). App: `role="note"`:
  uno stato annunciato e' di `Avviso` (`tools/controlli_veste.py`); la pillola resta, segno e parole
  compresi.
- **Testi nuovi** (la tavola non li ha): «Inquadratura in calcolo…» (detto dallo scheletro), «Campi in calcolo…», «Scrivi
  la focale per vedere il campo.».

## Planner -- Cielo profondo, carta `Pose` e Salva nell'Inquadratura (passo 44.3 C6c2, tavola v84, 8/12)

Tavola `Planner.dc.html` 232-247, 263-265, script 916-993. Ogni gesto della carta rimanda le righe a
Crea (`POST /planner/object/{key}/create`), che risponde con ore, frame, barrette e totale; Salva
scrive con `POST /projects` (nuovo) o `PATCH /projects/{id}` (stesso oggetto e setup).
- **Il titolo e i secondi.** Tavola: titolo `Pose`, `Pose di partenza…`, `pose di 120 s`. App:
  titolo `Pose` (i frame da fare, come il glossario), i secondi al singolare: «Posa di partenza da
  Impostazioni › Planner: 120 s in banda larga, 300 s in banda stretta.» (Marco, 8/12/2026).
- **«Tutti i filtri».** Tavola: non lo disegna. App: in «+ Aggiungi un filtro», un bottone
  «Tutti i filtri» chiuso coi filtri di Attrezzatura fuori dal setup (`others` di Crea), aggiunti
  a un'ora come gli altri; senza il perche' per filtro di DECISIONI (Issue #164).
- **Schemi.** Tavola: gli schemi che il setup puo' fare, altrimenti tutti. App: uguale, da `offered`
  di Crea; l'ordine e' quello di Crea (il suggerito per il tipo dell'oggetto).
- **Annulla del toast.** Tavola: simulato. App: un progetto nuovo si elimina; uno aggiornato torna
  com'era (nome, inquadratura, righe, stelle, priorita' letti prima di salvare).
- **«Prima di salvare».** Tavola: «la rotazione (0° → 20°)» e «il centro», durata dalla tavola. App:
  le ore vere di `hours_would_drop`; cambi detti: la rotazione e «il mosaico ({a} → {b})» (testo
  nuovo); senza cambi detti «l'inquadratura» (testo nuovo). Il centro non si sposta ancora (carta).
- **Progetto in corso senza obiettivo.** Tavola: solo «In corso · {fatte} di {ob}». App: «In corso ·
  {fatte} fatte · {setup}» (testo nuovo), barretta vuota.
- **Un doppione nato altrove.** Tavola: nessuno stato. App: se `POST` risponde `project_exists`, Crea
  si rilegge e Salva diventa «Aggiorna il progetto».
- **Caricamento ed errori.** Tavola: nessuno stato. App: lo `Scheletro` «Preparo il piano…» mentre
  Crea risponde, l'`Avviso` «!» con «Riprova» se non risponde (testo nuovo).
- **Ingressi.** Tavola: `?da=progetto&p=…&rot=…&fil=…` e `?da=archivio&oggetto=&setup=`. App:
  «Reinquadra» di Progetti apre `/planner?p={id}`, che diventa `?sel={oggetto}&piano={oggetto}&
  setup={setup}`: rotazione, mosaico, righe e ore li ridanno il progetto e Crea, non l'indirizzo.
  Il gesto nell'Archivio e' del passo 44 (aspetta Design); la pagina gia' legge `setup`.
- **Frame senza progetto.** Tavola (dall'Archivio, `daiFrame`): solo i filtri coi frame. App: anche i
  filtri dello schema, «senza obiettivo» col − spento (Crea dal 44.3 C4c1); il + scrive
  l'obiettivo. Le righe di un progetto salvato tornano nell'ordine dello schema (L R G B), poi gli
  altri nell'ordine di Attrezzatura.
- **Nomi dei filtri del setup virtuale.** Tavola: `FD` di `tema.js`. App: le bande come le scrive
  l'app (Hα, OIII…), «Hα + OIII» e «Nessun filtro».
- **Ore divise fra i filtri.** Tavola: arrotonda ogni filtro per conto suo, e la somma puo' non
  fare le ore di partenza. App: mezz'ore col resto maggiore (`planner.md`, «Crea»), la somma e'
  sempre quella. I frame da fare arrotondano per eccesso (la tavola al piu' vicino): l'ultimo
  frame che manca si fa.
- **Righe e altezza della carta (Issue #133, difetto della tavola).** Tavola: le righe dei filtri
  (`min-height` 46) si schiacciano sotto il binning e coprono la riga dopo; con l'avviso
  lungo dei due setup la carta scende a 53 px. App: le righe tengono il loro contenuto,
  la carta non scende sotto 190 px (la sua altezza nella tavola a 1440x900) e scorre la colonna.

## Planner -- Cielo profondo, l'Inquadratura sul telefono (passo 44.3 C6c3b, tavola v84, 8/12)

Tavola `Planner.dc.html` 348-463, script 531-563, 1074-1153. «Pianifica» al telefono apre lo schema a
tutto schermo, con le barre sopra, il righello, la barra d'accesso e il foglio a tre altezze
(chiuso, 58%, 91%). Valgono qui le differenze del desktop (C6c1, C6c2): niente Aladin, niente
spostamento del centro, zoom senza scala libera, altezza adesso senza il settore, Mesi buoni senza
le righe che non hanno un campo.
- **La pillola delle pagine e «Altro».** Tavola: la bolla del Planner in basso a sinistra apre
  Dashboard, Notti, Planner, Archivio, Meteo, Altro, con le icone sue (un bersaglio per il Planner,
  quattro quadrati per Altro). App: la bolla e il menu Altro sono quelli del telaio
  (`schedeDelTelefono`, icone di `TelaioTelefono`), col Planner in testa come ogni pagina fuori
  dalle cinque, e sul vetro del cielo; il Planner resta fra le schede aperte e le richiude. Esc
  chiude prima il menu Altro, poi il riquadro, poi il foglio, poi torna al cielo.
- **«Come si inquadra».** Tavola: «Trascina il cielo per spostare il centro; con due dita lo
  avvicini.» in testa. App: «"Adatta" rimette il campo intero al centro.» (Marco 8/12: l'app non
  sposta il centro e non ha il pinch); le altre due righe come la tavola. Si vede una volta per
  browser (`astrolog.planner.gesti`), solo col foglio chiuso e senza riquadri aperti.
- **Pinch e trascinamento.** Tavola: due dita avvicinano, un dito sposta il cielo. App: niente
  (come il desktop); un tocco sul cielo chiude il riquadro aperto, poi il foglio, come la tavola.
- **Righello e Mosaico.** Come la tavola: pieno all'ingresso, pillola dopo 4,5 s, dopo un
  trascinamento 3,5 s; il Mosaico aperto lo tiene pieno e abbassa il foglio. Lo spostamento del
  campo col Mosaico aperto segue le misure della tavola (centro al 30,5%, riquadro al 22%).
- **La nota Schema.** Tavola: «griglia di 15′ · N ↑ E ←», la pillola, «{oggetto} · {stato}». App:
  uguale; la pillola dice il giudizio in breve («! se lo ruoti»).
- **Stanotte nel foglio.** Tavola: «Più alta», «Luna, per il filtro», «Meridiano», la data
  simulata. App: le righe della carta Stanotte del Cielo (finestra, più alta, Luna per filtro) e
  «Passa al meridiano», la parola della carta Notte; la data e' la notte dell'oggetto.
- **La barra d'accesso.** Tavola: «Set – dic · mese buono» e la riga «In corso · … · setup · 1 × 1
  · schema ore». App: uguale; la stagione in breve coi mesi abbreviati dell'app, «Mai» o «Senza
  sito» quando non c'e'.
- **Di giorno.** Tavola: «dov'è adesso · 51° E» sempre (l'ora e' simulata). App: fuori dalla notte
  dell'oggetto la pillola e Stanotte dicono «—», come il desktop: l'altezza adesso c'e' solo nella
  traccia della notte.
- **Linguette larghe almeno 44 px.** La terza linguetta e' piu' stretta del bersaglio: l'app le da' 44 px di
  larghezza minima.
- **Testi nuovi** (non nella tavola, presi dalle sue parole): «Senza sito» e «Mai» per i mesi
  buoni in breve; «dal nord» sotto la rotazione; «Rotazione {rot} dal nord: apri il righello»,
  «Sezioni del piano», «Torna al cielo», «Apri tutto il piano», «Abbassa il piano», «{pagina}:
  nascondi le pagine» come etichette per chi legge lo schermo (le ultime quattro sono gli `aria`
  della tavola). L'inglese delle chiavi
  nuove e' provvisorio fino al `traduttore`.

## Archivio -- i progetti finiti (passo 44, tavola v83, 8/12)

- **Dove porta la pillola.** Tavola: `Progetti.dc.html?oggetto={nome}` (Archivio 162, Riepilogo
  181), che Progetti non legge. App: `/progetti?p={id}`, il progetto stesso (con piu' produzioni,
  quello finito per ultimo). Perche': Progetti apre un progetto per id dal passo 44.
- **Il Finito della prima scansione non e' un link.** Tavola: «Progetto finito · dalla prima
  scansione» porta a Progetti come gli altri (Riepilogo 181). App: pillola senza ↗ e niente
  «Apri in Progetti». Perche': non e' un progetto (ADR 0052), in Progetti non c'e' (Marco 8/12).
- **La data del Finito della prima scansione.** Tavola: un mese simulato. App: il mese
  dell'ultima notte ripresa prima della risposta.
- **Il gesto verso il Planner.** Tavola: `Planner.dc.html?oggetto=&setup=&da=archivio`
  (Riepilogo 182). App: `/planner?sel=&piano=&setup=`, i parametri del Planner (passo 44.3); il
  gesto manca per un oggetto che non puo' essere un progetto (fuori catalogo, corpo, cometa).
- **Una riga per setup, non per linguetta.** Tavola: la produzione della linguetta scelta
  (Riepilogo 179). App: ogni setup della carta Setup ha la sua riga, perche' un progetto e'
  oggetto e setup. La riga «Anche in corso con {setup}» (DECISIONI v83, da decidere) non c'e'.
- **Testi nuovi**: «Progetto finito: apri {nome} in Progetti» della tavola anche come nome del
  link; l'inglese delle chiavi nuove e' provvisorio fino al `traduttore`.

## Progetti e Dashboard -- gli ingressi del Planner (passo 44.3 C6d, tavola v93.1, 8/12)

- **«Scrivi l'obiettivo» apre Modifica come la tavola** (20/12, 44.3.2.5), col tondo «Reinquadra
  ↗» accanto e il menu senza «Modifica». Resta diverso: la tavola parte da un'ora sopra le fatte
  per filtro, l'app da zero. Perche': la proposta e' un numero da derivare, e il backend non lo
  da' ancora (le derivazioni stanno in Python, CLAUDE.md).

## Planner e Impostazioni -- binning, stelle, N.I.N.A. (passo 44.3 C6e, tavola v93.2, 8/12)

- **Postazioni e chiavi fuori.** Tavola: carta «Postazioni» e l'introduzione che le nomina
  (SezioneServizi:34-40). App: nessuna, le chiavi nascono col passo 44.5 (piano.json); la riga
  del menu dice «il plugin: camere, dithering» finche' non arrivano.
- **Binning da 1 a 4.** Tavola: 1 × 1, 2 × 2, 3 × 3. App: anche 4 × 4 (camere di altri utenti; la
  guardia dello schema e' 1-4) e «—» quando non e' scritto: vale il profilo di N.I.N.A.
- **Mancano R, G, B.** Tavola: la riga tiene posa, meno e piu' accanto a «—». App: solo «—»,
  perche' non c'e' una riga da cambiare.
- **Stelle in frame, non in ore.** Contratto 7/12 (1 h a 30 s): superato dalla tavola v93, 20
  frame per filtro, passo 5; planner.md riscritto. Le ore le conta Crea (`stars_s`).
- **«cambiato per questo progetto».** Tavola: confronto col valore di partenza in pagina. App:
  la partenza arriva con ogni riga da Crea (`start_binning`).
- **«frame corti a colori».** Tavola: il sinonimo che il glossario esclude (Planner:239). App:
  «frame», la parola del glossario (lo controlla `glossary`).

## Attrezzatura, Notti, Oggetto -- il nome di un setup senza nome (passo 44.3.2.2.B, #141, 11/12)

- **Un nome solo, scritto dal backend.** Tavola: `nomeC` (dettaglio, nomi interi, «ottica non
  indicata») e la finestra della notte («ottica + camera»). App: ovunque il titolo della carta
  (`corto`, 444), «Ottica · Camera» coi nomi corti e «?» per il pezzo che manca (Marco, #141).
  Sotto il nome, nel dettaglio, la coppia per intero resta (`defC`).

## Progetti, Planner -- l'obiettivo parte da zero (passo 44.3.2.2.B, #141, 11/12)

- **Niente obiettivo proposto.** Tavola: Progetti.dc.html:235 parte un'ora sopra le fatte, a ore
  intere; Planner v84:922 e 936 divide le ore mancanti sui filtri e parte dalle fatte piu' mezz'ora.
  App: il campo parte da zero, «+» da' 30 minuti, l'obiettivo lo scrive l'utente (Marco, #141); un
  progetto in corso che cambia schema tiene i suoi obiettivi, i filtri nuovi senza.

## Misure, Progetti -- il campionamento in tre classi (passo 44.3.2.2.B, #141, 11/12)

- **Il gradino grave esce.** Tavola: `soglie.js:100` e DECISIONI 302, 2322 dicono «sottocampionata
  (grave)» sotto 1,5 px. App: tre classi della FWHM, sotto 2 sottocampionata, 2-3 ideale, oltre
  sovracampionata (Marco, #141: astronomy.tools, Nyquist, Starizona), come Meteo e Planner.

## Ovunque -- le ore da secondi in «3 h 42» (passo 44.3.2.2.B, #141, 11/12)

Perche' di tutte: Marco, #141, «3 h 42 ovunque»; l'API da' secondi interi, non ore in decimi.
- **La barra dell'anno del Planner.** Tavola: Planner v84 1037 (oggi 1080), ore intere
  (`Math.round(x) + ' h'`). App: ore e minuti, «12 h 40».
- **Il totale dell'Archivio.** Tavola: Notti 92, 150, «486 ore». App: «486 h».
- **Il mese senza riprese.** Tavola: Notti 276, «nessuna ora». App: «0 h».
- **Il buio delle prossime notti e del calendario della Luna.** Tavola: Dashboard 357, 543, «9 ore
  di buio». App: «9 h 12 di buio», coi minuti.
- **Le ore di posa e di buio a decimi.** Tavola: Dashboard 346, 422 «4,1 ore», Notti 210 «7,9 ore
  di posa su 9 di buio». App: «4 h 06», «7 h 54 di posa su 9 h 24 di buio»; le tacche restano una
  per ora intera.
- **Le etichette della barra dell'anno su due righe.** Tavola: Planner 1080, una riga a 10 px.
  App: l'ultima parola sotto, in ogni colonna («2 h» sopra «45», «19» sopra «min»): su una riga
  «19 min» era largo 27 px su colonne da 24 a 390 e toccava il vicino.
- **Le ore del calendario della Luna sul telefono.** Tavola: Dashboard 495-543, 10 px con 1 px di
  spaziatura. App: sul telefono 9 px senza spaziatura e mai a capo («10 h 56» andava su due righe
  in una cella da 44 px); sul desktop come la tavola, mai a capo.
- **La riga di stato di un progetto sul telefono.** Tavola: Progetti, `al-prog__blocco-7` su una
  riga coi puntini. App: sul telefono va a capo, perche' la colonna destra «di 10 h · 1 senza
  durata» la tagliava.
- **Un progetto coi frame tutti senza tempo.** Tavola: le ore fatte sono sempre un numero. App:
  «senza durata» al posto di «0 h», e la riga destra non ripete il conteggio, come l'Archivio.

## Ovunque -- il vocabolario ridotto (#141, gruppo 12, 11/12)

Perche' di tutte: Marco, #141, scelte dell'11/12 (piu' nuove delle tavole). Le frasi di tavola
della Selezione con «togli» restano.
- **Un caricamento non riuscito.** Tavola: Telaio 13, 38, 55, titolo «AstroLog non risponde,
  riprova», sotto «Nessun dato è cambiato. Se non torna, riavvia AstroLog.». App: titolo «X non
  disponibile» («Dati di stanotte non disponibili», «Previsione non disponibile»...), sotto
  «AstroLog non risponde, riprova.», e Riprova.
- **Solo «Seleziona».** Tavola: Dashboard 616-621 e Sistema 188 `Scegli il sito`, `Scegli la
  cartella (delle riprese)`; Primo avvio 63 `Scegli una cartella`, 248 `Seleziona cartella`;
  Impostazioni 117, 321 `Seleziona questa cartella`, 537, 606, 526 e SezioneServizi 139
  («scegline», «lo scegli», «Si sceglie»); Planner 184, 373, 971 e PlannerSolare2 27, 90;
  Notti 298; MisureFrame 214; Cerca 34. App: «Seleziona», la cartella sempre «Seleziona la
  cartella».
- **Togli ed Elimina.** Tavola: Primo avvio 258 `Rimuovi chiave`, Planner 45
  `Cancella la ricerca`, Selezione 468, 667 `cancellati / si cancellano per sempre`. App: «Togli
  la chiave», «Togli la ricerca», «eliminati / si eliminano per sempre».
- **Parole uguali.** Tavola: Attrezzatura 46 «Componenti», 297 «un altro pezzo»; Avviso 37, 55,
  Dashboard 315 e Dashboard stati 57 `Meteo non raggiungibile`; Cerca 142 «Niente per»; Progetti
  218 `Nessun progetto col nome`; Impostazioni 96, 299 `Nessun luogo con questo nome`; Da
  confermare 90 «Caso prima»; Dashboard 619 «casi da confermare»; Progetti 92 «notte ripresa»;
  Riepilogo 42, Dashboard 627, Planner 922, 1200, Progetti 287, 308 e Progetti stati 67 «ore già
  fatte», «già riprese»; MisureFrame 103, 200, 245 e soglie.js 131 «tempo di posa»; Da confermare
  342 «Durata» per le ore dei frame; Dashboard 162, 263 «per ora»; Notti 87 «Le altre notti non
  sono arrivate». App: «Strumenti», «strumento», «Meteo non risponde», «Nessun risultato per
  «q»», «Domanda prima», «domande da confermare», «notte di ripresa», «ore fatte», «posa»,
  «Integrazione», «ancora», «Altre notti non disponibili».

## Componenti comuni -- Avviso, Scheletro, SceltaTema, Luna sul foglio nuovo (44.3.2.5, 19/12)

I quattro componenti che le pagine gia' portate (telaio, Cerca, Riepilogo, Primo avvio) mostrano
sono quelli della tavola v139 (`componenti/*.dc.html`), anche dentro una pagina non ancora
portata: ognuno apre un buco del foglio nuovo (`Tema foglio="nuovo"`), perche' sotto il foglio
vecchio le classi della consegna tornano a quelle del browser. Prima uscivano senza veste sotto
il foglio nuovo (l'avviso dei file trovati tutto attaccato in una riga).
- **Avviso.** Come la tavola: pagina in una Carta, blocco e riga in una Tessera, il «!» rosso
  solo nel fallimento. Diversi: l'azione e' un bottone (tavola: un link «#»); non ci sono i tipi
  `vuoto`, `dentro` e `neutro`, che nessuna pagina portata chiede ancora; un percorso o un nome
  senza spazi va a capo nella sua colonna invece di spingere l'azione fuori dalla tessera (la
  tavola ha solo testi corti: un percorso usa `al-imp-percorso` del foglio; un altro testo lungo senza spazi esce dalla sua colonna senza spingere l'azione (`al-riducibile`), da quando `app.css` e' tolto (Marco 20/12)). Il margine di lato
  sul telefono (`rientro`) esce: la tavola non lo ha e nessuno lo passava.
- **Scheletro.** Come la tavola: ogni misura va al passo piu' vicino della scala del foglio
  (`data-h`, `data-w`, `data-gap`...), con la stessa regola della tavola (a pari distanza il
  passo piu' piccolo). Diverso: le pagine non ancora portate passano anche gli angoli delle loro
  carte (`r: "18px"`); fanno tondo un blocco solo un raggio pieno (`50%` o `999px`), come la
  tavola, che il raggio lo da' solo ai cerchi; gli altri tengono l'angolo del foglio. Una
  griglia che la tavola non nomina (Progetti, `5fr 7fr`) cade sulle 12 colonne: torna giusta
  quando Progetti passa al foglio nuovo.
- **SceltaTema.** Come la tavola: Tessere piccole, la scelta piena; il campione con la Pillola
  della scelta. Diverso: niente `piede`, che nessuna pagina passa.
- **Luna.** Come la tavola: il disco `al-luna` col tratto del foglio e la riga di titolo e testo.
  Diverso: niente `misura="riga"`, che nessuna pagina passa; il formato esce, il foglio non lo usa.

## Componenti comuni -- Pillola, PillolaScelta, RigaElenco sul foglio nuovo (44.3.2.5 Da confermare, 19/12)

Portati con Da confermare, che li mostra; come Avviso aprono un buco del foglio nuovo anche nelle
pagine non ancora portate, col modo e l'accento del `Tema` piu' vicino.
- **Pillola.** Come la tavola: allineamento e testo a destra sono `data-allinea` e `data-destra`
  del foglio, non stile in linea. Diverso: si aggiunge la veste `contorno accento` della tavola
  («cambiata, da applicare»), che prima mancava.
- **PillolaScelta.** Come la tavola: il pallino del filtro e' `--scelta-background` con
  `data-vuoto` (ignoto, tratteggio) e `data-anello` (senza filtro), la linea `--scelta-border-top-color`,
  l'allineamento `data-allinea` con le parole della tavola (inizio, centro, fine). Diverso: niente
  forma `contatore`, che nessuna pagina chiede; la voce a risposta con la riga sotto non ha piu' la
  classe in piu' del foglio vecchio. L'icona nelle pillole (`al-scelta__icona`) arriva con
  l'Attrezzatura, che la chiede (voce sotto).
- **Classi del foglio vecchio passate dalle pagine non portate.** Il componente apre un buco del
  foglio nuovo, dove le classi della copia vecchia non valgono: le pillole del Planner Inquadra
  (fattore, mono e colore: `al-scelta--riempie`) non riempiono piu' la riga, e cosi' le pillole
  delle soglie della Selezione (`al-sel__pillola-3`) perdono il loro ritocco. Le pagine restano
  leggibili; si chiude col porting di Planner e Selezione dei frame in questo passo. Misure dei
  frame e Frame per frame sono chiuse (20/12): la scelta e' `al-scelta--sottili` della tavola.
- **RigaElenco.** Prende il `numero` della tavola (il tondo col conto o la spunta). Diverso: il
  link e' del router, quindi l'`href` dell'indice e' `/da-confermare#sezione` invece di `#sezione`.

## Attrezzatura -- sul foglio nuovo (44.3.2.5, tavola v139 a 18cc36c8, 19/12)

Markup e classi della tavola v139 (`Attrezzatura.dc.html`): barra, indice a carte e pillole,
dettaglio del setup (carta, treno, Parti, Campo, Dati del setup, Filtri), gruppo a righe, coi
componenti comuni Modulo, Pillola, PillolaScelta, Avviso e Scheletro; niente misure in linea, solo
le `--props` che la tavola mette (`--attr-width`, `--sfondo`, `--treno-x`). Restano diversi:
- **I gruppi dell'indice sono bottoni.** Tavola: pillole `<a aria-pressed>`. App: le stesse con
  `role="button"`. Perche': `aria-pressed` vale solo su un bottone (axe `aria-allowed-attr`);
  a schermo non cambia niente. Vale per ogni PillolaScelta a pillole, in tutte le pagine; come un
  bottone, la pillola risponde a Spazio oltre che a Invio.
- **Nomi del confronto che cadrebbero uno sull'altro.** Tavola: `stretto` (330) passa ai numeri
  solo se un nome non entra nel suo riquadro; le etichette si alternano in alto e in basso
  (`k % 2`), cosi' due setup di campo quasi uguale sullo stesso lato scrivono un nome sopra
  l'altro. App: passa ai numeri con la legenda anche quando due nomi dello stesso lato cadrebbero
  a meno di una riga l'uno dall'altro. Perche': difetto della tavola, corretto (il caso
  `stretto` e' gia' la sua risposta). «Luna piena, per misura» sta su una riga
  (`al-testo--di-fila`): nella tavola va a capo nella larghezza del disco ed esce dal riquadro.
- **Testi del #141.** Tavola: «Componenti», «ottica non indicata», «fra i componenti». App:
  «Strumenti», «ottica non disponibile», «fra gli strumenti». Perche': il vocabolario unico di
  Marco (#141, 11/12) e' piu' recente della tavola su queste parole.
- **«Dalle schede tecniche degli strumenti.»** sotto «Dati del setup» esce: la tavola v139 non
  l'ha. Testo tolto anche dalle traduzioni.
- **Programma di ripresa vuoto.** Tavola e app ora uguali: «○ non scritto nei file: lo dicono
  solo i file» (prima «da indicare»).

## Componenti comuni -- Modulo sul foglio nuovo (44.3.2.5 Attrezzatura, 19/12)

Portato con l'Attrezzatura, che lo mostra (`componenti/Modulo.dc.html`): carta, `data-ctx`
pagina o dentro, `data-formato`, `data-schema`; tasselli dei tipi e tipo scelto, blocchi con
titolo e riassunto, campi con l'origine in una Pillola, tendina con la freccia del foglio, righe
d'avviso, rifiuto col Segno, Salva con `--opacita` e la ruota `al-in-corso`, Elimina con la
conferma. Come Pillola apre un buco del foglio nuovo col modo e l'accento del `Tema` piu' vicino.
Restano diversi:
- **Niente anello intorno al modulo aperto in una carta.** Prima: l'anello nell'accento. Ora come
  la tavola: il contesto lo dice `data-ctx`, il foglio disegna il resto.
- **Le icone dei tipi** sono i simboli dello sprite della consegna (`#ico-ottica`...), come la
  tavola; prima erano tracciati copiati nel codice.
- **Il modulo lo usa solo l'Attrezzatura**: nessuna pagina vecchia passa classi del foglio
  vecchio al Modulo.

## Notti -- sul foglio nuovo (44.3.2.5, tavola v139 a 18cc36c8, 19/12)

Desktop dalla tavola `Notti.dc.html`: il ritorno «← Tutte le notti», le righe di stato, la
striscia, la protagonista, il calendario, i criteri, *A confronto* e *Tutto l'archivio*, coi
componenti comuni Ripresa, BarraFiltri, Filtri, CalendarioNotti, Striscia, Pillola, RigaElenco e
Luna; niente misure in linea, solo le `--props` della tavola. Restano diversi:
- **Il telefono resta quello della v76.** La tavola v139 sul telefono mostra solo la finestra del
  Riepilogo, non la pagina. Perche': senza tavola il telefono resta com'era (`NottiTelefono.tsx`,
  sotto il foglio vecchio) finche' non si porta il telefono (passo 48).
- **«Carica altre» solo se ce ne sono.** Tavola: il bottone c'e' sempre. App: c'e' solo se il
  backend dice che ci sono altre notti; prima e dopo uguale.
- **«Caricamento…»** sul bottone mentre arrivano le altre notti: il vocabolario del #141 (11/12)
  e' piu' recente della tavola.
- **Testi tolti come nella tavola**: il sottotitolo della striscia («le ultime 7 · le altre dal
  calendario e sotto»), quello di *A confronto* senza criteri, «Le copie calibrate non sono
  contate.», l'elenco dei criteri accanto a «nessuno attivo». Tolti anche dalle traduzioni.
- **«Altre notti non arrivate. Riprova.»** come la tavola (prima «Altre notti non disponibili:
  AstroLog non risponde, riprova.»).
- **Le righe di *A confronto* sono link con `aria-current`.** Tavola: `<a>` con lo sfondo della
  scelta. App: la riga comune RigaElenco, e la scelta la dice `aria-current` a chi non vede.
- **Il ↗ della protagonista e ogni voce di *Tutto l'archivio* portano dove dice la tavola**: la
  finestra di *Tutto della notte* e la pagina della voce (Da confermare, Impostazioni).
- **Ore e minuti**, «12 h 40», come prima (#141).

## Progetti -- sul foglio nuovo (44.3.2.5, tavola v139 a 18cc36c8, 20/12)

Desktop dalla tavola `Progetti.dc.html`: testa, elenco a gruppi con RigaElenco, scheda con
Pillola del gruppo, azioni e menu «⋯», proposta, Elimina, Modifica, l'anello grande coi filtri
(Avanzamento comune), Mosaico, Le notti col calendario comune, Le misure; la domanda della prima
scansione nella regione `al-prog__fine`. Restano valide le voci della sezione «Progetti -- La
pagina» (Sistema solare, Piano della notte, miniatura, ordine, misure senza
giudizio). In piu':
- **Il telefono resta quello della v76** (`ProgettiTelefono.tsx`, `ProgettiSchedaTelefono.tsx`,
  `ProgettiNottiTelefono.tsx`, `ProgettiModificaTelefono.tsx`, `AvanzamentoTelefono.tsx`,
  `CalendarioDelProgettoTelefono.tsx`, `CartaPrimaLetturaTelefono.tsx`) fino al passo 48.
- **«Prima di salvare» e' l'Avviso comune** (`role="status"`), come la tavola; prima era un
  `alertdialog` in linea. Il titolo e' quello del Planner, una casa sola.
- **Ore «provvisorie» e «non trovate»** (44.5.3): come la tavola in Progetti, Planner e Dashboard.
  Sotto un'ora il plurale e' dei minuti («30 min provvisori», «20 min non trovati»). L'avviso
  nella scheda elenca ogni notte coi suoi filtri. DECISIONI v96 diceva una riga per filtro e notte
  anche per le provvisorie: la tavola ha solo la pillola, vale la tavola. Il telefono al passo 48.
- **Sotto la barra del filtro solo la posa.** Tavola (246): «posa · gain · offset». App: «posa
  300 s». Perche': gain e offset li da' la camera in N.I.N.A., il piano non li tiene (Marco 12/12).

## Misure dei frame -- sul foglio nuovo (44.3.2.5, tavola v139 a 18cc36c8, 20/12)

Dal componente della tavola `componenti/MisureFrame.dc.html`, nelle finestre della notte e
dell'oggetto: sei Carte (Le misure dei frame, I grafici, Il frame, A confronto, Per filtro, Tilt e
curvatura di campo) coi componenti comuni Carta, Pillola, PillolaScelta e i nuovi TesseraMisura,
Quartili (con `soglia` e `scelto` della tavola) e PallinoDelFiltro (il pallino della legenda, gia'
in due posti). Restano valide le voci di «Archivio -- La finestra dell'oggetto». In piu':
- **La pagina `Misure dei frame.dc.html` non ha una rotta.** Tavola: una vetrina con il
  componente, le misure di una produzione dell'Archivio, la luminosita' del cielo per filtro, il
  Bortle del sito dalle misure e gli stati. App: il componente vive nel Riepilogo della notte e
  nella finestra dell'oggetto; il Bortle sta nelle Impostazioni del sito, come dice la tavola
  stessa. Perche': la tavola e' di riferimento dalla v17.1 (DECISIONI, «esce Misure dei frame»);
  le misure di una produzione e le tessere dello SQM per filtro non hanno un dato dell'API che le
  dia gia' fatte, e arrivano col loro passo.
- **Testi sotto le carte tolti** («Mediane, coi quartili sotto…», «Dalle HFD dei quattro
  angoli…», «Ogni barra…», la tabella per filtro). Tavola: non ci sono. La riga della scala di A
  confronto dice solo «stessa scala per tutte le righe», come la tavola.
- **La tessera del lato del pilastro e' fissa** (`al-tessera--fissa`, fuori dal Tab): non entra
  nei grafici, quindi non si preme. Prima era un bottone che non faceva niente.
- **Sotto la Curvatura del frame** (tavola 345: «HFD angoli − centro»). App: «HFD oltre il 75%
  verso gli angoli meno HFD al centro». Perche': difetto della tavola; la misura e' l'aberrazione
  fuori asse di ASTAP (anello esterno meno centro, `inspection.py`), non i quattro angoli.
- **Il telefono prende le colonne della v76** (tessere e sensori a due, la carta del sensore in
  una colonna, il nome sopra la riga di A confronto): la v139 non ha regole del telefono per
  questi pezzi; stanno in `vecchio/telefono.css` fino al passo 48, come quelle dell'Archivio.

## Piano della notte -- la pagina Deep sky (passo 44.4.2, consegna v139, tavola v100+v101, 21/12)

Tavola: `handoff/design/pagine/Piano della notte.dc.html` (T); il desktop soltanto.
- **Si apre col piano gia' fatto.** T:131, 797: senza blocchi «Trascina qui un progetto.». App:
  aperta senza un piano salvato compone il piano automatico e lo salva; «Trascina qui» resta per
  il piano svuotato a mano. Perche': Marco 21/12, la pagina e' il passaggio prima di N.I.N.A.
- **Niente conferma al cambio di linguetta.** T:57 «Il piano di stanotte si svuota: cambio?».
  App: nessuna domanda, nulla si svuota. Perche': Marco 14/12 (`piano-della-notte.md`, «Tre
  linguette»), piu' recente della tavola.
- **Blocco stretto: icona e nome.** T:438 `largo` sotto il 9% della notte nasconde durata e
  filtri, il motivo resta. App: soglia 12%, sotto anche il motivo sparisce (resta nel suggerimento);
  la durata non va a capo. Perche': a 1440 un blocco di 1 h 35 (9,9%) spezzava e tagliava tutto.
- **Niente minuti per filtro nell'editor.** T:149, 743: − / + da 15 minuti per filtro. App: solo
  i frame per giro (T:150). Perche': il tempo di ogni filtro esce dalle fasce della Luna e dai
  frame per giro (D11, v100); un ± in minuti li contraddirebbe.
- **Sistema solare e Ricerca «in arrivo».** T:649-693 le disegnano complete. App: la linguetta
  dice che arrivano. Perche': passi 44.6 e seguenti; come riprendere a video si decide di nuovo
  con Marco (7/12).
- **Eventi di stanotte (45.2.3).** Tavola: righe ferme, ora nella riga sotto. App: ogni riga apre l'evento nel
  Planner, con l'ora a destra; da tramonto ad alba del piano.
- **Niente comete.** T:68, 634-647 «Aggiungi una cometa». App: no. Perche': un blocco di un corpo
  che si muove e' un passo suo, da aprire.
- **Niente «Sopra il bordo alto» e «Sopra {n}°».** T:516-517. App: no. Perche': altezza massima
  e bordo alto arrivano col passo 44.5.1.
- **«Il primo torna su la notte di …».** T:647, testo fisso. App: solo «Nessun progetto alto
  piu' di {n} gradi stanotte.». Perche': la notte in cui torna su non si calcola ancora.
- **Asse della linea del tempo.** T:322: dal tramonto all'alba arrotondati a 30 minuti. App:
  l'asse del grafico della notte di Meteo e Dashboard (`sun.chart_window`). Perche': un fatto,
  una casa.
- **Il foglio: posizioni dei livelli.** T scrive left, width e top in linea. App: variabili
  `--piano-l`, `--piano-w`, `--piano-r`, `--piano-top`, `--piano-sfondo` sulle classi strato e
  sulle barrette, tinte via `data-livello` e `data-k` (sezione al-piano dei ritocchi di
  `astrolog.css`, impronta aggiornata). Perche': la regola del porting vuole lo stile nel foglio,
  non in linea.
- **Zona del flip.** T la disegna lunga quanto il flip. App: dal transito all'ultimo flip
  possibile, come la definisce il contratto («Meridian flip», Marco 7/12).
- **Luna tratteggiata.** T lo dice in legenda solo dal 25% di fase. App: dove la Luna supera il
  pavimento della regola della Luna, a ogni fase (ADR 0034).
- **Pallini dei filtri.** T `al-piano__tondo-5`. App: `PallinoDelFiltro`, il pezzo comune.
- **Dal quinto progetto.** T ha quattro colori. App: dal quinto si riparte dal primo.
- **«consigliata banda stretta».** T: «solo banda stretta» nella legenda e nella nota della <!-- glossario-ok -->
  proposta («dalle 23:43 …», «tutta la notte …»). App: «consigliata banda stretta». Perche': il
  glossario (ADR 0025, Issue #141): la Luna consiglia, non vieta; e' la parola del Meteo.
- **«Seleziona il sito».** T: «Scegli il sito» (senza sito). Perche': il glossario, `action.select` <!-- glossario-ok -->
  (Marco 11/12, #141).
- **Rifiuti delle azioni.** T non li disegna, salvo «non c'e' posto». App: una riga d'avviso
  sotto la linea del tempo coi testi minimi («I frame per giro vanno da 1 a 20.», «Non c'e'
  niente da annullare.», «Il piano non ha risposto: riprova.»). Perche': un gesto rifiutato
  senza parola sembra un difetto.
- **Tendina del setup.** T: «FRA400 · 4 blocchi». App: il numero solo se il piano di quel setup
  per quella notte e' salvato; senza, il nome. Perche': un piano non aperto non si compone per
  contarlo.
- **Titolo grande.** T:18 «Piano della notte» in testa. App: niente, come le altre pagine
  (DECISIONI v56: niente titolo grande nella pagina).
- **Tendina del setup.** T:46-49 un menu a lista. App: la tendina standard del foglio.
- **Niente esportazione ne' postazione.** T:155-166, 30-51: «Totali ed export», Esporta,
  «Esportato alle», «postazione» negli aria-label. App: carta dei totali, «setup». Perche': v100
  (Marco 12/12), il codice della tavola li forza gia' a vuoto; glossario.
- **Rifiuti di «Aggiungi».** T ha solo «non c'e' posto». App: tre perche' sotto la proposta
  chiesta: «{nome} è già nel piano: allunga o sposta il suo blocco.» (`in_plan`), «Stanotte
  {nome} non ha un’ora adatta nel tempo libero.» (`not_up`), «Stanotte non c’è posto per <!-- glifo-ok: testo -->
  {nome}: togli o accorcia un blocco.» (`no_room`). Perche': «togli o accorcia» mentiva quando
  l'oggetto non sale nel tempo libero o e' gia' nel piano (collaudo 21/12); testi minimi.
- **Conto dell'editor.** T `ed.conto` (`contoP`) chiude la riga con la durata del blocco. App: la
  stessa riga («SII 1 × 300 s = 5 min · dither … · filtro 10 × 8 s → <!-- glifo-ok: testo -->
  {somma delle parti}»), poi «resta vuoto {durata}» se il blocco ha piu' di un minuto senza
  frame; i minuti nella forma della tavola (`mn`: sotto l'ora «5 min»). Perche': la freccia
  diceva la durata del blocco con parti che non la sommavano (collaudo 21/12).
- **Frame per giro.** T `al-piano__tondo-8`, 44×44, 16 px. App: il Contatore del foglio (catalogo <!-- glifo-ok: testo -->
  v139: «− e + di Progetti e Piano della notte sono il Contatore»), senza pallino del filtro; <!-- glifo-ok: testo -->
  l'aiuto dell'editor dice anche «Canc lo toglie». Perche': un pezzo standard; Canc e' vero.
- **Tempi non scritti.** T elenca anche «dither ogni». App: non manca mai (vale 1 di partenza,
  `nina_dither_every`); i flat («flat e dark-flat per filtro») solo se il setup li fa.
- **Pillola della Luna.** T «Hα sì». App: il nome del primo filtro stretto come l'utente l'ha <!-- glifo-ok: testo -->
  scritto («Hα 7nm sì»); l'ordine delle bande e' quello delle righe dell'app (L R G B Hα OIII <!-- glifo-ok: testo -->
  SII), lo stesso di «da riprendere».
- **Errore del caricamento.** T: l'Avviso a blocco di `componenti/Avviso` v139 (griglia neutra,
  segno pieno giallo, testo chiaro). App: l'Avviso comune, col «!» rosso nel fallimento come su
  tutte le pagine (sezione «Componenti», voce Avviso); testo e azione della tavola. Perche': un
  pezzo comune si allinea per tutte le pagine insieme, non in una.
- **Conflitti e «Cambiato dopo la richiesta».** T `role="status"`. App: `aria-live="polite"`, lo
  stesso annuncio al lettore di schermo. Perche': `role="status"` scritto a mano e' dell'Avviso
  (`tools/controlli_veste.py`); qui il segno non cromatico c'e' gia' (✕ e !). <!-- glifo-ok: testo -->
- **Nome nella proposta.** Come T va a capo prima del setup; in piu' il nome non si spezza
  dentro («M 31» resta intero: spazi non separabili). Perche': il collaudo 21/12 a 1280 lo
  spezzava in «M | 31».

## Selezione dei frame -- sul foglio nuovo (44.3.2.5, tavola v139 a 18cc36c8, 20/12)

Desktop dalla tavola `Selezione dei frame.dc.html`: testa, Le notti col calendario comune
(MeseDelCalendario), il resoconto, Da scartare, Frame per frame con riquadro, grafico, soglie e
formula, «scartate», le finestre di Sposta ed Elimina; il nuovo componente VistaFrame (le nove
celle, i tondi del centro e degli angoli, lo schermo intero), SceltaIcone (barre o linee, Scarta
o Tieni, anche nel Frame per frame delle Misure) e PallinoDelFiltro. Restano valide le voci delle due sezioni «Selezione dei frame» del passo 40.1. In piu':
- **Nessun progetto in corso: la carta «La scelta» sola.** Tavola: sotto restano Da scartare a
  zero e Frame per frame vuoto («Nessun frame in questa scelta.»). App: solo «La scelta» con
  «Nessun progetto in corso» e «Parti dalle notti». Perche': senza progetto la pagina non ha frame,
  e tre carte vuote ripetono la stessa cosa; il bottone e' la sola strada.
- **Si parte dal progetto anche dal menu**, come la tavola (`parti` vale «progetto» se non si
  sceglie); il rimando di Tutto della notte (`?notte=`) parte dalle notti, quello dei Progetti
  (`?progetto=`) dal suo progetto. La tendina elenca i progetti del gruppo «In corso» dei
  Progetti, non quelli in attesa o fermi, come la tavola.
- **Nella tendina dei progetti anche il setup**, accanto al nome e piu' chiaro (`nome` di
  RigaElenco). Tavola: solo il nome (`vociDD`). Difetto della tavola: un progetto e' oggetto e
  setup, e due progetti dello stesso oggetto su due setup avevano due righe uguali.
- **Telefono: l'anello sopra le barre** (regola in `vecchio/telefono.css` fino al passo 48): accanto, le ore
  della barra uscivano dallo schermo di 390.
- **Il riquadro della foto e' 3:2** come la tavola, con la foto intera dentro (prima seguiva il
  lato della foto). Centro e angoli sono le celle del foglio di nove ritagli, ognuna nel suo 3:2.
- **Tre campioni della legenda erano invisibili** nella tavola («tenuto a mano», «quello nel
  riquadro», «non misurato»: `data-serie="legenda"` senza stato, senza riempimento ne' tratto).
  App: ognuno e' disegnato come il pezzo che nomina (il segno tondo, la barra accesa, il
  quadratino tenue). Difetto della tavola, corretto.
- **Il confronto di una soglia e' una tendina** (`al-tendina`, «> maggiore di», «≥ da», «< minore
  di», «≤ fino a»), come la tavola; l'eccentricita' offre solo «>» e «≥», come prima.
- **Scarta e Tieni sono una scelta a due** («Esito del frame», `role="radio"`), con le icone
  croce e spunta, come la tavola; lo stato vero del frame resta nella riga sotto la foto.
- **Grafico e soglie solo sul desktop**: il telefono mostra i frame da rivedere uno alla volta e
  le soglie applicate, come la v76, fino al passo 48; le righe del resoconto sul telefono vanno
  su due righe come la v76 (`vecchio/telefono.css`), perche' le tre colonne della v139 spezzano «3 di 3 frame
  tenuti» una parola per riga.
- **Testi della tavola**: «★ notte con frame» nella legenda del calendario, «← → · S scarta · T
  tiene · Esc» nello schermo intero, il titolo senza sottotitolo sul desktop (il telefono tiene la sua riga della v76).

## Planner -- il cielo sul foglio nuovo (44.3.2.5, tavola v139 a 18cc36c8, 20/12)

Desktop dalla tavola `Planner.dc.html` (15-98) e `componenti/CieloLista`: i modi sopra il cielo,
la ricerca con «Liste pronte», i Criteri nel pannello Filtri (v115), la lista, la scheda, gli
avvisi sotto il cielo. Componenti comuni cresciuti: PillolaScelta col contatore (v110), Filtri coi
gruppi di forme diverse, numeri, tendina, nota e piede (v115), RigaElenco con valore, riga sotto e
barra (v119). Restano valide le voci della sezione «Cielo profondo, il modo Cielo senza carta»,
salvo quelle che questa cambia. In piu':
- **Inquadratura sul foglio nuovo** (tavola 113-225): cornice, righello, carta Schema, popover
  Setup, Setup virtuale e Mosaico, e l'aside nell'ordine della tavola: Progetto, Stanotte, `Pose`,
  Mesi buoni, Salva. Differenze:
  - **Stanotte sta nell'aside**, sempre: via il bottone «Stanotte ▾» e la carta sovrapposta al
    campo. La curva e' il Grafico comune.
  - **Via la riga dei tasti** sotto il righello («frecce 1°, maiuscolo 10°»), il suggerimento
    «[ ] ruota · + − zoom · A adatta» e il sottotitolo della rotazione: la tavola non li scrive
    a schermo. I tasti restano (funzione in piu' sul righello e sull'area); quelli dell'area si
    dicono nel suo nome per chi ascolta, come l'`aria` dell'immagine della tavola (942).
  - **Il bottone Setup non porta piu' il campo** (gradi): il campo sta nella pillola sotto il
    riquadro e nella carta Schema, come la tavola.
  - **Schema in SVG**, a scala vera: resta finche' la foto non arriva (45.0.1).
  - **Avviso dei frame** (rotazione misurata) e' Avviso riga; il segno ◎ diventa «?» (Avviso ha
    un insieme chiuso di segni).
  - **«Stelle»** e' l'etichetta corta della tavola: via «Frame per le stelle» e la riga sotto.
  - **`Pose`, nota delle ore annunciate dal plugin e non trovate** (`nonTrov`, 44.5.3): le notti e
    i filtri fra parentesi, perche' possono essere piu' d'uno; la tavola ne ha uno fisso nella frase.
  - **Popover Setup**: ogni setup e' una risposta di PillolaScelta, col campo, l'adattamento,
    il campionamento, il progetto e i frame in una riga sotto.
  - **Telefono** (passo 48): v139 non ha l'Inquadratura del telefono; i pezzi comuni passano al
    foglio nuovo dentro la v84 del telefono (Tema nuovo), il righello, il toast e la barra in
    corso del telefono restano v84 (`PlannerInquadraTelefonoRighello`, `...TelefonoSalva`); i
    popover sotto le due barre del telefono con regole di `vecchio/telefono.css`.
  - **Il nome del setup si taglia coi puntini** (`al-testo--una-riga`, tavola `al-testo--di-fila`):
    sul telefono a 390 px un setup lungo spingeva «Adatta» fuori dallo schermo. Difetto della
    tavola, corretto; a nome corto non cambia niente.
  - **Il telaio va pieno** (`data-pieno`, tavola `M.pienoD`): l'Inquadratura sta nella finestra,
    righello e «Aggiorna il progetto» compresi; lo chiede il Planner solo con l'oggetto arrivato
    (mentre carica o se non c'e' piu' resta la cornice).
  - **Telefono, testa di Stanotte**: dopo l'ora porta la data della notte, come la v84 del
    telefono; la v139 non ha il telefono.
- **Telefono, ricerca aperta**: il campo prende il posto della lente, che sparisce finche' la
  ricerca e' aperta (prima restava mezza sotto il campo). Le tre linguette della lista stanno a
  390 px col margine interno stretto (`vecchio/telefono.css`, passo 48).
- **La lista che non c'e' ancora non dice «0 oggetti»**: senza risposta, e col cielo di stanotte
  ancora da scrivere (`state: pending`), niente conto; al posto
  delle righe «Caricamento…» con sei righe finte (tavola, «lista in preparazione»), o «AstroLog non
  risponde, riprova.» se l'API e' caduta, oltre all'avviso sotto il cielo.
- **La lista e' sempre aperta sul desktop** nella sua colonna a destra, come la v119; il tasto ▴
  «Riduci la lista» la chiude in un bottone col suo nome e il conto, che la riapre. Prima si
  apriva solo dalle «Liste pronte». La scheda le lascia il posto (`--plan-right` 436), e
  scegliere una riga non chiude piu' la lista. Le tre liste si cambiano anche dalla lista stessa.
- **Criteri: il pannello Filtri.** «Altri criteri» non si apre piu' a parte: numeri e
  costellazione stanno sempre nel loro gruppo, come la tavola; «Ripristina» diventa «Togli i
  criteri» del piede, sotto il conto. Il titolo e' «Criteri di Migliori di stanotte», senza la
  riga «Valgono per la lista; la ricerca per nome li ignora.» (Marco 10/12): la tavola del 18/12
  non la porta (`sub: ''`). I passi spenti di altezza e durata sono `aria-disabled`.
- **Criteri, «Campo del setup» (Entra nel campo di {setup}).** Tavola: un interruttore. App:
  niente, come prima; arriva col setup del piano nella lista (`planner.md`).
- **I risultati della ricerca sono righe RigaElenco** in un `listbox`, come Cerca, non la scelta
  «risposta» della tavola: le frecce e Invio scelgono con `aria-activedescendant`, il campo
  tiene il fuoco. Il bottone Criteri accanto al campo e' il `bottone` di Filtri.
- **Le righe della lista sono RigaElenco**: numero, nome, info o barra del progetto, ore e riga
  sotto. Tavola: anche la pillola «com'e' alle {hh}»; app no (vedi sopra, la barra dell'ora e'
  il passo 45).
- **Scheda: il tipo senza pallino colorato** e senza la riga verticale dell'ora (passo 45); i
  bottoni a misura piena, non piu' piccoli. Le ore sotto la curva con `--plan-left` della tavola.
- **Avvisi sotto il cielo** nella griglia della pagina (`al-comune__griglia-3`), uno per carta
  larga, come `Sito mancante` della tavola.
- **Fuori, coi passi che li fanno.** Viste, «Cosa colora il cielo», «Mostra», ingrandimento,
  legenda, barra dell'ora e «Cercalo sulla sfera»: passo 45.0.3. Sistema solare
  ed Eventi (`PlannerSolare2`, `PlannerEventi2`): passo 45.1. Il piano della notte coi progetti:
  44.4.2. Il setup scelto nel plugin: 44.5.
- **Telefono non rotto** (passo 48): stessa pagina, la lente in alto a sinistra apre la ricerca,
  la lista sotto il cielo in una Carta; la Luna dei Criteri resta due per riga (`vecchio/telefono.css`).

## Planner -- Sistema solare (passo 45.1.4, tavola v139 PlannerSolare2, 29/12)

- **Ripresa consigliata, Sequenza.** Tavola: tempi e fotogrammi consigliati. App: tolti, nessuna
  fonte pubblica li regge; resta la riga su posa e fotogrammi al secondo.
- **Lune di Giove (46.4).** Tavola: le quattro col nome, posti simulati. App: i posti veri, anche davanti a Giove, con le
  loro ombre; nell'ombra di Giove solo il contorno. In piu' la carta «Lune di Giove» fra Quando e Ripresa: cosa fanno nella notte.
  Coi nomi che si coprirebbero (Giove sotto 5 px di raggio), o che cadono su nord ed est, restano i punti.
- **Le prossime opposizioni (46.6).** Tavola: solo la prossima, in fondo a «Quando», con «Porta la data lì». App: una carta
  dopo Ripresa con le prossime 12, diametro e altezza al meridiano; un clic sulla riga porta la data.
- **Curva dell'altezza.** Tavola: 14 ore. App: tutta la notte da mezzogiorno a mezzogiorno; per Sole,
  Mercurio e Venere il giorno. Ore scritte ogni tre.
- **Globo.** Tavola: foto fissa. App: mappa avvolta sul disco, con asse, fase e meridiano dell'ora.
- **Corpo fra i comandi.** Tavola: 24 px sotto il centro, il righello lo copre. App: centrato fra i
  comandi e il righello, intero.
- **Seeing del momento migliore.** Tavola: accanto all'ora. App: riga sotto, o andava a capo.
- **Sole.** App: «I prossimi giorni», non notti; Luce bianca e Hα cambiano insieme foto e filtro dei
  numeri (Marco 29/12).
- **Corpo che resta basso.** Tavola: «non sale», la sera «tramontato». App: quanto sale e a che ora;
  la riga di oggi dice quanto e' salito.
  Il Sole ha lo stesso il momento migliore, con la pillola «basso» (Marco 29/12).
- **Ora di partenza.** Tavola: adesso. App: di giorno Luna e pianeti della notte partono da stanotte,
  da quando sono utili.
- **Sito.** Tavola: assente. App: il nome sotto data e ora.
- **Mosaico, zona.** App: il gesto si ferma a un diametro dal centro del disco.
- **Setup virtuale.** App: anche l'apertura, che serve al rapporto focale.
- **Tema chiaro.** Tavola: comandi sul cielo bianchi su bianco. App: testo scuro; la barra del
  righello resta scura, anche nel Cielo profondo (difetto corretto).
- **Righello e riquadri.** App: gli stessi pezzi del Cielo profondo.
- **Impostazioni, Planner.** App: una carta in piu', le soglie del Sistema solare.
- **Sul terminatore (46.3).** Tavola: non c'e'. App: sulla Luna una carta fra Quando e Ripresa (Marco 29/12).

## Planner -- Eventi (passo 45.2.2, tavola v139 PlannerEventi2, 30/12)

- **Parti alle, Aggiungi al piano, sequenza.** Tavola: ci sono. App: tolti, gli eventi sono solo
  informazione (Marco 7/12).
- **Mappa (45.3).** Tavola: Leaflet, posti numerati, posizione. App: mappa disegnata da noi, solo striscia, linea e
  sito; niente posti (Marco 29/12). Sotto: ingrandimento, «Centra sul sito» e credito al posto dei momenti.
- **Mappa che non arriva (45.3).** Tavola: assente. App: «OpenStreetMap non risponde» e Riprova nel piede, con la linea
  chiara sotto quella tratteggiata; se non risponde AstroLog, «Mappa non disponibile» e Riprova.
- **Orologio del computer (45.3).** Tavola: «Orologio del computer», sempre scritto, prima del meteo. App: «Orologio di
  questo computer», quello che guarda e non il NAS; si controlla con un pulsante, dopo il meteo.
- **Calendario (45.3).** Tavola: da «parti alle» a 10 minuti dopo l'evento. App: dal primo all'ultimo momento, almeno un
  minuto; «parti alle» non c'e'.
- **Dove metterti.** Tavola: i posti. App: distanza e verso della linea centrale, con lo schema della
  striscia; il sito sta sopra o sotto la linea dalla parte vera.
- **Corpo.** Tavola: foto fissa. App: il globo del Sistema solare, con fase e asse di quell'ora.
- **Giove e la sua ombra.** Tavola: l'ombra a meta' strada. App: dov'e' all'ora dell'evento; con due ombre
  l'orario e' quello in cui ci sono tutte e due.
- **Congiunzioni, Lune di Giove.** App: «Incontri» e «Ombre su Giove», cio' che sono.
- **Incontro, «non entrano nel campo».** App: non scritto, si vede nel disegno.
- **«Prossimo evento», «Dettagli».** Tavola: titoli dentro le carte. App: tolti, sono gia' il nome della carta.
- **Crediti delle immagini.** Tavola: assenti. App: in fondo ai Dettagli.
- **Campo accanto al setup.** Tavola: «115,4′ × 77,1′». App: «1,9° × 1,3°», come nel Cielo profondo.
- **Conto alla rovescia.** Tavola: «fra 7 h 36 min», «fra 1 giorno». App: «tra 7 h 36», «domani», come
  il resto dell'app.
- **Occultazione.** Tavola: il pianeta appena fuori dal bordo. App: sul bordo, dove sparisce e ricompare
  davvero; un'ora sotto l'orizzonte non si scrive.
- **Incontro.** Tavola: «alba civile» fra i momenti e «prima dell'alba» in lista. App: tolti, l'ora
  scelta e' gia' quella buona; in lista dice se e' basso.
- **Ombra su Giove.** Tavola: Io disegnata accanto a Giove. App: tutte le lune dove sono (46.4).
  «Io entra» (solo se la luna sta sul disco con l'ombra) e' nei Dettagli, non fra i momenti sul cielo.
  «Ombra sul disco, 2 h 16 min»: assente, ci sono le due ore.
- **Altezza.** Tavola: «sopra 30° da Cima Ekar». App: «sopra 30°»; il sito e' nella barra in alto.
- **Contatti di un'eclissi di Sole.** Tavola: «primo contatto», «ultimo contatto»; di Luna «ombra,
  inizio / fine». App: «parziale, inizio / fine» per tutte e due, e l'anello o la totalita'.
- **Lista.** App: dice fin dove satelliti e ombre sono cercati; Riprova dice che CelesTrak accetta una
  richiesta ogni 2 ore.
- **Avvisi.** Tavola: righe disegnate a mano. App: il pezzo `Avviso`, anche per il cielo senza eventi.
- **Altezza della pagina, rosa di nord ed est.** App: come il Sistema solare; «est» non tocca piu' la riga.
- **Impostazioni, Planner.** App: una riga in piu', gli incontri, nella carta Sistema solare.

## Progetti -- gruppo Sistema solare (passo 45.1.5, tavola v139 Progetti, 29/12)

- **Ripresa, Durata nel piano, Nel piano, Ultima volta nel piano, Aggiungi al piano.** App: assenti,
  e nella riga niente a destra. Perche': chi esegue il video e' da decidere (Marco 7/12).
- **Il momento migliore.** Tavola: assente. App: l'ora delle prossime 24 e la sua finestra.
- **Barlow e rotazione.** Tavola: assenti. App: righe della scheda.
- **Riga «Corpo».** App: tolta, e' gia' il titolo.
- **Nome.** Tavola: «Luna · mosaico intero». App: «Luna · mosaico»; una zona ha il nome del cratere al
  suo centro.
- **«Elimina».** Tavola: nel menu «⋯». App: pulsante in vista accanto ad «Apri nel Planner ↗».
  Perche': sarebbe l'unica voce del menu.
- **Setup sotto il titolo.** Tavola: sotto il nome e nella riga «Setup». App: solo nella riga.
- **Planner, il pulsante.** App: riaperto da Progetti e cambiato, «Aggiorna il progetto».
- **Telefono.** App: il gruppo non c'e', come il Planner del Sistema solare (passo 48).

## Tutte le pagine -- una parola, una chiave (44.3.2.5 ultimo commit, Marco 20/12)

Ogni parola che piu' pagine dicono ha una chiave sola (`i18n/it-parole.ts`); la maiuscola a
inizio frase la mette il codice. Cio' che cambia a schermo rispetto alla tavola:
- **Inglese, decisioni di Marco 20/12.** «Catalogue» ovunque (prima anche «Catalog»); il setup
  e' «Rig», «Rigs» negli elenchi; un progetto e' «in progress» (anche nella ricerca), una
  scansione «running»; «The measures», «Other measures»; «Never rises from {sito}» (prima «Does
  not rise from»); «Cannot be saved»; «A night in {mese}» (prima «One night of»); «Seeing needs
  a Meteoblue key.».
- **Inglese, plurali.** «no hours», «no objects», «no projects», «Identifying objects» (prima al
  singolare o con l'articolo).
- **Attrezzatura, tessere del tipo.** Tavola: «Filtro» maiuscolo fra le altre minuscole. App:
  «filtro», come le altre (difetto della tavola, corretto).
- **Pillola «? non disponibile».** Tavola: «Non disponibile» maiuscolo fra pillole minuscole.
  App: minuscolo, come le altre.
- **Scansione interrotta o bloccata.** Il «!» e' il segno della ricevuta, non del testo: a
  schermo identico, la parola tradotta non lo porta piu'.
- **Frame per frame, allo zenit.** Una parola sola con «allo zenit» della tendina: a schermo
  identico.

## Componenti comuni -- Ripresa, BarraFiltri, Filtri, CalendarioNotti, Striscia (44.3.2.5 Notti, 19/12)

Portati con le Notti, che li mostrano, ognuno in un buco del foglio nuovo (`Tema foglio="nuovo"`)
col modo e l'accento del `Tema` piu' vicino. Restano diversi:
- **Le pagine non ancora portate perdono le loro misure.** Dashboard e Meteo sono portate
  (20/12): la Ripresa e' quella della tavola, senza fondo suo, anche sulla protagonista del
  Meteo.
- **Il telefono della Striscia** resta quello della v76, come il telefono delle Notti.
- **La cornice dei calendari** (`CorniceCalendario`) resta la v58 per il telefono dei Progetti;
  la Selezione e' sul calendario della tavola dal 20/12. La Luna della Dashboard e' sul calendario della tavola dal 20/12.
- **Pillola `base`** (la pillola senza esito della tavola) e **le colonne libere di RigaElenco**
  (la riga a sei colonne di *A confronto*) sono nuove; le altre pagine non le usano.
- **Un filtro sconosciuto nella barra** e' un pezzo vuoto e tratteggiato; «senza filtro» e' tenue.

## Tutte le pagine -- Il foglio desktop rifatto sui pezzi (passo 44.3.2.8.1, 18/12)

Le tavole di `handoff/desktop/pagine/` (foglio v139) disegnano ogni cosa ripetuta con un pezzo
del catalogo (`handoff/desktop/catalogo/estratti.json`, 57 voci) e misure, colori e angoli dalla
scala del foglio; l'app mostra ancora il disegno di prima. Perche': l'app prende il foglio col
passo 44.3.2.5 (un foglio solo); fino ad allora vale l'elenco qui sotto, voce per voce le
«Differenze per Marco» del passo 44.3.2.8.1 in `docs/piano.json`.
- **Misure sulla scala.** Tavola: spazi solo `--s-1..9` (2-64), angoli `--r-1..5`, testi
  `--t-*`, colori dai token, nessun px o colore scritto negli script. App: i valori a mano di
  prima (per esempio angoli 14, 22, 36; spazi 6, 10, 14).
- **Pulsante e campi.** Tavola: Pulsante alto 40, testo 13 peso 500; Campo col bordo, alto 36;
  sul telefono Pulsante, Campo e Tendina alti almeno 44. App: 44 ovunque, testo 14 forte, campo a
  pillola senza bordo.
- **Scelte.** Tavola: la voce scelta e' piena nel colore della scelta (Segmentata, Pillole,
  Tessera, notti di tendenza, filtri accesi), le altre sul fondo della Pillola o della Tessera.
  App: anello o contorno dell'accento, fondo trasparente.
- **Segni e passi.** Tavola: Segno da 24 (Avviso, Passi di Primo avvio e della Dashboard, esempi di
  Si cercano): fatto buono con la spunta, passo attuale neutro con l'anello, saltato neutro senza
  tratteggio. App: tondi da 28-44, passo attuale pieno nell'accento, saltato tratteggiato. Il
  Primo avvio ha i Segni della tavola dal 19/12 (44.3.2.5); restano Dashboard ed esempi di Si cercano.
- **Tieni e scarta in Selezione dei frame.** Tavola: una Scelta Segmentata con le icone croce e
  spunta al posto dei due tondi da 56; lo scarto scelto prende il colore della scelta, non il
  rosso. App: i due tondi, lo scarto rosso.
- **Contatori, pallini, pillole.** Tavola: − e + di Progetti e Piano della notte sono il
  Contatore (bottoni tondi, valore fra i due); pallino di legenda e del filtro da 8 (prima 10);
  anni di Statistiche, conteggi della Dashboard ed esiti di Sistema sono la Pillola. App: tasti
  e pillole fatti a mano.
- **Modulo.** Tavola: il modulo dentro una carta ha il fondo della Carta senza anello
  dell'accento, campi sempre pieni, valore calcolato in Testo medio senza puntini. App: fondo
  carta-2, anello dell'accento, campi senza fondo, valore sottolineato.
- **Grafici, calendario, Luna, icone.** Tavola: curve da 1,75 con l'area che sfuma, caselle del
  calendario alte 44 con 8 fra loro, Luna nuova e piena col disco da 16, icone a tratto 2 sulla
  scala (16, 24), barrette con angoli da 4. App: curve da 2,5, caselle 42 e 6, glifi, tratti da
  1,5 a 2,6.
- **Il telefono.** Tavola: le pagine desktop non hanno piu' la variante telefono (d5c06939, 14/12);
  i componenti la tengono e si ridisegnano dopo. App: la variante telefono di ogni pagina.
- **Riepilogo, carta Setup senza setup noto.** Tavola v139: la carta c'e' sempre, ma nessuno stato
  la disegna vuota. App: titolo «Setup non disponibile» (Marco 21/12, Issue #159), la freccia ad
  Attrezzatura, nessuna tessera.
- **Attrezzatura per i piani di N.I.N.A.** Tavola v139: «{n} da indicare» sul setup e in testa alle
  Parti, l'anello dei Filtri col suo elenco. App (Marco 21 e 22/12, 44.4.2.4): «Mancano {n} dati al
  piano» sulla carta del setup, una carta con l'elenco e i link fra il nome e il Treno ottico, «Al
  piano manca: …» sul pezzo, «Senza ruota» nella scelta della ruota; la carta Filtri elenca i posti
  della ruota (Posto · N.I.N.A. · Filtro) con «Modifica», l'anello sotto.
- **Impostazioni, Piano della notte.** Tavola: nessun pannello flat. App: «Pannello flat» si' o no
  sotto «Flat a fine notte» (44.4.2.4). Tavola: a destra del tempo solo la fonte. App: se il numero scritto e' lontano
  dal misurato, «le tue ultime notti: 84 s» («la prova dei tempi» finche' c'e' solo quella) e «Usa» (Marco 31/12/2026, 44.5.2.3).
- **Impostazioni, Accesso, e la pagina con cui si entra.** Tavola: nessuna. App (Marco 27/12/2026, su un'immagine
  coi pezzi della consegna): sezione dopo Notifiche, carta da 480 per nome e password (44.8.2, ADR 0058).
- **Ricerca, elenchi.** Tavola: righe tutte in fila. App: venti per pagina, con «Indietro», «Avanti» e
  «21–40 di 505» in fondo (Marco 26/12/2026).
- **Ricerca, posa dai dati del setup** (46.13.6). Tavola: niente. App: un avviso sopra l'editor dice quali numeri del setup scrivere; in
  Attrezzatura l'ottica ha «Ostruzione», la camera «Efficienza di picco», «Elettroni per ADU» e «Pozzo pieno». Perche': senza, la posa satura
  (ADR-006 del plugin, Marco 1/1/2027).
- **Ricerca, Misure.** Tavola: una colonna «Residuo», carta dei residui larga 5. App: «Dagli altri» e «Dall’orbita», carta larga 4 e
  tabella 8 (44.6.12).

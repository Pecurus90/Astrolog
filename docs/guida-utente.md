# Guida a AstroLog

AstroLog cataloga le tue sessioni di astrofotografia. Gli indichi dove tieni i FITS, lui legge
gli header, riconosce cosa hai ripreso e ricostruisce la tua cronologia osservativa.

Non c'e' nessuna registrazione, e sul tuo computer non chiede password: gira sul tuo computer, e i tuoi file non li
manda a nessuno. Li **legge soltanto**: non li sposta, non li rinomina, non li tocca.

Questa guida racconta **cio' che l'app fa adesso**. Quello che ancora non fa e' detto in fondo,
apertamente, invece di essere lasciato indovinare.

AstroLog gira in **una copia sola** per volta sugli stessi dati: se la apri una seconda volta (o
se sul NAS parte un secondo container sulla stessa cartella dei dati), la seconda non si avvia e
dice *AstroLog e' gia' aperto*. Due copie insieme farebbero sparire i frame a vicenda.

**Sul NAS chi e' in casa entra senza password** finche' non la imposti. Prima di aprire la sua porta sul
router impostala: *Da un altro dispositivo*, piu' avanti, dice come.

## Installarla su un NAS (anteprima)

Sul NAS AstroLog si installa dall'**app Docker** del NAS (Container Manager, Container Station,
l'app Docker di UGOS, Portainer...), senza terminale. Serve un NAS con Docker e un processore
Intel, AMD o ARM a 64 bit.

1. Nell'app Docker crea un **progetto** (o *stack*, o *compose*) e incolla il contenuto di
   [`compose.yaml`](../compose.yaml).
2. Cambia le due righe segnate: l'indirizzo con cui apri il NAS nel browser (per esempio
   `192.168.1.10`), e la cartella dove tieni le foto astronomiche, che l'app legge soltanto.
3. Avvia il progetto. Le immagini si risolvono subito col catalogo di stelle D05, che e' dentro
   l'immagine; intanto, in sottofondo, l'app scarica il D50 (circa 900 MB, una volta sola), piu'
   profondo, che ASTAP usa da solo appena e' arrivato. Se la linea cade, riprova ogni 10 minuti
   da dove si era fermata.
4. Apri `http://<indirizzo del NAS>:8765` nel browser.

E' un'**anteprima**: serve a provarla, non ancora a tenerci l'archivio.

## Il primo avvio

La prima volta l'app ti fa **cinque domande**, e poi si toglie di mezzo.

A sinistra vedi i passi, col loro nome e quello dove sei; a destra la domanda di quel passo, e in
fondo i comandi: *Salta*, *Indietro*, *Avanti*. Sul telefono i passi diventano una fila di segni in
alto e i comandi restano sempre in vista in fondo allo schermo.

1. **Nome utente.** Per ora l'app lo conserva soltanto. Si puo' lasciare vuoto.
2. **Sito di osservazione.** In *Cerca un luogo* scrivi un nome e scegli fra quelli che compaiono -- ognuno ti
   mostra le sue coordinate, cosi' scegli sapendo su cosa: l'app le riempie da sola, e da quelle
   ricava **il fuso orario e l'altitudine** senza chiedertele. Se preferisci, o se sei senza
   rete, **scrivi tu nome e coordinate**: la strada manuale e' sempre aperta, e non e' un
   ripiego -- e' li' fin dall'inizio, perche' i siti bui dove si osserva spesso la rete non ce
   l'hanno. Le coordinate le puoi scrivere come le scrivi di solito -- `46,4843` o `46.4843`, e
   anche `46,4843 N` -- e se una e' fuori scala te lo dice **sotto il campo**, prima che tu prema.
   Poi ti chiede il **Bortle**, da 1 a 9: non scegli un numero al buio,
   scegli guardando **cosa ci si vede** -- se la Via Lattea proietta ombre o se di notte si legge
   il giornale -- e la misura del cielo la ricava l'app da quella. Puoi **non rispondere**: il
   sito si salva lo stesso, e il cielo resta vuoto invece di prendersi un valore che non hai
   dato. Il sito si salva con **Salva sito**, in fondo insieme agli altri comandi, e poi si passa
   al passo dopo; **Avanti** va oltre senza salvare.
3. **Tema.** Scegli come si vede l'app: **Chiaro**, **Scuro** o **Automatico**, e uno dei cinque
   accenti, ognuno con un campione nel modo che stai usando. La scelta vale subito e la cambi
   quando vuoi da *Impostazioni*, *Generale*. **Automatico** e' scuro dal tramonto all'alba del
   tuo sito predefinito e chiaro di giorno, e cambia da solo all'ora giusta: per questo ha bisogno di
   un sito, e se hai saltato il passo prima non si puo' scegliere -- te lo dice sotto i tre modi.
   Appena dichiarato un sito, finche' l'app non ha calcolato tramonto e alba resta scuro.
4. **Cartelle.** Scrivi il percorso di una cartella e premi *Verifica*: l'app conta i
   FITS che ci sono **prima** di registrarla, cosi' ti accorgi subito se hai puntato la cartella
   sbagliata. Se la cartella non si raggiunge te lo dice, e non ti lascia aggiungerla. Se il
   conteggio non arriva in fondo -- un archivio enorme, o una sottocartella che non risponde --
   dice *Conteggio parziale*: potrebbero essercene altri. Sul NAS
   il percorso non lo scrivi: l'app gira dentro un container e i suoi percorsi non sono i tuoi,
   quindi ti fa **sfogliare** le cartelle e ti mostra in alto dove sei arrivato.
5. **Seeing (Meteoblue).** Se hai una **chiave Meteoblue** la scrivi qui: l'app la prova
   sul tuo conto e la tiene solo se vale, e da li' il seeing arriva ora per ora per sette notti.
   Non e' obbligatoria, e la maggior parte di chi comincia non ce l'ha: senza, il seeing non c'e' e
   il resto del meteo funziona uguale. La puoi mettere anche dopo, nelle Impostazioni.

**Puoi saltare, da qualunque passo, e non ti viene chiesta nessuna conferma.** Saltare e'
una scelta legittima: l'app cataloga e cerca lo stesso. L'unica cosa che non puo' fare e' creare
le **notti**, perche' una notte e' una data *piu' un sito*, e senza un sito non sa in che fuso
comincia e finisce la tua nottata. Preferisce dirtelo piuttosto che inventarsene uno.

Al quarto passo puoi indicare **quante cartelle vuoi**: ne aggiungi una, compare nell'elenco, ne
aggiungi un'altra. Prima di registrarne una l'app la **guarda** e ti dice quanti file FITS ci sono
dentro, cosi' ti accorgi subito se hai puntato la cartella sbagliata. Dove l'app ha una radice dei
dati -- e' il caso del NAS -- le cartelle si **scelgono da un elenco** invece di scrivere il
percorso a mano: entri dentro con un clic, risali con *Cartella superiore*, e quando sei dove
vuoi premi *Seleziona la cartella*. L'elenco parte dalla cartella dei dati e non esce da li'.

Se l'app non trova **ASTAP** sul tuo computer, aggiunge un **sesto passo**: ASTAP e' il
programma gratuito con cui l'app riconosce cosa hai ripreso, confrontando le tue foto col cielo.
Ti dice dove prenderlo, e se ce l'hai gia' ti lascia indicare dove sta -- il **programma**, non la
cartella dove l'hai installato. Puoi incollarlo come te lo copia Windows, virgolette comprese.
Appena scrivi il percorso l'app ti risponde se quel programma c'e'
davvero, cosi' un percorso sbagliato lo correggi subito invece di scoprirlo a lettura finita, e
quello che hai scritto si salva anche se non premi *Verifica percorso*. L'app non scarica e non installa
niente da sola. Puoi saltarlo: senza, l'app cataloga i file, mette in ordine i nomi e conta le ore,
ma non sa dirti **cosa** hai fotografato -- e quando lo installerai, i frame che aspettano verranno
riconosciuti. Se hai tutto a posto quel passo non compare nemmeno.

Quando chiudi il primo avvio, **l'app si mette a leggere da sola** le cartelle che le hai indicato:
non devi cercare nessun pulsante. Se non ne hai indicata nessuna non parte niente, e l'app funziona
lo stesso.

Dopo *Fine* l'app ti mostra **cosa hai dato**: il nome utente, il sito col suo cielo, quante
cartelle e se la scansione e' partita, e se c'e' la chiave per il seeing. Cio' che non hai dato
lo dice (*Nessun sito*, *Nessuna*, *Senza chiave*); se del sito o delle cartelle non riesce a
sapere, quella riga non la mostra. Da li' entri con *Apri AstroLog*: finche' non lo premi la
schermata resta. Se invece premi *Salta*, entri subito.

Che tu completi o che tu salti, l'app **si segna che le hai gia' viste**, e al prossimo avvio non
te le richiede.

## Come ci si muove

In alto c'e' il menu delle pagine: la **Dashboard**; **Pianifica**, che apre *Piano della notte*
(in che ordine riprendere, stanotte) e *Planner* (cosa c'e' da riprendere); la **Ricerca**, per
chi misura variabili, esopianeti e asteroidi; poi *Progetti*, *Notti* e *Meteo*. **Altro** tiene le
pagine che si aprono meno spesso: *Archivio*, *Statistiche*, *Selezione dei frame* e
*Attrezzatura*. Se la Ricerca non ti serve la spegni in *Impostazioni*, *Generale*: sparisce dal
menu e i suoi dati restano. A destra ci sono *Da confermare*, dove leggi quante cose aspettano una
risposta senza aprirla, e l'ingranaggio delle **Impostazioni**, che in fondo hanno i **Crediti**:
chi fa i dati, i servizi e i programmi che l'app usa. Una pagina che non c'e' ancora ha gia' la sua
voce, e aprendola leggi che sta arrivando. Se apri un indirizzo che non porta a nessuna pagina -- scritto
male, o tenuto nei preferiti da una pagina che non c'e' piu' -- l'app te lo dice e ti riporta alla
Dashboard.

In alto c'e' il **nome della pagina** che stai guardando, poi la **ricerca**, la **scansione** e,
a destra, la **pastiglia di Stanotte**.

La **ricerca** trova cio' che hai nell'archivio, da qualunque pagina: oggetti, notti, attrezzatura
e siti. Premi *Cerca* (o Ctrl K; sul Mac Cmd K) e scrivi: sotto il campo si apre un elenco diviso
in quattro gruppi, con poche voci per gruppo e, quando ce ne sono altre, quante sono in tutto
("5 di 23"): per vedere le altre scrivi qualche lettera in piu'. Un oggetto lo trovi con ogni suo
nome, anche quello comune; una notte con la data, come la scrivi tu, o col nome di un oggetto che
hai ripreso quella notte. Ogni voce dice quanti frame e quante ore porta; se i file non dicono la
durata leggi "senza durata", mai zero ore. Con le frecce scegli e con Invio apri, oppure tocchi la
voce: un oggetto apre l'Archivio su di lui solo, una notte la sua notte, uno strumento la sua riga in
Attrezzatura, un sito il suo posto nelle Impostazioni. Esc chiude; sul telefono c'e' *Annulla*.
Se non trova niente te lo dice. Trova anche le pagine dell'app e le voci delle Impostazioni.

La scansione dice com'e' messa: inattiva ti dice quando e' stata l'ultima (*Ultima scansione*)
e ti offre *Scansiona*; in corso ti dice cosa sta facendo, con i numeri e una
barra che avanza, e la puoi interrompere da qualunque pagina con *Interrompi*; *Interrotta* ti offre
*Riprendi*; se e' *Bloccata* ti dice perche', con *Dettagli*, e ti offre *Scansiona* per ripartire. Se qualcosa non si e' potuto leggere -- una cartella
irraggiungibile, o caduta mentre la leggeva -- lo trovi scritto in cima alla pagina, con *Dettagli*
che ti porta dove si sistema.

La pastiglia dice **da dove osservi** e, col disco, che luna fa. Premila e si apre **Stanotte**:
- il **sito**: se ne hai piu' di uno li trovi tutti e scegli quello di stanotte -- diventa il tuo
  sito predefinito, e Luna e meteo si aggiornano. Sotto c'e' che cielo ha, con il Bortle e
  la sua misura, e *Gestisci i siti*. Se non hai ancora un sito, la pastiglia dice *Seleziona
  sito* e Stanotte ti porta dove lo dichiari;
- la **Luna**: che fase e', quanto e' illuminata, a che ora sorge e tramonta. Gli orari sono
  quelli del **tuo sito**, anche se guardi l'app da un altro fuso. Se una notte la Luna non sorge
  o non tramonta, c'e' scritto: non un trattino;
- il **meteo di stanotte**: il verdetto, le ore di posa, quanti modelli sono d'accordo e il vento in
  quota, col collegamento al **Meteo** per il resto. Se la previsione non c'e', te lo dice.

Su uno schermo largo Stanotte resta aperta accanto alla pagina; su uno piu' stretto si apre
sopra, e la chiudi con *chiudi*, con Esc o toccando fuori. L'app ricorda se l'avevi lasciata
aperta. Sul **telefono** le pagine principali -- Dashboard, Notti, Archivio, Progetti -- stanno in
basso, e *Altro* apre un foglio con la scansione e tutte le altre.

Le **Impostazioni** sono una pagina sola con dentro le sue sezioni --
ognuna col suo indirizzo, quindi ci torni col tasto indietro e il collegamento si manda a
qualcuno. La prima con le tue cartelle e' **Cartelle e scansione**: quelle che l'app legge, quanti
frame ne sono entrati in archivio, se al momento si raggiungono. Da li' ne aggiungi una (scrivendo
il percorso, o sfogliando le cartelle se l'app gira sul NAS): *Verifica* guarda dentro e ti dice
quanti file FITS ci sono, senza registrare niente, e *Aggiungi cartella* la registra. Una cartella
la togli con *Togli* -- e togliere **non cancella niente**: l'app smette di leggerla, e i frame
gia' entrati restano con la loro storia. Te lo chiede prima, nella riga stessa. Accanto c'e' la
carta **Scansione**: quando e' stata l'ultima e cosa ha trovato, o quanti file ha letto se sta
girando, col tasto per avviarla o interromperla -- lo stesso di *Scansiona* nel menu
dell'ingranaggio.

**Se sposti le foto** -- su un altro disco, perche' il disco ha cambiato lettera, o perche' passi
al NAS -- non rimuovere la cartella e non aggiungerla di nuovo: le risposte che hai dato in *Da
confermare* su che file sono resterebbero legate al percorso vecchio. Hai due strade. Se aggiungi
il posto nuovo, l'app guarda dentro e, se ci trova gli stessi file di una cartella che conosce e
che non raggiunge piu' (o che avevi rimosso), te lo dice -- *Cartella gia' registrata* -- e
con *Usa questo percorso* la sposta invece di aggiungerne una nuova. Oppure, su ogni cartella
dell'elenco, *Sposta*: scrivi dove stanno adesso i file, *Verifica* controlla che siano gli
stessi senza cambiare niente, e *Usa questo percorso* la sposta. In tutti e due i casi, se non
sono gli stessi file, te lo dice e non cambia niente. Dopo lo spostamento la cartella e' la stessa di prima, con i suoi frame e le tue
risposte, e leggendola di nuovo non entra niente due volte.

**Se aggiungi una cartella che ne contiene altre gia' in elenco** -- per esempio `D:\Astro`
quando hai gia' `D:\Astro\M31` -- l'app te lo dice prima di aggiungerla: *Contiene una cartella
gia' in elenco*, con il percorso e quanti frame ha (o tutte, se sono piu' d'una). Con
*Sostituisci* la cartella nuova prende il loro posto: i loro frame e le risposte che hai dato
restano, e la scansione legge solo i file che stanno fuori da loro. Se invece scegli una cartella
che sta **dentro** una gia' in elenco, l'app non la aggiunge e ti dice perche': i suoi file li
legge gia'. Vale anche al primo avvio.

Poi **Siti**: da dove osservi. Ci trovi i posti che hai dichiarato, con le loro
coordinate e che cielo hanno, e uno segnato **predefinito** -- e' quello da cui l'app calcola le notti
e l'altezza degli oggetti; gli altri servono alle uscite. Se i tuoi file non dicono da dove hai ripreso, come quelli
dell'ASIAIR, altezza, Luna e cielo di quei frame si calcolano dal sito della loro notte, se no dal predefinito: se
cambi sito alla notte, o cambi predefinito, l'app li rifa' da sola. Di ognuno puoi modificare nome,
coordinate e cielo (*Modifica*), impostarlo come predefinito (*Imposta come predefinito*), o
eliminarlo (*Elimina il sito*). **Il cielo si corregge quando vuoi**:
cambia davvero -- un lampione nuovo, un quartiere che spegne di notte -- e prima lo sceglievi una
volta al primo avvio e restava li'. Se non sai che cielo hai, lo lasci in bianco: il sito funziona
lo stesso, quello che manca e' il confronto fra una notte e l'altra quando cambi posto.

Un sito che tiene delle notti **non si rimuove**: l'app te lo dice, e ti dice quante ne tiene.
Aggiungerne uno lo cerchi per nome, oppure ne scrivi le coordinate a mano -- e la strada a mano e'
sempre aperta, perche' dove si osserva la rete spesso non c'e'.

**Codice MPC**: solo se mandi misure di asteroidi e comete al Minor Planet Center e hai un codice di osservatorio. Con il
codice AstroLog chiede ogni giorno al Center quali delle tue misure ha pubblicato e dove. Per farlo gli manda le sigle che hai
dato tu alle misure, o le righe che gli hai gia' inviato: nient'altro. Lascialo vuoto e non chiede niente.

**L'orizzonte del sito** e' il cielo che da li' si vede davvero. Ha un **bordo basso** -- alberi,
case, montagne, il parapetto -- e, se riprendi da un balcone, da una finestra o sotto una gronda,
un **bordo alto**. Puoi dirlo in due modi, anche insieme:

- **il file `.hrz` di N.I.N.A.** (*Importa il .hrz*), un testo con una coppia *azimut altezza* in
  gradi per riga: porta solo il bordo basso. L'app lo legge come lo legge N.I.N.A.;
- **i punti dei bordi** (*Importa i punti*), una tabella con una riga per ogni punto che hai
  misurato: *azimut; altezza; basso* oppure *alto*. Come si fa e' spiegato qui sotto.

Se li hai tutti e due, in ogni direzione vale il bordo basso piu' alto. Un file che non si legge te
lo dice e lascia quello di prima. Il **margine dai bordi** (parte da 2°) e' quanto stare lontani
dagli ostacoli: alza il bordo basso e abbassa il bordo alto. Se i primi o gli ultimi frame vicino a
un ostacolo escono scuri, alzalo.

Sotto, **L'orizzonte a 360°** disegna il sito visto dall'alto, nord in alto: la parte grigia e'
coperta, il tratteggio e' l'altezza minima del Planner. Passando sul disegno, o con le frecce, leggi
per ogni direzione i due bordi e da che altezza a che altezza il cielo e' utile. Accanto c'e'
l'elenco dei punti: *Togli* leva quello sbagliato, *Annulla* lo rimette. Le ore visibili e i mesi
buoni dei tuoi progetti si rifanno subito, quelle del Planner entro poco; il Piano della notte
mette ogni blocco dentro la finestra. Senza orizzonte conta solo l'altezza minima.

### Come si misura la finestra

Serve sapere, dal punto in cui sta il telescopio, a che direzione (azimut: 0 nord, 90 est, 180 sud,
270 ovest) e a che altezza comincia e finisce il cielo.

1. **Mettiti dove sta il telescopio**, con gli occhi all'altezza del tubo. Con un ostacolo vicino
   spostarsi di mezzo metro cambia i gradi di molto.
2. **Usa un'app che mostra azimut e altezza sull'immagine della fotocamera**, come Theodolite, e
   scegli il **nord vero**, non quello magnetico. Il telefono vicino a una ringhiera di ferro o alla
   montatura sbaglia la direzione: controllalo su un oggetto conosciuto, per esempio la Luna, di
   cui l'app o un planetario ti dice l'azimut. Chi ha gia' allineato la montatura puo' puntare il
   bordo col telescopio e leggere azimut e altezza da N.I.N.A.: e' piu' preciso.
3. **Segna il bordo basso** (parapetto, tetti, alberi) da un lato all'altro della finestra, un punto
   ogni 10-20 gradi e uno a ogni spigolo. Poi fai lo stesso col **bordo alto** (gronda, tetto,
   tenda).
4. **Chiudi i lati.** Il bordo basso continua oltre l'ultimo punto, quindi per dire «da qui in la' c'e'
   il muro» aggiungi, appena fuori dalla finestra, un punto basso a **90**: uno a sinistra e uno a
   destra. Tutto cio' che sta dietro risulta coperto.
5. **Scrivi la tabella** in un foglio di calcolo o in un file di testo e salvala come CSV. Una
   finestra che guarda da est a sud-ovest, con un parapetto a 20° e una gronda a 60°:

   ```
   azimut;altezza;bordo
   99;90;basso
   100;20;basso
   170;18;basso
   240;20;basso
   241;90;basso
   100;65;alto
   170;58;alto
   240;65;alto
   ```

6. **Importala e guarda il disegno**: la parte chiara deve somigliare al cielo che vedi. Un punto fuori
   posto si vede subito, e si toglie dall'elenco.

Dove non hai segnato un bordo alto il cielo e' libero fino allo zenit. Due punti alti si uniscono con
una linea se distano fino a mezzo giro: se fra loro c'e' del cielo libero, dillo con un punto alto a
**90**. Il bordo alto vale solo in AstroLog: N.I.N.A. non ce l'ha, ma non serve, perche' gli orari del
piano sono gia' quelli giusti. Se la tabella ha tre numeri per riga (*azimut, altezza minima, altezza
massima*) si legge lo stesso.

Poi **Meteo**: su cosa si apre il Meteo -- *Deep sky*, le notti, oppure *Sole*, i giorni; la scelta si
salva subito -- e da dove vengono i dati: Open-Meteo per il meteo, Meteoblue per il seeing. La
chiave di Meteoblue sta in *Servizi*, e *Apri Servizi* ti ci porta.

Poi **ASTAP**: il programma che guarda le stelle inquadrate e dice dove
punta ogni ripresa. Qui vedi se l'app lo trova, **dove**, e da cosa l'ha capito: perche' gliel'hai
detto tu, perche' l'ha detto chi ha avviato l'app (sul NAS lo fa chi lo gestisce), perche' l'ha
cercato fra i programmi di sistema, o perche' l'ha trovato dove ASTAP si installa di solito --
quattro strade, e ti dice sempre quale. Sapere **chi ha deciso** conta: se l'app ha pescato da
sola una copia vecchia rimasta in giro, li' vedi che nessuno gliel'ha detto e che quel percorso
se l'e' scelto lei. Puoi dirgli tu dove sta e premere *Verifica percorso*, o premere **Cercalo tu**
e farlo cercare all'app: quello che trova te lo **propone**, e lo usa solo con *Usa questo
percorso*. Se il percorso che hai scritto non porta a nessun programma, l'app te lo dice subito --
non a scansione finita -- e quel percorso resta scritto, cosi' lo correggi invece di ribatterlo.
ASTAP non e' nel pacchetto di AstroLog: si installa a parte, dal sito del suo autore (hnsky.org).

Nella stessa sezione vedi anche **i cataloghi stellari di ASTAP**, uno per riga: il **D50** va
bene per quasi tutti i campi ed e' quello consigliato, il D80 serve ai campi molto stretti. E' un download a
parte, e senza di lui ASTAP parte e non riconosce niente: la lettura si ferma alla
prima posa. Se manca, l'app te lo dice e ti da' l'indirizzo per prenderlo -- non lo scarica lei.
Il catalogo va messo **nella stessa cartella del programma** -- l'autore dice che i file devono
stare tutti insieme -- ed e'
li' che l'app lo cerca, **solo** li': se lo tieni altrove l'app ti dira' che manca, e ti conviene
spostarlo dove ASTAP se lo aspetta. La
stessa cosa te la dice il **primo avvio**, che aggiunge il suo sesto passo anche a chi ASTAP ce
l'ha ma senza catalogo: si finisce allo stesso punto -- una scansione che non riconosce niente --
e conviene saperlo prima.

Poi **Luna**: la regola della **banda larga**, una sola per tutta l'app, quella che usano il
calendario della Luna nella Dashboard, il Meteo e le Notti. Con la Luna illuminata meno della prima
soglia (di fabbrica 25%) la banda larga e' **buona**; fino alla seconda (di fabbrica 65%) e' **al
limite**; oltre conviene la **banda stretta**. Sono il "buio" e il "grigio" dell'osservatorio ING.
La seconda soglia non puo' stare sotto la prima. Il terzo valore dice **da quale altezza la Luna
conta**: dall'orizzonte (di fabbrica), da 5° o 10°, o gia' da -5° sotto l'orizzonte, come la rete
di misura TESS. Un numero si salva quando lasci il campo, e calendario, previsione e notti si
aggiornano subito. Sotto un cielo buio la Luna disturba prima: abbassa le percentuali.

Poi **Servizi**: le chiavi personali dei servizi che l'app interroga, ognuna nella sua carta con
*Dove si prende*. Quella di **Meteoblue** porta il seeing nel Meteo; quella del **servizio del
cielo** (lightpollutionmap.info) fa funzionare *Dalla mappa* nella carta del cielo di un sito. La
incolli, premi *Verifica* (o Invio), e l'app la prova prima di tenerla: se il servizio non la
riconosce, o non risponde, te lo dice e non la salva. Una chiave salvata non la rivedi mai intera:
l'app ti mostra come finisce, che basta a sapere se e' quella giusta; *Cambia* ne fa provare
un'altra, *Togli* la toglie. Senza la chiave Meteoblue il seeing sparisce dal Meteo da stanotte in
poi; quello delle notti passate resta, per le statistiche. Le chiavi restano sul tuo computer: le
tiene anche il file delle risposte accanto al database, ma non escono in *Esporta*.

Poi **Scansioni**: una carta per ogni volta che hai premuto *Scansiona*, la piu' recente in alto.
Ognuna dice quando (oggi, ieri o la data, e l'ora), quanto e' durata e com'e' andata --
**completata**, **interrotta a mano**, **bloccata** col motivo e la cartella, o **in corso** con
la barra e *Interrompi*. Poi le cartelle lette, i frame **entrati**, cio' che e' **rimasto fuori**
e perche' (gia' in archivio, duplicati, calibrazioni, immagini integrate, file ancora in scrittura,
cartelle lasciate fuori) e i file **non leggibili**, ognuno col suo motivo: i primi cinque, poi
*Mostra tutti*. Se lo stesso scatto sta in due file (un backup, una copia in un'altra cartella)
e i due dicono cose diverse, conta quello che l'app ha visto per primo: aggiungere una copia dopo
non cambia niente; se cancelli il primo, vale la copia. L'elenco dei file non leggibili lo tiene **l'ultima scansione di ogni cartella**:
delle piu' vecchie restano i numeri, e l'app te lo dice. Sulla piu' recente bloccata c'e'
*Riprova*. Una scansione appena partita compare **da sola**, senza ricaricare.

Poi **Backup**: il file delle tue risposte, dove sta, quando l'app l'ha scritto l'ultima volta e
quanto pesa. *Esporta* ne scarica una copia da portare su un altro computer, *Importa* rimette le
risposte di un file esportato. Se il file non si legge, o un'importazione non arriva all'app, la
sezione te lo dice in testa.

Ogni pagina ha il suo indirizzo, quindi il tasto indietro del browser o del telefono funziona come
ti aspetti, e puoi **ricaricare** la pagina o tenerne l'indirizzo nei preferiti: riapri, e sei
dov'eri.

## Leggere le cartelle

In alto, su ogni pagina, c'e' il pulsante **Scansiona**: lo premi e l'app legge **tutte** le
cartelle che le hai indicato -- non ti chiede quale. Mentre lavora, accanto al pulsante, ti dice
cosa sta facendo e a che punto e' (*Lettura dei file 120 su 337*), e il pulsante diventa **Interrompi**.
Se interrompi, diventa **Riprendi**, e riprende davvero: torna sulle cartelle che non aveva finito di
leggere -- i file gia' letti li salta -- e poi va avanti col resto. Il lavoro continua anche se
cambi pagina: per questo il pulsante sta in alto e non dentro una pagina.

Se una cartella non si riesce a leggere -- un disco staccato, il NAS spento -- le altre si leggono
lo stesso, e quella ti viene detta, col suo percorso. E se una cartella sparisce **mentre** l'app
la sta leggendo, te lo dice lo stesso, anche se era la prima e le altre sono andate bene, e anche
quando l'app intanto e' passata ad altro: le altre restano lette, e quella si riprova col prossimo
*Scansiona*. Quando finisce, i conti si aggiornano da soli.

**Se cancelli dei file**, la scansione dopo dice quanti non sono piu' nella cartella, e in *Da
confermare* l'app ti chiede se togliere anche le loro ore (*Frame senza file*). Finche' non
rispondi le ore restano.

**Puoi dare all'app solo i frame che tieni.** Se scegli i frame con un altro programma, indica
la cartella di quelli gia' scelti: l'app conta le ore di cio' che trova li'. Puoi anche indicare la
cartella con tutto, scegliere dopo e cancellare gli scarti: rispondi *Si'* alla domanda sui frame senza file
e le ore scendono. Se invece gli scarti li sposti in un'altra cartella che l'app legge, continuano
a contare: mettili fuori dalle cartelle indicate.

**Come ordinare le cartelle.** Qualunque struttura va bene: l'app legge cosa c'e' scritto nei file,
non i nomi delle cartelle. Se parti da zero, o vuoi riordinare, la struttura che consigliamo e'
quella di **AstroLog Organizer**, un programma a parte che riordina un archivio spostando i file,
senza cancellarne nessuno:

- `01_Acquisizioni`: i light, per oggetto, notte e filtro
  (`01_Acquisizioni/M 31/SESSION_2026-11-20/Ha`);
- `02_Calibrazione`: flat, dark e bias;
- `03_Oggetti`: i master e le elaborazioni di ogni oggetto.

All'app basta la cartella `01_Acquisizioni`. Se riordini un archivio che l'app ha gia' letto non
perdi niente: dopo la scansione i file spostati sono gli stessi frame, purche' la cartella nuova
sia fra quelle che l'app legge.

## Dashboard

La pagina principale ti dice **com'e' stanotte** e cosa resta da fare.

- **La carta grande, in testa**: quante **ore di posa** ti da' stanotte e il verdetto della notte
  (buona, incerta, non adatta, ognuno col suo segno). Le ore di posa sono le ore di buio pesate
  per quanta luce lascia passare il cielo, la **Trasparenza** del Meteo. Sotto, cosa permette la
  Luna (per esempio *dopo le 23:40 consigliata banda stretta*) e una riga con le ore divise fra
  **banda larga** e **consigliata banda stretta**, il buio, i tratti senza Luna, la Trasparenza media,
  quanti modelli sono d'accordo e il vento in quota. Se la notte non e' adatta, la riga ti dice
  anche **la prossima notte buona** fra le sette del Meteo, con le sue ore di posa (non nelle
  notti di tendenza, dove la previsione non le sa ancora). Il grafico va da mezz'ora prima del tramonto
  a dopo l'alba, con le fasce del crepuscolo: la **Trasparenza ora per ora** e la **Luna**
  tratteggiata; sotto, una fascia dice quando si riprende in banda larga e quando solo in banda
  stretta. Passa col puntatore, o usa le frecce, e leggi i valori a quell'ora.
  La vista **Sistema solare** mostra invece Saturno, Giove, Marte, Venere e la Luna: in testa il
  pianeta piu' alto stanotte, con l'altezza e l'ora, e quando sorgono o tramontano gli altri.
- **La Luna**: la fase, quanto e' illuminata, quando sorge e tramonta, fin dove sale, quanto e'
  lontana, quanti giorni ha e da che parte sorge. Due tessere dicono quante ore di buio stanotte
  sono **banda larga** e quante **consigliata banda stretta**, e quando. La freccia apre il dettaglio.
  Sotto, il **calendario** di questo mese e del prossimo: ogni giorno ha il suo gradino -- banda
  larga buona con la Luna fino al 25%, al limite fino al 65%, poi consigliata banda stretta -- e le ore
  di buio senza Luna; *nuova* e *piena* nel loro giorno. Una **stella** segna le notti che hai
  ripreso: toccala e leggi dove e cosa, con la freccia che apre quella notte nelle Notti. Il
  calendario lo prepara l'app da sola appena c'e' un sito predefinito: nei primi secondi puo' non
  esserci ancora, e lo dice.
- **Il Sole**, dall'altra parte della stessa carta (tocca **Sole** in alto; per ora solo dal
  computer): quanto e' attivo, quante **macchie** ha e in quante regioni, il brillamento piu' forte
  delle ultime 24 ore, quando sorge e tramonta oggi. Il numero grande sono le macchie contate; il
  *numero di Wolf*, quello che leggi sui siti di meteo spaziale, e' un indice: vale 10 per ogni
  regione, piu' le macchie. Sotto c'e' il **disco di oggi**, in luce bianca o in Hα (li' si vedono
  le protuberanze sul bordo), con le tre regioni piu' grandi numerate; *complessa* vuol dire che le
  polarita' magnetiche sono mescolate, ed e' li' che nascono piu' spesso i brillamenti forti.
  **Effetti sulla notte** mostra il **Kp**, quanto e' disturbato il campo magnetico della Terra,
  ogni tre ore per tre giorni, e dice quale Kp serve per vedere l'aurora dal tuo sito. I dati sono
  del centro di meteo spaziale della NOAA, chiesti ogni ora: se non arrivano restano gli ultimi, e
  la carta dice da quando sono fermi. La freccia apre il Sole nel Planner.
- **Il meteo della notte**: sei carte, sempre nello stesso ordine -- Nuvole, Seeing, Jet stream,
  Vento, Condensa, Aerosol -- col valore della notte, le barrette ora per ora nei colori del
  giudizio, il picco e il giudizio. Senza chiave Meteoblue il seeing non c'e', e la carta lo dice;
  con un jet stream molto forte scrive *scarso*, la stima di Meteoblue. La freccia porta al Meteo.
- **Progetti in corso**, quando ne hai: ogni progetto con il suo anello, la barra dei filtri e le
  ore fatte sull'obiettivo, che tipo e' (*banda larga*, *banda stretta*, *banda larga e stretta*,
  *mosaico*) e fino a che mese resta nella sua stagione buona. A destra, per stanotte: le **ore di
  posa** dell'oggetto, cioe' la Trasparenza della previsione nelle ore in cui e' abbastanza alto e
  nel buio che i suoi filtri ammettono (per questo non sono le ore di posa della carta grande, che
  valgono per tutto il cielo), l'ora del **transito** e quanti gradi e' lontano dalla **Luna** a
  mezzanotte. *Per ore* mette prima chi ne ha fatte di piu', *Meglio stanotte* chi ne posa di
  piu'. Senza previsione le ore dicono *?* e *serve la previsione*. Tocca una riga e apri il
  progetto. Se usi il plugin di N.I.N.A., accanto alle ore fatte possono comparire quelle
  **provvisorie** e **non trovate**: cosa vogliono dire sta in *Le ore provvisorie*, nel Planner.
- **Le prossime 3 notti**: il giorno, cosa permette la Luna, il verdetto, le ore di posa con le
  ore buone, il cielo in parole (*Sereno*, *Nuvole sparse*, *Nuvoloso*, *Coperto*, contati in
  ottavi di cielo come i bollettini meteo) con la pioggia, e una piccola curva della Trasparenza.
  La terza e' gia' **tendenza**: dice le ore di buio.
- **Da riprendere**, in cima quando serve: quante domande ci sono **da confermare**, con
  *Rispondi*, e quanti frame sono **fuori dai conti** -- quelli che non stanno in nessuna notte --
  con la freccia verso le Notti.
- **L'anno**, in fondo: quante notti e ore hai ripreso quest'anno, mese per mese.

Sul **telefono** le carte stanno una sotto l'altra; delle prossime notti vedi la prima, e *Le
altre 2 notti* apre le altre.

Quando manca qualcosa, la parte che manca lo dice, e il resto resta:

- **Senza un sito** la pagina mostra *Per cominciare*: *Seleziona il sito* e, se manca, la cartella
  delle riprese.
- **Senza una cartella d'archivio** *Per cominciare* propone la cartella; stanotte, la Luna e il
  meteo ci sono gia', perche' dipendono solo dal sito.
- **Durante la prima scansione** *Per cominciare* dice quanti file ha letto su quanti e quanto
  manca; le domande da confermare arrivano a scansione finita.
- **Finita la prima scansione**, quando l'app ha riconosciuto gli oggetti, la carta *Prima
  scansione finita* chiede una volta *Quali progetti sono finiti?*: *Tutti finiti* lascia tutto in
  Archivio, *Scelgo io* ti porta in *Da confermare* a scegliere oggetto per oggetto, *Decido dopo*
  toglie la carta (la domanda resta in *Da confermare*). La stessa carta sta in cima a *Progetti*.
- **Se il meteo non risponde** e non resta una previsione che valga, la carta del meteo lo dice,
  con *Riprova ora*: l'app riprova anche da sola. In testa leggi quanto dura il buio, che si
  calcola. Prima della prima previsione la carta dice che e' in arrivo.
- **Se il fuso orario del sito non si riconosce**, in cima un avviso porta a modificare il sito.

Se qualcosa non risponde, l'app **te lo dice**: non ti mostra uno zero al posto di un numero che
non ha potuto leggere.

## Archivio

**Cosa hai ripreso, e quanto.** In cima leggi tutto il tuo archivio: quanti oggetti, quanti di
loro sono mosaici, e le ore, i frame e le notti di tutto quello che hai ripreso. Questi numeri non
cambiano coi criteri: sono quello che hai, non quello che stai guardando.

L'Archivio e' il lavoro **finito**: i frame di un progetto ancora in corso stanno in *Progetti* e
nelle *Notti*, non qui. Solo quelli del setup del progetto: se lo stesso oggetto l'hai ripreso
anche con un altro setup, quelle ore restano in Archivio. Quando segni il progetto come finito, i
suoi frame tornano qui. I mosaici confermati restano nella loro riga.

Ogni riga e' un oggetto, o un mosaico: quante **ore** gli hai dedicato, quanti **frame**, e con che
**filtri**, in una barra divisa nei colori dei filtri, larga per ognuno quanto le sue ore. Leggi
anche che cos'e' e in che **costellazione** sta, col suo nome latino ufficiale, uguale in ogni
lingua (*galassia · Andromeda*). Cio' che l'app non sa lo dice a parole -- *Tipo non disponibile*,
*Filtri non indicati* -- e i frame che non dicono la durata sono *senza durata*, mai zero ore.

La pagina ha **due viste**, che scegli con le due icone accanto all'ordine:

- **carte**, che e' come si apre. In alto il posto dell'immagine, col nome, diviso in un riquadro
  per ogni **produzione**, cioe' per ogni coppia di ottica e camera con cui hai ripreso
  quell'oggetto; sopra leggi quante sono (*2 produzioni*). Un riduttore non fa un'altra
  produzione; i frame che non dicono il setup ne fanno una a parte. Nel riquadro di ogni
  produzione puoi mettere la **tua foto finale**: tocca il tondo in basso a destra (la fotocamera
  per aggiungerla, la matita per cambiarla) e scegli un JPEG, un PNG o un WebP fino a 40 MB.
  L'app ne tiene una copia ridotta, senza i dati EXIF (niente posizione GPS), e la porta con se'
  in **Esporta** del Backup. Un mosaico ha un riquadro solo. Se l'app sta su un NAS dietro un
  reverse proxy, il proxy deve lasciar passare file di qualche MB;
- **elenco**, a colonne, per confrontare a colpo d'occhio: sotto il nome leggi il **nome comune**
  che il catalogo conosce (in inglese, come lo scrive il catalogo), poi tipo e costellazione,
  integrazione, filtri, e quante produzioni (*una*, *2 produzioni*, *mosaico · 4*).

Toccando una carta, o il nome nell'elenco, si apre la **finestra dell'oggetto**, con le frecce per
passare all'oggetto prima e dopo.

Un **mosaico** che hai confermato in *Da confermare* e' **una riga sola**, col nome che gli hai
dato e le ore di tutti i suoi pannelli, e porta il segno *mosaico · 4 pannelli*. I suoi pannelli
li trovi nella finestra dell'oggetto. Un oggetto ripreso anche da solo, fuori dal mosaico, ha la
sua riga con quelle sole riprese: niente si conta due volte.

I **frame senza oggetto** -- quelli che il cielo non ha ancora legato a niente -- hanno una carta
loro, in testa, con le loro ore e i loro filtri. Se **ASTAP** non e' installato la carta si chiama
*Non risolti*, e sopra un avviso ti porta alle Impostazioni: quei frame restano non risolti finche'
il programma non c'e'. Quei frame si guardano in *Da confermare*.

**Cercare e stringere.** Nel campo cerchi un oggetto con qualunque sigla lo conosci -- `m31`,
`M 31`, `NGC 224` sono la stessa galassia. **Criteri** apre i nove criteri: Periodo (gli anni),
Tipo (galassia, nebulosa, ammasso, stella; un ammasso con la sua nebulosa, come M 42, sta in tutti e due), Costellazione, Filtri, Produzioni (una, piu', mosaico),
Sito, Ottica, Camera e Catalogo. Puoi accendere piu' voci dello stesso criterio -- 2024 e 2025 --
e passa chi ne ha una; criteri diversi valgono tutti insieme. Ogni voce dice **quante righe ti
darebbe** con le altre scelte accese, e una voce che non darebbe niente resta li', spenta. Un
criterio con una sola voce non compare: sceglierla non cambierebbe niente. *Togli i criteri* li
toglie tutti; sul telefono, sotto i criteri, *Mostra N oggetti* li chiude e ti mostra il risultato.

Con periodo, sito, ottica o camera accesi ogni oggetto dice **solo cio' che hai chiesto**:
stringendo al 2025, M 31 porta le ore, i frame e i filtri del 2025. Il periodo guarda la **notte**,
non l'orologio: una posa delle due del primo gennaio appartiene alla notte del 31 dicembre.

L'**ordine** sta in una tendina: *Per nome*, che e' come si apre, *Per integrazione*, dalla piu'
lunga, e *Piu' recenti*, dall'ultima notte in cui l'hai ripreso. Accanto alla ricerca leggi quanti
ne vedi e quanti sono (*20 di 240, per nome*), o, con un criterio acceso, quanti ne hai trovati
(*12 oggetti con questi criteri*). In fondo, **Mostra altri** carica i successivi, venti alla volta.

Se un criterio non trova niente l'app te lo dice -- *Nessun oggetto con questi criteri* -- e non usa
le parole dell'archivio vuoto. Se la rete cade dopo una scelta, i criteri restano a schermo con
l'avviso *Archivio non disponibile* e *Riprova*: la scelta la puoi sempre togliere.

Quando apri un oggetto dalla **ricerca in alto**, l'Archivio mostra lui solo e lo dice: "Risultato
della ricerca: M 31", con *Archivio completo* per tornare all'elenco intero. Se quell'oggetto non
c'e' piu' l'app te lo dice, invece di mostrarti un archivio vuoto.

**Tutto quello che stai guardando finisce nell'indirizzo**: la vista, la ricerca, i criteri e
l'ordine. Se mandi il collegamento a qualcuno, gli si apre esattamente quello che vedi tu. Il tasto
indietro disfa l'**ultima scelta**; quello che **scrivi** nella ricerca non lascia una tappa per
ogni lettera.

Le ore sono quelle vere:

- le **copie calibrate o integrate** da un altro programma non entrano nell'archivio: le ore sono
  quelle dei file come li ha scritti la camera, e la ricevuta della scansione le conta a parte;
- un frame che hai spostato in **«scartate»** o eliminato dalla Selezione esce dalle ore, qui e in
  ogni altra pagina; se lo riporti indietro, torna a contare;
- un frame che **non dice quanto e' durato** non vale zero: non entra nelle ore, e l'app te lo
  dice a parte (*12 senza durata*);
- se **nessun** frame di un oggetto dice la durata, non leggi "0 h": restano i frame, *senza
  durata*;
- un tempo piccolo ma vero non diventa zero: leggi **< 6 min**.

Appena installata, l'Archivio e' vuoto e **te lo dice**, insieme a cosa fare per riempirlo.

## Notti

**Quando hai ripreso.** L'Archivio racconta gli oggetti; qui ci sono le **notti**.

In testa c'e' **una notte grande**, all'inizio la piu' recente: che **giorno** era -- con il
giorno della settimana, perche' una notte ce la si ricorda come *"quel sabato"* -- da quale
**sito** e come l'app lo sa (dalle coordinate dei frame, dal tuo sito predefinito, o dalla tua
risposta in *Da confermare*); quante **ore** e quanti **frame**; cosa hai **ripreso**, i primi tre
oggetti ognuno con una barra lunga quanto le sue ore e gli altri contati; con quali **filtri**, in
una barra divisa per ore; che **Luna** c'era e quale **ripresa** lasciava; e **che cielo** c'era.

Accanto ci sono le **ultime sette notti** in una striscia e il **calendario del mese**, con un
segno per ogni notte e, sotto, le ore del mese e quante notti erano buone. Tocchi una notte -- nella
striscia, nel calendario o nell'elenco -- e diventa lei quella grande.

Sotto, **a confronto**, l'elenco di tutte le notti diviso per mese, venti alla volta con *Carica
altre*; ogni mese dice quante notti e quante ore ha. Sopra l'elenco scegli i **criteri**: un
oggetto per nome, l'anno, il sito, il setup, i filtri (anche *Filtro non indicato*), la
costellazione e il cielo. Ogni scelta ti dice gia' **quante notti** darebbe con le altre scelte che
hai fatto; dentro un criterio basta una scelta qualsiasi, fra criteri diversi valgono tutti. Una
scelta che darebbe zero notti resta al suo posto, spenta, invece di sparire sotto il dito.

Sul telefono la pagina ha le sue linguette, il mese e i criteri, e con le frecce passi da una notte
all'altra senza perdere niente.
I filtri stanno sempre nello stesso ordine, in tutta l'app: L, R, G, B, Ha, OIII, SII, poi quelli
a colori, poi gli altri filtri che l'app riconosce, quelli che non riconosce e per ultimo "senza
filtro". Cosi' ogni filtro lo ritrovi sempre allo stesso posto.

Una notte e' una **data piu' un luogo**: se nella stessa sera hai ripreso da due postazioni, sono
due notti, e la riga dice da dove. Una notte con due oggetti resta **una carta sola**: le sue ore
sono le ore di quella notte, e gli oggetti stanno dentro.

In fondo, in **Tutto l'archivio**, leggi quante notti, quanti frame e quante ore hai **in tutto**
-- tutte le tue notti, non solo quelle che stai guardando -- e cio' che spiega un elenco piu' corto
del previsto:

- i frame che **aspettano una tua risposta** non stanno in nessuna notte: te li conta, e ti dice
  **dove** si risponde, che non e' sempre lo stesso posto -- in *Da confermare* per le domande su
  sito e oggetto, nelle **Impostazioni** quando manca il sito da cui osservi;
- i frame che **non dicono quando** sono stati ripresi te li conta e basta: a quelli non c'e'
  risposta che rimedi, e mandarti da qualche parte sarebbe una promessa vuota;
- se l'app **sta ancora leggendo** l'archivio, te lo dice con quanti frame mancano e una pista che
  dice quanto ha fatto: cosi' un elenco a meta' non sembra tutto quello che hai.

Se non hai ancora notti, l'app ti dice **quale** dei motivi e', perche' portano a gesti diversi:
non hai ancora frame (si parte dalla scansione), non hai detto **da dove osservi** (e allora le
notti non nasceranno mai, finche' non lo dici), i tuoi frame aspettano una risposta in *Da
confermare*, oppure l'app non ci e' ancora arrivata.

Ogni notte dice **che luna c'era** e quanto era illuminata -- e' quello che spiega perche' una
serata e' andata come e' andata -- e quale **ripresa** lasciava: tutta banda larga con la Luna
sotto l'orizzonte o poco illuminata, consigliata banda stretta se restava alta e piena per tutto il buio,
oppure una notte mista con le ore di banda larga accanto. Se di un sito non si riconosce il fuso
orario la Luna non si sa, e la notte **tace** invece di mettere un trattino che sembra un dato.

Ogni notte dice anche **com'era il cielo**, dal sito dove hai ripreso. Il verdetto -- buona,
incerta, non adatta -- viene dalla **trasparenza**: quanto cielo lasciavano le nuvole e,
quando si sa, la foschia dell'aria, ora per ora, pesando ogni ora per quanto era buia. Da 70 su 100 la notte e'
buona, da 40 incerta. Accanto leggi le **ore di posa** su quelle di buio, per esempio *8 ore di
posa su 9 di buio*, con una tacca per ogni ora di buio, e le nuvole a parole. L'archivio meteo delle
notti passate non ha la foschia: il conto si fa con le sole nuvole, e la notte lo dice con *senza
aerosol*. Arriva **da solo**
dopo la scansione, senza che tu chieda niente, dall'archivio meteo di Open-Meteo. Arriva quando
il mattino di quella notte ha cinque giorni: prima, l'archivio ha solo una previsione e non ancora
la ricostruzione definitiva, e leggi **il giorno in cui arriva**. Se un archivio di anni e' appena
entrato, l'app lo chiede un pezzo per volta, per non martellare il servizio; senza rete, o se
l'archivio non risponde, aspetta e riprova, e intanto leggi che non e' ancora arrivato, senza una data che non sa. Una notte di un sito senza fuso orario
dice che il meteo non si puo' sapere.

Non ci sono ancora le **misure** dei tuoi frame di quella notte: arrivano, e finche' non ci sono
la pagina tace invece di scrivere un numero che nessuno ha misurato.

## Statistiche

Qui confronti le tue annate: un anno accanto a un altro, le stagioni, i setup, i filtri e il cielo
del sito. La pagina sta nel menu **Altro**. In alto scegli l'anno (o *Tutto*, che li mette
insieme), con quale altro confrontarlo, il sito e il setup. Le scelte restano nell'indirizzo: se lo
salvi nei preferiti ritrovi la stessa vista.

- **L'anno in un colpo.** *18 su 31 notti buone*: di tutte le notti buone al tuo sito, quelle in cui
  hai ripreso. Una notte e' buona quando la sua Trasparenza e' almeno 70, anche se non sei uscito.
  Accanto trovi notti, ore, frame e **resa del buio**, cioe' quanta parte del buio di quelle notti
  hai usato. Finche' l'anno e' in corso il confronto si ferma allo stesso giorno, cosi' nove mesi non
  si misurano con dodici.
- **Il calendario.** Un quadretto per notte, piu' acceso con piu' ore. Il contorno segna una **notte
  buona persa**: cielo buono, e nessun frame. Se quella notte eri in un altro sito, o con un altro
  setup, non e' persa e il riquadro te lo dice.
- **I volumi.** Le ore di ogni notte, e la loro somma lungo l'anno accanto all'anno scelto. Una riga
  tratteggiata col nome segna la prima notte di un setup nuovo.
- **La capacita'.** FWHM, HFD ed eccentricita', un punto per notte e per setup: la barretta dice
  quanto variavano i frame di quella notte. Confronti due anni, oppure due setup. FWHM e HFD sono
  riportate allo zenit, cosi' un oggetto basso non sembra una notte peggiore.
- **Il cielo del sito.** Quanto e' buio secondo i tuoi frame, mese per mese e ora per ora, e la classe
  di Bortle che ne viene.
- **Le stagioni.** Una misura alla volta, mese per mese e anno per anno, come griglia o come linee. Una
  casella vuota ti dice perche' e' vuota: passaci sopra.
- **Per filtro e per setup.** Dove sono andate le ore.

Il meteo delle notti in cui non sei uscito arriva da solo, in sottofondo, a partire dalla tua prima
notte in quel sito e per gli anni in cui ci hai ripreso. Finche' ne manca qualcuna, la pagina dice
quante. Lo storico non misura il pulviscolo nell'aria: per questo la Trasparenza delle notti passate
e' **senza aerosol**. Il seeing c'e' solo dalle notti in cui AstroLog lo ha chiesto a Meteoblue con la
tua chiave.

Coi tasti: arrivi a un grafico con Tab, ti muovi con le frecce, e Esc chiude il riquadro. Sul telefono
la pagina non c'e' ancora.

## Planner

**Dove decidi una ripresa che non hai ancora fatto**: cerchi un oggetto, scegli il setup, lo
inquadri, scrivi le ore per filtro e lo salvi come **progetto**. E' il posto unico dove un progetto
nasce e si completa: ci arrivi anche da *Progetti* (*Reinquadra* e *Scrivi l'obiettivo*), dalla
*Dashboard* (*Crea un progetto*) e da un oggetto dell'*Archivio*. Per ora il Planner fa il
**Cielo profondo** e, sul computer, il **Sistema solare** e gli **Eventi**.

**Il Sistema solare.** Scegli il corpo (Luna, Sole o un pianeta) dal pulsante in alto a sinistra, dalla ricerca o
toccandolo nel cielo: lo vedi com'è a quell'ora dal tuo sito, con la fase e l'asse veri, dentro il campo del tuo
setup. Di giorno, Luna e pianeti si aprono già su stanotte; *Adesso* riporta all'ora attuale. A destra leggi **il momento migliore** delle prossime 24 ore, la curva dell'altezza e le prossime notti (per il
Sole, i prossimi giorni); se il corpo resta basso, leggi quanto sale e quando, e per il Sole hai lo stesso l'ora più alta. Un clic sulla curva porta lì l'ora.
Sotto, la **Ripresa**: diametro in pixel, scala, campo, rapporto focale contro quello critico del filtro, durata massima
del video; la Barlow o il riduttore li provi lì stesso, e anche un *Setup virtuale*. Per il **Sole** scegli *Luce
bianca* o *Hα*: cambiano insieme la foto di oggi e il filtro dei conti. Per Luna e Sole il **Mosaico** conta i
pannelli, su tutto il disco o su una zona che disegni. Sulla Luna, un clic dice il nome del cratere, e **Sul terminatore** elenca i crateri e i rilievi che a quell'ora
hanno il Sole basso e le ombre lunghe: toccane uno e il campo del setup ci va sopra. Su Giove vedi le quattro lune grandi dove sono a quell'ora, e **Lune di Giove** elenca
quando, nella notte, una gli passa davanti, dietro o nell'ombra, e quando la sua ombra attraversa il disco: un clic porta lì l'ora. Per ogni pianeta, in fondo, **Le prossime opposizioni** (per Mercurio e
Venere, **Le prossime massime elongazioni**) mette in fila gli anni: quanto è grande il disco e quanto sale dal tuo sito. Così vedi, per esempio, in
quale anno Marte è più grande e se quella volta resta basso; un clic porta lì la data. Le soglie stanno in
*Impostazioni*, *Planner*.

**Salva come progetto**, sotto la Ripresa e sempre in vista, mette il corpo in *Progetti*, nel gruppo **Sistema solare**, con il
setup, la Barlow, il filtro, la rotazione e il mosaico che vedi: non ha ore da raggiungere. Puoi salvarne più d'uno per lo stesso
corpo, per esempio due crateri, o il Sole in luce bianca e in Hα. Una zona disegnata sulla Luna resta sul suo
cratere anche nelle notti dopo; sul Sole, che gira, resta nello stesso punto del disco. In *Progetti* la scheda ti
dice quanti pannelli servono e il momento migliore delle prossime 24 ore; *Apri nel Planner* lo riapre
com'era e, se cambi qualcosa, *Aggiorna il progetto*. Un *Setup virtuale* non si salva.

**Gli Eventi.** Cosa succede nel cielo del tuo sito, quando e per quanto: la Stazione Spaziale (ISS), la Tiangong e
Hubble che passano davanti al Sole o alla Luna, le eclissi, i pianeti nascosti dalla Luna, gli incontri fra due
corpi, le ombre delle lune su Giove. La pagina si apre sul prossimo; il pulsante in alto a sinistra apre la lista,
per data, col **tipo** e il **periodo** da scegliere, e in fondo gli eventi dell'ultima settimana. Accanto scegli il
setup: vedi l'evento dentro il suo campo, alla scala vera.

A destra leggi quanto manca, l'ora, se il corpo è abbastanza alto e che nuvole ci sono a quell'ora, quando la
previsione ci arriva. *Aggiungi al calendario* salva un file che ogni calendario apre. Le ombre di una luna sola e gli incontri sempre bassi capitano spesso: non stanno in *Tutti i
tipi*, li trovi scegliendo il loro tipo. Davanti al Sole serve sempre il filtro solare.

Un **satellite** attraversa il disco in un secondo o due, e solo da una striscia di terra larga pochi chilometri:
*Dove metterti* dice se ci sei dentro, o di quanto sei fuori e da che parte passa la linea centrale, dove il passaggio
dura di più. **Mappa**, in alto a destra, mostra la striscia sulle strade: chi sta sulla linea tratteggiata vede il
satellite passare in mezzo al disco, chi sta sui bordi lo vede sfiorarlo. La mappa viene da OpenStreetMap, che vede quale
zona guardi: si scarica solo quando la apri. Un transito dura quanto l'errore di un orologio non regolato: *Controlla* dice di quanto è
avanti o indietro quello del computer che stai usando, chiedendo l'ora esatta a Cloudflare o, se non risponde, al NIST. L'ora cambia un poco a ogni orbita nuova, che AstroLog scarica da CelesTrak più volte al giorno: ricontrollala
poco prima. I transiti si cercano per due settimane, le ombre su Giove per un anno, il resto per tre. Quanto devono
essere vicini due corpi per un incontro (5° per partenza) lo decidi in *Impostazioni*, *Planner*.

**Il cielo di stanotte.** Sul computer, mentre cerchi, vedi il cielo sopra il tuo sito in tre modi: **Cupola**, da
fuori, con la metà davanti aperta per guardarci dentro; **Dentro**, come dal tuo posto di osservazione, col tuo
orizzonte e i tuoi alberi se li hai segnati; **Sfera**, tutto il cielo, anche quello sotto l'orizzonte. Trascini per
girare, usi la rotella o *−* e *+* per avvicinarti. In basso la **barra della notte** va dal tramonto all'alba: la
trascini, fai scorrere la notte con *▶*, torni ad *Adesso*. Il filo chiaro sulla barra dice quando c'è la Luna. Cielo,
lista e scheda dicono sempre la stessa ora: *alto*, *basso* (sotto la tua altezza minima), *coperto* (dietro il tuo
orizzonte) o *sotto*. I colori sono quelli dei cataloghi, scritti nella legenda. *Mostra* accende e spegne ogni cosa,
decide quanti oggetti vedere e quali cataloghi; il browser se lo ricorda.

Se scegli **un oggetto**, il cielo si gira verso di lui e disegna il suo **percorso della notte**, con le ore: la linea
è intera dove lo puoi riprendere e tratteggiata dove il tuo orizzonte lo copre. Se a quell'ora è sotto l'orizzonte un
avviso ti dice quando sale e ti ci porta. *Pianifica* vola fino a lui e apre l'inquadratura. Con la lista **Le mie
riprese** il cielo si colora dove hai più ore. Se il browser ha la grafica 3D spenta, la pagina te lo dice e la lista
funziona lo stesso.

**Trovare un oggetto.** Scrivi nella ricerca la sigla in qualunque grafia (*m31*, *Messier 31*,
*NGC 7000*) o il nome comune come lo scrive il catalogo, per ora in inglese (*Veil*): cerca in **tutto il catalogo** dell'app, non solo fra cio'
che hai ripreso. Valgono anche i nomi con cui gli astrofili chiamano gli oggetti meno noti: *Ou 4* (lo Squid),
*Simeis 57* (il Propeller), *PuWe 1*, *Jones 1*, *MW 3*. Una sigla puo' indicare due oggetti: *Abell 31* e' una
nebulosa planetaria, scritta *PN Abell 31*, e un ammasso di galassie; li vedi tutti e due, col tipo accanto.
Se il nome non c'e', l'app chiede a **Sesame** del CDS di Strasburgo e ti mostra
cosa ha trovato, con la fonte accanto; *Vola fin lì* lo aggiunge all'app. Senza rete la ricerca
online non parte, e l'app te lo dice.

**Le liste.** Toccando la ricerca compaiono tre liste pronte: **Migliori di stanotte** (gli
oggetti che rispettano i Criteri, coi loro numeri dal tuo sito di casa: ore visibili stanotte, fin
dove sale e a che ora, quanto e' lontano dalla Luna), **Progetti in corso** (ore visibili stanotte
e ore fatte) e **Le mie riprese** (frame e ore di posa che hai per ogni oggetto). Si vedono le
prime 12 righe; *Mostra tutti* le apre tutte.

**I Criteri** restringono *Migliori di stanotte*: altezza minima e per quanto tempo l'oggetto ci
deve stare col buio, la **Luna per il filtro** (banda larga, OIII, banda stretta o *Non conta*:
piu' la Luna e' piena, piu' l'oggetto le deve stare lontano), il **verso** del cielo in cui lo
vuoi (utile se una casa o un albero ti chiudono un lato), il tipo, il catalogo, l'**Archivio**
(*Mai ripresi* o *Già ripresi*: nessun altro pianificatore conosce il tuo archivio) e in *Altri
criteri* magnitudine, luminosita' superficiale, dimensione, coordinate e costellazione. *Ordina*
mette in fila per ore visibili, altezza, catalogo, dimensione, magnitudine, luminosita'
superficiale o ora del piu' alto. I Criteri partono da *Impostazioni*, *Planner*; qui li cambi
per una ricerca, senza salvarli, e *Ripristina* li rimette come erano. La ricerca per nome li
ignora.

Le ore di tutto il catalogo le calcola l'app da sola, in un giro di fondo che gira ogni minuto, e
le scrive: il Planner le legge e risponde subito. Dopo un cambio di sito o di soglie la pagina
dice *Soglie cambiate: le ore si stanno riscrivendo.* e si aggiorna da sola entro poco; al primo
avvio dice *Il cielo di stanotte è in preparazione*. Senza un sito di casa le ore non ci sono e
la pagina te lo chiede (*Aggiungi sito*).

**La scheda dell'oggetto.** Toccando un oggetto si apre la sua scheda, al posto della lista (*← Lista* la riporta): magnitudine, dimensione,
quanto e' alto all'ora della barra e da che parte, fin dove sale stanotte e per quanto sta sopra la tua altezza minima col buio, la curva
dell'altezza lungo la notte, le tue riprese (*Archivio ↗* le apre). Le ore tengono conto
dell'orizzonte del sito: un oggetto che passa dietro un tetto ha due tratti, scritti uno dopo l'altro. **Stanotte** aggiunge la finestra utile, la Luna per ogni filtro, il
passaggio al meridiano (la montatura gira) e il rimando al *Meteo di stanotte*. **Periodo
migliore** mostra le ore visibili il 15 di ogni mese, coi **mesi buoni** segnati: per partenza un
mese e' buono se l'oggetto ha almeno 3 ore visibili e almeno due terzi delle ore del mese
migliore; le due soglie si cambiano in *Impostazioni*, *Planner*. *Pianifica* apre
l'inquadratura.

**Il setup.** Scegli uno dei setup di *Attrezzatura*: accanto vedi il campo, la scala in ″/px e
il rapporto focale. Il **campionamento** ha un giudizio -- *ottimo*, *sottocampionato*,
*sovracampionato*, le stesse parole del Meteo -- solo se c'e' il **seeing previsto** per le ore in
cui l'oggetto e' visibile stanotte (serve la chiave Meteoblue); sotto, quando serve, come
arrivarci (bin 2 × 2 o un riduttore; dithering e drizzle). Puoi confrontare il campo con quello
di un altro setup, tratteggiato. Con **+ Setup virtuale** provi una focale, un riduttore o una
barlow e un sensore dall'elenco (camere astronomiche, raggruppate per uso) senza averli: serve
per guardare, **non si salva**; per salvare un progetto il setup va aggiunto in Attrezzatura.

**L'inquadratura.** Al centro uno **schema alla scala vera**: l'ellisse dell'oggetto col suo
angolo, il campo del setup, nord in alto ed est a sinistra. L'app ti dice se l'oggetto **entra nel campo**, **entra se lo ruoti** o **esce dal campo**. La **rotazione** si
cambia con la maniglia tonda sul campo o col righello, da 0 a 179° **da nord verso est**, come
la misurano ASTAP e N.I.N.A.: girato di mezzo giro il campo copre lo stesso cielo. Da tastiera
`[` e `]` ruotano, `+` e `−` avvicinano, `A` (*Adatta*) rimette il campo intero al centro.
**Mosaico** aggiunge colonne e righe di pannelli, con una sovrapposizione che parte dal 20% come
in N.I.N.A. **Copia** mette negli appunti centro e rotazione (*RA … · Dec … · rotazione 20° da
nord verso est*) da incollare in N.I.N.A. o ASIAIR. Se hai gia' frame risolti dell'oggetto con
quel setup, l'inquadratura parte da loro (*Inquadratura dai tuoi frame*: centro, rotazione e
mosaico come li hai ripresi); se la cambi, *Torna ai frame* la rimette.

**La foto del cielo.** Sul computer, sotto il campo c'e' il cielo fotografato, alla stessa scala: vedi
subito cosa entra. **Trascina** il cielo per spostare il centro, o usa le **frecce** (con Maiuscolo
vanno piu' lontano); la **rotella** avvicina e allontana, *Rimetti al centro* torna sull'oggetto. Il
centro che scegli si salva nel progetto. In alto a destra scegli l'**immagine**: *DSS2 colore* copre
tutto il cielo, *PanSTARRS colore* e' piu' nitida, *Hα*, *OIII*, *SII* e la loro combinazione fanno
vedere le nebulose del nord, *Hα sud* quelle del sud, *Polveri* la polvere fredda fra le stelle (i cirri
attorno a M 81 o alla Polare), quasi senza stelle. Con un'immagine diversa da DSS2 compare un
**cursore**: verso sinistra sfuma in *DSS2 colore*, nello stesso punto, e ritrovi le stelle. Se una mappa non arriva fin li', l'app lo dice e
lascia DSS2. Le immagini vengono dal CDS di Strasburgo attraverso Aladin Lite: serve la rete la prima
volta che guardi una zona, poi restano sul tuo computer (al massimo 2 GB, escono le piu' vecchie). Se il
CDS non risponde resta lo schema: l'ellisse dell'oggetto e il campo, alla scala vera, con *Riprova
l'immagine*.

**Cosa c'e' qui.** Sopra la foto vedi gli oggetti del catalogo, come i nomi su una mappa stradale: da
lontano i piu' grandi e luminosi, avvicinandoti (rotella, o + e −) anche gli altri. La forma e' solo
indicativa: un'ellisse o un cerchio grandi quanto dice il catalogo, un puntino se la dimensione non si
sa. Puoi allontanarti fino a vedere piu' costellazioni insieme. **Tocca una sigla** per la scheda
dell'oggetto: quanto e' grande, quanto sale stanotte, se l'hai gia' ripreso, quanti pannelli chiede col
tuo setup, e **Inquadra questo** per passare a lui. **Tocca un punto qualsiasi** per l'elenco di tutto
cio' che c'e' li', dal piu' grande.

Il pulsante **Oggetti** apre la legenda: ogni gruppo di cataloghi ha il suo colore, e toccandolo lo
spegni o lo riaccendi; un interruttore li toglie tutti. **Scoperte recenti** (verde lime) sono le nebulose
trovate dagli astrofili negli ultimi anni: accanto al tipo leggi *candidata* quando nessuno spettro ha
ancora confermato che cosa sono. Il cursore **Quanti oggetti** decide quanti se ne
vedono: scendendo restano i piu' grandi e luminosi di ogni zona, al 100% ci sono tutti quelli che ci stanno. Sotto ci sono tre filtri: **Mai ripresi**,
**Buoni stanotte** (gli altri restano, attenuati) e **Adatti al mio setup**, che toglie gli oggetti
troppo piccoli per il tuo campo e scrive accanto a quelli grandi i pannelli del mosaico. Quanto piccolo e'
«troppo» lo decidi in *Impostazioni*, *Planner* (per partenza il 10% del lato corto).

**Ore e frame.** Nella carta *Pose* scegli lo **schema dei filtri** -- SHO, HOO, LRGB, Multibanda o <!-- glossario-ok: titolo della carta (Marco, 8/12/2026) -->
Nessun filtro, con quello adatto al tipo dell'oggetto in testa -- e per ogni filtro le **ore**
(a mezz'ore, coi pulsanti − e +), la **posa** di ogni frame e, sotto, quante ore e quanti
**frame** riprendere. Qualche frame lo scarterai sempre, quindi se ne riprende un po' di piu' di
quello che manca: il 25% per partenza, che cambi in *Impostazioni*, *Planner*, *Margine per gli
scarti*.
Per partenza un progetto nuovo ha 10 ore divise fra i filtri, la posa e' di 120 s in banda larga
e di 300 s in banda stretta: tutti valori di *Impostazioni*, *Planner*, perche' non c'e' una
convenzione e dipendono dal tuo cielo e dalla tua camera. Il binning parte da
*Impostazioni*, *N.I.N.A.* e si cambia per il progetto; gain e offset non si scelgono qui, li da'
la camera nel profilo di N.I.N.A. **+ Aggiungi un filtro** porta un
altro filtro del setup. Con **Stelle** aggiungi frame corti per le stelle delle
immagini a banda stretta (per partenza 20 frame per filtro da 30 s), fuori dall'obiettivo.
Scegli la **priorita'** (Alta, Media, Bassa), che ordina Progetti e Dashboard; in fondo leggi il
totale e circa quante notti servono nel mese migliore. Se l'oggetto l'hai gia' ripreso con quel
setup, accanto a ogni filtro vedi le ore fatte e l'obiettivo lo scrivi tu, partendo da quelle.

**Le ore provvisorie.** Col plugin di N.I.N.A., AstroLog sa di ogni frame appena salvato, prima
ancora di leggere il file: quelle ore compaiono subito come **provvisorie** in *Progetti*, nella
*Dashboard* e qui, accanto alle ore fatte e mai sommate. Servono a non riprendere due volte la
stessa cosa: il Piano della notte le toglie da cio' che resta da riprendere. Quando la scansione
legge i file diventano ore fatte. Se dopo la notte la scansione legge la cartella e un file non
c'e', le sue ore diventano **non trovate**: l'hai spostato o cancellato, non contano e si
riprendono. Se il file torna, la prossima scansione lo conta; se no l'avviso sparisce da solo
quando la scansione legge una notte successiva del progetto. I frame corti per le stelle non
entrano in nessuna di queste ore. *Segnarlo come finito?* arriva solo quando l'obiettivo e'
coperto dalle ore fatte.

**Salvare.** *Salva il progetto* lo mette in *Progetti*; un messaggio ti dice se si puo' iniziare
e ti lascia *Annulla*. Un oggetto ha **un progetto per setup**: se ne ha gia' uno con lo stesso
setup il pulsante diventa *Aggiorna il progetto* e aggiorna quello. Se su un progetto gia'
cominciato cambi rotazione o mosaico, l'app prima ti dice quante ore fatte non
conterebbero piu', e decidi tu. Un oggetto che dal tuo sito non sale si salva lo stesso (*Salva
lo stesso*, per un altro sito); un setup virtuale no.

**Sul telefono** *Pianifica* apre lo schema a tutto schermo, con il righello in basso e il piano
in un foglio che tiri su dal fondo; la prima volta l'app ti mostra *Come si inquadra*.

**Impostazioni, N.I.N.A.** tiene cio' che il Planner usa per la sequenza: il **dithering** ogni
quanti frame (per partenza 1, come N.I.N.A.) e, per ogni camera di Attrezzatura, il **binning** di
partenza in banda larga e in banda stretta (una scelta sola per una camera a colori). Il trattino
«—» vuol dire «come il profilo di N.I.N.A.»; da li' vengono sempre gain e offset.

**Collegare N.I.N.A.** N.I.N.A. legge il Piano della notte col suo plugin AstroLog, anche da un
altro PC. In *Impostazioni*, *N.I.N.A.*, la carta **Computer col plugin** ti da' le due cose da
scrivere nella pagina *Astrolog* di N.I.N.A.:

1. l'**indirizzo** di AstroLog (*Copia*): quello della rete di casa o, se usi Tailscale, il suo. Se
   ce n'e' piu' d'uno (una VPN, una rete virtuale), parti dal primo;
2. la **chiave** di quel PC: premi *Aggiungi un computer*, dagli un nome, *Crea la chiave* e
   incollala nel plugin. La chiave intera si vede solo in quel momento; poi restano gli ultimi
   quattro caratteri.

Se hai piu' PC con N.I.N.A., aggiungine uno per volta: l'indirizzo e' lo stesso, la chiave no. Di
ognuno leggi quando si e' fatto sentire e con che setup e sito ha chiesto l'ultimo piano. *Nuova
chiave* serve se l'hai persa (la vecchia smette di valere); *Spegni* chiude quel PC senza toccare
gli altri, *Riaccendi* lo riapre con la chiave di prima.

La prima volta che apri AstroLog su Windows, il sistema chiede se lasciarlo comunicare in rete:
consenti le **reti private**, o gli altri PC non lo trovano. Da un altro PC entra solo il plugin,
con la sua chiave; le pagine di AstroLog si aprono con nome e password (*Da un altro dispositivo*). Sul
NAS la chiave non serve finche' non imposti una password: il plugin puo' lasciarla vuota, e se la metti
vedi quando quel PC si e' fatto sentire. **Con la password, sul NAS la chiave ci vuole**: senza, il
plugin non riceve piu' il piano.

**N.I.N.A. fuori casa** (un osservatorio, un altro sito): se AstroLog gira su un PC o un Mac, il
plugin entra da qualunque rete con la stessa chiave. Il modo piu' semplice e' **Tailscale** sui due
computer: scrivi nel plugin l'indirizzo *Tailscale* della carta. Se invece usi un indirizzo Internet
tuo, usa **https** (*Sul telefono*, *Con un proxy tuo*): su http la chiave viaggia in chiaro, e chi la
legge puo' vedere il piano e mandare frame al posto tuo, non aprire l'archivio. AstroLog non te lo
impedisce. Se pensi che qualcuno l'abbia letta, premi *Nuova chiave*. **Un NAS senza password non va
messo su Internet**: prima impostala, poi apri la porta.

**Errori e avvisi della notte.** Quando in N.I.N.A. un'istruzione fallisce, un dispositivo si
scollega, la copia dei frame non riesce o la sequenza si ferma, il plugin lo dice ad AstroLog, che lo salva e lo scrive nel suo
log: il file `astrolog.log` nella cartella `log`, dentro la cartella dei dati (*Dove stanno i tuoi
dati*). Cerca `N.I.N.A.:`; accanto trovi l'ora, l'istruzione o il dispositivo e il messaggio di
N.I.N.A. Gli stessi errori e avvisi si leggono nella *Torre di controllo*.

## Piano della notte

**Cosa riprendi stanotte, in che ordine, prima di aprire N.I.N.A.** La trovi nel menu, alla voce
*Piano della notte*. Quando la apri il piano c'e' gia': l'app lo compone da sola coi progetti aperti
del setup e lo salva, e tu lo ritocchi. Per ora fa il **Deep sky**; *Sistema solare* e' in testa e
dice che arriva. Variabili e minimi hanno la loro pagina, la [Ricerca](#ricerca): se per la stessa
notte lo stesso setup ha tutti e due i piani, le due pagine te lo dicono, perche' il telescopio e'
uno.

**La notte.** In alto scegli la notte, fra stanotte e le sei dopo, ognuna col verdetto del
*Meteo*, e il setup, se ne hai piu' d'uno: accanto a ogni setup leggi quanti blocchi ha gia' il
suo piano. Le ore sono quelle del sito.

**Cosa si fa stanotte.** A sinistra ci sono i progetti che stanotte stanno abbastanza in alto nel
buio, nell'ordine in cui conviene farli: prima chi **si chiude** (le ultime settimane nei mesi
buoni), poi chi ha piu' **ore di posa**, poi chi ha piu' ore da riprendere. Ognuno dice quanta
posa ha stanotte, cosa permette la Luna per la banda larga e per la banda stretta, le ore che
mancano per filtro e, se la Luna ferma i filtri larghi, da che ora e' consigliata la banda
stretta. *Aggiungi* lo mette nel piano dove lo metterebbe l'app; se non puo', ti dice perche': e' gia' nel
piano, nel tempo libero non sale abbastanza, o il tempo libero e' troppo corto.
Puoi anche trascinarlo sulla linea del tempo, all'ora che vuoi.

**Eventi di stanotte.** Sotto i progetti, cosa succede nel cielo del sito di casa fra il tramonto e l'alba: un
passaggio della ISS davanti alla Luna, un'eclissi, un incontro. È solo un promemoria: non entra nel piano e non lascia
buchi. Toccane uno e si apre negli *Eventi* del Planner.

**Come l'app sceglie l'ordine.** Comincia chi tramonta prima. Un oggetto che resta alto tutta la
notte lascia il posto a chi sale piu' tardi e tramonta prima di lui, e poi riprende: per questo puoi
trovare due blocchi dello stesso oggetto. Nessun blocco dura meno del tempo minimo di ripresa, se
non quando all'oggetto manca meno di cosi'. Un progetto all'ultimo mese buono cede solo a un altro
nella stessa situazione.

**La linea del tempo.** Al centro c'e' la notte, dal tramonto all'alba: le fasce del crepuscolo e
del buio, la Luna con la sua altezza, la previsione ora per ora e la striscia della ripresa, che
dice quando la Luna lascia la banda larga, quando e' al limite e quando conviene la banda stretta.
Tratteggiati vedi l'**avvio** (raffreddamento, apertura del tetto, sblocco della montatura), i **cambi** fra un oggetto e l'altro
(puntamento, messa a fuoco) e la **chiusura** (parcheggio, flat, riscaldamento): durano quanto i
tempi che hai scritto per il setup in *Impostazioni*, *N.I.N.A.*. Se non li hai scritti, la pagina
elenca i passi senza un tempo e te lo ricorda, con un collegamento che apre proprio quel setup. Ogni
**blocco** porta la curva dell'oggetto, il passaggio al meridiano e, se serve, la zona del flip.

**Dove scrivi la notte di un setup.** In *Impostazioni*, *N.I.N.A.*, la carta **Piano della
notte** tiene in un posto solo tutto cio' che entra nel piano, setup per setup; se ne hai piu'
d'uno li scegli in cima. Ogni numero si salva appena lasci il campo.

- **Avvio e fine**: un evento del Sole (tramonto, fine del crepuscolo civile, nautico o
  astronomico; al mattino il loro inizio o la levata) piu' o meno i minuti che vuoi. Lasciato su
  *automatico* il piano va dalla fine del crepuscolo civile la sera al suo inizio la mattina.
- **I tempi**: raffreddamento e riscaldamento della camera, unpark e park, apertura e chiusura del
  tetto (0 se non ce l'hai), puntamento, autofocus, cambio filtro, dither, scaricamento, flip,
  spostamento fra pannelli. **Tutti in secondi**, quindi un unpark di 45 s si scrive com'e'; solo
  *Un autofocus ogni* e' in ore. Al plugin raffreddamento e riscaldamento arrivano arrotondati al minuto in su, come li
  vuole N.I.N.A. Non c'e' una convenzione: scrivili larghi, il margine sta dentro il
  numero. Quando il plugin ha chiesto il piano almeno una volta, raffreddamento, riscaldamento,
  puntamento, autofocus e dither lasciati vuoti diventano *automatico*, col valore ricavato dal
  profilo di N.I.N.A. fra parentesi. Per puntamento e autofocus conta solo i frame, non i movimenti
  della montatura e del focheggiatore: se il tuo setup ci mette di piu', scrivi il tuo numero;
  vuotando il campo torni all'automatico. Dopo la prima notte ripresa col plugin non serve piu': il
  plugin misura quanto durano davvero puntamento, autofocus, cambi filtro, dither, flip, park e
  tetto, e l'app tiene per ogni setup il tempo che basta nove notti su dieci. Nel campo
  vuoto vale quello («dalle tue ultime notti»). Se invece hai scritto un numero lontano dal vero, accanto leggi
  «le tue ultime notti: 84 s» con *Usa*: il tuo numero cambia solo se lo premi. Raffreddamento e
  riscaldamento restano quelli scritti o del profilo, i minuti che N.I.N.A. esegue; i flat li scrivi tu, e anche il flip se
  riprendi senza guida. Anche lo scaricamento diventa automatico, dalle pause fra i
  frame che il plugin annuncia, se il dithering non e' a ogni frame. Gli altri, se non li scrivi, nel piano valgono zero. Non
  vuoi aspettare una notte intera? C'e' la *Prova dei tempi*, qui sotto. Se
  durante la notte non rifai mai l'autofocus, scrivi 0 in *Un autofocus ogni*.
- **Il flip**: pausa prima del meridiano, minuti dopo e minuti massimi (in minuti, come li mostra N.I.N.A.) arrivano dal profilo di
  N.I.N.A., che e' chi esegue il flip: li leggi e li cambi la'. Finche' il plugin non ha chiesto un
  piano li scrivi tu. *Meridian flip* e' la durata del solo flip: se usi la pausa, l'attesa la
  aggiunge l'app. *Flip al meridiano durante le serie di Ricerca* parte da No: la serie di un minimo
  si ferma prima del flip; col Si' il flip puo' cadere nella serie, ma mai dentro l'eclisse.
- **Il limite della guida**: N.I.N.A. ferma un frame quando la guida va male (vento, cavi che tirano).
  Tu dici quanto la guida puo' allargare le stelle rispetto allo stesso frame con la guida perfetta:
  di partenza il 30 %. L'app conosce le stelle di quel setup dalle ultime dieci notti riprese col
  plugin e lette dalla scansione, toglie la parte della guida e ne ricava l'*RMS che ferma il frame*,
  in secondi d'arco: ottica, pixel e seeing del tuo posto ci sono gia' dentro, quindi ogni setup ha il
  suo. Servono almeno tre notti; prima non c'e' limite, a meno che tu non lo scriva. L'automatico non
  scende sotto una volta e mezza la tua guida di sempre, per non fermare le notti buone. Un numero piu'
  basso da' stelle piu' piccole e meno ore. Serve il plugin PHD2 Tools in N.I.N.A., e in PHD2 la focale
  e i pixel della camera di guida. Un frame fermato non si salva e non si rifa': il giro va avanti.
- **NEO e comete**: *Scia ammessa su un frame*, in pixel, decide la posa; *Parte del campo che puo'
  attraversare*, in per cento del lato corto, decide quanto dura il blocco. Vuoti, l'app usa 6 secondi
  d'arco (o la larghezza delle stelle nei tuoi frame, se e' minore) e l'80%.
- **I flat**: *Flat a fine notte* si' o no; col si' scrivi i secondi per filtro e se hai un
  *Pannello flat* (dopo la prima richiesta del plugin lo dice il profilo di N.I.N.A.). Senza
  pannello i flat si fanno al cielo all'alba: *Sole per i flat al cielo* dice
  a che altezza del Sole cominciano (vuoto: −10°), e la notte finisce li'. Per il tempo per filtro
  conta: numero di flat × (posa + 3 s), piu' fino a un minuto perche' il plugin trovi la posa.
- **Temperatura della camera**: una per stagione (inverno da dicembre a febbraio, e cosi' via; a
  sud dell'equatore si rovesciano). Vuota, vale quella del profilo di N.I.N.A.

**Prova dei tempi.** Misura in una sera quanto dura ogni passo del setup, senza aspettare la prima notte di ripresa.
Il pulsante sta nel plugin, *Misura i tempi del setup* (arriva con una delle sue prossime versioni): crea
una sequenza breve, tu la avvii. AstroLog sceglie tre punti del cielo liberi dai tuoi ostacoli e l'ora: col cielo
gia' buio, o cinque minuti dopo che l'hai chiesta. La sequenza apre il tetto, se c'e', punta, mette a fuoco, prova tutti i
filtri, guida e fa qualche dither; poi due puntamenti ancora, l'ultimo poco prima del meridiano, cosi' N.I.N.A. fa un flip
vero; alla fine parcheggia e chiude. Conta da mezz'ora a un'ora: di piu' se nel profilo di N.I.N.A. la pausa prima del
flip e' lunga. Non salva frame e non tocca il piano della notte: la *Torre di controllo* e le notifiche non la scambiano per
la notte, e i suoi errori li trovi nel file `astrolog.log`. Se il flip non si puo' misurare, o stanotte non c'e' posto per la prova, N.I.N.A. ti
dice perche'. I tempi misurati valgono finche' non hai tre notti vere, poi contano solo quelle.

**Ritoccare.** Trascini un blocco per spostarlo e i suoi bordi per allungarlo o accorciarlo; coi
tasti, frecce di 5 minuti, con Maiuscolo di 15, *Canc* lo toglie. Toccando un blocco apri il suo
conto, che somma i frame e i tempi fra l'uno e l'altro e dice a parte il tempo che resta vuoto;
per ogni filtro i **frame per giro** (da 1 a 20), che valgono solo per stanotte e non
cambiano il progetto. *Rifai il piano* lo ricompone da capo, *Completa il piano* riempie il tempo
libero senza toccare cio' che hai messo tu, *Annulla* torna indietro di un passo. Se due blocchi si
sovrappongono, se la Luna e' troppo vicina, se un oggetto scende sotto il minimo o dietro
l'orizzonte, se sale sopra il bordo alto del sito, o se il flip cade nella pausa prima del meridiano, la pagina lo scrive sotto la linea.

**I totali e N.I.N.A.** In fondo leggi le ore pianificate, il buio, il tempo di avvio, cambi e
chiusura e quanto resta libero. N.I.N.A. legge questo piano quando premi *Genera sequenza* nel
plugin di AstroLog: la pagina scrive a che ora il plugin l'ha chiesto e, se l'hai cambiato dopo,
ti ricorda di rigenerare la sequenza. Il piano si ritocca qui, prima della notte; in N.I.N.A. solo
mentre la notte va.

**Quando non c'e' niente.** Senza un sito la pagina ti manda a sceglierlo; senza progetti aperti ti
mostra la notte vuota, col setup scelto, e ti porta al *Planner*; se stanotte non c'e' buio, o nessun progetto sale
abbastanza, lo dice.

## Torre di controllo

Mentre N.I.N.A. riprende, la **Torre di controllo** ti dice come va senza andare al telescopio. Si apre
dal tondo in alto a destra, che compare quando un computer col plugin e' collegato (*Collegare
N.I.N.A.*, nel capitolo Planner); un anello gli gira intorno mentre un setup riprende. La Torre guarda
soltanto: da qui non si comanda niente.

**Una scheda per setup.** In alto lo stato -- in corso, in pausa per la sicurezza, aspetta l'oggetto,
sequenza finita -- e l'ora dell'ultima notizia. Sotto, l'oggetto di adesso e il blocco del piano: quanti
frame sono fatti per ogni filtro e a che ora finisce. Il piano e' quello che N.I.N.A. ha chiesto: se
dopo lo cambi in AstroLog, qui resta quello in corso finche' non rigeneri la sequenza. Sopra c'e'
l'ultimo frame com'e' in N.I.N.A.: toccalo per vederlo grande.

**Le misure.** Altezza dell'oggetto, HFR, stelle, guida (RA e Dec), fuoco e fondo; tocca una misura
con la piccola curva accanto al nome per vedere come e' andata nella notte. *Fuoco* apre la curva
dell'ultimo autofocus: i punti misurati e la posizione scelta da N.I.N.A. Poi cosa viene dopo --
flip, prossimo oggetto, fine della notte -- e l'ultimo errore e l'ultimo avviso.

**L'attrezzatura.** In fondo alla scheda camera, montatura, rugiada, disco, tetto e sicurezza, solo per
i dispositivi collegati a N.I.N.A. Un segno giallo o rosso dice cosa guardare: rugiada possibile, tetto
chiuso mentre si riprende, disco che non basta per i frame ancora in piano.

**«Fuori linea».** Il plugin manda lo stato appena cambia qualcosa, e comunque ogni 15 secondi. Se ne mancano tre la scheda lo dice, e
tiene l'ultimo arrivato: controlla il computer, N.I.N.A. o la rete. Se tacciono tutti i setup
insieme, e' quasi sempre la rete, e le sequenze continuano. «N.I.N.A. chiuso» invece vuol dire che
l'ha chiuso qualcuno. Con un plugin piu' vecchio leggi «nessuna notizia da...», dopo tre
frame mancati e almeno un quarto d'ora.

**Il diario della notte.** Sotto le schede, dal piu' recente: sequenza avviata e finita, ogni oggetto
che comincia, messe a fuoco, flip, stella di guida persa, errori, pause. Con piu' setup lo restringi a
uno. Lo ritrovi in *Notti*, in fondo a *Tutto della notte*. Di giorno la pagina mostra l'ultima
notte di ogni setup.

## Notifiche

AstroLog puo' avvisarti anche ad app chiusa. In *Impostazioni*, *Notifiche*, premi **Attiva le
notifiche** su ogni dispositivo che deve riceverle: il browser ti chiede il permesso una volta sola.
La carta *Dispositivi* li elenca tutti; **Togli** ne leva uno anche da lontano.

**Manda una prova** ti dice se il giro funziona. Se accanto al dispositivo leggi *prova mandata* ma a
schermo non compare niente, la nasconde il sistema: su Windows guarda in *Impostazioni*, *Sistema*,
*Notifiche*, e controlla che il browser sia acceso.

Le notifiche partono da AstroLog: finche' e' spento non arriva niente. Il browser le permette solo se
apri AstroLog sul suo stesso PC o da un indirizzo https; su iPhone e iPad arrivano solo all'app
aggiunta alla schermata Home.

### Sul telefono

Serve un indirizzo **https**: senza, nessun browser permette le notifiche. Il modo piu' semplice e'
**Tailscale**, gratuito per uso personale: collega i tuoi dispositivi in una rete privata, anche fuori casa.

1. Installa Tailscale sul computer (o sul NAS) dove gira AstroLog e sul telefono, con lo stesso account.
2. Nel pannello di Tailscale, alla pagina **DNS**, accendi **MagicDNS** e **HTTPS Certificates**. Il nome del
   computer finisce in un elenco pubblico di certificati: se dice qualcosa di te, prima cambialo.
3. Sul computer apri un terminale e scrivi `tailscale serve --bg 8766` (il comando e' anche nella carta
   *Telefoni*, da copiare); su un NAS la porta e' `8765`. Ti risponde con l'indirizzo, del tipo
   `https://computer.nome-rete.ts.net`. Resta acceso anche dopo un riavvio; `tailscale serve reset` lo spegne.
4. Apri quell'indirizzo sul telefono, con Tailscale acceso. **Su iPhone e iPad** (iOS 16.4 o dopo) in Safari
   tocca *Condividi*, *Aggiungi alla schermata Home*, e apri AstroLog da li'. **Su Android** basta Chrome o
   Firefox.
5. Se AstroLog gira su un PC o un Mac, il telefono chiede un **codice**: sul computer apri *Impostazioni*,
   *Notifiche*, *Telefoni*, premi **Abbina un telefono** e scrivi sul telefono le sei cifre. Valgono dieci
   minuti e una volta sola. Su un NAS non serve: li' il telefono apre tutta l'app.
6. Sul telefono, in *Notifiche*, premi **Attiva le notifiche**, poi **Manda una prova**.

Un telefono abbinato vede la Torre di controllo e le sue notifiche; l'archivio e le impostazioni restano sul
computer. Se lo perdi, **Togli** nella carta *Telefoni* lo spegne subito. Suono e importanza li decidi nelle
impostazioni del telefono, alla voce del browser o dell'app.

**Tailscale Funnel e la porta aperta sul router** mettono AstroLog su Internet: fallo solo dopo aver impostato nome
e password (qui sotto). Un telefono solo abbinato, da li', viene respinto.

**Con un proxy tuo** (Caddy, nginx), sullo stesso computer di AstroLog: fallo puntare a `127.0.0.1:8766`, la
porta fatta per lui, **mai alla 8765**, dove potrebbe passare per il PC stesso e aprire tutto l'archivio.
Fagli passare il nome chiesto (`Host`) e `X-Forwarded-For`, e scrivi quel nome in `ASTROLOG_HOSTS`.

### Da un altro dispositivo

Con un **nome utente** e una **password** apri tutto AstroLog da un telefono, un tablet o un altro PC, anche fuori casa
e senza VPN. Sul computer dove gira non te li chiede mai.

1. In *Impostazioni*, *Accesso*, premi **Imposta nome e password**. La password e' lunga almeno **15 caratteri**: una frase
   va benissimo, con gli spazi. Quelle che provano tutti vengono rifiutate.
2. Dall'altro dispositivo apri l'indirizzo di AstroLog e scrivili. Con **Resta collegato** quel dispositivo non te li
   richiede finche' lo usi almeno una volta al mese; senza, solo finche' il browser e' aperto, al massimo un giorno.

**Che indirizzo aprire.** In casa quello della carta *Computer col plugin*, o quello del NAS. Fuori casa ne serve uno raggiungibile:
Tailscale, un proxy tuo (qui sopra), o la porta aperta sul router. Fuori casa usa **https**: su http la password viaggia in
chiaro e chi ascolta la rete la legge. AstroLog te lo dice, ma non te lo impedisce.

**Sul NAS** la password si chiede anche in casa, una volta per dispositivo, e il plugin di N.I.N.A. da quel momento vuole la
sua chiave. **Prima imposta la password, poi apri la porta sul router**: finche' non c'e', il NAS puo' scambiare chi arriva da
Internet per uno di casa.

**Chi e' collegato.** *Dispositivi collegati* li elenca, con l'ultimo uso: **Scollega** ne chiude uno subito, notifiche comprese. Se
perdi un telefono, scollegalo da li'. Una password nuova scollega tutti gli altri.

**Password sbagliata.** Dopo cinque errori AstroLog fa aspettare trenta secondi, poi sempre di piu', fino a un'ora. Dopo cento di
fila non fa piu' entrare nessun dispositivo nuovo: cambia la password dal computer dove gira o da un dispositivo gia'
collegato. Un nome utente che non si indovina (non `admin`, non il tuo indirizzo) evita che ci riesca un altro.

**Password dimenticata.** Su un PC o un Mac apri AstroLog li' e impostane una nuova: la vecchia non serve. Su un NAS cancella il
file `accesso.json` nella cartella dei dati di AstroLog e riavvia il container: si riapre senza password, e la reimposti.

**In due.** Nome e password sono uno solo per ogni AstroLog. Due persone usano due AstroLog, ognuno con la sua cartella dei
dati; sullo stesso NAS, due container con due porte e, meglio, due nomi.

### Gli avvisi

**Cosa ti dice.** Ogni avviso ha il suo interruttore, acceso di partenza. Di **N.I.N.A.**, con uno solo:

- la sequenza avviata, finita (con frame, ore ed errori della notte), fermata prima della fine o mai
  partita all'ora del piano;
- la guida persa da piu' di un minuto, un'istruzione fallita, un dispositivo che si scollega;
- le condizioni non sicure e quando tornano sicure; il tetto in errore, chiuso mentre riprendi, o ancora
  aperto quando dovrebbe chiudersi;
- un setup fuori linea da cinque minuti, o N.I.N.A. che risponde ma non fa arrivare frame;
- il disco che non basta per i frame ancora in piano; la montatura non parcheggiata o il tetto aperto un
  quarto d'ora dopo la fine;
- la copia dei frame su un NAS o un altro disco che non riesce, se l'hai accesa nel plugin: i frame restano
  sul PC di N.I.N.A.

Dell'**Archivio**: la scansione finita, solo se ha trovato file nuovi, con quante domande ti aspettano in
*Da confermare*; la scansione che non arriva in fondo o la cartella che non risponde da dieci minuti; i
frame che N.I.N.A. ha annunciato e nessuna scansione trova.

Del **Meteo**: dalle 17, se stanotte e' buona, con la trasparenza e il progetto da riprendere. Se poi la
previsione perde piu' di 5 punti, te lo dice una volta.

Dei **Progetti**: l'obiettivo raggiunto; il primo del mese, i progetti che cominciano i loro mesi buoni.

Della **Ricerca**, se la usi, dalle 17 a mezzanotte e solo se stanotte non e' da nuvole: quanti transiti e minimi
riprendi; il NEO da confermare, la cometa, la supernova o la campagna AAVSO appena arrivati che uno dei tuoi
setup puo' riprendere. Del NEO non trovi la sigla: l'MPC chiede di non divulgarla. A qualunque ora: una supernova
che riprendi viene classificata, una campagna che segui finisce, l'MPC conferma o rifiuta le tue misure,
esce una circolare (MPEC) su un oggetto che hai misurato o con le tue misure.

Del **Sistema**: il backup delle risposte che non si scrive, la chiave di Meteoblue o dell'AAVSO che il
servizio non accetta piu', meno di 2 GB liberi sul disco di AstroLog.

Ogni cosa la dice una volta sola: un guasto che si ripete a ogni frame e' un avviso, e nuvole che vanno e
vengono non ne fanno uno al minuto. Se il PC di ripresa era senza rete e manda tutto la mattina dopo,
AstroLog lo scrive nel diario e non ti sveglia.

## Ricerca

**Per chi misura, non per chi fotografa.** Oggi la pagina fa sei cose. La prima sono i **minimi delle binarie a
eclisse**, stelle doppie che calano di luce quando una passa davanti all'altra. L'ora esatta del
minimo e' una misura che serve agli astronomi, e molte stelle nessuno le segue da anni. La seconda sono
i **transiti degli esopianeti**: il pianeta passa davanti alla sua stella e la luce cala di poco. La terza sono
le **variabili pulsanti**, stelle che si gonfiano e si sgonfiano e cambiano di luce. La quarta sono le **campagne
AAVSO**, le stelle che gli astronomi chiedono di osservare adesso. La quinta sono le
**supernove**, stelle esplose in altre galassie. La sesta sono gli **asteroidi
vicini alla Terra (NEO) e le comete**, di cui serve la posizione per calcolare l'orbita. Le altre schede arrivano dopo. Se non ti interessa, la spegni in *Impostazioni*,
*Generale*.

**La prima volta** premi *Scarica l'elenco*: arriva dall'Osservatorio di Cracovia e dal catalogo
GCVS, poi si aggiorna da solo ogni mese. Serve anche un filtro adatto nella ruota: V, oppure L, G o R.

**Cosa si fa stanotte.** In alto scegli stazione, setup e notte. A sinistra ci sono le stelle col
minimo che quel setup riprende **per intero**: tutta l'eclisse, col margine di errore della
previsione, nel buio e abbastanza in alto. Prima chi ha l'ultimo minimo misurato piu' vecchio. Se
una non ci sta, la riga dice con quale si sovrappone.

**La linea del tempo.** Ogni stella ha il suo blocco col lucchetto: l'ora la decide il cielo, quindi
non si trascina. La linea tratteggiata e' il minimo previsto. Toccando un blocco leggi l'errore della
previsione, quanti frame ci stanno e la **posa**, che puoi cambiare per quella notte; svuota il campo e
torna quella dell'app. *Rifai il piano*, *Completa il piano* e *Togli dal piano* fanno come nel
Piano della notte.

**Da dove viene la posa.** L'app non vuole che la stella saturi: una stella saturata non si misura piu'. Se hai
gia' una decina di frame con quel filtro, la posa viene da quelli. Se no la calcola dai dati del setup, e non supera il
minuto. Per farlo servono alcuni numeri, che scrivi in *Attrezzatura*: l'**apertura** e l'**ostruzione** del telescopio,
l'**efficienza** della camera, il suo **pozzo pieno** (*full well*) e i suoi **elettroni per ADU** al guadagno che usi, coi **bit del convertitore**. Li trovi
nella pagina della camera sul sito di chi la fa; gli elettroni per ADU copiali come stanno nel grafico del guadagno (spesso *e-/ADU* o
*Gain*), senza conti. Dei sensori piu' usati l'app conosce gia' bit,
efficienza e pozzo pieno: li prende dal nome del sensore, o dalla sua misura. Il plugin di N.I.N.A. manda altri numeri da
solo, e quelli che scrivi tu vincono. Finche' ne manca uno la
pagina ti dice quale: intanto tiene la posa corta e lascia fuori le stelle luminose. Cercata per nome, una stella
troppo luminosa per il tuo setup lo dice. Nelle serie lunghe (transiti, minimi, variabili veloci, campagne da seguire) una
stella che satura in meno di mezzo minuto la si riprende meglio **sfocata**: l'app lo chiede al plugin, che decide di quanto
guardando l'ultimo autofocus, e poi misura la posa sulla stella vera. Quei frame hanno stelle larghe apposta e non contano
quando l'app guarda quanto sono nitide le tue immagini.

**I filtri nel rapporto.** Aperto un blocco, la pagina dice ogni filtro col codice da scrivere all'AAVSO e la sua posa: il rosso
di un set RGB e' *TR*, non *R*; il verde *TG*, il blu *TB*, la luminanza *CV*. Solo i filtri fotometrici, col nome che lo
dice (*Johnson B*, *Rc*, *V*), hanno la lettera sola.

**La galassia di una supernova.** Una supernova sta dentro la luce della sua galassia, e per misurarla bene quella luce va
tolta. Serve un'immagine della galassia senza di lei, con lo stesso setup e gli stessi filtri. Se nel tuo archivio c'e'
gia', la pagina ti dice la notte. Se no l'app te la propone un anno dopo la tua ultima ripresa, col nome della supernova e
*template*.

**Gli asteroidi veloci.** Se un asteroide esce dal campo in meno di mezz'ora, il suo blocco si divide in due o tre di fila:
N.I.N.A. chiede ogni volta dov'e' e lo rimette al centro.

**L'ora del computer.** Un transito o un minimo valgono per l'ora in cui succedono, e un asteroide veloce per il posto in cui
sta a quell'ora. A ogni avvio della sequenza il plugin misura di quanto sbaglia l'orologio del PC: lo trovi nel diario della
notte, e se e' troppo per un oggetto c'e' scritto *ora non affidabile per* e il suo nome.

**Aggiungi oggetto.** Scrivi un nome, come *Algol* o *U Cep*. Se stanotte il suo minimo ci sta entra
nel piano; se no la pagina ti dice perche' e quando capita il prossimo che riesci a riprendere
intero.

**Gia' fatta.** Quando il plugin di N.I.N.A. annuncia i frame di tutta l'eclisse, la stella e' fatta:
esce dalle proposte, su ogni setup, e dai piani gia' pronti delle notti dopo, tranne quelli dove
l'hai aggiunta tu. Se la serie si interrompe, resta fra le proposte. Una stella gia' fatta la puoi
rifare cercandola per nome. Un pianeta ripreso bene invece torna, in fondo all'elenco: servono piu' misure nel
tempo. Un asteroide o una cometa ci vanno dopo **due notti**, quante ne chiede il Minor Planet Center.

**Le spunte** *Binarie a eclisse*, *Esopianeti*, *Variabili pulsanti*, *Campagne AAVSO*, *Supernove* e *Asteroidi e comete* scelgono cosa
guardare, e cosa mettono nel piano *Rifai* e *Completa*.

**Esopianeti.** L'elenco arriva da **ExoClock**, il progetto che tiene gli orari dei transiti, piu' i pianeti
dell'**archivio NASA** che ExoClock non segue, e si aggiorna da solo ogni settimana. Serve un filtro **rosso**, oppure L. Il blocco copre tutto il transito con un'ora prima e
dopo; se le ultime misure danno il pianeta in anticipo o in ritardo, copre tutte e due le ore. Ogni pianeta
chiede un **telescopio minimo**: scrivi il diametro del tuo in *Attrezzatura* e vedi solo quelli che puoi
misurare. Senza diametro li vedi tutti, ma nel piano li metti tu. Prima della ripresa N.I.N.A. misura da sola
la posa giusta.

**Variabili pulsanti.** L'elenco arriva dal **VSX** dell'AAVSO, l'associazione degli osservatori di variabili, e si
aggiorna da solo ogni mese. Sono di due generi. Le **lente**, Mire, semiregolari, Cefeidi e RV Tauri, cambiano in giorni o mesi: basta una
**visita** di tre frame, da ripetere ogni notte per le Cefeidi piu' rapide, ogni una o due settimane per le Mire, e la riga dice ogni quanti giorni e fra quali
magnitudini sta stanotte: piu' e' vecchio il suo ultimo massimo noto, piu' l'intervallo e' largo. Le **veloci** fanno un ciclo in poche ore: il blocco dura un ciclo intero, cosi' dentro c'e' di
sicuro un massimo. L'AAVSO lo chiede ogni qualche anno: una volta riprese tornano dopo due anni. Mire e semiregolari
sono rosse e vogliono sempre un filtro, V meglio di tutti: col solo L non le vedi. Delle **RR Lyrae** si riprende il massimo: la pagina ne dice l'ora prevista, che puo' sbagliare di
un'ora e mezza, e il blocco dura abbastanza da comprenderla. Prima vengono quelle che segui gia' e che aspettano da piu' tempo. Una stella appena ripresa esce
dall'elenco e torna da sola quando serve di nuovo; se la cerchi per nome la pagina ti dice da che giorno. *Rifai*
mette tutte quelle che segui e al massimo cinque nuove; le altre le aggiungi tu. Il blocco **si trascina**.

**Campagne AAVSO.** Sono le stelle per cui l'AAVSO chiede osservazioni, spesso per aiutare un telescopio
professionale. Serve una **chiave gratuita** del *Target Tool*: si chiede sul loro sito e si incolla in *Impostazioni*,
*Servizi*. Ogni riga dice ogni quanti giorni la vogliono, in quali filtri, quando e' arrivata l'ultima osservazione di
chiunque, e porta all'avviso che la chiede. Prima vengono le prioritarie, poi quelle che nessuno osserva da piu' tempo. Il
blocco fa tre giri, un frame per ogni filtro chiesto che hai nella ruota. Alcune vanno **seguite per ore**: la riga lo dice e il
blocco e' una serie lunga in un filtro solo. Se la nota rimanda all'avviso per il ritmo, leggilo prima di riprendere. AstroLog non manda all'AAVSO dove sei.

**Supernove.** La prima volta premi *Scarica l'elenco*; poi si aggiorna da solo ogni giorno. Ogni riga dice il tipo, la
galassia, quanto era luminosa l'ultima volta che qualcuno l'ha misurata e quando, e il suo massimo finora. Da stanotte puo'
essere gia' piu' debole. Vicino al massimo si riprende ogni 2 notti, poi ogni 4: cosi' ne esce una curva di luce. Compaiono,
dopo, anche gli oggetti che nessuno ha ancora classificato, se stanno in una galassia. *Transient Name Server* apre la scheda
nel registro ufficiale.

**Asteroidi e comete.** La prima volta premi *Scarica NEO e comete*:
gli elenchi arrivano dal **Minor Planet Center** e si aggiornano da soli ogni 6 ore. Per calcolare
dove saranno gli oggetti, il servizio riceve le coordinate della stazione arrotondate a circa 1 km;
nessun altro servizio le riceve. Ogni riga dice magnitudine, velocita' e se servono altre misure
per l'orbita. Un asteroide *da confermare* e' appena stato scoperto: i suoi dati sono per uso
personale, non si pubblicano. Il suo blocco dura al massimo un'ora e **si trascina**, col mouse o con le
frecce. La posa e' corta quanto basta perche' l'oggetto non lasci la scia. In *Impostazioni*, *Luna*,
scegli quanto lontano dalla Luna deve stare (di fabbrica 20 gradi).

**In N.I.N.A.** il piano si legge col pulsante *Genera sequenza Ricerca* del plugin.

### Panoramica

**Le tue misure in un colpo d'occhio.** Quante sono confermate, quante aspettano l'ente, quante sono state
rifiutate, su quanti oggetti e in quante notti. Toccando un numero vai alla scheda che lo spiega. Le
**novita' dai controlli** dicono cosa e' stato pubblicato o rifiutato; quelle che non hai ancora visto sono
segnate *nuova*, e *Segna come lette* le toglie. **Da osservare** elenca gli oggetti che vuoi riprendere: li
scegli tu, dalla loro finestra.

### Oggetti

**Tutto cio' che hai misurato, oggetto per oggetto.** AstroLog non misura: lo fai col tuo programma, poi
in *Oggetti* premi *Importa* e scegli i file. Legge le 80 colonne del Minor Planet Center, l'ADES (PSV e
XML) e l'AAVSO Extended, e dice quante misure sono nuove, quante c'erano gia' e quali righe non ha
capito. Una misura che sta in due file conta una volta. Nella stessa finestra togli un file importato:
se ne vanno le misure che stanno solo li'.

L'elenco dice per ogni oggetto quante misure hai, la prima e l'ultima notte, la magnitudine e lo stato:
*provvisoria* finche' una misura aspetta l'ente, *confermata* quando e' pubblicata, *rifiutata* se
nessuna e' stata accettata. Si cerca per qualunque nome, si filtra per tipo e stato, si ordina toccando
un titolo e si esporta in CSV. Se misuri da piu' stazioni, in alto scegli quale guardare.

Toccando un asteroide o una cometa vedi la sua **orbita**: il Sistema solare dall'alto, in scala, con i pianeti
dove sono oggi. Coi pulsanti vai avanti e indietro di un mese. Accanto leggi quanto è lontano, quanto corre in
cielo, quanto è grande e quando passa al perielio. L'orbita la dà il JPL: AstroLog la chiede da solo, un po'
alla volta, o subito con *Chiedi ora*. Serve la sigla ufficiale. *Curva di luce* mostra le tue magnitudini.

Per ogni oggetto, stelle comprese, la finestra ha la **curva di luce** delle tue misure, un filtro alla volta,
con in grigio quando l'oggetto non si vedeva; dove sono state pubblicate; i tuoi **appunti** e le **altre
sigle** con cui lo conosci, che restano anche se togli i file e tornano col backup. Se due oggetti
dell'elenco sono lo stesso, scegli l'altro in *È lo stesso oggetto di…* e uniscili: tiene tutti e due i
nomi, e non si torna indietro.

Sotto gli appunti ci sono quattro interruttori. *Da osservare* lo mette nella Panoramica, *Priorita' alta* lo
porta in cima. *Archiviato* lo toglie dall'elenco: torna con *Mostra gli archiviati*. *Fuori dalle
statistiche* lo toglie dai conti, senza cancellare niente.

La **qualità** dice quanto sono vicine all'orbita le tue posizioni di quell'oggetto, tutte insieme (è lo
scarto quadratico medio dei residui): verde fino a
mezzo secondo d'arco, gialla fino a uno, rossa oltre. Nella finestra c'è anche l'orologio: se le misure
arrivano tardi o presto di mezzo secondo o più, ti dice di controllare l'ora del computer.

### Misure

**Le stesse misure una per una, e quanto sono buone.** In *Astrometria* ogni posizione ha il suo
**residuo**: quanto dista, in secondi d'arco, da dove l'orbita calcolata dal JPL mette l'oggetto in
quell'istante. Ma un'orbita puo' essere sbagliata, e allora tutti sembrano fuori: per questo AstroLog guarda anche le misure
degli **altri osservatori** negli stessi giorni, e quando ci sono il giudizio viene dalla distanza da loro. La colonna
*Dagli altri* la dice, *Dall'orbita* resta accanto. Il bersaglio li mostra tutti insieme: piu' sono vicini al centro, meglio e'. Se il gruppo sta
tutto da una parte lo dicono le medie. Il **ritardo dell'orologio** dice se l'ora scritta nei file e' avanti o
indietro: un valore positivo vuol dire che l'orologio del computer era in ritardo. Si misura solo con
oggetti abbastanza veloci.

AstroLog chiede le orbite da solo, un po' alla volta; *Chiedi ora* lo fa subito, ma dello stesso oggetto al
massimo una volta al giorno. Al JPL arrivano il nome ufficiale dell'oggetto, il codice della stazione e le
ore delle misure. Serve il codice MPC della stazione, che si scrive nel sito, in *Impostazioni*.

Gli elenchi della Ricerca mostrano venti righe per pagina: *Avanti* e *Indietro* le sfogliano. Dove c'e'
*Esporta in CSV*, il file ha le righe di tutte le pagine.

In *Curve di luce* c'e' una riga per ogni notte e filtro, con quanti punti hai e il loro errore tipico. In
*I file importati* trovi da dove vengono le misure, e puoi togliere un file.

### Invii

**Cosa hai mandato agli enti, e cosa ne hanno fatto.** L'invio lo fai tu, dal tuo programma o dal sito
dell'ente. Per asteroidi e comete non devi segnare niente: il Minor Planet Center dice a quale invio
appartiene ogni misura, e AstroLog mette insieme la data, gli oggetti, quante misure sono confermate e in
quale circolare. Un invio puo' essere *confermato in parte*: toccando la data vedi le misure una per una, e
per quelle non confermate le parole del Center, in inglese. Se qualche misura non risulta inviata, la pagina
lo dice.

Le **stelle variabili** non si possono controllare da sole: quando l'AAVSO ha accettato un file, premi
*Segna pubblicata*. *Togli il segno* lo riporta indietro. Se togli il file dal registro, si perde anche il
segno.

### Statistiche

**Quanto hai misurato, e da cosa dipende la qualità.** Scegli l'anno: vedi le misure mese per mese, col
tratteggio dell'anno prima e il confronto a pari periodo, e quante sono di asteroidi, comete e stelle.

Sotto, *Da cosa dipende la qualità* confronta i residui delle posizioni per magnitudine, altezza
sull'orizzonte, velocità dell'oggetto e notte. AstroLog divide le tue misure in gruppi di uguale numero e
dice quale va meglio e quale peggio, ma solo quando la differenza è più grande del caso. Se le misure sono
ancora poche, te lo dice. Un oggetto *fuori dalle statistiche* qui non conta.

*Il tuo posto fra gli altri* dice in quante circolari del Minor Planet Center (MPEC) compare la tua stazione
in quell'anno, e a che posto sei nel tuo paese e nel mondo. I conteggi li fa MPEC Watch, che li aggiorna ogni
notte. AstroLog scarica l'elenco di tutte le stazioni: il tuo codice non esce dal computer. Per le stelle
variabili un elenco leggibile non c'è.

Il **report del periodo** è una piccola rivista da dare ai soci. Scegli un periodo pronto, un mese in cui
hai misurato o due date, e premi *Apri il report*: in copertina ci sono le notti, gli oggetti, le misure e le circolari; poi quando si è lavorato,
gli oggetti **protagonisti** con la loro orbita o la curva di luce, quanto siete precisi, il vostro posto fra le
stazioni, i conti di ogni stazione e l'elenco di tutto.

Sopra all'anteprima lo componi. Scrivi due righe a chi legge, accendi o spegni ogni parte, e cambia i
protagonisti: AstroLog ne propone quattro, tu ne scegli fino a sei. Le tue parole e i protagonisti restano legati a
quel periodo. Nome in testa, colori, carattere, logo e parti accese valgono invece per tutti i report: con *Salva
modello* li metti in un file da dare a un altro gruppo, che lo carica con *Importa modello*. Le tue parole non ci
vanno.

*Salva in PDF* apre la stampa del browser: come stampante scegli *Salva come PDF*. Il file resta sul tuo
computer, AstroLog non lo manda a nessuno.

## Meteo

**Com'e' il cielo nelle prossime notti del tuo sito predefinito, e quante ore ci riprendi.** In
testa, nella carta **Le prossime notti**, leggi **quando e' arrivata** la previsione e da quanto
(*2 ore fa*) e, se hai la chiave Meteoblue, quando e' arrivato il seeing, che ha un'eta' sua. Le
ore della pagina sono quelle del sito. Accanto scegli il **modello** e con la freccia circolare
chiedi subito la previsione.

Sotto c'e' la **striscia delle sette notti**: ogni notte col suo giorno (*mer 30*), il verdetto --
*buona*, *incerta*, *non adatta*, ognuno col suo segno --, cosa permette la Luna, le **ore di
posa** e le barrette delle nuvole ora per ora. Le **prime tre** sono ora per ora; dalla quarta
alla settima vedi solo la **tendenza** -- il verdetto, le ore di buio, le nuvole e l'accordo dei
modelli -- perche' cosi' avanti la previsione ora per ora vale poco, e l'app lo dice invece di
farti credere a ore precise. Tocchi una notte e la pagina mostra quella.

Nella carta **della notte** il numero grande sono le **ore di posa**: le ore di buio contate per
quanta luce lascia passare il cielo, divise fra banda larga e consigliata banda stretta quando la Luna
e' alta (*3,1 in banda larga, 1,5 consigliata banda stretta*). Accanto c'e' il verdetto, sotto cosa
permette la Luna (*Luna al 62% dalle 23:40 · banda larga fino alle 23:40*) e **quanti modelli
sono d'accordo**, che e' cio' che ti dice quanto fidarti. Il verdetto lo decide la
**Trasparenza** della notte, da 0 a 100: quanta luce lasciano passare le nuvole e la foschia
(l'aerosol) in ogni ora di buio. Un'ora vale 0 se piove, se c'e' nebbia, se le nuvole sono oltre
la meta' del cielo, se il vento arriva a 29 km/h o le raffiche passano i 25. La notte e' la media
delle sue ore, ognuna per la parte di buio che contiene: **buona** da 70, **incerta** da 40,
**non adatta** sotto. In cima alla carta scegli l'**obiettivo**: *Deep sky*, cioe' le notti, oppure
*Sole*, cioe' i giorni.

**Il Meteo per il Sole.** Con *Sole* la pagina mostra i prossimi sette giorni: oggi finche' il Sole non
tramonta, poi da domani. Contano le ore intere **dall'alba al tramonto**. Il numero grande sono le **ore
buone**, quelle con la Trasparenza da 70 in su, e sotto leggi quando sono, l'ora col **seeing migliore**
fra quelle (con la chiave Meteoblue) e quanti modelli sono d'accordo. Il verdetto del giorno e' quello
della sua ora migliore, perche' per il Sole basta un'ora: una mattina limpida prima delle nuvole e'
**buona**, e il numero ti dice quante ore hai. Nei giorni di tendenza leggi le ore di Sole, il cielo e lo
stesso verdetto, senza sapere a che ora. Il grafico va dall'alba al tramonto e porta, tratteggiata,
l'altezza del Sole. Le misure sono quelle della notte senza la condensa, e la temperatura e' la massima
del giorno. Il seeing e' il numero di Meteoblue: il servizio non dice se tiene conto del terreno
scaldato dal Sole, che di giorno guasta l'aria vicino a te; spesso le ore migliori sono quelle della
mattina, poco dopo l'alba. Su cosa si apre la pagina lo scegli in *Impostazioni*, *Meteo*.

Accanto, in **Gli altri fattori**, ci sono le misure che pesano accanto al verdetto senza
cambiarlo -- le nuvole basse, la pioggia, il vento, le raffiche, la condensa, il jet stream, il
seeing, l'aerosol (*molto fosco*) e la Luna (*banda larga al limite* o *consigliata banda stretta*,
e solo se e' sopra l'orizzonte col buio) --, le piu' gravi prima. Ognuna dice la sua parola e
quando; toccane una e va sul grafico. La Luna dice anche quanto e' illuminata, in che ore e' su e
cosa resta nelle altre: "al 55% dalle 23:00 · banda larga fino alle 23:00". In vista ci sono le
prime due; se ce ne sono altre, **Altri N fattori** le apre sotto.

Sotto c'e' **il racconto della notte**: dal tramonto all'alba, un evento per riga con la sua ora.
Ci sono il tramonto e l'alba, quando inizia e finisce il buio, quando la notte diventa buona,
incerta o non adatta (con la Trasparenza di quel tratto), le nuvole che passano il 25% o il 50%,
la pioggia che inizia e finisce, la prima ora di condensa, il massimo delle raffiche, l'ora del
seeing migliore (solo con la chiave di Meteoblue), il sorgere e il tramonto della Luna, l'ora in
cui la Luna comincia o smette di pesare sulla banda larga, e il sorgere, il tramonto e la
culminazione di Saturno, Giove, Marte e Venere (la culminazione solo se il pianeta passa i 30
gradi, dove l'aria che attraversa e' il doppio di quella allo zenit). Tocchi un evento e il grafico
va a quell'ora. Sul telefono vedi prima **i momenti che contano** -- il buio, il verdetto e la
Luna --, e **Tutta la notte, ora per ora** apre gli altri. Quando la notte non ha eventi, in fondo
leggi le ore del buio e la Trasparenza della notte; in una notte di tendenza solo le ore del buio. Le
soglie
vengono da convenzioni pubbliche: la scala Beaufort per il vento medio, la regola di chiusura
dell'osservatorio iTelescope per le raffiche (oltre 25 km/h), le classi di Astronomy Tools per il
seeing, la NASA per l'aerosol, meteoblue per il jet stream; per la Luna, il buio, il grigio e il
chiaro dell'osservatorio ING (sotto il 25%, fino al 65%, oltre). La condensa usa il modello di
Beysens (2016): la rugiada si posa su un vetro esposto quando la differenza fra aria e punto di
rugiada scende sotto una soglia che cambia ogni ora, con le nuvole, il vento e la quota del sito.
Con cielo sereno e aria calma la soglia e' di circa 5 gradi; con mezzo cielo coperto la meta'; con
vento oltre 16 km/h quasi zero, perche' il vento scalda il vetro. Se il sito non ha la quota, la
soglia e' calcolata al livello del mare e la carta lo dice: scrivila nelle impostazioni del sito.
La condensa e' incerta e mai *non adatta*: la scaccia una fascia anticondensa.

Sotto il numero c'e' **il cielo della notte**, dal tramonto all'alba sullo sfondo del crepuscolo,
con le sue ore al minuto: le nuvole basse, medie e alte, ognuna dal suo zero perche' si coprono e
non si sommano, e la linea della **Trasparenza** ora per ora. Un'ora che il servizio non da' e' a
tratteggio, mai uno zero. In **Sul grafico** accendi l'umidita', in percento sulla scala di
sinistra, e **una misura alla volta** sulla scala di destra -- condensa, pioggia, vento, seeing,
jet stream, aerosol, visibilita' --, col colore del giudizio ora per ora e la sua parola dove
cambia. Con la condensa accesa una linea tratteggiata, **Soglia di rugiada**, mostra la soglia di
ogni ora: dove la linea della differenza fra aria e rugiada le scende sotto, arriva la condensa. Il seeing senza chiave c'e' ma non si accende, e dice perche'. Passando sul cielo,
toccandolo o con le frecce, un filo indica l'ora e un riquadro dice i valori, fino alle ore di posa
di quell'ora; **tutte le carte vanno a quell'ora**, ed Esc ti riporta alla notte.

Sotto ci sono **le misure della notte**, ognuna sempre allo stesso posto: nuvole, nuvole basse,
condensa, pioggia, visibilita', vento, seeing, jet stream e aerosol; clicchi una carta e la sua
misura va sul grafico. Poi le **altre misure**, senza giudizio: temperatura e punto di rugiada,
polveri e il vento a 700 hPa. La **visibilita'** dice la minima nel buio in chilometri: sotto 1 km
e' **nebbia** (la definizione dei manuali meteo per i piloti della FAA americana e dei bollettini
METAR), e la carta dice da che
ora; non tutti i modelli la danno, e allora la carta dice *Non disponibile*. Le sue barrette
arrivano a 20 km e si schiacciano in alto, cosi' la soglia della nebbia si legge anche in una notte
limpida. Ogni carta dice il **valore della notte** e cosa vuol dire (*media nel
buio*, *totale nel buio*, *la minima*), la parola con l'ora in cui comincia (*incerta dalle 22:00,
non adatta dalle 01:00*), il **picco** con le sue ore, e ha le barrette **ora per ora** dall'ultima ora
di giorno all'alba, col colore del giudizio di ogni ora nel buio. Un'ora che il
servizio non da' e' a tratteggio, mai uno zero. Tocchi una barretta (o usi le frecce) e la carta va
a quell'ora e ci resta, col valore e la parola di quell'ora; la *x* la riporta alla notte.

La carta del **vento a 700 hPa** (circa 3000 metri) lo legge accanto allo **storico del tuo sito**:
*superiore a 8 notti su 10 in questo sito*. Non e' un giudizio: un vento che altrove sarebbe normale da te
puo' essere raro, e viceversa. Lo storico l'app lo scarica da sola una volta l'anno; finche' non c'e'
la carta dice che il confronto non e' ancora disponibile.

Il **seeing** in arcosecondi viene solo da **Meteoblue**, ora per ora, se hai messo la tua
chiave: senza, la sua carta ti dice che per averlo serve, gratuita, e ti porta alle Impostazioni.
Senza il numero, se il vento in quota (il jet stream) arriva a 126 km/h la carta dice **scarso**,
come stima dal vento in quota: Meteoblue stessa scrive che un jet cosi' forte di solito vuol dire
seeing cattivo. Sotto quella soglia non ti dice niente: nessun "buono" senza una fonte. Se
Meteoblue non accetta la chiave la carta lo dice; se non risponde, resta il seeing che aveva dato
l'ultima volta e la pagina te lo dice. Se il seeing copre solo una parte della notte, la media lo
dice (*media fino alle 02:00*). Meteoblue si chiede al massimo due volte al giorno, perche' la
chiave gratuita ha un tetto di chiamate l'anno.

Quando c'e' il seeing in arcosecondi, in fondo alla pagina la carta **Campionamento** prende i tuoi
setup uno per uno, i piu' usati prima. Per ognuno dice la scala in ″/px e se con il seeing previsto
e' **ottimo**, **sottocampionato** (la scala supera meta' del seeing: le stelle stanno in troppo
pochi pixel) o **sovracampionato** (la scala e' sotto un terzo: i pixel sono piu' fini di quanto il
cielo permetta). Accanto dice se **quel seeing basta a quel setup**: ogni setup ha un **limite**, la
stella piu' fine che disegnerebbe con l'aria ferma, fatta dalla diffrazione dell'apertura e dalla
grandezza dei pixel. Quando il seeing arriva al limite il seeing e' **incerto**: per le stelle il
tempo di posa raddoppia. Quando e' 1,73 volte il limite le stelle escono larghe il doppio, ed e'
**non adatto**. Per questo lo stesso seeing di 2″ e' buono per un piccolo rifrattore e non adatto
per un Schmidt-Cassegrain da 20 cm con pixel fini. Il giudizio guarda l'ora peggiore della notte,
come la carta Seeing. Se all'ottica manca l'apertura, la carta lo dice e la scrivi in Attrezzatura.
Senza il numero del seeing la carta non c'e'.

D'estate al nord, dove il buio astronomico non arriva, le ore di posa si contano col Sole sotto i 12 gradi
e la notte lo dice: *ore di posa col Sole sotto −12°*; ancora piu' a nord,
dove manca anche quello, si contano col Sole sotto l'orizzonte, e la notte dice anche questo. Dove
il Sole non tramonta legge *Nessun buio* e, sotto, che non c'e' nessuna ora di buio, senza carte.
Se il modello non da' le nuvole di tutte le ore la notte dice solo *Non disponibile*, senza ore di
posa, e sotto perche' non si puo' valutare.

Il **modello** della previsione: il predefinito e' *Automatico*, quello che il servizio sceglie per il tuo posto,
oppure l'europeo (ECMWF), il tedesco (ICON) o l'americano (GFS), da un elenco che dice cos'e'
ogni voce. Cambiarlo non chiede niente a nessuno -- ogni previsione li porta tutti insieme -- e la
scelta resta. Se un modello quella volta non ha dato notti intere, la pagina te lo dice e puoi
guardarne un altro; se il cambio non riesce, una riga lo dice, dice quale modello resta e c'e'
*Riprova*.

Sul **telefono** la pagina ha le stesse carte in una colonna, con gli stessi dati. Da quando e'
arrivata la previsione sta in una riga corta (*Open-Meteo 2 ore fa*) che toccata si allunga. Le
misure sono carte piccole, due per riga, ognuna col valore della notte e la sua parola: toccane
una e sotto la coppia si apre il dettaglio, con le barrette da toccare per un'ora, la parola e
*Metti sul grafico*; la *x* la chiude.

La previsione **arriva da sola** appena hai un sito predefinito, e si rinnova ogni tre ore; con
la freccia circolare la chiedi subito. Se il servizio non risponde -- sei senza rete, o e' giu' -- resta
quella di prima, e una riga sotto la testa dice a che ora e' stata l'ultima richiesta senza risposta e di
che ora e' la previsione che stai leggendo, con *Aggiorna* accanto per riprovare (e solo li').
Se invece della previsione di prima non resta nessuna notte valida, la pagina lo dice con un
allarme, e *Aggiorna* e' l'unica cosa da fare. Senza un sito predefinito la pagina ti chiede di
aggiungerlo. Se del tuo sito predefinito non si riconosce il fuso orario, le sue notti non si possono
dividere: la pagina te lo dice e con *Modifica sito* ti porta a sistemarlo (in mare aperto vale il fuso
nautico). I dati vengono da Open-Meteo e Copernicus, e il seeing da Meteoblue: la pagina li cita in
fondo.

## Attrezzatura

**Con cosa hai ripreso, e quanto.** I tuoi strumenti raccolti per tipo -- telescopi, camere,
montature, e quello che ci sta intorno -- piu' i **setup** (l'ottica con la sua camera e la
focale) e i **filtri**. Di ogni strumento e di ogni filtro leggi la **scheda** e quante **ore** ti
e' servito, con una barra che lo confronta col piu' usato dello stesso tipo. I numeri li conta l'app mentre legge i tuoi file, non quando
apri la pagina, cosi' la pagina si apre subito anche con un archivio grande: uno strumento appena
trovato, a meta' di una scansione, dice *conteggio in corso* finche' la scansione non finisce.

Gli strumenti li riconosce dai tuoi file: il nome e' quello che l'header scrive, e le correzioni che
fai qui restano. Uno strumento nuovo non ti viene chiesto altrove: lo trovi qui. Uno strumento che hai
scritto tu e' segnato *inserito manualmente*.

**La ruota, il focheggiatore e la camera di guida li trova da solo**, se il tuo programma li
scrive: N.I.N.A. mette nell'header il nome della ruota portafiltri e del focheggiatore, l'ASIAIR
quello della camera di guida -- e siccome li scrive **su ogni posa**, l'app sa anche quante ore
hanno fatto. Li trovi in pagina senza aver scritto niente.

Se invece il tuo programma quei nomi non li scrive, la ruota che ti sei aggiunto a mano **non
dice zero ore**: dice che quelle ore l'app non le sa. Uno zero sarebbe una misura, e sarebbe falsa.

**Quello che i file non nominano lo scrivi tu.** Una guida, un riduttore, una montatura, o un
altro strumento che il tuo programma non nomina: *Aggiungi strumento*, in cima alla pagina, li fa esistere -- anche il primo giorno, prima di aver letto una sola cartella.
Scegli il tipo, dai un nome, e compila quello che sai: i campi che ti chiede cambiano col tipo
(la portata la chiede a una montatura, l'apertura a un telescopio). Se quel nome lo possiedi gia'
te lo dice, invece di farti un doppione: lo strumento che cerchi e' gia' nell'elenco.

**E ogni scheda si corregge da qui**, col bottone *Modifica* accanto allo strumento: la scheda si apre
dentro la sua riga. Cambiare il nome non perde niente -- l'app impara che il nome vecchio degli
header e' quello nuovo, cosi' la scansione dopo non ricrea lo strumento com'era. E cio' che scrivi
vince sui file: resta anche quando l'archivio viene riletto. Se due righe sono lo stesso strumento
scritto in due modi, nella scheda scegli *Unisci a*: la tendina offre solo quelli dello
stesso tipo. Lo stesso vale per i filtri, con *Modifica* accanto al filtro (nome, marca, modello,
le bande con la loro larghezza, la misura, lo spessore, o *Unisci a*), e un setup lo chiami come
vuoi con *Rinomina*.

La scheda ha due parti: *nome e modello* e *dati tecnici*, ognuna col conto di quanti campi hai
scritto. Accanto a ogni campo leggi da dove viene: *dai file* se l'ha scritto il tuo programma,
*inserito* se l'hai scritto tu. La marca la scegli fra quelle che hai gia' scritto, o con
*altra…* ne scrivi una nuova. Alcuni valori non li scrivi: il rapporto focale e il potere
risolutore di un telescopio, la dimensione del sensore di una camera li calcola l'app dai tuoi
dati e li aggiorna quando salvi; se manca un dato te lo dice (*servono apertura e focale*).

**Ostruzione**, **efficienza**, **elettroni per ADU** e **pozzo pieno** servono alla posa della [Ricerca](#ricerca). Se
cambi guadagno, cambia gli elettroni per ADU; il pozzo pieno e' del sensore e resta quello. Un telescopio senza specchio secondario ha ostruzione zero; a un rifrattore
non serve scriverla.

Il **bias** di una camera serve all'app per misurare quanto e' luminoso il cielo dalle foto a
colori. Il bias cambia con l'offset, quindi ne scrivi uno per ogni offset che i tuoi file usano:
*Bias (ADU), offset 50*, e cosi' via. Scritto il bias, l'app ricalcola il cielo di quelle foto.
Senza il bias il Bortle del sito non si misura dalle foto: se nessuna camera del sito lo ha, in
Impostazioni la carta del cielo del sito te lo dice.

**Uno strumento che non usi piu' lo elimini** dalla sua scheda, con *Elimina* in fondo: l'app ti
chiede conferma e ti dice da quali setup esce. Si elimina solo uno strumento senza frame, cosi'
nessuna ora si perde: se dei frame lo usano, *Elimina* e' spento e leggi quanti frame e di quali
setup; se e' lo stesso di un altro, uniscilo con *Unisci a*. Anche l'ottica o la camera di un
setup che hai scritto a mano restano, perche' il setup e' fatto di loro. Mentre l'app legge i
tuoi file, salvare ed eliminare aspettano la fine della scansione.

Se i file di una camera non dicono quanto e' grande il pixel, l'app lo **ricava dal cielo**: dalla
scala che ha misurato sulle foto risolte e dalla focale del setup. Serve che i file dicano almeno
il binning: senza, la scala misurata non dice quanti pixel erano uniti, e l'app non tira a indovinare. Lo leggi con scritto
*(calcolato)*, perche' non e' la stessa certezza -- un riduttore che il file non dice lo sposta --; se
il pixel lo scrivi tu nella scheda, vale il tuo.

Di un setup leggi anche **quanto cielo inquadra davvero**: la scala in arcosecondi per pixel e
il rettangolo in gradi, **misurati** sui frame che l'app ha risolto -- non calcolati da focale e
pixel. Cosi' un riduttore e' gia' dentro il numero, invece di essere una correzione da fare a
mente. Se di un setup l'app non ha ancora riconosciuto nessuna posa -- perche' non hai ancora
ripreso, o perche' ASTAP non ci e' ancora arrivato -- la scala non c'e', e te lo dice.

Di ogni setup leggi anche **tutte le parti che i suoi frame dicono di aver usato**: la
montatura, la ruota portafiltri, il focheggiatore, la camera di guida, il programma di ripresa, i
filtri. Accanto a ognuna, quanti frame. Se negli anni hai cambiato ruota, o sei passato da un
programma a un altro, le trovi tutte, dalla piu' usata. Una parte che i file non scrivono non
compare, a meno che tu non l'abbia scelta: allora accanto al nome leggi *tua scelta* al posto dei
frame. Oggi dalla pagina si sceglie la montatura (qui sotto); riduttore, ottica di guida e le
altre parti si potranno scegliere allo stesso modo con la pagina nuova. Un riduttore o un'ottica
di guida che nessun setup porta lo dice nella sua riga (*non associato a un setup*), come la
montatura: i file non li scrivono mai, quindi le loro ore arrivano solo da un setup.

**Cosa manca ai piani di N.I.N.A.** Se a un setup manca qualcosa che il Piano della notte legge, la
sua carta dice *Mancano {n} dati al piano*. Aperto il setup trovi l'elenco: ogni riga porta dove il
dato si scrive -- la scheda della camera o della ruota, le parti, i filtri, la carta *Piano della
notte* nelle Impostazioni. Lo stesso avviso sta sul pezzo a cui manca. Conta solo cio' che nessuno
dice: quello che arriva dai file o dal profilo di N.I.N.A. non te lo chiede. Quando non manca niente
l'avviso sparisce.

**I filtri nella ruota.** La carta *Filtri* di un setup elenca i posti della ruota: il numero, il
nome che quel posto ha in N.I.N.A. e il filtro che c'e' dentro. I nomi arrivano dal plugin la prima
volta che generi la sequenza, e quelli che l'app riconosce (*L*, *Ha*, *OIII*, il nome di un tuo
filtro) sono gia' abbinati. Gli altri dicono *da confermare*: premi *Modifica*, scegli il filtro e
salva. La risposta vale anche per le foto riprese con quel nome. Se in N.I.N.A. cambi il nome di un
posto, l'app te lo segnala e ti chiede di confermarlo, a meno che il nome nuovo dica lo stesso
filtro (da *Ha* a *H*). Il piano manda sempre a N.I.N.A. il nome che
usa lei, quindi un filtro che da te si chiama *Ha* e nella ruota *H* va bene cosi'. Senza plugin i
posti li compili tu, dopo aver scritto nella scheda della ruota quante posizioni ha. Se il setup non
ha ruota, scegli *Senza ruota* fra le parti: i filtri si scelgono da un elenco semplice.

**La montatura ha le sue ore.** Se il tuo programma di ripresa la scrive nei file, l'app la lega
da sola a ogni posa: fra i programmi che l'app conosce, oggi lo fa l'ASIAIR. Se no, apri un setup, premi *Seleziona montatura* e
scegli fra quelle che possiedi (una montatura che non trovi la scrivi con *Aggiungi strumento*):
da li' la montatura conta le ore, le notti e cosa ci hai ripreso con quel setup, e la riga del
setup dice su quale sta. Quello che scegli tu vale anche dove i file dicono altro; lasciando la
scelta vuota tornano i file. Finche' nessun setup la porta, la riga della montatura te lo dice
invece di scrivere zero, e accanto trovi *Seleziona montatura*: apre il setup piu' usato che non
ne ha ancora una, con quella montatura gia' scelta.

**Anche un filtro o un setup li puoi scrivere tu**, dallo stesso *Aggiungi strumento*, prima di
averci ripreso. Un **filtro** vuole il nome e la **banda** che lascia passare -- e' cio' che l'app
guarda per capire cosa hai ripreso -- e se vuoi marca e modello. Un **setup** vuole l'ottica e la
camera, scelte fra i tuoi strumenti, e la **focale** vera, col riduttore se lo usi. La focale dei tuoi
file l'app la **misura dal cielo** quando riconosce una foto e conosce il pixel della camera:
anche se il tuo programma scrive la focale del telescopio senza il riduttore, dopo il
riconoscimento i frame passano al setup della focale vera. Dove il cielo non c'e' (dark, flat,
foto non riconosciute) vale la focale che scrive il programma. Il giorno che i tuoi file li
portano, sono gli stessi: un filtro scritto col
nome che il tuo programma mette nei file (`L`, per esempio) prende i frame che lo dicono -- quelli
di una camera a colori restano *OSC* -- e un setup con la stessa ottica, la stessa camera e una
focale entro il 5% e' quello. Per la stessa ragione, se quel filtro ce l'hai gia' (i tuoi frame `L`
stanno gia' su *Lum*) o se hai gia' un setup uguale, te lo dice invece di fartene un secondo: il
filtro si rinomina con *Modifica*. Con l'ASIAIR i file non dicono l'ottica: i suoi frame vanno in un
setup senza ottica, finche' non dici quale era in *Da confermare* (*Attrezzatura da
completare*).

## Da confermare

Qui rispondi alle domande dell'app. Ogni domanda e' una **scheda**, sempre nello stesso ordine, e
quelle senza niente da chiedere non si vedono. Dentro ogni scheda, una riga per cosa: il nome e i
conteggi, e in alcune schede anche **l'indizio che viene dai tuoi file** da cui la domanda nasce,
cosi' puoi controllare invece di fidarti.

**Le risposte si accumulano**: rispondi a quello che sai, in qualunque scheda, e premi **Applica**
una volta sola. In fondo alla pagina una barra ti segue e ti dice **quante modifiche ci sono da
applicare** prima di premere; una riga a cui hai risposto lo dice con un segno e una parola, cosi' vedi
cosa stai per mandare anche se non distingui i colori. La pagina si rilegge e ti dice quante
modifiche ha applicato e quanti frame sono da rielaborare. Ogni risposta vale anche per i frame che
arriveranno, e **si cambia**: un gruppo a cui hai risposto resta in pagina con la sua risposta.

**Una domanda sola e' aperta alla volta**: le altre sono righe chiuse, che dicono di cosa si
parla, la risposta in breve (o fra cosa si sceglie) e il suo stato -- *senza risposta*, *da
applicare*, *salvata*, *cambiata, da applicare* (con cos'era prima). Apri una riga con *Rispondi*
o *Cambia*; quella di prima si chiude. Le scelte fra poche voci sono pillole. Una scheda con
tutte le risposte si chiude in una riga, al suo posto, e si riapre con *Riapri*; la spiegazione
di una scheda si legge solo in quella su cui stai lavorando.

Nella domanda aperta, sotto il nome, una tabellina raccoglie **i dati che aiutano a rispondere**:
a sinistra la parola (*Oggetti*, *Altri frame*, *Distanza*, *Notti*, *Durata*, *Posizione*, *Simile
a*, *Genere*), a destra il dato. In un mosaico i pannelli stanno accanto ai frame. Le notti sono raggruppate per mese, e le coordinate di un posto sono scritte come si
leggono (*46,1000 N - 12,0000 E*).

In cima leggi **quante domande aspettano**. A sinistra c'e' l'**indice** delle schede: accanto a
ognuna quante domande sono ancora senza risposta, o una spunta quando le hai risposte tutte; un
clic ti porta alla scheda. Sul telefono, e in una finestra stretta, la pagina ha un'altra forma: prima vedi l'elenco dei
**tipi di domanda** (*Filtri*, *Oggetti*...), ognuno con quante risposte ha e in che stato; toccandone
uno vedi **una domanda alla volta**, con in alto *Tutti i tipi* e *domanda 1 di 2*, e in fondo *Domanda
prima* e *Domanda dopo* (ai due capi, *Tipo prima* e *Tipo dopo*). Le risposte sono le stesse, e
*Applica* resta in fondo. Se fra le modifiche c'e'
un'**unione di strumenti**, la barra in fondo te lo dice prima di *Applica*: e' l'unica risposta
che non si annulla. Mentre l'app applica, la pagina si ferma; l'esito si chiude con *Chiudi*.
Quando non c'e' niente da chiedere la pagina dice *Niente da confermare*; se l'ultimo *Applica*
ha risposto a tutto, sopra resta il suo esito finche' non lo chiudi. Se in archivio non c'e'
ancora nessun frame la pagina lo dice e ti porta ad *Aggiungi cartelle*: le domande arrivano
quando l'app ha letto i file.

Il conto scende quando **rispondi**, non quando guardi: *Applica* scrive solo le risposte che hai
dato. Le cose su cui l'app ti sta chiedendo qualcosa -- un filtro che non riconosce, due strumenti che
sembrano lo stesso, un oggetto su cui ha un dubbio, un gruppo di frame senza risposta -- restano
contate finche' non rispondi. Il tuo equipaggiamento qui non c'e': uno strumento nuovo, trovato nei
file o scritto da te, lo vedi e lo completi nell'*Attrezzatura*.

Accanto ai gruppi di frame ci sono gli **oggetti**: quelli che l'app ha riconosciuto in
quei frame, con quanti frame ciascuno (i primi tre, e un *+ N* per gli altri), per rispondere senza dover
ricordare -- anche se il file non scrive l'oggetto, come succede con molte reflex. A parte dice i
frame *senza oggetti identificati* e quelli *non risolti*, perche' non sono la stessa cosa.

- **Progetti finiti.** La prima scheda, dopo la prima scansione e una volta sola: fra gli oggetti
  che avevi gia' ripreso, quali sono lavori finiti e quali sono ancora in corso? Una riga per oggetto
  e setup, con le ore per filtro e l'ultima notte; scegli *Finito* o *In corso*. *Finito* resta in
  Archivio, come prima. *In corso* diventa un progetto in *Progetti*, con le ore che hai gia' fatto
  e l'inquadratura presa dai tuoi frame; l'obiettivo lo scrivi tu. *Tutti finiti* mette *Finito*
  su tutte le righe che non hai detto *In corso*. L'ordine si cambia (ultima notte, nome, ore), e
  con molti oggetti la scheda ne mostra 12 e poi *Mostra altri*. Se non vuoi pensarci adesso,
  *Decido dopo*: restano tutti in Archivio, la scheda si chiude e non conta piu' fra le domande;
  *Riapri* la riporta quando vuoi. La domanda riguarda solo gli oggetti della prima scansione:
  un progetto nuovo nasce dal Planner. Un mosaico non e' nella domanda.
- **Strumenti duplicati.** Quando due camere hanno lo stesso nome a parte spazi, segni o un'aggiunta fra
  parentesi (per esempio `ATR2600M` e `ATR2600M(USB2.0)`), e lo stesso pixel e lo stesso colore,
  spesso sono la stessa camera vista da due programmi -- ma possono anche essere due camere dello
  stesso modello, e questo l'app non puo' saperlo. Te lo chiede sulla camera con meno frame: *Si',
  unisci a* la unisce a quella con piu' frame, *No, sono distinti* e la domanda non torna piu' per
  quelle due. Niente e'
  scelto prima di te, perche' un'unione non si disfa. Lo chiede anche per gli altri strumenti --
  ruote portafiltri, focheggiatori, montature, ottiche, camere di guida -- quando sono dello stesso
  genere e hanno lo stesso nome a parte spazi, segni o un numero in fondo che solo uno dei due porta
  (per esempio `ASCOM ToupTek AAF` e `ASCOM.ToupTek.AAF1`). Qui non c'e' un sensore da confrontare,
  quindi l'app si basa sul solo nome: la riga ti dice il *Genere*, e se sono due pezzi diversi
  rispondi *No*. Le altre unioni le scegli dall'*Attrezzatura*.
- **Filtri.** Qui arrivano solo i filtri che l'app non riconosce, come una `H` sola: dici cos'e',
  una volta, e vale anche per i frame che arriveranno. Scegli come rispondere fra tre modi, uno
  alla volta: *Filtro esistente* (lo scegli fra quelli che l'app conosce), *Modello da catalogo*
  (scrivi la marca o il nome, e scegli dall'elenco che compare; se non trova niente te lo dice) o
  *Nuovo filtro* (un nome con la sua banda). Cambiare modo toglie la risposta data con quello di
  prima. I filtri che
  l'app riconosce non te li chiede. A differenza delle altre domande, un filtro a cui hai risposto
  esce dalla pagina. Nell'Attrezzatura, con *Modifica* accanto al filtro, ne cambi nome, marca e
  modello, o lo unisci a un altro; la banda, per ora, no.
- **Attrezzatura da completare.** Quando i file non dicono con che camera, con che ottica o con
  che filtro hai ripreso, l'app te lo chiede in **una scheda sola** per ogni gruppo di file che
  scrivono le stesse cose: lo stesso nome di camera e di telescopio, la stessa focale (a meno del
  5%) e lo stesso sensore. Non per notte e non per cartella: la tua risposta vale per tutti quei
  frame, anche per quelli che arriveranno, in qualunque notte e da qualunque cartella. La scheda
  ti chiede solo cio' che manca.
  - *La camera.* Se un frame non la dice, prende quella degli altri frame della stessa notte, se
    dicono tutti la stessa, e non te la chiede; e se non dice l'ottica, prende quella della notte
    quando la notte ne dice una sola a una focale sola. Te la chiede quando nessun frame di quella
    notte dice la camera, o quando ne dicono piu' d'una. Scegli uno dei tuoi setup, oppure
    scrivi la camera e la focale, e l'ottica se serve: l'app ti propone l'ottica che i frame
    dicono e la focale nativa. La tua risposta vale anche se poi la notte direbbe un'altra camera.
    Se la scheda chiede anche l'ottica e il setup scelto non ne ha una, o non la scrivi, dopo
    *Applica* la scheda te la chiede da sola, sotto la camera.
  - *L'ottica.* Con l'ASIAIR il file scrive la montatura al posto dell'ottica, e altri programmi
    il telescopio non lo scrivono: scegli una delle tue ottiche o ne scrivi il nome, e se non ce
    l'hai nasce in Attrezzatura. I frame vanno nel setup che quell'ottica ha gia' con quella
    camera. Il nome della montatura non conta: due montature con la stessa camera alla stessa
    focale sono una scheda sola. Due ottiche diverse usate alla stessa focale con la stessa camera
    ti arrivano come una domanda sola.
  - *Il filtro.* Scegli cosa c'era davanti: *a colori, nessun filtro* (si scrive sulla scheda della
    camera, quindi prima serve sapere qual e' la camera: se la togli, la scelta non parte), *nessun filtro* o *filtro esistente*,
    che scegli da una tendina fra i filtri che l'app conosce. Se cambiavi filtri senza che il file
    li scrivesse non c'e' una risposta giusta: quei frame restano senza filtro. Una camera che i
    suoi file dicono a colori non te lo chiede: i suoi frame senza filtro vanno su OSC da soli.

  La scheda conta fra le cose da confermare finche' non hai risposto a tutte le parti che chiede;
  puoi rispondere una parte alla volta, e quella gia' data resta. Se rinomini o unisci la camera,
  l'ottica o il filtro che hai scritto, la risposta li segue; se rinomini o unisci una camera dei
  tuoi file, la risposta resta sul nome che i file scrivono. Se cambi casa o il suo fuso, le
  risposte sull'attrezzatura restano dove sono.

  La scheda aperta mostra a sinistra cio' che i file scrivono (camera, telescopio, sensore, ottica
  e focale, gli oggetti ripresi) e a destra una parte per ogni cosa che manca, ognuna col suo
  stato: *senza risposta*, *da applicare*, *salvata*. Chiusa, la riga dice in breve cosa hai gia'
  dato e cosa resta da indicare.
- **Frame senza tipo.** Alcuni programmi non scrivono nel file se e' un Light o un file
  di calibrazione. Se il nome del file e' quello che scrive ASIAIR (*Light_M101_600.0s_Bin1_...*,
  *Dark_300.0s_Bin1_...*), il tipo lo dice il nome. Altrimenti lo capisce l'app guardando il cielo: se riesce a riconoscere dove punta e' un
  Light, se non trova stelle e' una calibrazione (bias, flat e dark con pochi pixel caldi non ne hanno; e
  nemmeno un Light tutto coperto dalle nuvole, che cosi' non conta nelle ore). Un dark con molti
  pixel caldi puo' sembrarle un cielo: quello te lo chiede. Te lo chiede in tutti gli altri
  casi: quando vede delle stelle ma non riconosce il cielo, quando non ci riesce in tempo, o quando
  il file non si lascia leggere. Per quelle cartelle lo dici tu, una volta: *Light* li manda
  avanti come gli altri, *Calibrazione* li lascia da parte
  -- e da li' in poi l'app salta anche i file senza tipo che arriveranno in quella cartella e che
  l'archivio non ha ancora, contandoli fra i saltati della scansione. La tua risposta vale per
  tutti i file senza tipo della cartella, anche per quelli che l'app aveva gia' capito. Finche' non rispondi quei frame non contano nelle
  ore e non te li chiede fra i Frame senza nome ne' per il filtro: prima si sa **che
  file sono**, poi cosa inquadrano. La risposta e' della cartella, e vale anche per i file che ci
  sposti: in una cartella a cui non hai ancora risposto torna ad aspettare un file che il cielo non
  ha riconosciuto, in una cartella che hai detto di calibrazione qualunque file senza tipo, anche
  uno che il cielo aveva riconosciuto. In tutti e due i casi le sue ore escono dall'archivio, e
  tornano quando di quella cartella dici *Light*, o quando lo rimetti in una
  cartella che lo lascia andare. Se invece ce lo copi, e
  l'originale resta dov'era in una cartella che l'app legge, conta la cartella dell'originale e le
  ore restano. Una cartella
  che togli tiene invece le sue ore; per un file che sparisce te lo chiede l'app, in *Frame senza file*. L'elenco delle
  cartelle e i loro numeri si aggiornano quando l'app finisce di leggerle o di guardare il cielo:
  mentre lavora possono essere indietro di un passo, e se la fermi a meta' lettura restano indietro
  finche' non riparte. La tua risposta invece si vede subito.
- **Frame senza sito.** Dei frame ripresi a coordinate che non cadono in nessuno dei tuoi siti dici
  **da quale sito** vengono: te li propone dal piu' vicino, ma non ne sceglie uno. Accanto vedi le
  **notti** di quei frame, per ricordarti dov'eri: il fuso e' quello delle coordinate -- quando
  avrai risposto sara' quello del sito che scegli, e per una posa vicino a mezzogiorno le due date
  possono non coincidere.
- **Frame senza file.** I file di un oggetto non ci sono piu' in nessuna delle tue cartelle: l'app
  chiede se togliere anche le loro ore, una volta per oggetto. *Si'* le toglie da tutte le pagine;
  *No* le lascia dove sono. In tutti e due i casi non te lo chiede piu' per quei frame, e la risposta
  si cambia. Se un file torna, le sue ore tornano alla scansione dopo. Un file spostato in un'altra delle
  tue cartelle non e' sparito, e non te lo chiede. Se una cartella non si raggiunge -- un disco
  staccato, il NAS spento -- l'app aspetta di poterla leggere prima di chiedere: il file
  potrebbe essere li'. Aspetta anche quando in una cartella c'e' un file con lo stesso nome che non
  ha potuto leggere, perche' sta solo online o lo tiene aperto un altro programma; e se i file solo
  online di una cartella sono piu' di cento, aspetta che tu li renda disponibili sul disco. Se un disco non lo colleghi piu', toglilo dalle cartelle: le sue ore restano.
- **Mosaici proposti.** Dei pannelli affiancati che l'app ti propone come mosaico dici *Mosaico* o
  *Non e' un mosaico*: un no resta, e non te lo ripropone. Con *Mosaico* dici anche l'**oggetto del
  mosaico**: il campo
  arriva gia' compilato con l'oggetto del catalogo che sta al centro del mosaico, e se non e'
  quello scrivi il nome giusto. I pannelli che riprenderai dopo entrano nel mosaico da soli, e
  rinominare la camera o dire con che camera hai ripreso non cambia niente: la risposta resta.
  Un gruppo di frame conta come pannello solo se ha almeno un quarto del tempo del pannello piu'
  lungo (i frame, se i file non dicono la durata): i pochi frame spostati di un giro al meridiano
  non ti fanno proporre un mosaico, e restano col loro oggetto. Un frame di cui non si sa quanto e'
  grande il campo non entra nei mosaici. La domanda dice anche con quale **setup** hai ripreso il
  mosaico, col suo nome o con ottica e camera, e lo scrive anche nella riga chiusa, prima dei
  numeri: lo stesso cielo ripreso con due setup sono due mosaici, e cosi' li distingui. Se togli
  un pannello che univa due parti, il mosaico diventa due: la tua risposta resta alla parte con
  piu' ore, e l'altra torna una domanda.
- **Che oggetto e'.** L'oggetto te lo chiede in **una scheda per gruppo di frame**, sempre uguale:
  i frame che l'app ha messo su un oggetto di cui non e' sicura, oppure un gruppo di frame che non
  dicono cosa hai ripreso e di cui il cielo non dice niente. Non ti chiede un oggetto che il cielo
  riconosce, ne' una sigla del catalogo scritta nel file (`M 31`) anche se il cielo non c'e': quelli
  li conta fra gli oggetti gia' riconosciuti, che correggi dal fondo della sezione. Ti chiede un nome
  che il catalogo non conosce, e quello su cui nome e cielo non vanno d'accordo, o il cielo esita
  fra piu' oggetti vicini. Quando un oggetto sta dentro un altro (una galassia nana dentro la sua
  ospite, un ammasso dentro la sua nebulosa) l'app sceglie da sola il soggetto che spicca; se i due
  si equivalgono quasi, te lo chiede una volta, e la risposta vale per l'oggetto. Se nel campo
  che il cielo riconosce c'era **la Luna o un pianeta** all'ora del frame, l'oggetto e' quello
  (*Luna*, *Giove*, nella lingua dell'app; la scheda dice *metodo: plate solving ed effemeridi*):
  conta il centro del corpo dentro l'inquadratura. Vince solo una sigla scritta nel file che il
  cielo conferma, come *M 45* con la Luna davanti. Te lo chiede quando nel campo c'e' anche un
  oggetto del catalogo, o quando la Luna e' calcolata dalla tua casa perche' il file non dice da
  dove riprendevi. I frame con scritto *Moon* o *Luna* finiscono sullo stesso oggetto. A ogni scheda rispondi allo stesso modo: scegli una
  voce fra quelle che il cielo ha trovato -- quando ne ha trovate --, scrivi il nome, oppure spunta
  *non e' un oggetto*, per un frame di prova o una messa a fuoco. *Non e' un oggetto* vale anche
  per un oggetto che l'app ha riconosciuto: quei frame escono dalle ore, e la scheda resta, con
  quello che il cielo aveva trovato, per cambiare idea. Vale per i frame che c'erano quando hai
  risposto: se ne riprendi altri dello stesso oggetto, l'app li riconosce come prima. L'app non ti
  avvisa piu' di un oggetto nuovo che sa riconoscere da sola: lo trovi nell'Archivio.

  Nella scheda ogni voce trovata nel campo dice se sta *nell'inquadratura*, *fuori
  dall'inquadratura* o se la *posizione non e' nota*; *Altro nome* apre il campo dove lo scrivi.
  In fondo alla sezione leggi quanti oggetti l'app riconosce da sola (*218 oggetti
  riconosciuti*). Con *Apri* li vedi venti alla volta, e ti sposti con *Precedenti* e
  *Successivi*; *Chiudi* li toglie di nuovo. Non sono domande, quindi non hanno uno stato: accanto
  a ognuno c'e' *Correggi*, che apre la stessa scheda con il nome di adesso gia' scelto. Un oggetto
  che non e' in un catalogo (una cometa, un nome che hai scritto tu) si apre su *Altro nome*, col
  suo nome gia' nel campo. Da li'
  scrivi un altro nome o spunti *non e' un oggetto*; la correzione parte con *Applica*, insieme
  alle altre risposte. La sezione c'e' anche quando non ha domande, proprio per questo.

  *I frame senza nome.* I frame che non dicono cosa hai ripreso, e di cui il cielo non dice niente
  -- non ci ha trovato oggetti, o non e' riuscito a guardarli -- si chiedono per gruppo: la notte,
  la camera, il telescopio e **dove puntava la montatura**, non la cartella. I frame che puntano a
  meno di un campo inquadrato dal primo del gruppo sono lo stesso oggetto, cosi' il dithering non
  conta; per saperlo servono il puntamento, la focale e i pixel del file. Due oggetti ripresi nella
  stessa notte sono quindi due domande, tranne quando stanno a meno di un campo l'uno dall'altro
  (M 81 e M 82 con un campo largo) o quando il file non dice dove puntavi: li' restano una domanda
  sola, e rispondendo metti tutti quei frame sullo stesso oggetto. Per accorgertene, la domanda
  dice l'ora del primo e dell'ultimo frame (*dalle 21:10 alle 03:40*), nell'ora del posto; contano
  solo i frame che dicono quando sono stati ripresi, e un gruppo dove nessuno lo dice non mostra
  ore. Ogni notte
  e' una domanda a parte. Se i file del gruppo hanno nel nome l'oggetto, come quelli di ASIAIR
  (*Light_M101_...*; in un mosaico il pannello, *M16_1-1*, non conta), e tutti dicono lo stesso, la domanda te lo propone fra le risposte con la
  nota *dal nome del file*: il cielo non l'ha confermato, ma e' quello che avevi scritto quando hai
  ripreso. Quando invece il cielo riconosce il campo, il nome del file conta solo se il cielo lo
  vede: altrimenti vince il cielo. Scrivi l'oggetto oppure spunta *non e' un oggetto*, per un frame di prova o una
  messa a fuoco: la risposta vale anche per i frame che arriveranno nello stesso gruppo. La
  risposta resta scritta sui frame: se cambi casa o il suo fuso e un frame passa a un'altra notte,
  la porta con se'; se in un gruppo finiscono frame con due risposte diverse, la domanda torna
  aperta. Dove invece il cielo ha trovato qualcosa decide lui -- anche *non e' un oggetto* detto
  per il gruppo non tocca un frame che il cielo ha riconosciuto, nemmeno se lo riconosce dopo la
  tua risposta --, e un frame che il nome lo
  scrive tiene il suo.

  *Gli oggetti trovati.* In cima ci sono quelli su cui l'app ha un dubbio, ognuno con cio' che il
  cielo ha trovato nel campo di quel frame da cliccare, quando ha trovato qualcosa; se nessuno e'
  quello giusto, o se non c'e' niente da cliccare, il nome lo scrivi tu. Un dubbio resta aperto
  finche' non rispondi. Gli oggetti che l'app riconosce da sola stanno gia' chiusi, e li apri a
  pagine quando ti serve correggerne uno. Su ogni scheda trovi quanti frame sono e quante ore, e a parte
  i frame il cui header non dice il tempo.

Quando scrivi a mano un oggetto una **sigla** che il
catalogo conosce, come *M 81* o *m81*, diventa quella voce del catalogo; un altro nome resta com'e'.

## Selezione dei frame

Prima dello stacking si tolgono i frame che non servono. La pagina sta nel menu **Altro**.

- **Si parte dalle notti**: nel calendario tocchi le notti con frame, anche piu' d'una. A destra
  vedi, per oggetto e setup, quanti frame di ogni filtro sono tenuti e quante ore restano. Dalla
  finestra di una notte ci arrivi col tondo ↗ accanto a *Frame per frame*.
- **Le partenze stanno in Impostazioni**, *Selezione dei frame*: per ogni setup e filtro scegli
  quali soglie sono accese e da dove partono, e una formula per il setup. Valgono subito per ogni
  gruppo che non hai cambiato nella pagina; **Rimetti i valori di partenza** torna a quelle
  dell'app. Accanto a ogni riga c'e' la fonte del numero. L'altezza parte dall'altezza
  minima che hai scelto per il Planner (di fabbrica 30°): cambiala li' e cambia anche qui.
- **Le soglie segnano, tu decidi.** Il grafico *Frame per frame* mostra un filtro alla volta, con
  la misura che scegli e la soglia tratteggiata. Una soglia «rispetto al gruppo» parte dalla
  mediana del gruppo (oggetto, setup, filtro, posa, guadagno, offset e binning) e tace finche' il
  gruppo non ha almeno 10 frame misurati. Cambi una soglia o scrivi una formula: finche' non premi
  **Applica** i frame non cambiano, e accanto vedi quanti ne scarterebbe.
- **Scarta** e **Tieni** (anche coi tasti S e T) valgono su un frame per sempre, anche dopo una
  nuova scansione; **Annulla** riprende gli ultimi gesti.
- **Sposta in «scartate»** mette i file nella cartella «scartate» della stessa radice, con lo
  stesso percorso: lo stacking non li vede piu', e le ore dell'app non li contano. **Riporta
  indietro** li rimette dove erano. **Elimina dal disco** cancella solo i frame in «scartate»: nel
  cestino del computer dove c'e', per sempre dove non c'e' (un NAS, una chiavetta) -- e l'app te lo
  dice prima.
- Sul telefono la pagina si guarda e basta: scartare, tenere e spostare si fa dal computer.
- Nel riquadro vedi l'**immagine del frame**: intera, col centro ingrandito o con gli angoli e i
  bordi in nove riquadri al 100 %, per giudicare stelle allungate e campo storto. Con **Stretch
  uguale per tutti** i frame hanno la stessa resa, come un blink: un cielo piu' chiaro (Luna,
  nuvole, alba) si vede piu' chiaro. **Per frame** ognuno ha la sua, per guardare le stelle.
  **Riproduci** li scorre uno dopo l'altro; **Schermo intero** li mostra grandi, con le frecce per
  scorrere, S per scartare, T per tenere ed Esc per tornare. Sul telefono scorri col dito.
- Un frame appena misurato ha subito la sua immagine; quella con lo stretch uguale per tutti
  arriva a fine giro. Un frame compresso (.fz), a colori diversi da rosso, verde e blu, illeggibile
  o non piu' sul disco non ha immagine, e la pagina dice perche': si scarta e si tiene lo stesso.

## Cosa non fa ancora

- **AstroLog gira su Windows, sui Mac con chip Apple e su Linux (anche NAS); i Mac con processore
  Intel non sono supportati.**
- **Sul NAS la scansione puo' partire da sola a intervalli**, se chi avvia l'app imposta
  `ASTROLOG_SCAN_EVERY_MIN`. Per il resto partono da soli solo i giri del meteo -- la previsione,
  lo storico delle notti (anche quelle in cui non sei uscito) e il solito del sito -- e, se li accendi tu, quello delle orbite
  di comete e asteroidi: la scansione si chiede col pulsante.
- **Le orbite di comete e asteroidi non hanno ancora il loro interruttore a schermo.** Accese,
  l'app scarica dal **Minor Planet Center** tutte le comete e gli asteroidi piu' luminosi (circa
  95 MB da scaricare, pochi MB tenuti), poi lo rifa' da sola ogni mese; spente, non scarica
  niente. Con le orbite, una cometa o un asteroide **al centro** di una foto risolta diventa il
  suo oggetto, col nome completo del Minor Planet Center (*12P/Pons-Brooks*, *(4) Vesta*), e
  il metodo e' *plate solving ed effemeridi*; un asteroide che passa vicino a una galassia non
  le ruba il nome, e se la galassia e' anche lei nel campo l'app te lo chiede in *Da
  confermare*. Una cometa scritta nel nome del file (*12P*) va allo stesso oggetto. Anche senza
  orbite la stessa cometa scritta in due modi (*C-2025 A6* da ASIAIR, *C/2025 A6 (Lemmon)* da
  N.I.N.A.) e' un oggetto solo, col primo nome trovato nei file. Il pulsante
  in *Impostazioni* arriva col suo disegno; per ora si accendono solo dall'API
  (`orbits_auto`). Gli asteroidi che passano vicino alla Terra non ci sono ancora.
- **Un nome che l'app non conosce si puo' cercare online, una scheda alla volta.** In *Da
  confermare*, sulla scheda di un oggetto scritto nei file ma assente dal catalogo dell'app e
  senza plate solving, *Cerca online* chiede a **Sesame** del CDS di Strasburgo: esce solo il
  nome, e solo quando premi. Se Sesame lo porta a un oggetto che l'app ha gia' (*PGC 2557* e'
  *M 31*), te lo propone fra le scelte; altrimenti ti mostra tipo e coordinate, e *Usa queste
  coordinate* lo aggiunge all'app con la sua fonte: da li' i frame con quel nome lo trovano da
  soli, e quelli risolti solo se l'oggetto cade nel loro campo. La costellazione e le dimensioni
  non ci sono: Sesame non le da'.
- **ASTAP va installato a parte**, col suo catalogo: l'app ti dice se li trova e ti lascia
  indicare dove sta il programma -- al primo avvio e in Impostazioni -- ma non scarica ne' installa
  niente per te. In futuro viaggera' dentro l'app.
- Nelle **Notti** mancano ancora le misure dei
  tuoi frame, e **una notte non si apre**: il suo dettaglio, come quello di un
  oggetto, arrivera' tutto insieme; le Notti non si filtrano e non si riordinano. Nell'Archivio
  i pannelli di un mosaico si aprono dalla sua carta, non dall'elenco.
- **Il tuo nome si dichiara solo al primo avvio**: le cartelle, il sito e ASTAP ora si
  rivedono dalle Impostazioni, il nome no.
- **Le cartelle si sfogliano da un elenco solo sul NAS**, dove l'app ha una radice dei dati; sul
  computer il percorso si scrive.
- **Un campo della scheda non si svuota**: si corregge scrivendo un altro valore, ma un valore
  scritto non si toglie dalla pagina.
- **Il Meteo ha ancora la veste di prima**: col tema chiaro o con Automatico di giorno resta in
  un riquadro scuro, finche' non arriva il suo disegno. Il modo non si cambia ancora dalla barra
  in alto: si cambia da *Impostazioni*, *Generale*.
- **Nella Dashboard** il grafico non ha ancora la vista dei progetti, con le loro curve.
- **Nel Planner, sul telefono**, manca la cupola col cielo di stanotte, e
  l'inquadratura mostra lo schema alla scala vera, senza la foto del cielo e senza spostare il
  centro. Il *Sistema solare*, nel Planner e in Progetti, e gli *Eventi* ci sono solo sul computer; il cielo del catalogo si calcola solo per il
  sito di casa.
- **Gli avvisi dicono com'e' andata anche senza il colore**: ogni messaggio dell'app porta un
  tondo con la sua forma -- con una spunta se e' andata bene, un punto esclamativo se c'e' un
  problema, tratteggiato se aspetta -- perche' chi non distingue il verde dal rosso deve capire lo
  stesso. E nel primo avvio tre risposte che prima
  comparivano in silenzio -- la cartella che non si raggiunge, quanti file ha trovato, se
  ASTAP c'e' -- ora vengono **lette ad alta voce** da un lettore di schermo.

## Dove stanno i tuoi dati

Tutto in un file solo, fuori dalla cartella del programma:

- **Windows**: `%LOCALAPPDATA%\AstroLog`
- **Mac**: `~/Library/Application Support/AstroLog`
- **Docker / NAS**: `/data`

Li' dentro ci sono il database, la cache e i log. I tuoi FITS restano dove sono.

Accanto al database c'e' anche **`risposte.json`, il backup di tutto quello che hai detto
all'app**: le preferenze, i siti, le cartelle, gli strumenti e i filtri che hai scritto tu, i nomi che
le hai insegnato e ogni risposta di *Da confermare*. Si riscrive da solo dopo ogni tua risposta,
e dopo una scansione che legge una cartella per la prima volta, perche' porti con se' i file che
servono a riconoscerla.
Le foto non ci sono, e nemmeno cio' che l'app ricava leggendole: frame, setup, notti si rifanno
rileggendo le cartelle.

- **Se il database si perde** (reinstallazione, database ricreato, passaggio al NAS con la stessa
  cartella dati), all'avvio l'app ti dice *"Backup trovato"*, ti mostra quando e' stato
  scritto e cosa contiene (conferme, siti, cartelle, strumenti e filtri) e ti chiede se
  ripristinare i dati (*Ripristina*); poi rilegge le cartelle e ritrovi tutto come prima. Se preferisci
  *Inizia da zero*, il file si riscrive alla tua prima risposta.
- **Per portarle su un altro computer**: *Impostazioni > Backup > Esporta*, e
  sull'altro computer *Importa*. Il file esportato **non contiene le chiavi dei
  servizi** (Meteoblue, servizio del cielo), che riscrivi a mano, ne' i computer con N.I.N.A., che
  aggiungi di nuovo, ne' dove sta ASTAP: sull'altro computer l'app lo
  cerca da sola. L'importazione aggiunge e aggiorna, non cancella niente. Se sull'altro computer le foto stanno in un altro posto, aggiungi la cartella nel posto
  nuovo: l'app la riconosce dai file e le risposte la seguono. Se nel file c'e' una cartella che
  sull'altro computer esiste ma non si puo' usare (per esempio una cartella di sistema, o sul NAS
  una cartella fuori da quella dei dati), l'app
  la nomina e non importa niente.

# Per Claude Code · cosa è cambiato nelle pagine portate sul design system

Una sezione per pagina: **testi** (tolti, riscritti, nuovi), **classi** (vecchia → nuova; «tolta» = senza sostituta, il pezzo standard fa da sé), **elementi** (tolti, aggiunti, spostati). Le tabelle «prima → ora» con i nomi dei dati in renderVals restano in `per-claude-code-porting.md`, sezione per versione.
I testi sono quelli scritti nella tavola (markup e stringhe del codice). Le classi sono quelle del markup; quelle tolte anche dal foglio sono elencate nel porting.

---

## v137 · Spazi, angoli, impaginazione

- Token `--s-1…9`, `--r-1…7`, `--r-cornice` in `:root`; le misure del foglio, dei valori `L.*` nel codice e di Carta (prop `padding`, `gap`: passano per la scala) li usano.
- Classi nuove di impaginazione (vedi DECISIONI v137). 294 classi sostituite: elenco vecchio → nuovo in `docs/struttura-mappa.json`.

## v136 · Riquadro interno, separatore, titolo e testate

- Classi nuove: `al-interno`, `al-separato`, `al-titolo-pagina`, `al-testata-pagina`, `al-testata`, `al-testata__testi`, `al-testata__fine`.
- `al-interno` aggiunta a 96 classi di pagine e componenti (tolti fondo carta-2 e angoli dalla loro regola); `al-separato` a 99 (tolta la linea sopra). Elenco in `docs/pezzi-mappa.json`.
- `h1` di tutte le pagine → `al-titolo-pagina` (tolte `al-attr__testo-1`, `al-misure__testo-1`, `al-sel__testo-2`, `al-stat__testo-1`; tolto lo stile `font-size:{{ L.h1 }}` in Primo avvio e Attrezzatura).
- Torre: `al-torre__riga-8` → `al-testata-pagina`; `al-torre__riga-9`, `__colonna-10`, `__colonna-11` → `al-testata`, `__testi`, `__fine`.
- Misure dei frame: tolto «Dati simulati.» dal sottotitolo («Com'è venuta ogni ripresa, misura per misura.»).

## v135 · Scala dei testi

- Token `--t-*` (11 dimensioni) in `:root`; ogni `font-size` del foglio e i `fontSize` dei grafici disegnati nel codice li usano (tranne i testi dentro gli SVG che scalano col disegno: Planner).
- Classi nuove `al-testo`, `al-testo--{micro|nota|piccolo|testo|medio|grande|titolo|titolo-grande|numero|numero-grande|numero-enorme}`, `--forte`, `--leggero`, `--normale`, `--tenue`, `--pieno`, `--compatto`, `--una-riga`, `--di-fila`.
- Nel markup: le classi solo di testo sono sostituite da queste (es. `al-c-telaio__notte-sotto` → `al-testo al-testo--nota al-testo--tenue`); alle classi miste si aggiungono queste e dalla loro regola spariscono dimensione, peso, colore, interlinea e spaziatura. L'elenco completo vecchio → nuovo è in `docs/scala-testi-mappa.json`.
- Nell'app: un testo nuovo si scrive solo con queste classi.

## v134 · Torre di controllo: piano in riga e controllo del riuso

### Piano
- Avanzamento ha la forma nuova `forma="riga"` (design system): una riga per filtro con nome, barra, frame fatti/previsti e posa, senza le ore per filtro (le ore sono nell'anello). Nella Torre l'anello sta a sinistra e i filtri a destra, anche sul telefono. Il piano è quello dell'oggetto in corso (Est: NGC 7000 Hα 23/36, OIII 0/24; Ovest: AR Lac V 37/125; Sud: M 33 L, R, G, B).

### Riuso: cosa c'era già e ora si usa
| Nella Torre (prima) | Ora |
|---|---|
| banda «nessuna postazione risponde» (`al-torre__colonna-1`, `testo-8/9`) | Avviso `tipo="blocco"` |
| vuoto «Nessuna postazione collegata» (`colonna-2`, `testo-11/12`) | Avviso `tipo="vuoto"` con azione |
| salti alle postazioni (`riga-1/2`, `tondo-1`, `testo-10`, `pallino`) | PillolaScelta `forma="pillole"` con `href`, pallino e conto |
| filtro del diario (`riga-6/7`) | PillolaScelta `forma="segmentato"` `ruolo="radio"` |
| legenda del grafico (`riga-17/18`, `blocco-6`) | `al-legenda`, `al-legenda__voce`, `al-legenda__pallino` |
| × del grafico (`testo-2`) | `al-bottone--tenue al-bottone--icona al-bottone--piccolo` |
| immagine grande (`colonna-8`, `riga-24`, `testo-5`) | Finestra `larghezza="larga"` (titolo, sottotitolo, ×, Esc) |

Classi solo della Torre: da 89 (v132) a 37. Restano la struttura della pagina (sezioni, testata della postazione, anteprima dell'ultima posa, riquadro del grafico) e il titolo della pagina.

### Manca nel design system (vale per tutte le pagine)
- **Titolo di pagina**: ogni pagina ha il suo `h1` con classe propria (`al-torre__testo-6`, `al-stat__testo-1`, `al-sel__testo-2`, `al-attr__testo-1`, …). Serve un pezzo standard titolo + riga sotto.
- **Testata di carta**: nome, riga sotto, stato a destra (postazioni della Torre, setup di Attrezzatura, progetti). Da valutare quando si ripassano le altre pagine.

## v133 · Torre di controllo coi componenti; TesseraMisura ed Eventi

### Componenti nuovi
- **TesseraMisura** (`componenti/TesseraMisura`): nome (icona del grafico, punto), valore con esito (ok, inc, no, ten), riga sotto, Pillola, etichetta, mini-curva; `scelta` prima/seconda, `misura` media/piccola, `onPremi` (con `grafico` diventa un bottone che apre il grafico, `aria-expanded`). Classi `al-tessera*`. Prima: `al-c-misure-frame__colonna-3(--prima/--seconda)`, `__riga-7`, `__tondo-3`, `__testo-5`, `__testo-6`, `__riga-8`, `__blocco-3`, `__grafico-1`, `__spark(--prima)` dentro MisureFrame.
- **Eventi** (`componenti/Eventi`): titolo, righe con ora, asse col segno, nome (forte), riga sotto; segno `esito` (✓ ! ✕ ? o dato), `punto` (colore dai dati o esito), `anello`; `scorre` per l'elenco lungo di Meteo; senza ore la colonna dell'ora sparisce. Classi `al-eventi*`. Prima: `al-meteo__blocco-8/9`, `__strato-1/2`, `__griglia-2`, `__blocco-10`, `__riga-13`, `__tondo-1` in Meteo.

### Torre di controllo
| Prima (v132) | Ora |
|---|---|
| stato `al-torre__riga-3[data-st]` col pallino che pulsa | Pillola (buona ●, incerta ‖, contorno ○, neutra ■) |
| avvisi `al-torre__riga-10` | Avviso `tipo="riga"` |
| blocco, barra della posa, tacche, barra del progetto | Avanzamento piccola «Piano di stanotte»: anello sulle ore del piano, una riga per filtro con frame fatti su previsti e «oggetto · posa», nota con la posa in corso; il progetto come `al-bottone--testo` ↗ |
| misure `dl` con bottoni a mano | TesseraMisura piccola in `al-torre__misure` |
| «Dopo», ultimo errore e avviso, attrezzatura, diario | Eventi |
| 89 classi `al-torre__…` | 56 (struttura della pagina, anteprima, grafico, finestra grande) |

Nel codice: `PIANI` è il piano di stanotte di ogni postazione (oggetto, filtro, frame fatti, previsti, posa): nell'app arriva dal piano di AstroLog e dagli stati del plugin.

## v132 · Torre di controllo sul design system

### Testi
- Al dato: vuoto «Serve una chiave per postazione, da Impostazioni › N.I.N.A.», diario «dagli eventi delle postazioni», fuori linea «Sotto, l'ultimo stato arrivato.», tutte ferme «Ferme tutte alle 23:38: probabile la rete. Le sequenze in N.I.N.A. continuano.», giorno «Buio alle 17:52. Sotto, l'ultima notte di ogni postazione.», «Motivo non riconosciuto (dew_limit).», «La posa in corso non conta.».
- Note dei grafici ridotte a una riga: «RMS · RA blu, Dec rosso, pause in grigio», «tratteggio = autofocus», «stelle per posa», «passi del focheggiatore · HFR · R² sotto 0,9 = da rifare», «prima delle nuvole 1300 ADU», «scala logaritmica», «culmina a …° alle … · flip».

### Classi
| Prima | Ora |
|---|---|
| 380 dichiarazioni in `style` fissi (la pagina non aveva classi) | 89 classi `al-torre__…` (riga, colonna, griglia, testo, tondo, blocco) nel foglio; in linea restano solo i valori dai dati e da `L` |
| stato della postazione `st.bg/fg` | `al-torre__riga-3[data-st]` (corso, pausa, fuori, chiusa) |
| avvisi `a.bg/fg` | `al-torre__riga-10[data-esito]` (inc, no) |
| colori dei valori, del diario e delle voci di attrezzatura (`x.c`, `r.c`, `z.c`, `g.c` da `V`) | `al-torre__esito[data-esito]` (testo) e `al-torre__pallino[data-esito]` (punto): ok, inc, no, ten, evento |
| misura aperta `x.bg/sh` | `al-torre__colonna-4[aria-expanded]` |
| ultimo errore/avviso vuoto `errC/avvC` | `al-torre__blocco-14[data-vuoto]` |
| tacche della serie `k.bg/bd` (con `#4fd6b0` scritto) | `al-torre__blocco-10[data-st]` (fatta, persa, ora, dopo) |
| filtri del diario `f.bg/fg/fw` | `al-torre__riga-7[aria-checked]` |
| peso delle righe del diario `r.fw` | `al-torre__forte[data-forte]` |
| colori fissi sull'immagine (`#f4f4f6`, `rgba(0,0,0,.6)`) | `--su-immagine`, `--immagine-velo` |
| `al-torre__vivo` senza regola | regola aggiunta |

Restano in linea i colori dei dati: anteprima del frame, tinta del filtro, colore del tipo di oggetto, linee dei grafici.

## v131 · Sistema e pezzi mancanti del design system

### Sistema
- È la pagina di riferimento del design system: le descrizioni dei componenti restano (sono la specifica). Tolti i «dati simulati» e il richiamo a «Come si usa» (l'aiuto del Planner non c'è più).
- Bottoni: gli esempi `al-sis__pillola-5/6/7` e `al-sis__tondo-4` (fatti a mano) → `al-bottone--pieno/--contorno/--tenue --medio` e `al-bottone--tondo`; aggiunto l'esempio di `al-vista`. Nota: «--medio 40 (44 sul telefono) · --piccolo · --tondo · al-vista».
- Pillola: nuova riga «stati» con `scelta`, `contorno`, `contorno accento`, `avviso`, `spenta`. Contrasto «passa / sotto» con Pillola (era `al-sis__pillola-3`).
- Stili fissi → `al-sis__pallino-accento`, `__pallino-tenue`, `__barra-esempio`, `__aperture`, `__nina`, `__nota`, `__nina-pezzo`, `__nina-carta` (`--linea`, `--blocco`, `--colonna`), `__stretto`.

### Design system (mancavano, ora ci sono)
- `al-pillola--avviso` non aveva regola: la pillola «modifiche da applicare» di Selezione dei frame usciva senza fondo. Ora fondo `--avviso`, testo `--avviso-testo`.
- `al-segno--buona`, `--non-adatta`, `--neutra`, `--spenta` (Pillola `forma="segno"`) non avevano regola.
- `controllo.py` ora controlla anche le classi costruite col codice da Pillola (`al-pillola--…`, `al-segno--…`).

## v130 · Primo avvio sul design system

### Testi
- Perché dei passi al dato: sito «Per le notti e l'altezza degli oggetti.», tema tolto, cartelle «Anche le sottocartelle. Più di una.» (NAS «App in un container: scegli dall'elenco.»), seeing «Seeing ora per ora, sette notti. Facoltativa.», ASTAP «ASTAP non installato (plate solving).» / «Manca il catalogo stellare.» / «Serve un catalogo stellare, a parte.».
- Accorciati: «Ripristinare i dati salvati?», coordinate «es. 45,55 N», «Senza ASTAP gli oggetti non si identificano.», «Percorso di astap_cli.», «Catalogo D50 (D80 per campi stretti).», «Deve finire con astap_cli.», «Catalogo stellare mancante.», «Percorso nel container.», «Corrisponde a nas/astro/2026.», «Percorso non raggiungibile.», «Inserisci le coordinate.», «… è dentro una cartella già letta.», Meteoblue («Chiave non riconosciuta.», «Risposta non valida da Meteoblue.»), «Scansione non partita: da Scansiona, nel menu ⚙.», «Nessuna classe».

### Classi
| Prima | Ora |
|---|---|
| segni dei passi e del riepilogo `sg.bg/fg/bd/bs` | `al-avvio__segno[data-segno]` (ok, ora, dopo, saltato, avviso) |
| passo corrente `rowBg`, nome `fw/nc` | `al-avvio__riga-1[aria-current="step"]`, `al-avvio__nome[data-stato]` |
| `al-avvio__pillola-1` (esito ASTAP) | componenti/Pillola (buona · incerta) |
| Bortle `b.bg/fg`, etichetta `bL.fw` | `al-avvio__centro-5[aria-checked]`, `al-avvio__bortle[data-scelto]` |
| valore del riepilogo `r.c` | `al-avvio__testo-22[data-vuoto]` |
| errori dei campi `t.errFg` (non definito) | `al-avvio__riga-7` col colore nel foglio |
| riquadro «cartelle già in elenco» con `style` | `al-avvio__sovra*`; segno con Pillola `forma="segno"`; bottoni `--medio` |
| contenitore della pagina con `style` | `al-avvio__contenitore` (larghezza e margini dai dati in linea) |
| chiavi morte dei bottoni `B()` (`bg/fg/ring/fw/op/cur`) | tolte: i bottoni usano già `cls` |

## v129 · Selezione dei frame sul design system

### Testi
- Tolte le due descrizioni sotto il titolo (desktop e telefono) e «frame simulato» sull'immagine; «Frame simulato …» → «Frame …» nell'etichetta.
- Accorciati: «un filtro alla volta», «Anteprima non ancora disponibile.», «← → · S scarta · T tiene · Esc», «Vanno in «scartate», stesso percorso. Si riportano quando vuoi.», «Solo i frame in «scartate».», «Eliminati non si recuperano.», «Per ora dalle notti.», «frame del progetto per notte», «★ notte con frame», «Nessun progetto. Si crea dal Planner.», «Misure non ancora calcolate: frame tenuti.», «Più oggetti: soglia per oggetto.», «Valori tutti uguali.», stretch («Stesso stretch per tutti», «Stretch per frame»), errori dei file (sola lettura, disco staccato, file aperto, altro disco) senza il «poi riprova», cestino («Vanno nel cestino.», «Niente cestino: si cancellano per sempre.»), «cambiata qui». Tolto l'aiuto «Un clic porta il frame nel riquadro…».

### Classi
| Prima | Ora |
|---|---|
| ↗ Impostazioni con `style` | `al-bottone--tenue al-bottone--icona al-bottone--medio al-bottone--tondo` |
| scelta della vista a mano (`v.fg/sh`) | `al-vista`, `al-vista__voce[aria-checked]` |
| tendine Ordine e Setup con `style` (44 px) | `al-tendina--tondo al-tendina--medio al-sel__tendina` |
| contenitore degli strumenti del grafico | `al-sel__strumenti` |
| «Usa …» / «… in uso» sul grafico | `al-sel__sugg` (posizione dai dati in linea), «Usa» = `al-bottone al-bottone--pieno`, «in uso» = `al-sel__usa al-sel__usa--in-uso` |
| «cambiata per questo gruppo» + Ripristina | `al-sel__cambiata`; Ripristina `al-bottone--testo al-bottone--medio` |
| `al-sel__strato-3` (etichetta «frame simulato») | tolta |

Restano in linea i colori dei dati: tinte dei filtri, fondo dell'anteprima del frame.

## v128 · Da confermare sul design system

### Testi
- Tolto il riquadro «Le risposte si salvano tutte insieme con Applica…» e «Restano tutti in Archivio; la domanda resta qui.».
- Perché delle sezioni al dato: «Quali oggetti ripresi sono progetti finiti?», «Nome quasi uguale: forse lo stesso strumento. L'unione non è reversibile.», «Filtri non riconosciuti.», «Oggetto non certo o non indicato.», «Tipo di frame non indicato: fuori dalle ore.», «Coordinate di nessun sito.», «Senza data: fuori dalle notti.», «Una volta, per tutti i setup.», «Pannelli adiacenti, stesso setup.».
- Accorciati: plate solving («Non ancora cercato», «Campo non riconosciuto»), ricerca online («solo il nome, al CDS», «trovato online», «Nessun oggetto con questo nome.»), errori di Applica («… Niente salvato.», «Dati non aggiornati: ricarica.», «Scansione in corso: riprova dopo.»), esito («Rielaborazione in coda.»), riassunto dei progetti finiti «decidi dopo».

### Classi
| Prima | Ora |
|---|---|
| `al-conf__riga-7` (pillola di stato a mano, `bg/fg/ring`) | componenti/Pillola, esiti `contorno`, `scelta`, `buona`, `contorno accento` (nuovi nel design system) |
| tacche in alto `g.bg/bd` | `al-conf__blocco-2[data-st]` |
| voci delle sezioni `i.bg/fw`, segno `i.sg.bg/fg/bd` | `al-conf__riga-3[aria-current]`, `al-conf__tondo-1[data-ok]` |
| esito applicato `esito.bg/fg` | `al-conf__ok` |
| Riapri `s.riapri.bg/fg/ring` | nel foglio (`al-conf__riga-10`) |
| Applica `piede.b.bg/fg/op/cur` | `al-conf__riga-20[data-vuoto][aria-disabled][aria-busy]` |
| piede `piede.bg` | `al-conf__riga-17` (telefono con `[data-formato="telefono"]`) |
| separatore delle parti `pt.ptop/btop` | `.al-conf__fin + .al-conf__fin` |
| prove `pv.c`, riga breve `bfw/bc` | `al-conf__colonna-18[data-tenue]`, `al-conf__blocco-9[data-fatto]` |
| blocco «Cerca online» con `style` | `al-conf__online`, `__online-riga`, `__online-nota`, `__online-nome`, `__online-info`, `__online-msg`, `__online-attesa`, `__giro`, `__a-sinistra`, `__vai`; bottoni `al-bottone--medio` |
| `al-conf__testo-3` (testo introduttivo) | tolta |

### Elementi
- Tolto il testo introduttivo nella carta del conteggio e la nota accanto a «Decido dopo». Il resto uguale.

## v127 · Attrezzatura sul design system

### Correzione
- «Modifica · camera» (e gli altri moduli aperti dai Tweaks) andava in errore al primo caricamento: `preset()` chiamava `valori()` prima che `AL` fosse caricato. Ora lo stato parte con il modulo chiuso e `rifai: true`; quando `AL` arriva, `preset()` riparte. Nell'app non serve (i dati arrivano già pronti), ma il caso va tenuto presente.

### Testi
«Schema non in scala. Seleziona uno strumento per aprirlo.» → «non in scala»; tolto «Dalle schede tecniche degli strumenti.»; accorciati: pagina vuota («Arriva dai file dopo la scansione.»), elimina («: nessuna ora si perde.»), errori («Ottica e camera non valide.», «Dati non aggiornati: ricarica.»).

### Classi
| Prima | Ora |
|---|---|
| bottoni con stato (`btn()`: Aggiungi, Seleziona, Modifica, Rinomina) `bg/fg/ring` | `al-attr__riga-2[aria-expanded]`, `al-attr__riga-24[data-pieno]`, `al-attr__riga-15[data-pieno]` |
| carte dei setup e voci dei gruppi `r.bg/fg/mu/sh/icBg`, barra `r.track/bc`, anello `r.mRing` | `al-attr__colonna-3[aria-current]`, `al-attr__riga-13[aria-current]`, `al-attr__tenue`, colori nel foglio |
| pannello del setup `P.bg/fg/mu/track/line` | nel foglio (`al-attr__colonna-6`, `__riga-18`, `__tenue`) |
| parti del setup `r.bg/sh/icBg/icBd` | `al-attr__colonna-12[data-vuoto][data-aperto]`, `al-attr__tondo-6` |
| componente aperto `p.sh` | `al-attr__colonna-24[data-aperto]` |
| campo a confronto `q.bd/bg/fg/fw` | `al-attr__strato-1[data-on]` |
| Luna di misura `cor.lunaBg` | `al-attr__tondo-8` (chiaro con `[data-modo="chiaro"]`) |
| legenda del confronto con `style` (`g.fg/fw`) | `al-attr__legenda`, `__legenda-riga[data-on]`, `__legenda-n`, `__legenda-nome`, `__legenda-dim` |

Restano in linea i colori dei dati: tinte dei filtri, anello dei filtri del setup.

### Controlli fatti
`controllo.py`: 0 errori (Attrezzatura e Modulo in `PORTATE`). Guardati desktop scuro e chiaro, telefono (dettaglio), «Camere · Modifica camera». A clic: scelta di un setup, «Aggiungi strumento». Nessun errore.

---

## v126 · Meteo sul design system

### Testi
Tolti: «· ora locale del sito», «Tocca il grafico o le barrette per vedere un'ora», «pesano accanto al verdetto, senza cambiarlo», «toccane uno per portarci il grafico», il sottotitolo lungo de «Le misure della notte», «senza giudizio, per contesto», «Gli altri modelli si scelgono qui sopra.», la frase sulla tendenza dopo il terzo giorno; i crediti in fondo alla pagina (Open-Meteo, meteoblue, Copernicus) ora sono nella pagina **Crediti** (aggiunta la voce Copernicus con la frase richiesta).
Accorciati: Sole «Arriva col Sistema solare.», tendenza «Tendenza: senza dettaglio orario.», «tendenza» (Striscia), «meno vento in N notti su 10», «Niente buio: ore col Sole sotto l'orizzonte.», errori di modello, fuso e nuvole incomplete, chiave Meteoblue.

### Classi
| Prima | Ora |
|---|---|
| pillola del verdetto `al-meteo__pillola-1`, `__pillola-3` (`hv.pBg/pFg`) | `componenti/Pillola` (`hv.es`, `hv.pw`) |
| blocchi «decide il verdetto» (`pesa.verdict`, mai valorizzato) | tolti, con `al-meteo__colonna-6(--tel)`, `__pillola-2`, `__pillola-4` |
| menu dei modelli sul telefono `o.mbg` (+ `bg/fg` non usati) | `al-meteo__riga-22[aria-checked]` |
| evento sotto il puntatore `e.bg` | `al-meteo__griglia-2[data-su]` |
| segno dell'avviso (`av.sBg/sFg`, CardMeteo `av.bg/fg`) | `al-meteo__tondo-4[data-segno]`, `al-c-card-meteo__tondo-4[data-segno]` |
| contenitori con `style` | `al-meteo__fila(--a-capo)`, `al-meteo__colonna-destra`, `al-c-card-meteo__link` |
| footer dei crediti (`al-meteo__riga-16`, `__colonna-29`, `credT`, `seeCred`, `camsY`) | tolti (vedi Crediti) |

Restano in linea i colori dei dati: barrette delle misure, puntini degli eventi (Sole, Luna, esito), legende.

### Controlli fatti
`controllo.py`: 0 errori (Meteo, CardMeteo, Crediti in `PORTATE`). Guardati desktop, telefono, «Sole», «seeing senza chiave». A clic: evento → grafico all'ora. Nessun errore.

---

## v125 · Statistiche sul design system

### Testi
Tolti: «dati simulati», «Notti con trasparenza da 70 al sito…», righe d'aiuto «Passa sopra / Tocca un giorno, un mese, una barra…» (`riga`, `rigaC`), spiegazioni dei grafici (barretta dei quartili, mediana mobile, «Allo zenit: valore diviso…», «Solo frame L…», «Frecce per passare…»), «in basso il filtro con più ore», «in ordine di ore».
Accorciati: «Fino al 30 settembre.», «notte per notte», «notti buone · notti di ripresa», «anno per anno» / «mese per mese», «FWHM mediana allo zenit.», «Senza cielo: si propone Bortle …», «Tutti i setup: in px non confrontabili.», «Notti buone perse: col meteo delle notti senza frame.».

### Classi
| Prima | Ora |
|---|---|
| tendine con `style` (44 px) | `al-tendina--tondo al-tendina--medio` + `al-stat__tendina`, `__tendina-larga`, `__tendina-280`, `__forte` |
| contenitori con `style` | `al-stat__flex`, `__a-filo`, `__comandi(--a-capo)` |
| vista griglia/linee con `style` (`v.fg`, `v.sh`) | **nuovo nel design system**: `al-vista`, `al-vista__voce[aria-checked]` (40 px, 44 sul telefono). Usato anche da MisureFrame al posto di `al-c-misure-frame__vista*` |
| anno corrente e «media» nelle stagioni (`r.bg/fg/fw`) | `al-stat__pillola-1[data-sel]`, `[data-media]` |
| variazione sull'anno prima (`c.dc`, `VERDE`, `ROSSO`) | `al-stat__riga-7[data-delta="su|giu|pari"]`, freccia in `currentColor` |

Restano in linea i colori dei dati: celle del calendario e delle stagioni (scala), filtri, linee dei grafici.

### Controlli fatti
`controllo.py`: 0 errori (Statistiche in `PORTATE`). Guardati desktop (tutta la pagina), telefono, «primo anno». A clic: vista a linee sul telefono. Nessun errore.

---

## v124 · Notti (e Riepilogo, MisureFrame) sul design system

### Testi
| Prima | Ora |
|---|---|
| «le ultime 7 · le altre dal calendario e sotto», «dalla più recente», «oggetti, filtri e cielo, notte per notte» | tolti (`lista.testa` tolta) |
| Criteri: «nessuno attivo · oggetto, anno, sito, setup, filtri, costellazione, cielo» | «nessuno attivo» |
| «una tacca per ora di buio: …» (`barT`) | tolto |
| sito: «il sito di casa, dalle Impostazioni» / «dalle coordinate nei frame» / «dalla tua risposta in Da confermare» | «dalle Impostazioni» / «dai frame» / «da Da confermare» |
| meteo: «L'archivio del meteo è definitivo dopo 5 giorni.», «Il servizio del meteo non ha ancora risposto…» | tolti |
| «Togline uno, o tutti…», «Le copie calibrate non sono contate.» | tolti |
| stati vuoti e righe di stato (sito mancante, lettura, risposte, senza data, scansione) | una riga col dato |
| Riepilogo: «simulato», nota lunga «Apre il Planner con questo setup…», «Nell'archivio non c'è più: forse…», «fuori catalogo: per esempio una cometa» | tolti / «Non c'è più nell'archivio.» / «fuori catalogo» |
| MisureFrame: «simulate», paragrafi d'aiuto (mediane, barre, confronto, tilt), note lunghe dei valori | tolti / note al dato |

### Classi
| Prima | Ora |
|---|---|
| Notti: riga notte `r.bg`, `r.ring` | `al-notti__griglia-6[aria-pressed]` |
| Notti: bottone del mese `tc.meseBg/Fg` | `al-notti__riga-23[aria-expanded]` |
| Notti: «cose da vedere» `rT.fg` | `data-brutto` |
| Notti: link «fuori» con `style`; foglio del telefono con `style` | `al-notti__fuori`; `al-notti__foglio`, `__foglio-dentro` (in linea restano le misure dal codice) |
| Riepilogo: linguette `o.bg/fg/sh/mu` | `al-c-riepilogo__colonna-2[aria-selected]` |
| Riepilogo: tondi ↗ e bottoni con `style` | `al-bottone--tenue al-bottone--icona al-bottone--medio al-bottone--tondo`, `al-bottone--medio` |
| Riepilogo: strumenti, progetto, ore con `style` | `al-c-riepilogo__strum`, `__strum-icona`, `__strum-testo`, `__progetto(--colonna)`, `__progetto-t`, `__ore`, `__testa`, `__a-destra` |
| MisureFrame: vista barre/linee con `style` (`v.fg`, `v.sh`) | `al-c-misure-frame__viste`, `__vista`, `__vista-voce[aria-checked]` |
| MisureFrame: tendine 44 px con `style` | `al-tendina--medio al-c-misure-frame__tendina` |
| tolte dal foglio | `al-notti__blocco-9`, `al-c-misure-frame__testo-7`, `__testo-18` |

### Controlli fatti
`controllo.py`: 0 errori (Notti e i suoi componenti in `PORTATE`). Guardati desktop e telefono, dettaglio aperto; Archivio col dettaglio (usa lo stesso Riepilogo). A clic: scelta di una notte, vista linee, mese sul telefono. Nessun errore.

---

## v123 · Impostazioni (e SezioneServizi) sul design system

### Testi
Tolte le spiegazioni: descrizioni delle sezioni (`SEZ` terzo campo ora vuoto), sottotitoli delle carte («come si vede l'app», «quattro vie, una alla volta», «soglie, con la partenza e la fonte», «Usato per intestare le statistiche.», «Le parole dell'app…», «Il sito dei conti…»), aiuti sotto i campi («Virgola o punto…», «Vengono lette anche le sottocartelle…», «Passa sul disegno…», «Scrivi tempi larghi…», «Dithering ogni N frame…», «La Selezione dei frame parte da questi valori…», «Sotto un cielo buio…», «Il Planner, Progetti e il Piano della notte leggono…», «Da 1, cielo buio, a 9, centro città.», «riprese su questo sito», la regola lunga delle misure del cielo); «nessuna convenzione: scegli tu» ovunque; i paragrafi d'apertura di N.I.N.A., Servizi, Orbite, Scansioni, Diagnostica e Backup (SezioneServizi).
Accorciati al dato: orizzonte (.hrz, punti, errori), cielo (vie, proposta, misure), codice MPC, eliminare un sito, cartelle (esiti, sovrapposte: «I frame restano.»), ASTAP («plate solving», «Percorso fino ad astap_cli.», cataloghi «D50; D80 per campi stretti.», «hnsky.org ↗»), Meteo («Open-Meteo · Meteoblue per il seeing»), Selezione (fonte: solo «partenza …», «· spenta»; legenda «Come funzionano» in una riga per segno), Luna, Planner (fonte senza « · » vuoto), servizi e chiavi, orbite, errori di scansione. Tolti i «dati simulati» visibili.

### Classi
| Prima | Ora |
|---|---|
| bottoni del .hrz e dei punti `al-imp__pillola-2` (`a.fw/bg/fg/sh`) | `al-bottone al-bottone--medio` + `a.cls` (`--pieno` / `--contorno`) |
| «Salva» del nome, «Verifica» della cartella `al-imp__riga-5` (`bg/fg`) | `al-bottone al-bottone--pieno al-bottone--medio` con `aria-disabled` |
| cataloghi ASTAP `al-imp__riga-13`, `al-imp__pillola-3` (`c.bg/fg`) | `componenti/Pillola` (`c.es`: buona / mancante) |
| errore del file d'orizzonte (`errBg`, `errFg`) | `.al-imp__riga-7` nel foglio (incerto) |
| cartelle sovrapposte, riquadro con `style` | `al-imp__sovra`, `__sovra-testa`, `__sovra-segno`, `__sovra-titoli`, `__sovra-t`, `__sovra-x`, `__sovra-elenco`, `__sovra-riga`, `__sovra-p`, `__sovra-n`, `__sovra-az`; bottoni `al-bottone--medio` |
| indice del telefono `v.bd` | bordo nel foglio |
| `grid-column:1 / -1` | `al-imp__tutta` |
| SezioneServizi: barra delle orbite con `style` | `al-comune__pillola-2` + `al-comune__strato-1 al-c-sezione-servizi__barra` |
| SezioneServizi: computer del plugin `q.c`, `q.op` | `al-imp__nina-luce[data-viva]`, `al-imp__nina-blocco-1[data-spento]` |
| tolte dal foglio | `al-imp__pillola-2`, `__pillola-3`, `__riga-13`, `__riga-5`, `__blocco-22(--tel)`, `__blocco-30`, `__tempi-nota--tenue`, `al-imp-intro` |

### Codice tolto
`kA`, `kT`, `autoP`, `fonteS`, `errBg/errFg`; chiavi `fw/bg/fg/bgT/fgT/ring` delle scelte e `ring/rw` di `campo`.

### Controlli fatti
`controllo.py`: 0 errori (Impostazioni e SezioneServizi in `PORTATE`). Guardate tutte le 13 sezioni sul desktop, l'indice sul telefono, le cartelle sovrapposte, le orbite in scaricamento. A clic: linguette, «Togli» di una cartella (conferma), scelta della Luna (5°, la riga «Ora» cambia). Nessun errore.

---

## v122 · Progetti sul design system

### Testi
| Prima | Ora |
|---|---|
| ore provvisorie: «1 h 30 provvisorie, da confermare» + «Hα 1 h, OIII 30 min, la notte del 28 settembre. Le annuncia il plugin N.I.N.A. …» | solo la pillola «1 h 30 provvisorie» (tolto `s.prov.x`) |
| non trovate: «1 h 20 non trovate dalla scansione» + frase lunga | «1 h 20 non trovate» · «Hα, notte del 20 settembre: non sono nei file.» |
| testata: «43 progetti, 5 in corso, 5 del Sistema solare · ultima scansione oggi, 07:12» | «43 progetti · 5 in corso · scansione oggi, 07:12» |
| note dei gruppi («nei loro mesi buoni», «fuori dai mesi buoni», …) | tolte (`GR` ora coppie chiave, nome) |
| gruppi vuoti (frasi diverse per gruppo) | «Nessun progetto.» |
| prima scansione finita: titolo + «prima scansione finita» + spiegazione | «? Quali progetti sono finiti?» · «28 oggetti già ripresi.» |
| Modifica: sottotitolo «le ore fatte restano; …» | tolto |
| Stelle: «pose corte R, G, B nel crepuscolo nautico, …» | «RGB corte nel crepuscolo, fuori dalle ore» |
| Prima di salvare: «… già riprese non conterebbero più: sono di un altro setup. I frame restano nell'archivio.» | «… già riprese non contano più.» |
| errori: «! Non eliminato: AstroLog non risponde. Riprova.», «! Modifica non salvata: …» | Avviso riga «Non eliminato. Riprova.», «Non salvata. Riprova.» |
| «CDS hips2fits · DSS2 colore» sotto la carta | tolto (è nei Crediti) |
| pillola di stato: «In corso · obiettivo da scrivere», «In attesa · torna buono a …», «Sistema solare · a video», «Finito · dalla prima scansione, …» | «In corso · senza obiettivo», «In attesa · fino a …», «Sistema solare», «Finito …» |
| Prossima notte: «… · con l'orizzonte di Cima Ekar» | tolto (e `CON_FILE`) |
| calendario: «… · tocca un giorno acceso» | tolto |
| schede: «… · scorri di lato» | tolto |
| Sistema solare: «senza barlow», «sulla carta del Planner», «pannelli × (ripresa + spostamento), dai tempi delle Impostazioni» | tolti |
| misure: «Le misure arrivano con i primi frame.»; «Tutte le misure, per filtro e per notte, nell'Archivio ↗» | «Nessuna misura.»; «Tutte le misure ↗» |
| finito: «dalla prima scansione: obiettivo = ore fatte» / «segnato da te» | «dalla prima scansione» / niente |

### Classi
| Prima | Ora |
|---|---|
| tendine d'ordine e setup con `style` | `al-tendina--medio` + `al-prog__ordine` / `al-prog__setup` |
| ricerca `al-campo--piccolo` / senza misura | `al-campo--medio` |
| riquadro «prima scansione finita» con `style` | `al-prog__fine`, `__fine-t`, `__fine-x`, `__fine-az`; bottoni `al-bottone--medio` |
| riga: `r.bg`, `r.ring`, `r.dentro`, `r.pfs`, `r.statoC`, `r.subC` | `aria-current`, `data-nuovo`, `data-grande`, `data-fermo`, `data-oltre`; `al-prog__titoli`, `__taglia`, `__tenue`, `__barra` |
| pillola di stato `al-prog__riga-7` + `__tondo-5` (`s.gr.bg/fg/sBg/sFg`) | `componenti/Pillola` (`s.gr.es`: buona, incerta, neutra) |
| azione principale `al-prog__riga-9` / `__riga-19` (`s.az.prim.bg/fg`) | `al-bottone al-bottone--medio` + `s.az.prim.cls` (`--pieno` / `--contorno`) |
| bottoni tondi con `style` | nuovo `al-bottone--tondo` (design system) + `al-bottone--medio`; «⋯» `al-prog__piu` |
| menu «⋯» con `style` (`mTop`, `mBot`, `m.fg`, `m.bd`) | `al-pannello al-pannello--sopra al-prog__menu[data-su]`; voci `al-bottone--testo al-bottone--medio al-prog__menu-voce[data-elimina]` |
| «Prima di salvare», errori | `componenti/Avviso` (blocco, riga) |
| misure `al-prog__riga-26` (`m.gz.bg/fg`) | `componenti/Pillola` (`m.gz.e`) |
| righe delle notti `n.bd` | bordo nel foglio |
| segno del tipo di ripresa `rb`, `rs` | `al-prog__pillola-3[data-rip="l|m|s"]` |
| celle del mosaico `c.bd` | `al-prog__strato-1[data-mos]` |
| tolte dal foglio | `al-prog__riga-7`, `__riga-9`, `__riga-19`, `__riga-26`, `__tondo-5` |

### Codice tolto
`ordine` (non usato), `bg/fg/ring/fw` delle pillole dei gruppi e dei setup, `setup` della modifica (non usato), `CON_FILE`, `PRIM`/`SEC` ridotti a `cls`.

### v122b · frame per filtro
- Avanzamento: ogni filtro può avere `fr` (testo, es. «74 di 96 frame»); con `fr` la riga ha `data-frame="true"` e una quarta colonna `al-c-avanzamento__frame` (sul telefono va sotto le ore). Senza `fr` il componente resta com'era.
- Progetti: `fr` dalle ore fatte e dall'obiettivo divisi per la posa del filtro (`POSA`, simulata: 300 s banda stretta, 120 s LRGB, 180 s senza filtro). Nell'app: frame contati dai file e obiettivo in frame dalla posa del piano. Senza obiettivo: solo «N frame».
- Avanzamento: ogni filtro può avere anche `imp` (es. «posa 300 s · gain 100 · offset 50»), riga sotto la barra (`al-c-avanzamento__impostazioni`; sul telefono a tutta larghezza, a destra). Progetti: posa da `POSA`, gain e offset dalla camera del setup (`CAM`, simulati: 2600MM 100/50, 294MC 120/30). Nell'app: i valori decisi nel piano per quel filtro.

### Controlli fatti
`controllo.py`: 0 errori (Progetti aggiunta a `PORTATE`). Guardati desktop e telefono; stati «prima scansione finita», «prima di salvare» con la modifica aperta, «elimina non riuscito», «provvisorie non trovate». A clic: «⋯» apre il menu (desktop sotto, telefono sopra), riga → scheda sul telefono. Nessun errore.

---

## v121c · colori di stato nel foglio (Telaio, Menu, Dashboard, Eventi)

| Pagina | Prima (in linea) | Ora |
|---|---|---|
| Telaio | sfondo pagina `pageBg` | `data-sfondo="telaio|pagina"` su `al-c-telaio__blocco-2` e `__blocco-4` (`sfondo`, `A.sf`) |
| Telaio | voce di navigazione `n.bg`, `n.fg`, `n.fw` | `aria-current="page"` → `--nav-su` / `--nav-su-testo` |
| Telaio | «Altro» `altroBg`, `altroFg`; ingranaggio `impBg` | `data-acceso` (`m.altroSu`, `m.impSu`) |
| Telaio | barra del telefono `b.bg`, `b.fg` | `data-su`, `data-acc` (`b.su`, `b.acc`) |
| Telaio | contatore «Da confermare» e segni della scansione fatti con `style` nel codice | classi `al-c-telaio__badge`, `__badge-alone`, `__badge-n`, `__segno-giro`, `__segno-avviso`; in linea restano solo le posizioni |
| Telaio | `navTel` (non usato) | tolto |
| Menu | fasi della scansione `f.bg`, `f.fg`, `f.bd`, `f.c`, `f.fw` | `data-stato="fatto|ora|ferma|dopo"` su `al-c-menu__riga-7` |
| Menu | bottone della scansione `bBg`, `bFg` | `data-pieno` (`sc.bPieno`) |
| Menu | cartelle `c.col` | `al-c-menu__cart-r[data-tenue]` (`c.tenue`) |
| Dashboard | «Per cominciare» `ps.bg`, `pad`, `nBg`, `nFg`, `nSh`, `fs`, `fw` (+ `aBg`, `aFg`, `aSh` non usati) | `al-dash__passo[data-primo]`, titolo `al-dash__passo-t` (`ps.primo`) |
| Dashboard | `sSeg` `sBg`, `sFg`, `sSh` (non usati) | tolti, resta `es` |
| Dashboard | mesi vuoti `m.bg` (tratteggio) | nel foglio, `.al-dash__pillola-8` |
| Planner | ore della barra `h.c` | nel foglio, `.al-plan__strato-17` |
| Eventi | separatore tra le fasi `f.bd`; `LG` `bd`, `fg`, `fw` (non usati) | separatore nel foglio; tolti |

Restano in linea solo i colori che vengono dai dati: colori dei filtri e degli oggetti, legenda dei mesi, bande del crepuscolo, mappa di calore. I grafici della Dashboard e del Sistema solare hanno ancora gli stili scritti nel codice (assi, etichette, punti): `controllo.py` li elenca come VEDI.

---

## v121 · Sistema solare ed Eventi sul design system, piano con le pose sotto Stanotte

### Planner · elementi
| Prima | Ora |
|---|---|
| piano (desktop): Stanotte, Mesi buoni, Pose | Stanotte, Pose, Mesi buoni (in fondo, prima del salvataggio) |
| piano (telefono): sezioni Stanotte · Mesi buoni · Pose | Stanotte · Pose · Mesi buoni (`LG`, e la sezione stagione dopo `crea-tel`) |
| bottone Filtri «Migliori di stanotte» a sinistra | a destra (`align-self: flex-end`) |

### PlannerSolare2 · testi
| Prima | Ora |
|---|---|
| sottotitolo Luna con frase lunga | «62% · calante» |
| sottotitolo pianeti con frase | «% · el° E/O» |
| note ADC, terminatore, mosaico, pose sotto 30 ms, derotazione, GRS, critico, Hα, finestra, rete, vuoto | una riga ciascuna, solo il dato |
| «· dati simulati» | tolto |
| suggerimento (`hint`), credito, sottotitolo del righello, aiuto «Come si usa» | tolti |
| avviso di sicurezza (blocco lungo) | Avviso riga: «Solo filtro solare a tutta apertura, davanti all'ottica» / «Mai filtri da oculare. Copri il cercatore.» |

### PlannerSolare2 · classi
| Prima | Ora |
|---|---|
| span pillola a mano (6) | `componenti/Pillola` (`pillEs`) |
| giorni e sensori con sfondo in linea | `al-bottone--riga[aria-pressed]` |
| colore «sempre» in linea | `al-c-planner-solare__testo-66--tenue` |
| ora sotto l'orizzonte in linea | `al-plan__ora--sotto` (`corpoB.altCl`) |
| corpo, setup, zoom | `al-bottone--medio` (40 px, 44 sul telefono); setup acceso `data-acceso` |
| navigazione telefono con colore in linea | `data-aperto` |
| tolte dal foglio | `blocco-31`, `colonna-42`, `strato-21`, `strato-22`, `strato-33`, `strato-43`, `testo-33` |

### PlannerSolare2 · elementi
- Tolti: campo setup doppio, aiuto, credito, hint.

### PlannerEventi2 · testi
| Prima | Ora |
|---|---|
| senza rete, vuoto, meteo, note orbita | «Orbita del 30/9», «Orbita in caricamento», «non entrano nel campo»: solo il dato |
| nota della mappa | tolta |
| «dati simulati», «posti simulati», credito, aiuto | tolti |

### PlannerEventi2 · classi
| Prima | Ora |
|---|---|
| span pillola a mano (8) | `componenti/Pillola` |
| evento scelto con sfondo in linea (`q.bg`) | `.al-c-planner-eventi__blocco-15[data-acceso="true"]` |
| barre evento e setup | `al-bottone--medio` |
| navigazione telefono | `data-aperto` |
| tolte dal foglio | `blocco-18`, `colonna-27`, `strato-18`, `strato-29`, `strato-9`, `testo-57`; anche `al-plan__blocco-3(--tel)`, `al-plan__riga-60` |

### Ripasso finale (v121b) · residui tolti
| Prima | Ora |
|---|---|
| Planner: «ore di posa · dati simulati»; nota lista «Progetti simulati, gli stessi del Planner.» | «ore di posa»; nota tolta |
| Planner telefono: pannello «Come si inquadra» (stato `pAiuto`, `aiuto`, `aiutoVia`, localStorage `astrolog-planner-gesti`) | tolto; tolte dal foglio `al-plan__strato-78`, `al-plan__colonna-51`, `al-plan__blocco-37` |
| Planner ricerca online: span `al-pillola` fatto a mano per la fonte | `componenti/Pillola` (neutra, piccola) |
| Planner e Sistema solare: gradiente del righello in linea | nel foglio (`.al-plan__strato-37, .al-c-planner-solare__strato-19`); in linea resta solo `background-position` |
| Sistema solare: «seeing Meteoblue · simulato» | «seeing Meteoblue» |
| Eventi: «(posizione simulata)» | tolto |
| Filtri: sfondo e colore del bottone e del contatore in linea (`B.bg`, `B.fg`) | `data-acceso` sul bottone; colori nel foglio (`--carta-2`/`--testo`, acceso `--scelta`/`--scelta-testo`). Vale per tutte le pagine che usano Filtri |

### Controlli fatti
Desktop e telefono guardati. A clic: Sistema solare (corpo apre/sceglie Giove e Luna, setup apre/chiude, mosaico, giorno), Eventi (lista eventi apre/chiude, setup apre/chiude). Nessun errore.

---

## v120 · lista riducibile, scheda prima del piano, controlli a clic

### Planner · elementi
| Prima | Ora |
|---|---|
| lista sempre aperta | si riduce col bottone ▴ nell'intestazione della lista (CieloLista, `on-riduci`); ridotta resta il bottone Filtri «Migliori di stanotte 167 ▾» a destra, che la riapre (`listaBar`, `listaApri`, stato `listaChiusa`). Ridotta: legenda e avvisi tornano larghi (`B = !tel && !s.listaChiusa`); la scheda resta a 436 px dal bordo, sotto la ricerca |
| clic su una riga della lista: volo e piano subito | si apre la scheda dell'oggetto (`sel`), il cielo non si muove; «Pianifica» nella scheda fa il volo e apre il piano |
| «Pianifica» senza il cielo 3D (WebGL spento): non succedeva niente | apre subito il piano, senza il volo |
| CieloLista: «Cambia», «Mostra tutti» non rispondevano (funzioni dentro l'oggetto `lista`, che il componente non riceve) | CieloLista ha la sua parte di codice; le azioni arrivano come `on-riduci`, `on-crit`, `on-piu` |
| interruttori che leggevano lo stato vecchio (`critOn`, `livTel`, `tutti`, `altriOn`, `pAdd`) | `setState(st => …)` |
| piano: le righe dei filtri in «Pose» si sovrapponevano (sezione schiacciata) | `al-plan__crea` non si restringe; il pannello scorre tutto, la barra «Salva» resta in fondo (`sticky`) |
| colonna della lista: dove e' vuota fermava i clic sul cielo | `pointer-events: none` sulla colonna, `auto` sui suoi pezzi |

### Planner · testi
| Prima | Ora |
|---|---|
| «… · col margine del 25% per gli scarti» / «da riprendere · obiettivo 10 h col margine del 25% per gli scarti» | «… · +25%» / «da riprendere · obiettivo 10 h + 25%» |

### Controlli
- Planner: criteri (apri, ×, Cambia, richiudi), Mostra tutti, riduci e riapri la lista, Mostra, riga → scheda (il piano non si apre), Pianifica → piano, Setup, Mosaico e «Fatto», ← Cielo: tutti verificati a clic.
- Archivio: Criteri, viste, linguetta Ricerca. Archivio Ricerca: carta → dettaglio, chiudi, Criteri, vista elenco, Dettagli. Dashboard: linguette, mese.

## v119 · standard e testi corti (Planner, Archivio, Archivio Ricerca, Dashboard)

### Regola (vale per ogni pagina, nuova o gia' fatta)
Solo componenti e misure standard: nelle barre tutto a 40 px (`--medio`), sul telefono 44; stati dei bottoni con `aria-pressed`, `al-bottone--pieno`, `data-acceso`, `aria-disabled`; pillole dal componente Pillola; righe di elenco da RigaElenco; nessuna classe senza regola, nessuno style= fisso, nessun codice o classe morta. Testi: una riga, niente descrizioni; il sottotitolo e' il dato (es. solo il nome del sito).

### Planner · elementi
| Prima | Ora |
|---|---|
| «Migliori di stanotte» a scomparsa sotto la ricerca (bottone Filtri + «Nascondi i numeri») | colonna fissa a destra (400 px, dall'alto fino sopra la barra dell'ora): ricerca e Criteri, sotto la lista sempre aperta (CieloLista). Scheda, legenda e avvisi lasciano il posto alla colonna (`B = !tel`) |
| «Nascondi i numeri» / «Mostra i numeri» | voce «Numeri della lista» nel pannello Mostra (desktop e telefono); tolta la striscia del telefono (`al-plan__strato-52`) |
| righe della lista: bottone `al-plan__griglia-16` con 12 classi e `background`/`opacity` in linea | componenti/RigaElenco (nuovo): `numero`, `titolo`, `nome`, `info`, `avanzamento`, `valore`, `sotto`, `pillola`, `attiva` (aria-current), `spenta`, `on-scegli` |
| liste pronte: `al-bottone--scelta` in sc-for, `onMouseDown` | PillolaScelta radio (`listeS`, col conto); il campo non chiude il pannello se il fuoco va nelle liste (`chiudiDopo` guarda `relatedTarget`) |
| ricerca: campo 36 px, × piccolo, Criteri 36 | campo `al-campo--medio`, × `al-bottone--medio`, Criteri 40 |
| ricerca del telefono: `label.al-plan__riga-60` con lente e input nudo | `al-plan__cerca-riga` + `al-campo al-campo--tondo al-campo--medio` + × |
| piano: «Stanotte» pannello flottante sul campo (`al-plan__strato-35`), apri/chiudi | sezione nel pannello laterale del piano (dopo il nome); tolti `snAp`, `snTog`, il bottone «Stanotte ▾» |
| piano: stati «Inquadratura dai tuoi frame» e «Rotazione della camera» (`al-plan__riga-28` scritto a mano, icona camera, colore in linea) | Avviso `tipo="riga"` (`segnoA`, `testo` = sub · nota) |
| piano: Setup con riga del campo sotto | «Setup · nome ▾», `al-bottone--medio` |
| piano: «Immagine» label + select nascosto | `select.al-tendina.al-tendina--tondo.al-tendina--medio` |
| piano: ← Cielo, Adatta | `al-bottone--medio` |
| scheda: altezza con `font-size` in linea, pallino del tipo `al-comune__tondo-11` | classi (`al-plan__alt--piccola`), `al-legenda__voce` + `al-legenda__pallino` |
| mesi buoni: colori e pesi in linea | classi `al-plan__mese--buono`, `al-plan__mese--ora` |
| ora dell'oggetto, origine del binning: colore in linea | `al-plan__ora--sotto`, `al-plan__da`, `al-plan__da--cambiato` |
| barra delle pagine del piano (telefono): colori in linea | `aria-current` + `data-aperto` |
| telefono: viste nella colonna di destra, sovrapposte alla ricerca | viste sotto «Stanotte / Le mie riprese» a sinistra; a destra solo ricerca e Mostra |

### Planner · testi
| Prima | Ora |
|---|---|
| «da Cima Ekar col buio, 20:35–05:32 · la pillola dice com'è alle 21:40» | «Cima Ekar» (il sito scelto) |
| «Nessun oggetto con questo nome. Prova con la sigla (M 31, NGC 7000) o col nome comune.» | «Nessun oggetto con questo nome.» |
| «Liste pronte, coi numeri sulla carta» | «Liste pronte» |
| «Valgono per la lista e per i numeri sulla carta; la ricerca per nome li ignora.» | tolto |
| «Confronta: il campo di un altro setup, tratteggiato» | «Confronta con» |
| «provi focale e sensore; non si salva», «da nord verso est», «partenza 20%, come N.I.N.A.», «l'ordine in Progetti e nella Dashboard», «pose corte R, G, B nel crepuscolo…», «Frecce sposta · [ ] ruota · + − zoom · A adatta», « · banda larga, da Impostazioni › N.I.N.A.» | tolti |
| «altezza da Cima Ekar dalle 18 alle 07:30 · la riga verticale è l'ora della barra, 21:40» | «21:40» |
| partenza: «Dai tuoi frame con …: accanto a ogni filtro le ore fatte. L'obiettivo lo scrivi tu…» e le varianti | «Dai tuoi frame con …», altrimenti niente |
| stelle: «… · nel crepuscolo nautico, dither ogni 5 · non contano nelle ore del progetto» / «In Attrezzatura questo setup non ha R, G e B…» | «… · crepuscolo nautico» / «Questo setup non ha R, G e B» |
| mesi buoni: sottotitoli e note lunghe («il 15 di ogni mese · ✓ mese buono: almeno…», «Nei mesi buoni la Dashboard te lo ricorda · dati simulati»…) | «ore sopra i 30° col buio»; note tolte |
| camera: «Nessuna postazione con … ha ancora risolto un campo…», «postazione 2 · … · misurata … su …», «Se da allora hai smontato…», «I tuoi frame sono a …°: con …° i frame nuovi non combaciano…» | «arriva col primo plate solve», «misurata …», «i tuoi frame sono a …°» |
| inquadratura: «… frame in … notti · rotazione …° · trascina per spostarla» | «… frame · rotazione …°» |
| due setup: frase di due righe | «Frame con 2 setup: questo progetto è per …» |
| Luna nei criteri: «Stanotte Luna al …%: oltre …° per la banda larga…» | «Luna al …%» |
| seeing: «Seeing tipico di …: 1,6″, dalle tue riprese (simulato). Da 2 a 3 px…» | «Seeing 1,6″» |
| campionamento: «consiglio: bin 2×2 (… px per stella), meno rumore…» / «consiglio: dithering…» | «meglio bin 2×2» / «meglio drizzle» / niente |
| viste: «Dal centro della cupola, come al telescopio» ecc. | «dal centro», «da fuori», «tutto il cielo» |
| salvataggio: «I frame nuovi non combaciano con quelli fatti senza ritagliare o riallineare.» | tolto |
| caricamento, rete, Aladin, criteri vuoti, archivio vuoto, «sotto l'orizzonte»: frasi lunghe | una riga |

### Archivio, Archivio Ricerca, Dashboard
- Testi: tutte le frasi lunghe accorciate a una riga (elenco completo nei diff: ASTAP, criteri vuoti, cartelle; in Ricerca le descrizioni degli oggetti, delle misure, delle fonti, il piede «Ogni mattina alle 07:00 · Codice MPC · Chiavi dei servizi», lo stato vuoto; in Dashboard aurora, Luna, 2026, fuso, buio polare, prima scansione, previsioni, meteo, chiave, «Filtro 5»; tolto «Ore, notti e filtri dell'anno, mese per mese.»; la riga sotto «nessuna ora» non ripete «nessuna ora»).
- Misure: campo di ricerca `al-campo--medio`, ordine `al-tendina--medio` (tolto il 44 px di `.al-tendina.al-arch__ordine`): campo, ordine, viste e Criteri tutti a 40 px.

### Design system
- Nuovi: componenti/RigaElenco (`al-riga-elenco*`), `al-campo--medio`, `al-tendina--medio`, regola telefono per i `--medio` (44 px).
- Classi tolte (nessuno le usa piu'): `al-comune__testo-24`, `al-plan__colonna-15`, `al-plan__colonna-65`, `al-plan__griglia-16`, `al-plan__lista-riga`, `al-plan__riga-32`, `al-plan__riga-34`, `al-plan__riga-82`, `al-plan__riga-83`, `al-plan__riga-84`, `al-plan__riga-9`, `al-plan__strato-35`, `al-plan__strato-40`, `al-plan__strato-52`, `al-plan__testo-108`, `al-plan__testo-112`, `al-plan__testo-114`, `al-plan__testo-29`, `al-plan__testo-31`, `al-plan__testo-32`, `al-plan__testo-33`, `al-plan__tondo-24`, `al-plan__tondo-25`.

## v118 · pulizia (Planner cielo profondo, Dashboard, Archivio, Telaio, Menu, foglio)

### Planner · cielo profondo
| Prima | Ora |
|---|---|
| «Stanotte / Le mie riprese»: PillolaScelta a pillole dentro `al-plan__riga-3` col fondo | PillolaScelta `forma="segmentato"` (come le viste); `al-plan__riga-2` e `al-plan__riga-3` solo `display: flex` |
| «Cosa pianifichi» sul cielo: pillole | `forma="segmentato"` |
| Mostra: Filtri senza altezza (si allungava a 46 px) | `altezza="40px"`; barra in alto `align-items: center`: tutto a 40 px |
| zoom: `al-bottone--icona` (44 px, allungato) | `al-bottone--icona al-bottone--medio` (40 px, nuovo nel design system) |
| pillole scritte a mano `<span class="{{ x.cls }}">{{ x.segno }} {{ x.l }}</span>` (scheda, mesi buoni, «entra», righe della lista) | componenti/Pillola `esito`, `segno`, `testo`, `dimensione` (da `pilEs`: `es`, `dim` ricavati da `cls`) |
| liste pronte: `style="background:{{ x.bg }};color:{{ x.fg }}"` | `aria-pressed="{{ x.sel }}"` su `al-bottone--scelta` |
| «Va bene» dell'inquadratura e della camera: colori in linea | `al-bottone--pieno` (camera: `{{ P.cam.cl }}` = `al-bottone--pieno` / `al-bottone--tenue`) |
| salva: colori in linea | `al-bottone--pieno` + `aria-disabled` |
| bottone Setup e riga «Setup virtuale» col setup virtuale attivo: `box-shadow` / `background` in linea | `data-acceso="true"` (nuovo stato del design system: anello d'accento) |
| JS morto: `seg`, `segC`, `livelliTel`, `pillC` e i `c:` delle scelte, `mostra[].anello/fg/pallino`, `strip.on/l/trk/kx`, `critBtn.on/bg/fg`, `disp.a/b`, `salva.bgC/fgC`, chiavi `viste`, `livelli`, `livelliTel`, `mostra` nel return | tolto |

### Dashboard
| Prima | Ora |
|---|---|
| «pochi progetti»: link scritto a mano con 5 style= («Apri il Planner ↗») | Avviso `tipo="vuoto"` (titolo e testo dai dati, azione «Apri il Planner ↗», `href`) in `al-dash__pochi` |
| 19 style= fissi | classi `al-dash__blocco-14…16`, `al-dash__riga-45…47`, `al-dash__colonna-30/31`, `al-dash__griglia-22`, `al-dash__testo-35/36` |
| JS morto: `months`, `filterRing` (e il suo calcolo), `calOpen`, `calChev`, `calToggle`, `dow` | tolto |

### Archivio
| Prima | Ora |
|---|---|
| link al progetto nelle carte e nell'elenco: `a.al-arch__progetto` (classe senza regola) con 18 dichiarazioni in linea | `al-bottone al-bottone--tenue` (+ `al-bottone--piccolo` sul desktop) `al-arch__progetto` (`--elenco` nell'elenco), parti `al-arch__progetto-nome`, `al-arch__progetto-sub` |
| Archivio Ricerca: `al-ric__imp` (classe senza regola) | tolta |

### Telaio e Menu
- Gli style= fissi nel foglio: classi nuove `al-c-telaio__*` e `al-c-menu__*` (numerate dopo le esistenti). In linea restano solo i valori dai dati.

### Foglio
- Tolte 293 classi che nessuna tavola, componente o script usa piu' (al-c-planner-solare 89, al-plan 49, al-imp 26, al-c-planner-eventi 24, al-c-misure-frame 15, al-arch 14, al-foglio 12, al-sel 12, al-sis 10, al-comune 6, al-dash 6, al-prog 6, al-conf 5, al-stat 4, al-c-riepilogo 3, al-c-scelta-tema 2, al-c-telaio 2, al-piano 2, al-c-card-meteo 1, al-misure 1, al-notti 1, al-plan--eventi 1, al-plan--senza-eventi 1, al-sel2 1). Elenco completo in fondo a questo file. Restano, anche se oggi nessuno le usa, quattro varianti del design system: `al-pannello--in-basso`, `al-barra--spessa`, `al-tendina--rovescio`, `al-riquadro--etichetta`.
- Nuove: `al-bottone--medio`, `.al-bottone[data-acceso="true"]`, `al-dash__pochi`, `al-arch__progetto*`.

## Planner · cielo profondo (v114 → v117)

### Testi
| Prima | Ora |
|---|---|
| «Cerca un oggetto e premi «Pianifica»: il piano si apre sull'immagine di Aladin.» (sotto le linguette) | tolto (v116) |
| «Il cielo in 3D non si carica: serve la rete per il motore di disegno (three.js).» | due casi: «Il cielo in 3D non si disegna: questo browser ha WebGL spento.» / «Il cielo in 3D non si carica: manca il motore di disegno (three.js).» (v116) |
| crediti in basso a destra: «Nell'app: stelle fino a mag 6,5 e i 22 080 oggetti di OpenNGC (Sh2 compreso), nel pacchetto; qui un catalogo ridotto · Via Lattea: d3-celestial · immagini di Aladin dal proxy dell'app» / «· senza rete: restano le stelle disegnate» | tolti: vanno nella pagina **Crediti** (v117) |
| sotto l'immagine di Aladin (desktop e telefono): «Aladin · DSS2 colore, CDS» / «Aladin · … · Northern Sky Narrowband Survey, S. Ziegenbalg, CC BY-NC-SA» | tolto il credito (pagina Crediti); resta solo l'avviso utile «<survey> copre solo <zona>: resta DSS2» (`A.copre`) (v117) |
| «Aladin · carico l'immagine…» | «Carico l'immagine di Aladin…», nella legenda come voce di stato (`imgStato`) (v117) |
| «Aladin non risponde: resta il cielo disegnato» | uguale, nella legenda (`imgStato`) (v117) |
| striscia: «12 sulla carta · Migliori di stanotte», bottoni «Lista», «Nascondi» / «Mostra» | bottone «Migliori di stanotte» col numero, bottone «Nascondi i numeri» / «Mostra i numeri» (v117) |
| intestazione della lista: «Lista sulla carta» + × | tolta: la lista si apre e chiude dal bottone (v117) |
| «Cosa mostrare» (etichetta della riga) | bottone «Mostra» col numero dei livelli accesi; «Cosa mostrare» resta come etichetta per chi non vede (v116) |
| criteri (CieloCriteri): «Direzione nel cielo», «Luna, per il filtro», «Ordina», «Ripristina» | Filtri: «Verso, col buio», «Luna», «Ordina per», «Togli i criteri»; nuovi «Campo del setup», «Altri criteri» (v115) |
| lente nella ricerca | tolta (v115) |
| — | nuovi aria-label: «Ingrandimento» (gruppo − +), «Chiudi i criteri» |

### Classi
| Vecchia | Nuova |
|---|---|
| `al-bottone--cielo`, `al-bottone--vetro` | `al-bottone--tenue` (v115) |
| `al-bottone--cielo-pieno` | `al-bottone--pieno` (v115) |
| `al-bottone--velo` | tolta (v116) |
| PillolaScelta `fondo="cielo"`, `al-scelta--su-cielo`, `al-contatore--su-cielo` | pillole e contatore standard (v115) |
| `al-plan__riga-5` (ricerca a vetro), `al-plan__riga-6` | `al-plan__cerca-riga` + `al-campo al-campo--tondo al-campo--piccolo al-plan__cerca-campo` (v115) |
| `al-plan__strato-4` (Cosa mostrare a metà schermo) | `al-plan__mostra` (v114.1), poi bottone Filtri «Mostra» + `al-pannello al-pannello--sopra al-plan__mostra-pannello` con `al-scelta--colonna` (v116) |
| `al-plan__strato-51` (pannello Mostra, telefono, a vetro) | `al-pannello al-pannello--sopra al-plan__strato-51` (v116) |
| pannelli sul cielo `al-plan__blocco-5`, `colonna-2`, `colonna-37`, `colonna-4`, `colonna-5`, `strato-43`, `strato-44`, `strato-45`, `strato-54`, `strato-6`, `strato-7`, `strato-73`, `strato-74`, `strato-75`, `strato-78` (fondo, colore, angoli, ombra propri) | `al-pannello al-pannello--sopra` + la classe del Planner, che tiene solo posto e misure (v115) |
| `al-plan__strato-9` (zoom in basso a destra) + `al-plan__blocco-8` | `al-plan__zoom` nella barra in alto (v117) |
| `al-plan__strato-12` (striscia in basso) + `al-plan__griglia-2` (numero) | `al-plan__lista-riga` sotto la ricerca, col bottone Filtri (v117) |
| `al-plan__strato-11`, `al-plan__colonna-11`, `al-plan__riga-23`, `al-plan__tondo-7`, `al-plan__testo-73`, `al-plan__strato-55` (crediti) | tolte: pagina Crediti (v117) |
| legenda `al-plan__riga-21` + `al-comune__tondo-10` | `al-legenda__voce` + `al-legenda__pallino` (v114) |
| criteri: classi di CieloCriteri (`al-plan__blocco-38/39`, `colonna-53/58/59`, `griglia-15`, `riga-74/76/77/78`, `testo-98`, `tondo-21/22`, `al-comune__strato-5`) | componenti/Filtri: `al-c-filtri__campi`, `__campo`, `__campo-l`, `__nota`, `__conto` (v115) |
| altre tolte senza sostituta (v115): `al-plan__griglia-1`, `griglia-3`, `riga-59`, `testo-42/43/44/45`, `testo-62`, `testo-62--tel`, `tondo-17/18`, `al-comune__testo-57`, `al-comune__testo-71`, `al-c-telaio__stanotte-sito` | — |
| fondi `var(--cielo-velo)` / `var(--vetro)` + `backdrop-filter` in `al-plan__*` | `var(--carta)`, testo `var(--testo)`, bordo `var(--linea)`; gettoni `--vetro`, `--vetro-bordo`, `--vetro-filtro`, `--cielo-velo` tolti (v116) |

### Elementi
- Tolti: riga di nota sotto le linguette (cielo profondo); crediti in basso (desktop e telefono); striscia «sulla carta» in basso (desktop); zoom in basso a destra; intestazione della lista; lente della ricerca; componente CieloCriteri.
- Spostati: zoom − + nella barra in alto dopo «Mostra»; «Mostra» accanto a «Le mie riprese»; la lista «Migliori di stanotte» sotto la ricerca (si apre dal bottone, sotto c'è il pannello con CieloLista).
- Aggiunti: bottone «Mostra» (Filtri `parte="bottone"`, `etichetta`) con pannello in colonna che si chiude toccando il cielo o scegliendo un oggetto; voce di stato dell'immagine di Aladin nella legenda; three.js nel progetto (`componenti/three.module.min.js`).
- In basso restano solo la legenda (ora larga quanto il cielo, `100% - 36px`) e la barra dell'ora.

## Planner · Sistema solare ed Eventi (componenti PlannerSolare2, PlannerEventi2, v115)
- Testi: «Più sovrapposizione» passa da testo del bottone ad aria-label del contatore; nient'altro.
- Classi: `al-bottone--cielo`, `al-bottone--vetro`, `al-bottone--scelta` → PillolaScelta (radio, segmentato, linguette, risposta, contatore); gli `style=` fissi → classi `al-c-planner-solare__*` / `al-c-planner-eventi__*` (elenco nel CSV `per-claude-code-varianti.csv` e nel foglio, coi commenti). Tolte: `al-c-planner-eventi__blocco-11/14/16`, `al-c-planner-solare__blocco-18/21/29`, `riga-45`, `testo-38/39/46`. Fondi a vetro → carta (v116).
- Elementi: nessuno tolto; si rifanno nel prossimo passo (Sistema solare, poi Eventi).

## Pagina Crediti (nuova, v117)
- Elementi: pagina `Crediti.dc.html` (Telaio, `pagina="Crediti"`): tre gruppi (Il cielo e le immagini, Dati e servizi, Programmi), ogni voce con nome e link, chi la fa, a cosa serve nell'app. Voce «Crediti» nel menu Altro (desktop e telefono, componenti/Menu).
- Classi nuove: `al-crediti`, `al-crediti__intro`, `__gruppo`, `__voce`, `__nome`, `__chi`, `__uso`; usa `al-pannello`, `al-pannello__titolo`, `al-solo-voce`.

## Archivio › Ricerca (v112 → v113)
### Testi
| Prima | Ora |
|---|---|
| titolo «Ricerca» a vista, «Oggetti di ricerca», «Gli oggetti ripresi per la ricerca, con quello che i servizi ne hanno fatto. Curve di luce, misure e MPEC arrivano da MPC, AAVSO, ExoClock e TNS…» | titolo solo per chi non vede «Archivio · Ricerca»; sotto «oggetti ripresi per la ricerca · servizi · curve, misure e MPEC arrivano dai servizi» |
| «Nessun oggetto di ricerca, ancora.» + «Quando il Piano della notte riprende una variabile… l'oggetto compare qui…» + «Apri il Piano della notte» | Avviso vuoto standard (testi nei dati della tavola) |
| «Codice d'osservatorio e importazioni», «Codice d'osservatorio MPC · Cima Ekar», «Chiavi dei servizi», «cosa è arrivato dai servizi e quando» | riga in fondo «Codice MPC · Cima Ekar · …» + «ultime importazioni oggi alle 07:12, tutte arrivate» (o «AAVSO non risponde, …», «nessuna importazione ancora») + Finestra «Dettagli» |
| «AstroLog chiede ai servizi… Le chiavi di AAVSO e TNS stanno in…» | «… Il codice MPC si scrive in Impostazioni › Siti, le chiavi di AAVSO e TNS in …» |
| «ripresi per la ricerca, dal più recente», «Tipo», «Oggetti», «… oggetti» | ordine «Dal più recente» (tendina «Ordine»), viste «Elenco»/carte («Vista»), criteri «oggetto», «tipo», «stato», «servizio», ricerca «Cerca: SS Cyg, 2026 XB12…» |
### Classi
| Vecchia | Nuova |
|---|---|
| `al-ric__testa`, `al-ric__titolo`, `al-ric__intro` | testa dell'Archivio (`al-arch__riga-3`, `al-arch__ordine`, `al-tendina al-tendina--tondo`), `h1.al-solo-voce` |
| `al-ric__filtri`, copia di `al-scelta` | componenti/Filtri + `al-campo al-campo--tondo al-campo--piccolo` |
| `al-ric__carta`, `al-ric__carta-t`, `al-ric__carta-testa`, `al-ric__griglia` | componenti/Carta in `al-arch__centro-1`, `a.al-ric__carta-apri` |
| `al-ric__lista`, `al-ric__riga`, `al-ric__voce`, `al-ric__voce-d`, `al-ric__voce-n` | `al-arch__centro-3`, `al-arch__riga-apri`, `al-ric__elenco-righe` |
| `al-ric__legenda`, `al-ric__legenda-voce`, `al-ric__legenda-segno` | `al-legenda`, `al-legenda__voce`, `al-legenda__pallino` |
| `al-ric__vuoto`, `al-ric__vuoto-t`, `al-ric__vuoto-x` | Avviso `tipo="vuoto"` (`al-vuoto*`) |
| `al-ric__avviso` | Avviso `tipo="riga"` |
| `al-ric__codice`, `al-ric__codice-nota`, `al-ric__codice-valore`, `al-ric__link` | `al-ric__piede`, `al-ric__piede-codice` + Finestra |
| `al-pillola*` scritte a mano | componenti/Pillola |
| linguette scritte a mano (`al-scelta--linguette`) | PillolaScelta `forma="linguette"` |
### Elementi
- Aggiunti: ordine, viste carte/elenco, Finestra larga col dettaglio (curva o misure), riga dei servizi in fondo con Finestra «Dettagli»; stato «nessun risultato».
- Tolti: introduzione lunga, blocco «Codice d'osservatorio e importazioni» in pagina (ora nella Finestra), foto nelle carte (solo nome e pillola).

## Archivio (v112)
- Testi: nessuno cambiato nella tavola (le linguette prendono le voci dai dati).
- Classi: `al-arch__viste`, `al-arch__vista`, `al-arch__vista-parola` → PillolaScelta `forma="segmentato" ruolo="radio" icone` (`al-scelta__icona`, `al-scelta__parola`); linguette a mano → PillolaScelta `forma="linguette"`.
- Elementi: nessuno tolto o aggiunto.

## Dashboard (v111, v111.1)
### Testi
| Prima | Ora |
|---|---|
| Luna della notte: «Senza Luna fino alle 00 · Luna al 62% dalle 00» (due pezzi ripetuti) | una frase: «Senza Luna fino alle 00, poi Luna al 62%» (e le altre forme, vedi porting v111.1) |
| riga di descrizione sotto ore e pillola (vista Notte, stato normale) | tolta |
| righe dei progetti (telefono): «… di … · transito … · … dalla Luna · ore …» | da RigaProgetto: «fatte di obiettivo · transito · luna dalla Luna · ore» (stessa sostanza, scritta dal componente) |
### Classi
| Vecchia | Nuova |
|---|---|
| `al-dash__griglia-7`, `al-dash__griglia-18`, `al-dash__griglia-13(--tel)`, `al-dash__riga-27`, `al-dash__riga-40`, `al-dash__provvisorie-tel`, `al-ore-provvisorie(--non-trovate)` | componenti/RigaProgetto (`al-riga-progetto*`) |
| `al-dash__tondo-10(--tel)`, `al-dash__tondo-11` | componenti/Anello (`al-anello*`) |
| `al-dash__pillola-9/10/10--anno-prima`, `al-dash__griglia-20`, `al-comune__riga-42/43/49` | componenti/Mesi (`al-mesi*`) |
| `al-dash__pillola-2`, `al-dash__pillola-12` | componenti/Pillola |
| `al-dash__tondo-1` (segni ! e ?) | Pillola `forma="segno"` |
| `al-dash__tondo-3` (↗) | `al-bottone al-bottone--tenue al-bottone--icona` |
| altre tolte senza sostituta: `al-comune__blocco-10`, `colonna-20`, `riga-31/41/48`, `strato-2`, `testo-35/46`, `tondo-9/10`, `al-dash__colonna-16`, `strato-1/2`, `testo-37`, `tondo-6/16`, `al-plan--a-destra`, `al-notti__barra-posa` | — |
### Elementi
- Tolta la riga di descrizione sotto il valore (stato normale). Il resto uguale, rifatto coi componenti.

## Impostazioni e Modulo (v109)
- Testi: nessuno tolto; il gruppo «Sito» prende l'etichetta dal componente.
- Classi: `al-imp__riga-18`, `al-imp__riga-40`, `al-imp__pillola-1`, `al-imp__riga-30` → PillolaScelta `ruolo="radio"`. Modulo: suggerimenti `al-bottone--scelta al-bottone--piccolo` → PillolaScelta `misura="piccola"` dentro `al-c-modulo__sugg`.
- Elementi: nessuno tolto o aggiunto. Il resto delle Impostazioni si porta nel suo passo.

## Componenti condivisi
- **Filtri**: prop `etichetta` del bottone (v116); gruppi con `forma`, `ruolo`, `misura`, `nota`, `campi`, `tendina`; props `piede`, `conto` (v115). Testo «Ripristina» → «Togli i criteri».
- **PillolaScelta**: forme contatore, risposta, interruttore; opzioni `icona`, `pallino`, `pallinoBordo` (v110–v112); tolto `fondo="cielo"` (v115); nuova classe `al-scelta--colonna` via prop `classe` (v116).
- **Avviso**: tipo vuoto con `href`, `azione2`, `href2` (v110–v112).
- **Menu**: voce «Crediti» (v117).
- **Nuovi**: Anello, RigaProgetto, Mesi (v110); tolto CieloCriteri (v115).

---

## Elenco · classi tolte dal foglio in v118 (nessuno le usava)

`al-arch__blocco-14` `al-arch__blocco-3` `al-arch__campo-riga` `al-arch__centro-4` `al-arch__colonna-10` `al-arch__colonna-13` `al-arch__colonna-8` `al-arch__griglia-1` `al-arch__pillola-1` `al-arch__strato-1` `al-arch__testo-13` `al-arch__testo-13--forte` `al-arch__tondo-1` `al-arch__tondo-2` `al-c-card-meteo__blocco-2` `al-c-misure-frame__colonna-5` `al-c-misure-frame__pannello` `al-c-misure-frame__riga-10` `al-c-misure-frame__riga-11` `al-c-misure-frame__riga-12` `al-c-misure-frame__riga-13` `al-c-misure-frame__riga-15` `al-c-misure-frame__riga-16` `al-c-misure-frame__riga-17` `al-c-misure-frame__riga-18` `al-c-misure-frame__riga-3` `al-c-misure-frame__riga-4` `al-c-misure-frame__segmentato` `al-c-misure-frame__testo-3` `al-c-misure-frame__tondo-4` `al-c-planner-eventi__blocco-2` `al-c-planner-eventi__blocco-3` `al-c-planner-eventi__blocco-4` `al-c-planner-eventi__blocco-5` `al-c-planner-eventi__blocco-6` `al-c-planner-eventi__blocco-8` `al-c-planner-eventi__centro-2` `al-c-planner-eventi__colonna-3` `al-c-planner-eventi__colonna-6` `al-c-planner-eventi__griglia-1` `al-c-planner-eventi__griglia-2` `al-c-planner-eventi__griglia-3` `al-c-planner-eventi__riga-5` `al-c-planner-eventi__riga-8` `al-c-planner-eventi__riga-9` `al-c-planner-eventi__riquadro-1` `al-c-planner-eventi__strato-1` `al-c-planner-eventi__strato-2` `al-c-planner-eventi__testo-14` `al-c-planner-eventi__testo-7` `al-c-planner-eventi__testo-9` `al-c-planner-eventi__tondo-1` `al-c-planner-eventi__tondo-2` `al-c-planner-eventi__tondo-3` `al-c-planner-solare__blocco-10` `al-c-planner-solare__blocco-11` `al-c-planner-solare__blocco-12` `al-c-planner-solare__blocco-13` `al-c-planner-solare__blocco-14` `al-c-planner-solare__blocco-15` `al-c-planner-solare__blocco-2` `al-c-planner-solare__blocco-3` `al-c-planner-solare__blocco-4` `al-c-planner-solare__blocco-5` `al-c-planner-solare__blocco-6` `al-c-planner-solare__blocco-7` `al-c-planner-solare__blocco-8` `al-c-planner-solare__blocco-9` `al-c-planner-solare__centro-1` `al-c-planner-solare__centro-2` `al-c-planner-solare__centro-3` `al-c-planner-solare__centro-5` `al-c-planner-solare__centro-6` `al-c-planner-solare__centro-7` `al-c-planner-solare__colonna-1` `al-c-planner-solare__colonna-11` `al-c-planner-solare__colonna-12` `al-c-planner-solare__colonna-13` `al-c-planner-solare__colonna-14` `al-c-planner-solare__colonna-15` `al-c-planner-solare__colonna-17` `al-c-planner-solare__colonna-2` `al-c-planner-solare__colonna-3` `al-c-planner-solare__colonna-5` `al-c-planner-solare__colonna-6` `al-c-planner-solare__colonna-7` `al-c-planner-solare__colonna-9` `al-c-planner-solare__griglia-1` `al-c-planner-solare__griglia-2` `al-c-planner-solare__griglia-5` `al-c-planner-solare__pillola-1` `al-c-planner-solare__riga-1` `al-c-planner-solare__riga-10` `al-c-planner-solare__riga-11` `al-c-planner-solare__riga-12` `al-c-planner-solare__riga-13` `al-c-planner-solare__riga-14` `al-c-planner-solare__riga-16` `al-c-planner-solare__riga-17` `al-c-planner-solare__riga-18` `al-c-planner-solare__riga-19` `al-c-planner-solare__riga-2` `al-c-planner-solare__riga-23` `al-c-planner-solare__riga-25` `al-c-planner-solare__riga-27` `al-c-planner-solare__riga-28` `al-c-planner-solare__riga-29` `al-c-planner-solare__riga-3` `al-c-planner-solare__riga-33` `al-c-planner-solare__riga-34` `al-c-planner-solare__riga-35` `al-c-planner-solare__riga-36` `al-c-planner-solare__riga-37` `al-c-planner-solare__riga-4` `al-c-planner-solare__riga-6` `al-c-planner-solare__riga-8` `al-c-planner-solare__riga-9` `al-c-planner-solare__riquadro-1` `al-c-planner-solare__riquadro-2` `al-c-planner-solare__riquadro-3` `al-c-planner-solare__riquadro-4` `al-c-planner-solare__strato-1` `al-c-planner-solare__strato-10` `al-c-planner-solare__strato-11` `al-c-planner-solare__strato-12` `al-c-planner-solare__strato-2` `al-c-planner-solare__strato-3` `al-c-planner-solare__strato-4` `al-c-planner-solare__strato-5` `al-c-planner-solare__strato-6` `al-c-planner-solare__strato-7` `al-c-planner-solare__strato-8` `al-c-planner-solare__strato-9` `al-c-planner-solare__testo-1` `al-c-planner-solare__testo-13` `al-c-planner-solare__testo-14` `al-c-planner-solare__testo-20` `al-c-planner-solare__testo-25` `al-c-planner-solare__testo-27` `al-c-planner-solare__testo-3` `al-c-planner-solare__tondo-1` `al-c-planner-solare__tondo-2` `al-c-planner-solare__tondo-4` `al-c-riepilogo__blocco-7` `al-c-riepilogo__griglia-5` `al-c-riepilogo__riga-14` `al-c-scelta-tema__riga-1` `al-c-scelta-tema__riga-2` `al-c-telaio__centro-1` `al-c-telaio__colonna-4` `al-comune__colonna-11` `al-comune__colonna-12` `al-comune__griglia-2` `al-comune__riga-19` `al-comune__testo-27` `al-comune__tondo-6` `al-conf__blocco-14` `al-conf__colonna-20` `al-conf__colonna-21` `al-conf__riga-14` `al-conf__testo-8` `al-dash__blocco-5` `al-dash__pillola-1` `al-dash__pillola-7` `al-dash__riga-36` `al-dash__riga-42` `al-dash__riga-44` `al-foglio` `al-foglio__carta` `al-foglio__fermo` `al-foglio__fila` `al-foglio__griglia` `al-foglio__nota` `al-foglio__palco` `al-foglio__palco--alto` `al-foglio__stretto` `al-foglio__telaio` `al-foglio__telefono` `al-foglio__testa` `al-imp__anello` `al-imp__anello--scelto` `al-imp__blocco-11` `al-imp__blocco-15` `al-imp__blocco-18` `al-imp__blocco-23` `al-imp__colonna-10` `al-imp__colonna-11` `al-imp__colonna-19` `al-imp__colonna-20` `al-imp__colonna-24` `al-imp__colonna-25` `al-imp__nina-blocco-3` `al-imp__nina-cella` `al-imp__nina-cella--banda` `al-imp__nina-cella--camera` `al-imp__nina-cella--nascosta` `al-imp__nina-cella--prima` `al-imp__nina-cella--tel` `al-imp__riga-14` `al-imp__riga-31` `al-imp__riga-32` `al-imp__riga-33` `al-imp__riga-35` `al-imp__riga-36` `al-imp__testo-6` `al-misure__riga-2` `al-notti__blocco-4` `al-piano__riga-12` `al-piano__riga-4` `al-plan--eventi` `al-plan--senza-eventi` `al-plan__angolo` `al-plan__avviso-pulsante` `al-plan__avviso-pulsante--segno` `al-plan__blocco-22` `al-plan__blocco-22--tel` `al-plan__carta-colonna` `al-plan__carta-colonna--mesi` `al-plan__cielo` `al-plan__cielo--tel` `al-plan__colonna-3--tendina` `al-plan__etichetta-mosaico` `al-plan__fasce` `al-plan__fasce-banda` `al-plan__fasce-banda--astronomico` `al-plan__fasce-banda--civile` `al-plan__fasce-banda--nautico` `al-plan__fasce-banda--notte` `al-plan__fasce-lettera` `al-plan__fasce-lettera--forte` `al-plan__fasce-lettera--sotto` `al-plan__fasce-scala` `al-plan__fasce-scala--alto` `al-plan__fasce-scala--mezzo` `al-plan__fasce-scala--pavimento` `al-plan__linguetta` `al-plan__linguetta--barra-aperta` `al-plan__linguetta--corrente` `al-plan__linguetta--ritirata` `al-plan__maniglia` `al-plan__messaggio-centro` `al-plan__pallino` `al-plan__pallino--menu` `al-plan__pannello-ricerca` `al-plan__pannello-ricerca-tel` `al-plan__riga-18--piccola` `al-plan__riga-4--setup` `al-plan__riga-4--tel` `al-plan__riquadro-sopra` `al-plan__riquadro-sopra--virtuale` `al-plan__salvato` `al-plan__scheda-sopra` `al-plan__sezione-tel` `al-plan__sezione-tel--mesi` `al-plan__stelle-cella` `al-plan__stelle-nota` `al-plan__strato-1--fuoco` `al-plan__strato-71--copiabile` `al-plan__testo-53--nota-setup` `al-plan__testo-60--tel` `al-prog__blocco-3` `al-prog__blocco-4` `al-prog__centro-3` `al-prog__tondo-10` `al-prog__tondo-11` `al-prog__tondo-2` `al-sel2__blocco-1` `al-sel__blocco-1` `al-sel__blocco-14` `al-sel__blocco-18` `al-sel__blocco-7` `al-sel__centro-7` `al-sel__colonna-20` `al-sel__griglia-3` `al-sel__riga-25` `al-sel__riga-35` `al-sel__riga-37` `al-sel__testo-38` `al-sel__tondo-2` `al-sis__griglia-14` `al-sis__griglia-15` `al-sis__griglia-16` `al-sis__griglia-17` `al-sis__testo-28` `al-sis__tondo-2` `al-sis__tondo-3` `al-sis__tondo-5` `al-sis__tondo-8` `al-sis__tondo-9` `al-stat__centro-11` `al-stat__centro-9` `al-stat__colonna-9` `al-stat__riga-23`

## v138 — componenti di base
- Avviso: segno con `data-segno` (ok / avviso / manca) e `data-fondo`; Carta: `data-tono` (carta / protagonista) e `data-formato`; Mesi: `data-st` (passato / corrente / futuro); CieloNotte: classi del mese `{{ m.cl }}` su barra ed etichetta; SceltaTema: stati da `aria-checked` / `aria-disabled`; Cerca: `data-velo`, `data-fondo`, `data-segno`, `aria-selected`; Planner Cielo senza carta: modi con PillolaScelta, righe con `data-incerto`.
- Le chiavi usate come `font-size:{{ x }}` danno `var(--t-…)`, mai `'NNpx'`: controllo.py lo verifica (errore «testo fuori scala nel codice»).

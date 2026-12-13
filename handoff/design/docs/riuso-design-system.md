# Riuso: le pagine sul design system

Resoconto del 12/12/2026, dopo la v109. Fonte: lettura delle tavole (markup e foglio) pagina per pagina, con un controllo a mano dei casi dubbi. I numeri vengono da una ricerca nelle tavole: sono un ordine di grandezza, si confermano quando si lavora la pagina.

## La regola

Il design system (pagine/Sistema.dc.html, «Token, telaio e mattoni») e' la fonte. Un pezzo che si ripete sta nel design system come componente o come classe del foglio; le pagine lo usano, non lo riscrivono. Se manca, prima si aggiunge al design system, poi si porta su tutte le pagine. Niente componenti nuovi per variazioni piccole: una variante (prop o modificatore) del pezzo che c'e'.

Fuori da questo lavoro: le tavole del plugin (Opzioni NINA, Ricerca NINA, Stanotte NINA, componenti Nina*). Imitano l'interfaccia di N.I.N.A., non quella di AstroLog.

## Cosa c'e' gia' nel design system

Componenti: Carta, Pillola, PillolaScelta (pillole, segmentato, linguette, spunta, risposta, interruttore), Avviso, Finestra, Scheletro, Luna, Ripresa, BarraFiltri, CardMeteo, CalendarioNotti, Striscia, Modulo, Filtri, Cerca, Menu, Telaio, Riepilogo, Avanzamento, Quartili, piu' quelli di una pagina sola (CieloCriteri, CieloLista, CieloNotte, MisureFrame, PlannerEventi2, PlannerSolare2, SezioneServizi, DaConfermare, SceltaTema).

Classi del foglio: bottoni (`al-bottone` e varianti, compreso il tondo ↗: `al-bottone--tenue al-bottone--icona`), campi (`al-campo`), riquadro dei valori (`al-riquadro`), vetro sul cielo.

Nel design system ma disegnati a mano, senza componente: «Riga con anello», «Anello e barre dell'anno», «Legenda e grafici», «Scheda della notte», «Riga della notte». Il design system stesso disegna il ↗ con una classe sua (`al-sis__tondo-2`) invece del bottone standard.

## Cosa manca nel design system (da aggiungere prima)

| Pezzo | Oggi | Proposta |
|---|---|---|
| Anello | a mano in Dashboard, Progetti, Sistema, Attrezzatura, Planner; dentro Avanzamento | componente **Anello** (valore, misura, colori o segmenti, testo dentro); Avanzamento lo usa |
| Riga del progetto | a mano in Dashboard (desktop e telefono), Progetti, Piano della notte, Sistema | componente **RigaProgetto** (anello, nome, posa, barra dei filtri, fatte di obiettivo, ore provvisorie) |
| Contatore − / + | a mano: Planner 7, PlannerSolare2 6, CieloCriteri 1; in arrivo nel Piano (frame per giro) | **PillolaScelta forma="contatore"** oppure classe `al-contatore`: valore in mezzo, − e + con stato spento |
| Testa della pagina | 9 pagine con un titolo `h1` a classe propria, tutte nascoste a vista | nessun pezzo nuovo: la classe `al-solo-voce` che c'e' gia' (il titolo a vista lo mostra il Telaio) |
| Legenda | a mano in 9 punti (Dashboard, Meteo, Planner 6, Sistema, Archivio Ricerca, SezioneServizi) | classe `al-legenda` + `al-legenda__voce` (pallino, nome, valore) |
| Grafico dei mesi | Dashboard e Statistiche, varianti vicine in Sistema e Misure dei frame | componente **Mesi** (barre per mese, l'anno prima tratteggiato) |
| Stato vuoto | testo e titolo a mano in 19 punti (Impostazioni 6, Piano 3, Dashboard 2, Notti 2…) | **Avviso tipo="vuoto"** (titolo, testo, azione facoltativa) |
| Scelta in elenco | `al-bottone--riga` con `role="option"` in Planner, PlannerEventi2, PlannerSolare2 (setup, corpi, oggetti cercati) | **PillolaScelta forma="risposta"**, che c'e' gia' (righe intere, una scelta, testo sotto) |
| Scelte sul cielo | Planner «Cosa mostrare», «Vista», livelli: bottoni vetro fatti a mano | **PillolaScelta fondo="cielo"** (vetro, pallino di colore, piu' accese insieme) |
| Barra di avanzamento semplice | a mano (Attrezzatura, Piano, Planner, Avanzamento) | classe `al-barra` (binario + riempimento) |

## Pagina per pagina

Legenda: **CS** = scelta scritta a mano; **Pil** = pillola di stato a mano; **Car** = carta a mano; **Fin** = finestra o foglio a mano; **Vuo** = stato vuoto a mano; **↗** = tondo ↗ con classe propria; *in linea* = stili fissi in `style=`.

### Dashboard
- Anello e riga del progetto a mano (desktop e telefono) → Anello, RigaProgetto.
- Barra a segmenti dei progetti a mano → BarraFiltri.
- Pil 8 (verdetto, valori) → Pillola.
- ↗ 13 con `al-dash__tondo-3` → bottone standard.
- Legenda 2, grafico dei mesi, anello dei filtri → Legenda, Mesi, Anello.
- Vuo 2; 19 stili in linea.

### Impostazioni
- CS: 14 gruppi copiano a mano il markup di PillolaScelta (`al-scelta__voce`: sezioni, lingua, «per nome / coordinate», dove sono le cartelle, obiettivo, tempi) → dc-import PillolaScelta. (I 10 gruppi con l'anello sono gia' fatti nella v109.)
- Campi, unita' ed errori sotto il campo scritti a mano (circa 28 righe d'errore) → Modulo o una classe `al-campo__errore` comune.
- Vuo 6 → Avviso vuoto. 20 stili in linea.
- Risultati della ricerca di un luogo: elenco a due righe → PillolaScelta «elenco».

### Planner
- CS 25: `al-bottone--scelta` a mano (modi, livelli, confronto, sensori, schemi, priorita'), viste a icona, «Cosa mostrare» sul vetro → PillolaScelta (anche «cielo»).
- Scelte in elenco (setup, oggetti cercati) → PillolaScelta «elenco».
- Car 17 (pannelli di Crea, schede, liste) → Carta (sul cielo: Carta tono vetro, da aggiungere se manca).
- Fin 5 (Setup virtuale, Mosaico, fogli sul telefono) → Finestra.
- Contatore 7 → Contatore. Legenda 6. Interruttori 3 a mano → PillolaScelta interruttore.
- Avvisi a mano 10 (stato dell'inquadratura, errore del cielo) → Avviso riga.

### PlannerEventi2 e PlannerSolare2 (componenti del Planner)
- CS 9 + 11, scelte in elenco, Fin 3 + 3, contatore 6, interruttori 2, avvisi 5 + 2.
- 238 e 286 stili fissi in linea: sono i due pezzi piu' lontani dal foglio. Prima il foglio (come la v94 per il Planner), poi i componenti.

### Piano della notte
- CS 7 copiano PillolaScelta (notti, giorni, modi, schede) → dc-import. Postazioni come radio e come elenco → PillolaScelta.
- Criteri come caselle a mano → PillolaScelta «spunta».
- Fin 5 (editor del blocco, conferme) → Finestra. Pil 3 → Pillola. Vuo 3. Avvisi 6 → Avviso.
- Riga del progetto nelle proposte → RigaProgetto.

### Progetti
- Riga del progetto con anello e barra a mano → RigaProgetto.
- Linguette che copiano PillolaScelta → dc-import.
- Conferma «finisci / elimina» (v107) scritta a mano → Avviso riga con azione.
- Pil 2, ↗ 2 gia' standard, 30 stili in linea.

### Meteo
- Pil 7 → Pillola. Modelli in menu (`menuitemradio`, desktop e telefono) → Menu o PillolaScelta.
- Legenda 1.

### Notti
- Linguette che copiano PillolaScelta → dc-import. Righe elenco premibili a mano → va bene cosi' (e' la riga della notte: da mettere nel design system come «Riga della notte»).
- ↗ 4 con `al-notti__tondo-1` → bottone standard. Vuo 2.

### Archivio
- Viste a mano (`al-arch__vista`, due volte) → PillolaScelta.
- Campo di ricerca a mano → classe `al-campo` con icona, uguale ovunque (anche Progetti, Selezione, Planner).

### Archivio Ricerca (v102, mia)
- Carte a mano (`al-ric__carta`) → Carta. Filtri e lista: copia di PillolaScelta e scelta in elenco → dc-import.
- Legenda della curva, testa della pagina, Vuo 1.

### Selezione dei frame
- CS 5: viste (radio senza classe, solo stili), zoom (`al-sel__tondo-3`), opzioni di menu → PillolaScelta.
- Avvisi 5, testa della pagina, 10 stili in linea.

### Statistiche
- Scelta della vista sul telefono a mano (solo stili) → PillolaScelta. Pil 3. Grafico dei mesi → Mesi.

### Attrezzatura
- Barra d'uso a mano → `al-barra`. Testa della pagina. Avviso 1.

### Da confermare
- Pil 2 → Pillola. Esito «confermato» a mano → Avviso riga. 11 stili in linea.

### Primo avvio
- Bortle a mano (`al-avvio__centro-5`) → PillolaScelta. Pil 5 (segni dei passi) → Pillola o Avviso «passi». Testa, Vuo 1, 10 stili in linea.

### Misure dei frame
- Testa della pagina; il resto passa da MisureFrame (vedi sotto).

### Sistema (il design system)
- Deve usare i pezzi che mostra: ↗ standard, Anello, RigaProgetto, Mesi, Legenda appena esistono. Oggi 6 carte e 23 stili in linea suoi.

### Torre di controllo
- Nessun componente: 94 stili fissi in linea, finestra, avviso e stato vuoto a mano. Da rifare sul design system (Carta, Avviso, Finestra, Pillola, PillolaScelta).

### Planner Cielo senza carta
- Modi a mano (`al-plan__riga-90`) → PillolaScelta; campo di ricerca; 3 avvisi a mano.

### Componenti che a loro volta riscrivono altri componenti
- MisureFrame: visibilita' (radio a stili), tessere e righe premibili; 6 stili in linea.
- Riepilogo: linguette a mano (`al-c-riepilogo__colonna-2`) → PillolaScelta linguette; ↗ 2 propri.
- Striscia: linguette a mano (giorni) → PillolaScelta linguette.
- SceltaTema: accenti a mano → PillolaScelta (con pallino colore).
- Modulo: tipi a mano → PillolaScelta.
- CieloCriteri: contatore e interruttore a mano.
- SezioneServizi: interruttore e legenda a mano.
- Menu, Telaio, CardMeteo: 12, 14 e 1 stili in linea.

## Fatto
- v137: scala degli spazi e degli angoli; classi di impaginazione (294 classi di struttura sostituite).
- v136: al-interno, al-separato, al-titolo-pagina, al-testata-pagina, al-testata.
- v135: scala dei testi (11 dimensioni, classi al-testo); 835 classi di pagine e componenti ricondotte alla scala.
- v134: Avanzamento `forma="riga"`; Torre con Avviso, PillolaScelta, al-legenda, Finestra (89 → 37 classi proprie). Mancano un titolo di pagina e una testata di carta standard.
- v133: TesseraMisura (da MisureFrame) ed Eventi (da Meteo); Torre di controllo rifatta coi componenti; controllo del riuso (classi solo di una pagina).
- v132: Torre di controllo, stili e stati nel foglio. Schermate del plugin N.I.N.A. lasciate col plugin.
- v131: Sistema sui pezzi standard; aggiunti `al-pillola--avviso` e i segni `al-segno--buona/non-adatta/neutra/spenta`.
- v130: Primo avvio su Pillola e stati nel foglio.
- v129: Selezione dei frame su `al-vista`, `al-bottone--tondo`, tendine `--medio`; testi al dato.
- v128: Da confermare su Pillola (esiti nuovi scelta, contorno, contorno accento) e stati nel foglio. Piano della notte lasciato a Claude Code.
- v127: Attrezzatura, stati nel foglio.
- v126: Meteo e CardMeteo su Pillola e stati nel foglio.
- v125: Statistiche; nuovo `al-vista` (scelta della vista), anche in MisureFrame.
- v124: Notti, Riepilogo, MisureFrame su bottoni standard e stati nel foglio.
- v123: Impostazioni e SezioneServizi su Pillola, `al-bottone--medio`, stati nel foglio.
- v122: Progetti su Pillola, Avviso, `al-bottone--medio`, `al-bottone--tondo` (nuovo), `al-pannello` per il menu «⋯».
- v121: Sistema solare ed Eventi su Pillola, `al-bottone--medio`, `al-bottone--riga[aria-pressed]`, Avviso riga.

- v119: RigaElenco; lista del Planner a colonna; testi di una riga su tutte le pagine portate.
- v117: Planner cielo profondo, comandi in alto; pagina Crediti.
- v116: Planner, «Mostra» a scomparsa con al-scelta--colonna; niente piu' fondi a vetro.
- v115: Planner finito (niente vetro, Criteri = Filtri, elenchi, pannelli, PlannerSolare2 e PlannerEventi2).
- v114: Planner, prima parte (scelte, contatori, legenda).
- v113: Archivio › Ricerca rifatta coi pezzi dell'Archivio.
- v112: Archivio e Archivio › Ricerca portati.
- v111: Dashboard portata (righe dei progetti, anello dei filtri, mesi, pillola in testa, segni, ↗).
- v110: aggiunti al design system Anello, RigaProgetto, Mesi, PillolaScelta contatore e cielo, Avviso vuoto, al-legenda, al-barra.

## Ordine proposto

1. Design system: aggiungere i pezzi che mancano (tabella sopra), ciascuno con le sue varianti, nella pagina Sistema.
2. Pagine, una alla volta, nell'ordine Dashboard, Archivio, Planner, Progetti, Impostazioni, poi le altre: ogni pezzo a mano diventa il pezzo del design system; tolte le classi che non servono piu'.
3. Per ogni passo una sezione nel porting per Claude Code, come per il foglio.

Cosa cambia a schermo: dove due copie oggi differiscono di poco (un colore, un pixel, l'anello d'accento delle Impostazioni), dopo sono uguali. Lo segno pagina per pagina.

## Stati e colori (v138)
Un componente non calcola colori di stato: passa lo stato in un attributo e la regola nel foglio sceglie il colore. Esempi in Avviso, Carta, Mesi, SceltaTema, Cerca.

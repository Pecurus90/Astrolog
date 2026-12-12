# 0052 -- I progetti dalla prima lettura

**Stato:** in vigore; accettata, 6/12/2026 (passo 44.1; Marco 27/10 e 6/12). Contratto: `planner.md`,
"Progetti dall'archivio"; `archivio.md`, "Le decisioni".

## Contesto

Chi arriva ha gia' un archivio, con lavori finiti e lavori in corso. L'Archivio e' la vetrina del
lavoro finito; un progetto nasce nel Planner. Design (tavola v72, DECISIONI 130-131, 286-291) chiede
una volta, dopo la prima scansione, quali oggetti ripresi sono finiti; DECISIONI 2622, che li
creava finiti da soli con obiettivo = ore fatte, e' superata.

## Decisione

- **Chi entra**: ogni coppia oggetto + setup senza progetto con un frame letto nella **prima
  lettura** -- il primo gesto dell'utente con una cartella letta fino in fondo, chiuso in tutte le
  sue cartelle (`pipeline_scans.gesture`, `pipeline_frames.created_at` entro il suo `ended_at`
  piu' tardo). Fuori i mosaici (un campo solo ne dividerebbe i pannelli) e i corpi mobili. Le ore
  sono tutte quelle della coppia, contate come quelle di un progetto.
- **Quando**: a prima lettura chiusa e cielo finito (niente in attesa di ASTAP, nomi, gruppi):
  prima gli oggetti si stanno ancora nominando e un'inquadratura nascerebbe vuota.
- **Le risposte**: «Finito» si scrive (`project_offer_answers`, chiave oggetto e setup, in
  `risposte.json`) e la coppia resta in Archivio; «In corso» e' un progetto
  (`projects.origin = first_reading`), con l'obiettivo vuoto. Un progetto e un Finito insieme:
  vince il progetto. Eliminato il progetto, la coppia si chiede di nuovo. «Decido dopo» e' un
  timbro (`offers_later_at`): toglie le carte e il conto, la sezione resta chiusa; «Riapri» lo
  toglie. Nel conto di Da confermare la sezione vale una domanda (tavola 317).
- **L'inquadratura dai frame risolti**: centro mediano (l'ascensione retta sul cerchio), angolo
  medio assiale (Mardia & Jupp, *Directional Statistics*, 2000, 9.3), un campo, 20% come N.I.N.A.
  L'angolo del progetto e' meno quello del WCS (CROTA2), modulo 180: gli spigoli di 3 frame veri
  di 2 setup coincidono entro 1/10 000 del campo. Un frame specchiato o senza angolo, il campo del
  setup non misurato, un frame che uscirebbe dal campo: niente inquadratura, i frame contano per
  nome e nessuna ora fatta si perde; la si fissa nel Planner.
- **L'Archivio**: un progetto aperto toglie i frame che tiene (solo quelli del suo setup) da righe,
  conti, criteri e finestra dell'oggetto (`counts.ALONE`); finito, tornano. I mosaici confermati
  restano nella loro riga. `project_frames` si riscrive intero a ogni giro: un trigger toglierebbe
  la freschezza (ADR 0048) ogni volta, quindi la toglie il suo scrittore quando cambiano i frame
  tenuti da un progetto aperto; `projects` ha i suoi trigger.

## Conseguenze

- Un file sparito e tornato e' un frame nuovo, fuori dalla prima lettura.
- Un database ricostruito da `risposte.json` rilegge tutto in una prima lettura: i Finito
  tornano, le coppie senza risposta si chiedono di nuovo.
- Durante ogni lettura successiva col cielo in corso la domanda tace e torna a cielo chiuso.
- Filtri nuovi, durata dei frame e anteprima dell'inquadratura si danno nel Planner (44.2), il
  posto unico per creare e completare un progetto; il gesto «E' un progetto in corso» su un oggetto
  dell'Archivio aspetta la tavola di Design.

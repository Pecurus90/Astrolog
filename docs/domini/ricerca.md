# La Ricerca: le regole di ogni tipo -- contratto

Il dettaglio di cio' che il Piano della notte propone nella linguetta Ricerca. Le regole comuni
(linguette, flip nelle serie, conflitti, fonti) stanno in
[`piano-della-notte.md`](piano-della-notte.md); cio' che va al plugin in
[`notte-col-plugin.md`](notte-col-plugin.md) par. 4 e 6.

## I minimi delle binarie a eclisse

Passo 44.6.2, `spine/research_minima.py`, `spine/research_exposure.py`, `research/binaries.py`.

- **Fonti**: l'ora dagli elementi di Kreiner aggiornati a Cracovia (`EPHEM.TXT`), non da VizieR
  J/AcA/54/207 fermo al 2004: contro 22 minimi misurati dal 2022 lo scarto mediano e' 13 minuti
  invece di 122. Posto, magnitudini e durata dell'eclisse dal GCVS (VizieR B/gcvs, prima il CDS
  poi lo specchio di Harvard). Fuori chi non ha errori noti, magnitudini o, se EA, la durata. Si
  scarica col pulsante della Ricerca, poi da solo ogni mese (Marco, 24/12/2026).
- **Ordine**: prima chi ha l'ultimo minimo misurato piu' vecchio, dove la misura serve di piu'; a
  pari anno il piu' alto (Marco, 24/12/2026; per i minimi supera la regola 7).
- **Blocco**: mezza eclisse (a contatto un quarto di periodo, almeno 1 h) piu' due volte
  l'errore della previsione; le EA con 30 minuti di base per lato, fino a 60 dove notte, cielo
  e flip lo permettono; mai meno di un'ora per ramo. Intero o niente: non si taglia, non si
  sposta (`fixed_hour`), e un piano salvato segue la previsione di oggi.
- **Cielo**: buio della banda larga, altezza minima e bordi del sito. La Luna non esclude: la
  fotometria e' differenziale, e il fondo sta nel conto del segnale.
- **Filtro**: V (dal nome), poi L, trasparente o a colori, poi G, poi R (AAVSO, *Guide to CCD/CMOS
  Photometry* 2022, p. 22 e 109), solo fra quelli della ruota di N.I.N.A.; a colori
  l'OSC passa dal posto che il plugin userebbe (L, taglio UV/IR, vuoto), anche prima del suo primo frame.
- **Posa**: dal punto zero, FWHM e rumore dei frame misurati del setup con quel filtro (almeno
  10, mono, bin 1): sotto il 65% del tetto (AAVSO 3.3.7), fra 10 e 300 s, almeno 50 frame
  sull'evento; una stella troppo luminosa o con segnale sotto 20 volte il rumore resta fuori.
  Senza frame misurati 60 s al massimo, con un avviso. Niente dither ne' autofocus nella serie.

# 0050 -- I giudizi di gruppo scritti per frame

**Stato:** superato da ADR 0059 (1/1/2027: nessuna pagina li leggeva); accettata, 29/11/2026 (passo 40.9; Marco 29/11: "5% sulle migliori"). Costruisce i
giudizi che ADR 0022 e ADR 0045 lasciavano al passo 40; vale ADR 0039 dove supera ADR 0022.

## Contesto

ADR 0022 elenca i giudizi del frame contro la notte e l'oggetto: fuoco, SNR, HFD, FWHM contro il
limite del setup. Nessuno era costruito, nemmeno nel vecchio. Due decisioni scritte divergevano sul
fuoco: ADR 0022:75 e DECISIONI.md:2138 col 5% sulle migliori (N.I.N.A.), DECISIONI.md:71 coi 2,5 Qn.

## Decisione

- **Dove**: `pipeline_frame_judgments`, derivata, piu' giudizi per frame; la riscrive
  `pipeline/frame_judgments.py` a fine giro di Behind e di `group` (una notte cambiata). Solo light
  originali, misurati, con un oggetto. Nessuna pagina la legge ancora: lo schermo al porting, la
  selezione al 40.1.
- **Gruppo**: l'oggetto nel gruppo DSPX delle regole fra frame (setup, filtro, posa, guadagno,
  offset, binning), per notte per i giudizi della notte, a notti unite per quelli dell'oggetto: due
  setup nella stessa notte non si mescolano. Sotto 10 valori tace (ADR 0022, scelta di Marco).
- **Fuoco peggiore**: HFD oltre il 5% del 10° percentile della notte (N.I.N.A.,
  `AutofocusAfterHFRIncreaseTrigger`, Default = 5), scelta di Marco del 29/11.
- **SNR basso per la notte e per l'oggetto**: PSF SNR sotto mediana - 2,5 Qn; **HFD alta per
  l'oggetto**: sopra mediana + 2,5 Qn (ADR 0039).
- **Al limite del setup**: FWHM strettamente sotto F, con F = diffrazione e pixel in quadratura
  (ADR 0039, `optics_limits.py`, lo stesso numero della scheda del setup) invece di
  max(2 x scala, Airy) di ADR 0022:69. FWHM e F sulla scala risolta del frame, lo stesso metro
  sui due lati; la scheda del setup resta sulla scala nominale. Con F oltre 3″ il setup non si
  giudica e non si scrive niente (ADR 0022:69-70).
- **Le fasce 2/3/4/5″** di ADR 0022 non si scrivono: Design ha tolto le pillole (DECISIONI.md:71).

## Conseguenze

- DECISIONI.md:71 va corretta per il fuoco: richiesta in `handoff/per-design.md`.
- I testi a schermo e il "perche'" del non giudicabile li decide Marco al porting.

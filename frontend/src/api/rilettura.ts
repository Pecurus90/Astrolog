// Mentre la scansione mette i frame nelle notti le pagine si rileggono: non al ritmo della scansione.
// Fuori da Notti.tsx, o chi la legge si porterebbe dietro tutta la pagina.
export const MENTRE_LEGGE_MS = 15000
// ms between scan status reads while the pipeline runs: the spine and the scans list
export const MENTRE_GIRA_MS = 1500
// ms after the last key before a search asks: one request per word, not per key
export const ATTESA_DELLA_PAROLA_MS = 250

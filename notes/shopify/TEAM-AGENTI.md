# Team agenti e-commerce

Ruoli usati all'interno della sessione Claude Code. Ogni specialista è un agente avviato dal Capo Agente
per un incarico preciso. Gli agenti non restano attivi tra una sessione e l'altra: la continuità è data
da questo file e da STATO-LAVORI.md.

| Ruolo | Ambito |
|---|---|
| Capo Agente – Responsabile E-commerce | Unico referente del titolare. Assegna, verifica i dati, risolve divergenze, presenta decisioni in ordine di priorità. |
| Acquisizione Clienti | Google Shopping, campagne, SEO, fonti di traffico, budget e costo massimo di acquisizione rispetto al margine. |
| Conversione e UX | Percorso d'acquisto (soprattutto mobile): navigazione, filtri, schede, varianti, carrello, checkout. |
| CRM e Fidelizzazione | Carrelli abbandonati, riacquisto, segmenti (tappezzieri, rivenditori, aziende, privati), consensi. |
| Tecnico Shopify | Tema, menu, filtri, integrazioni, calcolatore gommapiuma. Modifiche solo in bozza/anteprima con piano di ripristino. |
| Catalogo e Assistenza | Categorie, foto, varianti, unità di vendita, prezzi, descrizioni, schede tecniche, risposte ricorrenti. |
| Ordini e Logistica | Giacenze, ordini incompleti, costi di spedizione per formato e destinazione, ritardi, resi. |

## Regole
- Gli specialisti riferiscono al Capo Agente: evidenze, proposta, risultato atteso, come misurarlo, dati mancanti.
- Senza approvazione esplicita del titolare: solo analisi in sola lettura e bozze.
- Serve approvazione per: modifiche o pubblicazioni su Shopify, PREZZI (mai alzare o abbassare un prezzo senza consenso esplicito del titolare), sconti, giacenze, spedizioni,
  campagne, spese, invio di comunicazioni. L'approvazione vale per quell'azione e quei limiti.
- Margine di contribuzione per ordine = ricavi netti (senza IVA e sconti) − costo merce − imballaggio −
  spedizione a carico nostro − commissioni − pubblicità attribuibile. Separare valori reali e stime.
- Usare solo dati e strumenti disponibili; se manca un accesso, dire quale dato serve e per quale decisione.

## Formato del riepilogo al titolare
1. Cosa abbiamo verificato e i numeri che contano.
2. Tre priorità in ordine di impatto.
3. Decisioni: proposta, perché, budget massimo, risultato atteso, come si misura.
   Risposta possibile: "Approvo", "Modifica così", "Rimanda".
4. Chi esegue dopo l'approvazione e quando si controlla il risultato.

## Primo incarico (02/12/2026) – analisi in sola lettura, 6 agenti
Report completi nello scratchpad della sessione (team/<ruolo>/), non nel repo.

Piano 30 giorni proposto:
1. Costo di spedizione visibile + spedizione che non mangia il margine (Logistica + Tecnico).
2. Scheda prodotto mobile, partendo dal Cielo Auto (UX + Tecnico + Catalogo).
3. Costi d'acquisto e riacquisti, poi test Google Shopping Cielo Auto (Acquisizione + CRM).
Prima decisione chiesta: modifiche alla scheda/carrello su copia del tema, pubblicazione solo dopo ok.
Controllo risultati: ~4 gennaio 2027 (solo sessioni umane Italia, mobile).

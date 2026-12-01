# Stato lavori Shopify – da riprendere

Ultimo aggiornamento: 30/11/2026

## Fatto
- Installate in `.claude/skills/` le skill e-commerce: nexscope (Shopify + generiche), visual copywriting,
  40RTY shopify-admin-skills, Shopify AI Toolkit (`shopify`, `ucp`).
- Audit "agentic readiness" dello store: punteggio iniziale 62/100.
- Tema live: link WhatsApp del pulsante flottante corretto (+39) e tariffa di spedizione nel JSON-LD
  portata a 15 € (consegna 24/48h). Pubblicato.
- Assegnata la categoria Shopify a 619 prodotti Actona che ne erano privi (0 prodotti attivi senza categoria).
- Preparata l'anteprima degli attributi (colore, materiali, tessuto…): 1.625 valori su 717 prodotti,
  file `anteprima-attributi-prodotti.xlsx` inviato in chat. Nulla ancora scritto su Shopify.

## Da fare (in sospeso)
1. FATTO 01/12: scritti 476 attributi ad affidabilità alta (colore, materiale mobili, tessuto, materiale,
   materiale hardware, rivestimento). Bloccati 341 valori su tavoli/tavolini/comodini/scrivanie/consolle:
   Shopify non abilita quei campi per quelle categorie via API (definizioni 'shopify' non modificabili).
   Da verificare nell'admin se compaiono tra i "metafield di categoria". Righe gialle (affidabilità media) ancora da fare.
   Per scriverli: rigenerare l'anteprima con `infer_attrs.py` (servono i prodotti scaricati di nuovo),
   abilitare le definizioni metafield standard della categoria, creare i metaobject con
   `taxonomy_reference` e poi `metafieldsSet`.
2. 100 prodotti analizzati con descrizione troncata (chiamata rifiutata): rifare il download completo.
3. A mano nell'editor tema: link WhatsApp nel footer -> `https://wa.me/393382007281`
   (anche barra annunci, ora disattivata).
4. A mano: incollare la nuova informativa spedizioni (24/48h, 15 € IT / 20 € UE / 40 € resto del mondo).
5. Altri punti audit: codici a barre/GTIN assenti, `llms.txt`, schema Organization (contatti, sameAs vuoti),
   possibile JSON-LD doppio con l'app Plug-in SEO, email di contatto diverse tra footer e policy.

## Prossima sessione
- Amazon: l'utente vuole aiuto per vendere su Amazon. Skill escluse in precedenza perché non Shopify:
  si possono installare quelle Amazon di nexscope-ai/eCommerce-Skills e nexscope-ai/Amazon-Skills.
- "Vediamo altro": riprendere la lista qui sopra.
- Ricerca nuovi clienti B2B: SAP sconsigliato per lead generation (è un ERP). Proposta: CRM leggero
  (HubSpot/Pipedrive/Zoho) + lista mirata di tappezzieri, sellerie, cantieri nautici, carrozzerie,
  contract/hotel, arredatori (Google Maps, Registro Imprese per ATECO, LinkedIn, fiere).
  Valutare un ERP solo se serve integrare magazzino/ordini/fatture tra Shopify e Amazon.
- Fornitore crociere (MSC, Royal Caribbean): iscrizione al portale fornitori resta "da accreditare" finché
  un buyer non avvia la qualifica. Da fare: messaggio in inglese ai buyer (Supply Chain / Sourcing, area
  hotel-interni-refit), verificare quali articoli hanno certificazione IMO FTP Code / MED, lista di
  allestitori navali e ditte di refit italiane come canale alternativo.
  Contatti da preparare: Costa Crociere (Genova, gruppo Carnival: portale solo su invito del buyer),
  TUI Cruises (Amburgo, 50% Royal Caribbean), AIDA (gruppo Carnival), Meyer Werft e Fincantieri (allestitori).

## Audit catalogo completo (01/12/2026) — punteggio 60/100
Priorità: 1) prezzo Fusore per Colla 4.500 € (errore?) e prezzi incoerenti nelle famiglie (Teorema 2.600/2.500);
2) 619 Actona non pubblicati su Google/Meta; 3) giacenze finte (100/50 fisse) sul 94%; 4) testo collezione
Promozioni ("sconti dal 50%") a rischio Omnibus; 5) collezione Gommapiuma su Misura non pubblicata (404), redirect
Moquette Car/Naval; 6) 13 famiglie duplicate (28 pagine); 7) costi d'acquisto mancanti (884) o = prezzo (137);
8) foto 500px (323) / <3 foto (251); 9) 25 prodotti con misure nel titolo senza varianti; 10) pesi, SKU duplicati, testi.

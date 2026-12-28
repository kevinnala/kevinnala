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

### Fatto il 01/12/2026 (dopo l'audit)
- Fusore per Colla: il prezzo di 4.500 € è CORRETTO (macchinario grande). Corretto il peso: da 0,2 kg a 150 kg.
- Pubblicati i 619 prodotti Actona e le 11 collezioni Actona su Google & YouTube e su Facebook & Instagram.
- Pubblicata la collezione Gommapiuma su Misura (Negozio online + Google + Meta).
- Riscritti il testo e la SEO della collezione Promozioni: tolto "sconti dal 50%", per il rischio Omnibus.
- Sistemati 14 redirect: 6 catene ora puntano direttamente alla destinazione finale; catalogo-vowalon
  porta a /collections/ecopelle; le 3 tende sartoriali portano a /collections/tendaggi; velcro asola,
  adesivo Termik (verso colla-alta-temperatura-4-kg), YKK 40 mm e filato titolo 30 vanno ai prodotti giusti.

### Ancora da fare (servono dati o decisioni dell'utente)
1. FATTO: Moquette Car e Naval non sono più in vendita (restano archiviate). Redirect: Car -> /collections/automotive-1, Naval -> /collections/nautica-1. Giacenze azzerate (Car 7 varianti da 100 a 0, Naval da 100 a 0, motivo: correzione).
2. Prezzi incoerenti nelle famiglie di prodotti: Teorema 2.600/2.500, Crono, Rudy, Divano File.
3. Giacenze: il 94% ha valori fissi finti (100/50). Servono le giacenze reali.
4. Costi d'acquisto: 884 mancanti e 137 uguali al prezzo di vendita.
5. Foto: 323 piccole (500px) e 251 prodotti con meno di 3 foto. 22 prodotti usano foto prese da Amazon/eBay: verificare i diritti.
6. 25 prodotti hanno le misure nel titolo ma non hanno varianti di misura.
7. 13 famiglie duplicate (28 pagine) da unire, con redirect 301.
8. 194 pesi da sistemare, 23 SKU duplicati, testi boilerplate o copiati.
9. Circa 27 redirect di lampade e paralumi puntano ai divani, quelli di tappeti/moquette ai tessuti. Taglierina Bosh/Bosch.
10. Da fare a mano: link del footer (policy) e WhatsApp, incollare l'informativa spedizioni.
11. Attributi: 341 bloccati su tavoli e simili, più quelli ad affidabilità media.
12. Amazon: in attesa di 3 risposte (stato dell'account, quali prodotti, FBM o FBA). Lista lead B2B. Contatti con le compagnie di crociera.

### Ricontrollo con 6 agenti (01/12/2026)
Esito: tutto a posto su pubblicazione (619 Actona e 1.055 attivi su tutti i canali) e sui 506 redirect, nessuno rotto né in catena.
Correzioni fatte: 4 oscuranti con tessuto Acrilico → Poliestere; Lisbona Fintapelle, tolto tessuto "Pelle";
tolto "Legno di quercia" su Seaford (scaffale, libreria), Wilma 101 e Palmdale, dove è solo un effetto rovere;
Prolunga Southampton colore Grigio → Marrone; Divina Plain e Belgravia Velvet: categoria → Tessuto;
Piedi in Plastica: opzione COLORE → Altezza; collezione Promozioni rinominata "IN EVIDENZA DEL MESE"
(nessun prodotto è scontato); Gommapiuma, testo e SEO accorciati.
FATTO: descrizioni Texas (beige), Spencer (3 colori reali) e Sylvia 115 (base nero opaco, 5 colori). FATTO: pesi materasso Catalani 40, graffatrice 4, punti serie 80 1,7, forbici e velcro 0,1 kg , pouf Atena e Rudy 18 kg, taglierina Bosch 8 kg, aghi 50 g. FATTO: 80 kg su 27 letti Ariel Italia (141 varianti). FATTO: 150 kg su 26 divani Ariel Italia che pesavano 0 (Rudy, compreso Rudy Divano Town, a 200 kg; Actona invariati).
Da decidere/servono dati: descrizione del Fusore (testo da hobby, servono le specifiche); peso 0 sui letti (Amos, Celine, Panerai…)
e su 10 articoli (materasso Catalani, pouf, taglierina Bosch, graffatrice, punti, forbici, aghi, velcro);
immagine "promozione speciale" della collezione; Palmdale, seconda finitura troncata (rimandato dall'utente; colore impostato a Marrone + Nero); descrizioni Actona
in contraddizione: Madison, opzione Size 1/2.

### Redirect sistemati (01/12, sera)
- 27 lampade/paralumi (compresa lampada-eresia) -> /collections/complementi-actona (il negozio non vende più lampade).
- 5 tappeti archiviati -> /search?q=tappeto (non esiste una collezione Tappeti; i tappeti attivi sono Harmony, Macramè, Cosy, Verona).
- moquette, moquette-glamour, -dolcevita, -eros -> /products/moquette-oceania.
- taglierina-bosch e taglierina-bosh -> entrambi /products/taglierina-bosch-kit-completo.
- In corso: riscrittura delle descrizioni duplicate (divani, tessuti auto, tappeti, oscuranti, bastoni), con verifica prima di pubblicarle.
- FATTO: 59 descrizioni duplicate riscritte e verificate da agenti. Backup dei testi vecchi in scratchpad/desc_backup.json (non nel repo).
  Rudy Town tiene il testo Rudy; Teorema Cottolino ha un testo nuovo; Crown e Jazz descritti come tessuti; Azur 37 indica 5 colori.
- FATTO: "Stralis Shangai" rinominato "Shanghai" (titolo, testo, SEO; handle invariato). Divano Logan (doppione) archiviato,
  con redirect alla scheda LOGAN ENVOL con misure. Cooper Single archiviato (non più in vendita), con redirect ad accessori-per-tende.
- FATTO: Teorema unificato su TEOREMA cm 185-225-265 Envol (2.600 €, 19 foto); "Teorema Divano - Envol" archiviato + redirect. NOTA: la scheda tenuta non entra nella collezione automatica DIVANI & LETTI (regola non leggibile via API): aggiungere la condizione dall'admin.
- Foley e Vega NON sono doppioni: i codici fornitore sono diversi. Vega tondo 90 "da salotto" ha il piano in vetro: rinominato
  "Tavolino da salotto Vega tondo 90 con piano in vetro", corretto un refuso. Foley caffè tondo 80: tolta una riga vuota nei materiali.
  Roger e Vivi: 4 articoli diversi. FATTO: colore aggiunto ai titoli (Roger Grigio / Roger Beige / Vivi Beige - struttura grigia / Vivi Sabbia - struttura nera); Vivi beige: tolti ~25 punti vuoti; Vivi sabbia: peso da 0,1 a 5,6 kg come la gemella, corretto FSC.
- Crono Pastel (2.800 €) e Divano File (3.000 € contro File con Balza 2.150 €): servono i prezzi giusti dall'utente.
- FATTO: cuscini in gommapiuma, 22 pagine unite in 3 prodotti attivi (seduta 150 varianti, schienale 90, pallet/panche/dondoli 90), prezzi verificati (0 differenze), stessi 12 canali, collezione gommapiuma automatica ok, 22 vecchie archiviate + 22 redirect verificati.
  Backup in scratchpad/cuscini_backup.json. FATTO Bullette: unite in "Bullette per Tappezzeria" (8 varianti Finitura × Formato, stessi prezzi, 12 canali), 8 vecchie archiviate, 16 redirect (anche liste-*/chiodini-*). Backup scratchpad/bullette_backup.json. Tolto il tag refuso BULETTE. Tutte le 8 varianti ora "continua a vendere se esaurito".
- FATTO: alt text sistemato su 48 file immagine (vuoti, codici colore, un prompt AI rimasto su Lisbona); backup scratchpad/alt_backup.json. Elenco foto_da_rifare.csv: 277 prodotti (219 con meno di 3 foto, 155 con foto < 800px, 1 da Amazon/eBay: pisa).
- Vowalon (14 collezioni confrontate con vowalon.eu): nessun colore mancante nel negozio. TOLTI i colori fuori catalogo
  Peri avocado 016044, noce 016045, uva 016047 e Pasco moka 021605, con le loro foto (backup scratchpad/vowalon_rimossi_backup.json).
  FATTO: prezzo unico Pisa 26,00 € (31 colori, prima 16,00/25,64) e Pavona 55,00 € (13 colori, prima 44,00/54,94).
  FATTO: schede tecniche Vowalon corrette (Pisa, Prestige, Puria Basic/Linen, Pasco, Padova Plus, Amalfi). Backup scratchpad/vowalon_desc_backup.json. Pisa ora >200.000 Martindale (valore attuale Vowalon). Padova Plus: tolta la nautica; productType "Similpelle per nautica e arredamento" lasciato così (decisione utente).
- SKU (controllo su 5.433 varianti): 361 duplicati. 338 sono copie archiviate di cuscini e bullette (normale). 23 sono articoli diversi:
  velc01-09 (asola/uncino), ARL-POLYPVC650-* (250/300 cm), "100" (cianacrilato vs Panda Celeste). FATTO: 23 codici resi unici (velcNN-UNC, ARL-POLYPVC650-300-*, Panda Celeste) e 3 codici aggiunti (Catalani x2, rete nautica 160). Codici proposti in
  scratchpad/sku_duplicati.csv, in attesa dell'ok. 3 varianti senza SKU (materasso-catalani x2, rete-nautica 160 cm).
- FATTO: attributi ad affidabilità media, 113 valori scritti su 67 prodotti (55 colori, 57 materiali mobili, 1 rivestimento), verificati. 12 scartati perché il testo non li conferma più (es. solo "effetto rovere"). 128 valori su 66 prodotti bloccati da Shopify per categoria (tavoli da pranzo, tavolini, comodini, scrivanie). Log: scratchpad/attr/media_write_log.json.
- Foto ufficiali Actona/Bosch/YKK/Tenax: nessuna aggiunta. Actona: foto solo nel portale rivenditori (shop.actonagroup.com). Bosch: sito bloccato dalla rete della sessione. Tenax e cerniera YKK: prodotto non identificato con certezza. YKK Snad: foto ufficiale solo 350 px, tolta. Inviata all'utente la lista scatti (scratchpad/lista-scatti-foto.xlsx).
- FATTO: Foley 80x80 unificato ("Tavolino da caffè Foley 80x80" H000025540 archiviato, redirect alla pagina con 2 finiture).
  Il sito ACT Distribuzione mostra la stessa foto per entrambi.
- IN CORSO: immagini generate (scheda prodotto + misure) per i prodotti con poche foto o foto piccole, dalla foto esistente e dai dati
  della scheda. Script in scratchpad/genscripts/make_cards.py. Rete dell'ambiente: aggiunti cdn.shopify.com e shopify-staged-uploads.
- FATTO: collezione TAPPETI creata (automatica, tipo prodotto = Tappeto, 5 prodotti), pubblicata su negozio/Google/Meta; i 5 redirect dei vecchi tappeti ora portano lì.
- FATTO: "Graffatrice Omer" rinominata "Graffatrice Omer Becco Corto".
- FATTO: Crono e Crono Punzonata uniti in "Crono Vera Pelle" (handle crono), opzione Finitura Liscia/Punzonata a 178 €, con le foto di entrambe; Crono Punzonata archiviato + redirect; descrizione corretta (prima diceva "punzonata" anche per la liscia).
- DA DECIDERE: Boris + Boris Bison come varianti: serve il nome del rivestimento della versione standard.
- Regole Google: le immagini aggiuntive possono contenere grafica, ma non info del negozio o inviti all'azione. Tolta la fascia
  "Ariel Italia · Assistenza WhatsApp" dalle immagini generate (make_cards.py); l'agente sostituisce quelle già caricate.
- IN CORSO: audit di conformità Google Merchant Center con 5 controllori + verifica (dati prodotto, immagini, sito/policy, prezzi/promo, contenuti limitati).
- FATTO: audit regole Google Merchant (scratchpad/audit-google-merchant.xlsx): 5 problemi gravi, 15 medi, 10 lievi.
  Gravi: 41 immagini principali < 500 px (obbligo dal 31/01/2027); ~22 immagini principali con loghi/watermark di terzi o screenshot;
  ~16 principali che sono campionari/disegni/solo tessuto; ragione sociale/indirizzo/telefono diversi tra footer, recapiti e note legali;
  FAQ spedizione 12,50 € in ogni scheda ma tariffa Shopify 15 €.
- IN CORSO (02/12): correzioni Google approvate: prima foto Actona = mobile intero; titoli maiuscoli/asterisco; foto IA con stellina Gemini; descrizione materasso Aloe; nomi colore al posto dei numeri (103 prodotti). Ripreso dopo riavvio anche il caricamento immagini scheda/misure.
- 02/12: spedizione decisa 15 € (Italia). Tariffa Shopify già 15/20/40; policy senza 12,50. FAQ scheda prodotto (templates/product.json) corretta a 15 € e pubblicata (02/12).
- 02/12 FATTO: Actona prima foto = mobile intero su 79 prodotti (solo riordino). Titoli maiuscoli/asterisco corretti su 27 prodotti (handle invariati). Foto Gemini staccate: 2 Lodi + 1 Naxos 130 (file restano in Contenuti > File). Morella-Roger senza stellina, lasciata. Descrizione materasso Aloe senza frasi mediche.
- 02/12 FATTO: nomi colore "Nome + codice" su 1.444 valori di 99 prodotti (solo productOptionUpdate; varianti/prezzi invariati). 102 valori restano numerici: oscuranti (Rumba 24, Soundproof 21, Kairo 24, Plain 25, Manhattan 12, Maldivas 22, Lanzarote 7), Voyager Plain, Barbados, e alcuni con foto variante sfalsata (Eagle/Ilios 2, Velvet 2006, Cross, Chester, Memory, Bahama, Korsyka, Loneta, Rumba). Servono foto campioni o nomi fornitore.
- 02/12 FATTO: card "scheda" (247) e "misure" (32) caricate in fondo alla galleria, senza fascia negozio. 29 prodotti saltati per descrizione troppo povera.
- 02/12 FATTO (Decisione 1, approvata due volte): pubblicato il tema "Ariel Italia — Bozza scheda e carrello mobile" (199253983558).
  Barra d'acquisto fissa su mobile, spedizione 15 € in scheda e carrello (impostazione unica "Ariel – Spedizione"),
  colori in griglia, WhatsApp +39, validazione calcolatore. Tema precedente 199155253574 conservato per ripristino.
  Controllo risultati ~4/01/2027 (mobile Italia, solo umani). Da fare: link WhatsApp senza 39 nella descrizione Cordoba Luxe.
- 02/12: costi d'acquisto. Il titolare conferma che l'ultimo costo del gestionale è IVA compresa: caricamento v4 (costo/1,22) in corso.
  Prezzi di vendita MAI modificati senza consenso esplicito.
- 02/12: costi d'acquisto v4 (ultimo costo gestionale /1,22, netto IVA) caricati su 946 varianti, verificati 946/946 senza discrepanze (~71% del fatturato 12 mesi coperto). Nessun prezzo di vendita modificato.
- 02/12: link WhatsApp senza prefisso 39 corretto in 15 descrizioni di similpelle (Cordoba Luxe + 14), verificato da Shopify.
- 02/12: il titolare ha chiesto di accantonare: prezzi graffette INOX (restano invariati) e richiesta dati (listino corriere, peso rotoli, costo gommapiuma, codici Cartex). Non riproporre salvo sua richiesta.
- 03/12: Search Console: ~97% dei 404 erano URL delle lingue rimosse (/de /nl /fr /es /it-de /it-es). Creati 7.236 redirect verso la versione italiana (import Shopify, 0 errori). Da misurare: 404 in Search Console nelle 4-6 settimane. In attesa conferma titolare per ~12 prodotti/pagine eliminati.
- 04/12: analisi Amazon (sola lettura): candidati = cielo auto rotoli 10/20/30/60 m + tagli 3-4 m su Amazon.it; estero solo tagli fino a 4 m (Francia mercato più promettente). Dettagli e CSV nello scratchpad della sessione, non nel repo. Account Seller Central in verifica.
- 08/12: gommapiuma su misura acquistabile. Creato prodotto "Gommapiuma su misura" (non in elenco, solo Negozio online), varianti Elastica/Rigida, venduto a peso: 1 unità = 10 g a 0,11 € IVA incl. (= 9 €/kg + IVA del calcolatore, densità 40). Tema: calcolatore in snippet riusabile con campo Pezzi, "Aggiungi al carrello" e finestra di conferma obbligatoria (misure + "non restituibile", art. 59 lett. c Cod. Consumo); nel carrello quantità bloccata e mostrata come peso; template product.su-misura. PUBBLICATO 08/12 con ok titolare dopo prova su copia "PROVA gommapiuma su misura" (199548731718, eliminabile). Foto prodotto = foto gommapiuma a fogli. Template su-misura assegnato. Verificato sul sito vivo. Test completo ok (2 x 54x71x15 rigida = 4,61 kg, 50,71 €). Da proporre: frase su prodotti su misura nella politica di rimborso.
- 04/12 Amazon: il connettore ufficiale Amazon Selling Partner per Claude funziona solo per gli USA, quindi si lavora a mano con fogli preparati da Claude. Account Amazon.it in buono stato; in sospeso l'indirizzo per i resi e i documenti IVA. Carta Visa sostituita con l'Amex dal titolare.
  Formati decisi: pacchetti 2-3-4 m (Italia ed estero) e rotoli 10/20/30/60 m (solo Italia). SKU Amazon ricavati da quelli del sito (ARL-CA-<cifre finali>-<n>M, ARL-CAR<m>-<cifre finali>).
  Marchio Ariel Italia registrato: valutare il Registro dei marchi Amazon prima dell'esenzione GTIN. Fogli di preparazione e margini nello scratchpad, non nel repo.
  Aperti: prezzi Amazon (decide il titolare), larghezza del vellutino, costo spedizione per pacchetto, categoria Amazon.
- 04/12 Amazon (seguito): imballo pacchetti = cartone 50x30x20, 1,5 kg (4 m), che per Amazon è "fuori misura piccolo". Logistica di Amazon in Italia conviene solo se il proprio corriere costa più di circa 9,30 € a pacco; dal magazzino italiano verso DE/FR/ES (EFN) circa in pari, quindi no. USA solo con FBA + spedizioniere sdoganato (marchio USPTO, account Nord America): rimandato.
  In attesa del tariffario GLS (Italia + UE) per il collo 50x30x20 1,5 kg. Carta e conto: Amex attiva, conto corrente in verifica; creazione annunci bloccata finché la carta non è convalidata (fino a 24 h).
- 09/12 Amazon: DECISO dal titolare di vendere AL METRO (quantità = metri, un unico pezzo), non a pacchetti. Prezzi al metro uguali al sito (nido d'ape/vellutino e scamosciato) e spedizione 15 € a ordine pagata dal cliente. Spedizione con GLS (la Logistica di Amazon non va bene per la vendita al metro). SKU al metro: ARL-CA-<cifre finali SKU sito>-M.
  Verifica account Amazon completata (Azioni 0). Tipologia proposta da Amazon: "Tessuto". Prossimi passi: primo annuncio grigio chiaro nido d'ape al metro, modello di spedizione 15 € a ordine, poi file in blocco per gli altri colori. In attesa del tariffario GLS.
- 08/12: frase "prodotti su misura esclusi dal recesso" approvata per la Politica di rimborso; non modificabile via API (manca permesso write_legal_policies): inserita dal titolare 08/12, verificata sul sito.
- 09/12: analisi Search Console 3 mesi (solo dati aggregati qui): clic fermi ~150-200/settimana, impressioni +25% (set->nov), posizione media da 8,5 a ~10. Metà dei clic sono ricerche del marchio. Leve: cielo auto (~3.400 impr. pos 7-10, CTR 2%), stelle recensioni negli snippet prodotto (54k impr., CTR 2,4%), colla gommapiuma (pos 4-6, CTR 1,3%), Panda 141 (~1.650 impr. pos 9-10). Incoerenza larghezza cielo auto: collezione 145 cm, prodotto 152 cm, titolare dice 140. Proposte inviate, in attesa ok.
- 09/12 FATTO (approvato 1-2-3-4, larghezza cielo auto 152 cm): collezione cielo auto riscritta come guida (metri per tipo auto, come si applica, colla, FAQ) + SEO 145->152; prodotto Tessuto Cielo Auto orientato ad "acquisto al metro" con link alla guida. Titoli/descrizioni Google aggiornati su 13 schede (colle, punti inox, Panda, cellula chiusa, C2, anelli, bastoni); nessun prezzo cambiato. Creata collezione manuale "Tessuti Sedili Fiat Panda 141" (5 prodotti, negozio+Google+Meta) con link dalle 2 schede Panda principali. Tema: guida lunga sotto i prodotti (snippet ariel-collection-intro + sezione ariel-collection-guide) pubblicata 09/12 con ok titolare, verificata (cielo auto, Panda 141; collezioni senza guida invariate). Recensioni: app Judge.me da installare a cura del titolare. Backup testi in scratchpad/seo.
- 09/12: confermato dal titolare: ordini al metro spediti in un unico pezzo (FAQ cielo auto corretta così).
- 10/12: Merchant Center nov: 9,3K approvati, 10 non approvati, 4 limitati, qualità negozio "ottimo". Da export prodotti: 1 foto variante vuota (tinta unita), 1 prodotto con peso 0 su tutte le varianti, 1 articolo creato a mano in MC, 1 prodotto archiviato preso dal sito, feed doppio IT+EN per l'Italia. FATTO con ok titolare: foto vera sulle 2 varianti con immagine vuota + scheda come prima foto; peso 1,2 kg sulle 16 varianti (come stessa famiglia). Nessun prezzo cambiato. A cura titolare: eliminare articolo manuale in MC, togliere lingua EN per Italia nell'app Google & YouTube.
- 14/12: su richiesta titolare creato e pubblicato nuovo prodotto "Levante – Similpelle Trapuntata a Rombi per Nautica" (rinominato da articolo fornitore), 5 colori, 65 €/m IVA incl., 6 foto (una per colore), negozio+Google+Meta, collezioni NAUTICA e SIMILPELLE. Inventario non tracciato; peso 1,2 kg/m stimato; costo d'acquisto da inserire. Lavoro INP mobile (tema di prova 199689797958) sospeso, nessuna modifica fatta.
- 17/12: su richiesta titolare creato e pubblicato "Tessuto Fiat Panda 141 Trekking", 28 €/m, stesse impostazioni degli altri tessuti Panda 141 (140 cm, 1,5 kg/m, vendibile anche a scorte zero), foto del titolare, tutti i canali come gli altri Panda, collezioni AUTOMOTIVE, Tessuti Sedili Auto e Tessuti Fiat Panda 141. Verificato sul sito. In sospeso: ok a pubblicare la correzione del menu mobile (tema di prova 199689797958, apertura menu ~163 -> ~122 ms).
- 17/12 FATTO (ok titolare): correzione menu mobile pubblicata sul tema live 199253983558 (assets/global.js: altezza schermo letta prima delle modifiche, scrittura solo se cambia). Verificata sul sito: menu si apre; apertura media ~142 ms (prima ~163, tema di prova ~122). Da fare: "Convalida correzione" INP in Search Console; controllo esito ~metà gennaio. Tema di prova 199689797958 eliminabile dal titolare.
- 19/12 Smedo: 24 varianti colore con codice cartella (Col. 02–38), foto per colore + cartella, descrizione/SEO aggiornate. Prezzo invariato.
- 22/12 Guide: nuova grafica elenco guide e pagina guida su tema di prova (indice, prodotti citati, guide correlate, box WhatsApp). In attesa di ok per pubblicare tema + 30 guide.
- 22/12 Guide PUBBLICATE: nuova grafica sul tema attivo (pubblicato con ok) + 30 guide visibili. Verificate tutte 30 + elenco, computer e telefono: pagine ok, nessun errore, nessuna foto rotta.
- 22/12 Menu principale: aggiunta voce "Guide" (/blogs/guide) dopo Arredamento. Visibile nella barra laterale (computer) e nel menu del telefono.
- 22/12 Voce menu rinominata GUIDE (maiuscolo come le altre nel menu telefono); tema: snippet ariel-shop-nav mostra "Guide" nella barra laterale (pubblicato con ok).
- 22/12 Confermato da Federico: tutti i cieli auto senza sottomaglina. Guida cielo auto aggiornata (vale per diamante, vellutino, scamosciato).
- 22/12 Configuratore tende (tenda di fondo + sovratenda) in PROVA sul tema 199689797958: sezione ariel-curtain-configurator, template page.configuratore-tende. Non sul sito. Anteprima: /pages/tappezzeria?view=configuratore-tende&preview_theme_id=199689797958
- 28/12 Collezione tessuti d'arredamento: aggiunti 34 tessuti Nofire per tende (124→158). Velvet senza tag OSCURANTE, Smedo tipo 'Tessuto per tappezzeria'. Pulsanti Tendaggi/Oscuranti basati su nome+tipo prodotto: pubblicati sul sito e verificati (Tendaggi 37, Oscuranti 5, Tappezzeria 35, Velluti 12).
- 28/12 Configuratore tende Wave (fatto con ChatGPT) già sul sito: /collections/tendaggi?view=wave, con pulsante nella pagina Tendaggi. Verificato: 36 tessuti Nofire, nessun errore. Federico conferma che le tende Wave le confezionano loro (eccezione alla regola 'solo materiale'). Usa i prodotti ariel-wave-confezione (30€/telo) e ariel-wave-binario (75€ fino a 200 cm, 98€ fino a 300 cm).
- 28/12 Foster e Scotland: tipo prodotto -> 'Tessuto per tappezzeria' (sono tessuti, non tendaggi). Riquadro configuratore Wave (snippets/ariel-wave-promo + sezione ariel-wave-promo) sul tema PROVA: home in fondo e pagina Tendaggi sotto il banner. Pubblicato sul live 28/12 (vecchio pulsante ariel-wave-link tolto), verificato home e Tendaggi da computer e telefono.
- 28/12 Configuratore Wave: nota in fondo al riepilogo ora cambia con l'opzione (solo tessuto / confezionata / completa). Pubblicato e verificato, nessun errore.
- 28/12 Prova carrello Wave (Tenda completa, 200x250, Lino 285): carrello corretto con 3 righe (tessuto 5 m, confezione 30€, binario 75€), totale 994,55€, dati di taglio nelle note riga. Carrello di prova svuotato. Nota: riepilogo mostra 'Totale stimato' con 15€ spedizione stimata, i riquadri dicono 'spedizione esclusa'.
- 28/12 Configuratore Wave: tolta la spedizione stimata (15€) dal riepilogo; ora 'Totale · X € · spedizione esclusa', uguale al carrello. Pubblicato e riprovato (completa 994,55€, confezionata 919,55€), carrelli di prova svuotati.
- 28/12 Tessuti tende archiviati (Kenzo, Bond, Noell, Raquel, Champion, Cross, Loneta…): Federico decide di NON riattivarne nessuno. Non riproporre.
- 28/12 Redirect /products/bastone-acciaio -> /products/bastone-acciaio-2 creato e verificato (301).
- 28/12 /products/evolution: nessun prodotto (nemmeno archiviato), nessun redirect, niente nelle note. Lasciato 404 in attesa che Federico dica cos'era.
- 28/12 Configuratore Wave: casella di conferma ingrandita + avviso sotto 'Acquista tenda su misura' disattivato; link 'Consulta il tessuto' nascosto se non è 'Solo tessuto'. Nuovo riquadro 'Vuoi la tenda già confezionata?' (snippets/ariel-wave-product-cta) nelle schede dei prodotti della collezione tendaggi disponibili: porta al configuratore con il tessuto già scelto (?tessuto=titolo). Pubblicato e verificato su telefono.
- 28/12 Testo riquadro schede tendaggi: 'Vuoi essere confezionata? / Te la cuciamo noi su misura con questo tessuto. Scegli le misure e vedi subito il prezzo.' (scelta A di Federico). Pubblicato.
- 28/12 Prova carrello dalla scheda Cerino 088 (telefono): riquadro -> configuratore con Cerino 088 -> conferma -> carrello con tessuto 5 m + confezione, totale 260,05€ uguale al riepilogo. Carrello svuotato. Limite: il colore scelto nella scheda non passa al configuratore (parte dal primo colore).
- 28/12 Riquadro "Vuoi essere confezionata?" ora porta anche il colore scelto nella scheda (?colore=); verificato con Cerino 088 Bianco Z434.
- 28/12 Core Web Vitals mobile (export 27/12): INP >200 ms su 183 URL "da migliorare", 35 buoni, 0 scadenti; peggiorato dal 4/12 (tema nuovo pubblicato il 2/12), convalida non iniziata. Prova di laboratorio (Pixel 5, CPU 4x, senza GTM/Facebook): tutte le interazioni sotto 200 ms; la più lenta è il tocco sull'icona del menu (80-128 ms). Le app/pixel (Facebook, Google, TikTok, Pinterest) girano nei pixel Shopify isolati. Proposta: alleggerire l'apertura del menu mobile su tema PROVA.
- 28/12 INP sito intero: causa trovata = ricalcolo stile di tutta la pagina a ogni tocco (2.200 elementi nelle collezioni, ~90-110 ms con CPU 4x). Rimedio su tema PROVA: snippets/ariel-perf-inp.liquid (content-visibility:auto su schede griglia, footer, prodotti correlati, guida) incluso in layout/theme.liquid. Misure PROVA vs sito: Tendaggi 132->56 ms, Tessuti 119->70, Similpelle 124->67, prodotto 74->64. Filtri mobile e footer verificati. Da pubblicare sul live dopo ok.
- 28/12 Correzione INP pubblicata sul live (snippets/ariel-perf-inp.liquid in layout/theme.liquid). Verifica live: Tendaggi 132->54 ms, Tessuti 119->59, Similpelle 124->63, prodotto 74->57, home 47->59 (variabilità). Filtri mobile e footer ok. Ricordare a Federico: 'Convalida correzione' INP in Search Console quando le pagine iniziano a scendere (dati su 28 giorni).
- 28/12 Ricerca altri rallentamenti (home e scheda, telefono CPU 4x, senza script esterni): tutte le interazioni 24-112 ms, sotto la soglia 200 ms; content-visibility in più su home/scheda non dà guadagni misurabili (non applicato). Trovato: sulla pagina principale girano 4 tag Google (G-NYC90YM39N, AW-18330146255, GT-T5N2B9QV, GT-55K8FZGV) caricati dal pixel dell'app Google & YouTube + fbevents.js (pixel Meta) + TikTok, non nel sandbox. Probabile causa principale dell'INP reale; non misurabile qui (host bloccati). Proposte: ridurre i tag Google a uno nell'app; consentire temporaneamente googletagmanager.com/connect.facebook.net per misurarli.

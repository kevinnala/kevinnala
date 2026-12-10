# Piattaforma di brokeraggio B2B per materiali da imbottito (prototipo)

Marketplace gestito di **materiali per l'imbottito** (espansi, fibre, tessuti, pelle, molleggi, telai,
meccanismi, componenti, colle, TNT) per aziende dell'Unione Europea: i fornitori sono verificati e restano anonimi,
la piattaforma rivende con una provvigione (12% predefinito), controlla la merce nel proprio magazzino
e la consegna al cliente. Il fornitore viene pagato solo quando la merce arriva al cliente finale.

## Avvio

```bash
cd broker
pip install -r requirements.txt
python3 seed.py      # crea un database dimostrativo (cancella quello esistente)
python3 app.py       # http://localhost:5000
```

Accessi demo (password `demo12345`): `admin@demo.it`, `magazzino@demo.it`, `fornitore1@demo.it` (espansi),
`fornitore2@demo.it` (tessuti), `fornitore3@demo.it` (molleggi e componenti), `fornitore4@demo.it` (in verifica), `cliente@demo.it` (Italia), `cliente.fr@demo.it` (Francia).

Variabili d'ambiente: `BROKER_NOME` (nome del marchio), `BROKER_SECRET` (chiave delle sessioni, obbligatoria in produzione),
`BROKER_DB` (percorso del database).

## Flusso

1. **Fornitore** si registra (P.IVA UE controllata nel formato e su VIES), completa sede, legale rappresentante e IBAN,
   carica visura camerale, documento d'identita e certificato P.IVA, poi invia per la verifica.
2. Carica i prodotti uno per uno o da listino **Excel / CSV / JSON** (foto in uno ZIP): prezzo, quantita minima,
   disponibilita, peso, campioni gratuiti o a pagamento, paesi di spedizione. Le foto vengono ripulite dai metadati.
3. **Admin** approva il fornitore, assegna a ogni prodotto un **nome e un codice pubblici univoci** (generati in automatico,
   il database impedisce i doppioni), la categoria e l'eventuale provvigione specifica, poi pubblica.
4. **Cliente** (azienda) vede il catalogo per categorie: nome pubblico, zona di origine, quantita minima, prezzo con provvigione.
   Ordina o chiede campioni. IVA: 22% per clienti italiani, inversione contabile per clienti UE con P.IVA valida in VIES.
5. Il cliente **paga la piattaforma**; nascono una spedizione per fornitore e un pagamento al fornitore **bloccato**.
6. Il fornitore riceve l'ordine **senza i dati del cliente**, stampa l'etichetta con QR (destinazione: il nostro magazzino).
7. **Magazzino/autista** inquadra il QR col telefono: ritirata → in magazzino → controllo conformita (conforme / non conforme)
   → etichetta di consegna anonima → in consegna → consegnata con **PIN** fornito dal cliente.
8. Alla consegna il pagamento al fornitore passa a **da pagare** con scadenza (7 giorni, configurabile).
   Una non conformita lo sospende.
9. Il cliente segue la spedizione da **Traccia spedizione** con il codice TRK, come con un corriere espresso
   (le note interne del controllo qualita non sono visibili).

## Settore e scheda tecnica

Le categorie del settore e i campi della loro scheda tecnica sono in `settore.py` (es. densita e portanza per
gli espansi, Martindale e altezza per i tessuti, certificazione ignifuga). Su un database nuovo le categorie
vengono create in automatico. Il fornitore compila la scheda nel modulo prodotto oppure aggiunge le colonne
corrispondenti al listino Excel/CSV/JSON; il cliente la vede nella scheda pubblica.

## Provvigione

Impostazioni → "percentuale sul prezzo di vendita" (prezzo = costo ÷ 0,88: guadagni esattamente il 12% dell'incassato)
oppure "ricarico sul costo" (prezzo = costo × 1,12). Si puo sovrascrivere per categoria e per singolo prodotto.
Gli ordini conservano i prezzi del momento in cui sono stati fatti.

## Struttura

- `app.py` – tutte le pagine (pubblico, cliente, fornitore, magazzino, admin)
- `db.py` – schema SQLite e impostazioni
- `logica.py` – prezzi, IVA, P.IVA/VIES, nomi anonimi, foto, stati di spedizione
- `importa.py` – importazione listini CSV/XLSX/JSON e modelli scaricabili
- `settore.py` – categorie del settore imbottito e campi della scheda tecnica
- `seed.py` – dati dimostrativi
- `templates/`, `static/` – interfaccia

## Prima di andare in produzione

- Pagamento con carta reale (es. Stripe Checkout + webhook): oggi il pagamento con carta e simulato, il bonifico si registra dall'admin.
- Database PostgreSQL, archiviazione dei file su storage privato con backup, HTTPS.
- Email/notifiche (nuovo ordine al fornitore, spedizione al cliente, esito verifica).
- Collegamento API ai corrieri (BRT, GLS, DHL... o Sendcloud/Packlink) per i ritiri e le consegne.
- Fatturazione elettronica (SDI) per l'Italia, condizioni di vendita, privacy GDPR, contratto fornitori
  con clausola di non aggiramento e responsabilita sulla merce non conforme.

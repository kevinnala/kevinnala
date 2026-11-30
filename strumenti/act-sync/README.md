# act-sync: catalogo ACT Distribuzione → Ariel Italia (Shopify)

Scarica il catalogo completo di ACT Distribuzione (marchio Actona), lo confronta con i
prodotti Actona del negozio Shopify e prepara i file CSV di importazione.

## Regole del catalogo

- Prezzo: **(listino ACT + 35 €) × 1,22** (IVA inclusa, il negozio mostra prezzi IVA inclusa).
- SKU = codice ACT, barcode = EAN, peso dal sito ACT.
- Handle con prefisso `actona-`, fornitore `Actona`, tag `ACT`, tipo = categoria ACT
  (Sedie, Sgabelli, Tavoli, Tavolini, Poltrone, Divani, Mobili, Complementi, Panche, Scrivanie, Letti, Pouf).
- Le collezioni `*-actona` sono smart (fornitore Actona + tipo) e il menu ARREDAMENTO le collega:
  i prodotti nuovi ci entrano da soli.
- SEO: titolo ≤ 70 caratteri senza misure ripetute, descrizione ≤ 160 senza troncamenti.
- L'elenco prodotti va preso da `products/limit=2000`: la sitemap ACT non contiene le novità.

## Uso

```bash
python3 scrape_act.py /tmp/act/catalogo.json            # ~10 min, serve l'host www.act-distribuzione.it
python3 build_shopify.py /tmp/act/catalogo.json /tmp/act/catalogo.jsonl /tmp/act/report_build.json
python3 confronta.py /tmp/act/catalogo.jsonl negozio_p*.json --out /tmp/act/esito
python3 jsonl_to_csv.py /tmp/act/esito/nuovi.jsonl nuovi.csv 20 --attivi        # importare SENZA "sovrascrivi"
python3 jsonl_to_csv.py /tmp/act/esito/aggiornati.jsonl aggiornati.csv 20 --attivi  # importare CON "sovrascrivi"
```

`negozio_p*.json` sono le pagine (100 prodotti l'una) della query Shopify:

```graphql
query($first:Int,$after:String){ products(first:$first, after:$after, query:"vendor:Actona"){
  nodes{ h:handle v:variants(first:50){ nodes{ s:sku p:price } } } pageInfo{ hasNextPage endCursor } } }
```

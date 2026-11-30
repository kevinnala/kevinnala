"""Confronta il catalogo ACT appena scaricato con i prodotti Actona del negozio Shopify.

uso: python3 confronta.py catalogo.jsonl negozio_p1.json [negozio_p2.json ...] --out CARTELLA

I file negozio_*.json sono le risposte della query Shopify:
  products(first:100, query:"vendor:Actona") { nodes { h:handle v:variants(first:50){ nodes { s:sku p:price } } } }

Produce in CARTELLA:
  nuovi.jsonl         prodotti ACT che non sono sul sito
  aggiornati.jsonl    prodotti sul sito con varianti nuove/sparite o prezzi da aggiornare
  report.md           riepilogo leggibile
"""
import json, sys, os

args = [a for a in sys.argv[1:]]
out = args[args.index("--out") + 1]
args = args[: args.index("--out")]
cat_path, store_files = args[0], args[1:]
os.makedirs(out, exist_ok=True)

act = {}
for line in open(cat_path):
    row = json.loads(line)
    act[row["input"]["handle"]] = row

store = {}
for f in store_files:
    for n in json.load(open(f))["data"]["products"]["nodes"]:
        store[n["h"]] = {v["s"]: v["p"] for v in n["v"]["nodes"]}

nuovi = [h for h in act if h not in store]
fuori = [h for h in store if h not in act]
aggiornati, prezzi, varianti = [], [], []
for h, row in act.items():
    if h not in store:
        continue
    exp = {v["sku"]: v["price"] for v in row["input"]["variants"]}
    have = store[h]
    changed = False
    if set(exp) != set(have):
        varianti.append((h, sorted(set(exp) - set(have)), sorted(set(have) - set(exp))))
        changed = True
    for sku, p in exp.items():
        if sku in have and abs(float(have[sku]) - float(p)) > 0.005:
            prezzi.append((h, sku, have[sku], p))
            changed = True
    if changed:
        aggiornati.append(h)

with open(os.path.join(out, "nuovi.jsonl"), "w") as f:
    for h in nuovi:
        f.write(json.dumps(act[h], ensure_ascii=False) + "\n")
with open(os.path.join(out, "aggiornati.jsonl"), "w") as f:
    for h in aggiornati:
        f.write(json.dumps(act[h], ensure_ascii=False) + "\n")

L = ["# Controllo catalogo ACT / Ariel Italia", "",
     f"- Prodotti ACT in vendita (con dati completi): **{len(act)}**",
     f"- Prodotti Actona sul sito: **{len(store)}**",
     f"- Nuovi da caricare: **{len(nuovi)}**",
     f"- Sul sito ma non più nel catalogo ACT: **{len(fuori)}**",
     f"- Prodotti con prezzi o varianti cambiati: **{len(aggiornati)}** ({len(prezzi)} prezzi, {len(varianti)} con varianti diverse)", ""]
if nuovi:
    L += ["## Nuovi prodotti", ""] + [f"- {act[h]['input']['title']} ({len(act[h]['input']['variants'])} varianti)" for h in nuovi] + [""]
if fuori:
    L += ["## Non più nel catalogo ACT (valuta se archiviarli)", ""] + [f"- {h}" for h in fuori] + [""]
if prezzi:
    L += ["## Prezzi cambiati (prezzo sito → nuovo prezzo)", ""] + [f"- {h} · {s}: {a} → {b}" for h, s, a, b in prezzi] + [""]
if varianti:
    L += ["## Varianti cambiate", ""] + [f"- {h}: nuove {a or '-'}, sparite {b or '-'}" for h, a, b in varianti] + [""]
open(os.path.join(out, "report.md"), "w").write("\n".join(L))
print("\n".join(L[:8]))

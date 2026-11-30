"""Converte catalogo ACT (JSON) in righe JSONL per productSet (bulk) + report di controllo.

uso: python3 build_shopify.py catalogo.json out.jsonl report.json [collezioni.json]
"""
import html as H, json, re, sys

MARKUP = 35.0
SRC, OUT, REP = sys.argv[1:4]
COLL = json.load(open(sys.argv[4])) if len(sys.argv) > 4 else {}

SKIP_SPEC = {"Codice", "Fabbrica Origine", "Categoria Magazzino", "Peso Tessuto", "Tessitura imbottitura", "Telaio imbottitura", "Molle imbottitura"}
FEAT_UNIT = {"Altezza gambe", "Altezza schienale", "Profondità seduta", "Larghezza seduta",
             "Altezza massima seduta", "Altezza minima seduta", "Altezza braccioli", "Lunghezza",
             "Larghezza", "Altezza", "Profondità", "Spessore piano", "Diametro", "Lunghezza braccioli", "Larghezza braccioli"}
EN_IT = {"Yes": "Sì", "Si": "Sì", "No": "No", "Pocket Springs": "Molle insacchettate", "Foam": "Gommapiuma", "Springs": "Molle"}


def esc(s):
    return H.escape(s or "", quote=False)


def clean_mat(v):
    v = re.sub(r"\bTessuto Tessuto\b", "Tessuto", v)
    v = re.sub(r"\bPU PU\b", "PU", v)
    return v.strip()


def num(s):
    try:
        return float(str(s).replace(",", ".").split()[0])
    except Exception:
        return None


def variant_label(v, varying):
    mats = v.get("materials", {})
    parts = [clean_mat(mats[k]) for k in varying if mats.get(k)]
    if not parts:
        parts = [v.get("short", "").split(",")[1].strip()] if "," in v.get("short", "") else []
    return " / ".join(parts) or v.get("code", "")


def build(p):
    issues = []
    vs = [v for v in p.get("variants", []) if not v.get("error") and v.get("code")]
    if len(vs) != len(p.get("variants", [])):
        issues.append("varianti non scaricate: " + ",".join(v.get("code", "?") for v in p["variants"] if v.get("error")))
    priced = [v for v in vs if num(v.get("price"))]
    if len(priced) < len(vs):
        issues.append("prezzo mancante per: " + ",".join(v["code"] for v in vs if not num(v.get("price"))))
    uniq = {}
    for v in priced:
        uniq.setdefault(v["code"], v)
    vs = list(uniq.values())
    if not vs:
        return None, issues + ["nessuna variante valida: prodotto saltato"]

    keys = []
    for v in vs:
        for k in v.get("materials", {}):
            if k not in keys:
                keys.append(k)
    varying = [k for k in keys if len({clean_mat(v["materials"].get(k, "")) for v in vs}) > 1]
    if not varying and len(vs) > 1:
        varying = keys
    labels = []
    for v in vs:
        lab = variant_label(v, varying)[:240]
        if lab in labels:
            lab = f"{lab} ({v['code']})"
        labels.append(lab)

    title = p["name"]
    crumbs = p.get("crumbs") or []
    ptype = crumbs[2] if len(crumbs) > 3 else (crumbs[-2] if len(crumbs) > 1 else "Arredo")
    sub = crumbs[3] if len(crumbs) > 4 else ptype

    # immagini: miniatura di ogni variante per prima, poi tutte le foto della galleria, senza duplicati
    thumbs = p.get("thumbs", {})
    files, seen, first_img = [], set(), {}

    def add(u, alt):
        if u and u not in seen:
            seen.add(u)
            files.append({"originalSource": u, "alt": alt[:500], "contentType": "IMAGE"})

    for v, lab in zip(vs, labels):
        u = thumbs.get(v["code"]) or next((x for x in v.get("images", []) if x.split("/")[-1].startswith(v["code"] + "__")), None) \
            or (v.get("images") or [None])[0]
        if u:
            first_img[v["code"]] = u
            add(u, f"{title} - {lab}")
    for v, lab in zip(vs, labels):
        for u in v.get("images", []):
            add(u, f"{title} - {lab}" if u.split("/")[-1].startswith(v["code"] + "__") else title)
    if len(files) > 60:
        files = files[:60]
    no_img = [v["code"] for v in vs if v["code"] not in first_img]
    if no_img:
        issues.append("varianti senza foto: " + ",".join(no_img))
    if not files:
        issues.append("PRODOTTO SENZA FOTO")

    single = len(vs) == 1
    opt_name = "Finitura"
    variants = []
    for i, (v, lab) in enumerate(zip(vs, labels)):
        price = round((num(v["price"]) + MARKUP) * 1.22, 2)
        var = {
            "optionValues": [{"optionName": "Title" if single else opt_name, "name": "Default Title" if single else lab}],
            "price": f"{price:.2f}",
            "sku": v["code"],
            "position": i + 1,
            "inventoryPolicy": "CONTINUE",
            "inventoryItem": {"tracked": False, "requiresShipping": True},
            "metafields": [{"namespace": "act", "key": "prezzo_listino", "type": "number_decimal", "value": f"{num(v['price']):.2f}"}],
        }
        w = num(v.get("specs", {}).get("Peso"))
        if w:
            var["inventoryItem"]["measurement"] = {"weight": {"unit": "KILOGRAMS", "value": w}}
        if v.get("ean") and re.fullmatch(r"\d{8,14}", v["ean"]):
            var["barcodes"] = [{"type": "EAN", "value": v["ean"]}]
        if v["code"] in first_img:
            var["file"] = {"originalSource": first_img[v["code"]], "contentType": "IMAGE"}
        variants.append(var)
    del_sku = [v["code"] for v in vs]
    if len(set(del_sku)) != len(del_sku):
        issues.append("SKU duplicati")

    # descrizione
    v0 = vs[0]
    minimo = re.search(r"minimo ordinabile (\d+) pezzi", " ".join(v.get("short", "") for v in vs))
    desc = p.get("description_html") or ""
    desc = re.sub(r'\s*class="[^"]*"', "", desc)
    desc = re.sub(r"(<li>(?:(?!</li>|<li>).)*?)(</ul>)", r"\1</li>\2", desc, flags=re.S)
    desc = re.sub(r"</li>[^<]*</ul>", "</li></ul>", desc)
    rows = []
    for k, val in v0.get("specs", {}).items():
        if k not in SKIP_SPEC and val:
            rows.append((k, EN_IT.get(val, val)))
    for k, val in v0.get("features", {}).items():
        if val and k not in SKIP_SPEC and not re.search(r"[a-z]+;[a-z]+|nozag", val):
            val = EN_IT.get(val, val)
            if k == "Numero sedute" and not re.fullmatch(r"\d+", val):
                continue
            if k in FEAT_UNIT and num(val) is not None and re.fullmatch(r"[\d.]+", val):
                val += " cm"
            if k == "Portata massima" and re.fullmatch(r"[\d.]+", val):
                val += " kg"
            rows.append((k, val))
    table = "".join(f"<tr><td><strong>{esc(k)}</strong></td><td>{esc(v)}</td></tr>" for k, v in rows)
    mats = "".join(f"<li><strong>{esc(k)}:</strong> {esc(clean_mat(val))}</li>" for k, val in v0.get("materials", {}).items())
    fin = "".join(f"<li>{esc(l)}</li>" for l in labels) if not single else ""
    html = f"<p>{esc(title)} della collezione Actona, distribuita in Italia da Ariel Italia. {esc(sub)} dal design contemporaneo, disponibile {'in ' + str(len(vs)) + ' finiture' if not single else 'nella finitura indicata'}.</p>"
    html += desc
    if mats:
        html += f"<h3>Materiali</h3><ul>{mats}</ul>"
    if fin:
        html += f"<h3>Finiture disponibili</h3><ul>{fin}</ul>"
    if table:
        html += f"<h3>Scheda tecnica</h3><table>{table}</table>"
    if minimo:
        html += f"<p><strong>Ordine minimo: {minimo.group(1)} pezzi.</strong></p>"
    html += "<p>Prodotto nuovo, consegnato imballato. Per forniture contract (hotel, ristoranti, bar) richiedi un preventivo: rivestimenti anche con i tessuti Ariel Italia.</p>"

    dims = v0.get("specs", {}).get("Dimensioni", "")
    if re.search(r"\d+(\.\d+)?x\d", title):
        seo_title = f"{title} cm - Actona | Ariel Italia"
        if len(seo_title) > 70:
            seo_title = f"{title} | Ariel Italia"
    else:
        seo_title = f"{title} | Ariel Italia"
        if len(seo_title) < 50 and dims:
            seo_title = f"{title} {dims} | Ariel Italia"
    seo_title = seo_title[:70]
    fin_txt = f", {len(vs)} finiture" if not single else ""
    dim_txt = f", {dims}" if dims else ""
    cands = [
        f"{title}: {sub.lower()} Actona{fin_txt}{dim_txt}. Spedizione in tutta Italia e forniture contract. Acquista su Ariel Italia.",
        f"{title}: {sub.lower()} Actona{fin_txt}{dim_txt}. Spedizione in tutta Italia e forniture contract.",
        f"{title}: {sub.lower()} Actona{fin_txt}{dim_txt}. Spedizione in tutta Italia.",
        f"{title}: {sub.lower()} Actona{fin_txt}. Spedizione in tutta Italia.",
        f"{title}, Actona{fin_txt}. Spedizione in tutta Italia.",
    ]
    seo_desc = next((c for c in cands if len(c) <= 160), cands[-1][:160])
    tags = ["ACT", "Actona", ptype, sub]
    if minimo:
        tags.append(f"minimo {minimo.group(1)} pezzi")
    if any(v.get("features", {}).get("Resistente al fuoco") in ("Si", "Sì", "Yes") for v in vs):
        tags.append("ignifugo")
    inp = {
        "title": title,
        "handle": p["handle"],
        "descriptionHtml": html,
        "vendor": "Actona",
        "productType": ptype,
        "status": "DRAFT",
        "tags": sorted(set(t for t in tags if t)),
        "seo": {"title": seo_title, "description": seo_desc},
        "files": files,
        "productOptions": [{"name": "Title", "values": [{"name": "Default Title"}]}] if single else
                          [{"name": opt_name, "values": [{"name": l} for l in labels]}],
        "variants": variants,
    }
    if COLL.get(ptype):
        inp["collections"] = [COLL[ptype]]
    elif COLL:
        issues.append(f"nessuna collezione per tipo '{ptype}'")
    inp["handle"] = "actona-" + p["handle"]
    return {"identifier": {"handle": inp["handle"]}, "input": inp}, issues


def main():
    data = json.load(open(SRC))
    rep = {"ok": 0, "skipped": [], "issues": {}, "types": {}, "variants": 0, "images": 0}
    with open(OUT, "w") as f:
        for p in data:
            if p.get("error"):
                rep["skipped"].append({"url": p["url"], "why": p["error"]})
                continue
            row, issues = build(p)
            if issues:
                rep["issues"][p["handle"]] = issues
            if row is None:
                rep["skipped"].append({"url": p["url"], "why": "; ".join(issues)})
                continue
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            rep["ok"] += 1
            rep["variants"] += len(row["input"]["variants"])
            rep["images"] += len(row["input"]["files"])
            t = row["input"]["productType"]
            rep["types"][t] = rep["types"].get(t, 0) + 1
    json.dump(rep, open(REP, "w"), ensure_ascii=False, indent=1)
    print(json.dumps({k: (v if not isinstance(v, (list, dict)) or k == "types" else len(v)) for k, v in rep.items()}, ensure_ascii=False))


main()

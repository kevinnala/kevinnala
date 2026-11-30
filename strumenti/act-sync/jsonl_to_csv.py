"""Converte le righe productSet (JSONL) nel CSV di importazione prodotti di Shopify."""
import csv, json, sys

SRC, OUT = sys.argv[1], sys.argv[2]
MAX_IMG = int(sys.argv[3]) if len(sys.argv) > 3 else 20
ATTIVI = "--attivi" in sys.argv
COLS = ["Handle", "Title", "Body (HTML)", "Vendor", "Type", "Tags", "Published",
        "Option1 Name", "Option1 Value", "Variant SKU", "Variant Grams", "Variant Inventory Tracker",
        "Variant Inventory Policy", "Variant Fulfillment Service", "Variant Price", "Variant Compare At Price",
        "Variant Requires Shipping", "Variant Taxable", "Variant Barcode", "Image Src", "Image Position",
        "Image Alt Text", "Gift Card", "SEO Title", "SEO Description", "Variant Image", "Variant Weight Unit",
        "Status"]

n_rows = n_prod = 0
with open(OUT, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, COLS)
    w.writeheader()
    for line in open(SRC):
        i = json.loads(line)["input"]
        h = i["handle"]
        files = i["files"]
        # le foto delle varianti devono stare tra le immagini importate
        vimgs = [v["file"]["originalSource"] for v in i["variants"] if v.get("file")]
        keep = list(dict.fromkeys(vimgs + [x["originalSource"] for x in files]))[:max(MAX_IMG, len(set(vimgs)))]
        alt = {x["originalSource"]: x.get("alt", "") for x in files}
        rows = []
        for k, v in enumerate(i["variants"]):
            ov = v["optionValues"][0]
            grams = ""
            m = v.get("inventoryItem", {}).get("measurement")
            if m:
                grams = str(int(round(m["weight"]["value"] * 1000)))
            rows.append({
                "Handle": h,
                "Option1 Name": (ov["optionName"] if k == 0 else ""),
                "Option1 Value": ov["name"],
                "Variant SKU": v["sku"], "Variant Grams": grams, "Variant Inventory Tracker": "",
                "Variant Inventory Policy": "continue", "Variant Fulfillment Service": "manual",
                "Variant Price": v["price"], "Variant Requires Shipping": "TRUE", "Variant Taxable": "TRUE",
                "Variant Barcode": (v.get("barcodes") or [{}])[0].get("value", ""),
                "Variant Image": v.get("file", {}).get("originalSource", ""), "Variant Weight Unit": "kg",
            })
        for k, src in enumerate(keep):
            if k >= len(rows):
                rows.append({"Handle": h})
            rows[k].update({"Image Src": src, "Image Position": k + 1, "Image Alt Text": alt.get(src, i["title"])})
        rows[0].update({
            "Title": i["title"], "Body (HTML)": i["descriptionHtml"], "Vendor": i["vendor"], "Type": i["productType"],
            "Tags": ", ".join(i["tags"]), "Published": "TRUE" if ATTIVI else "FALSE", "Gift Card": "FALSE",
            "SEO Title": i["seo"]["title"], "SEO Description": i["seo"]["description"], "Status": "active" if ATTIVI else "draft",
        })
        if rows[0]["Option1 Name"] == "Title":
            rows[0]["Option1 Name"], rows[0]["Option1 Value"] = "Title", "Default Title"
        for r in rows:
            w.writerow(r)
        n_rows += len(rows)
        n_prod += 1
print("prodotti", n_prod, "righe", n_rows)

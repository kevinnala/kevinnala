"""Scarica il catalogo ACT Distribuzione in JSON (un oggetto per prodotto, con varianti)."""
import html as H, json, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

OUT = sys.argv[1]
BASE = "https://www.act-distribuzione.it/"
IMG_RX = r'https://www\.act-distribuzione\.it/source_data/ecom-product-data/[^"\' )]+'


def get(url, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 catalog-import"})
            with urllib.request.urlopen(req, timeout=40) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            err = e
            time.sleep(2 * (i + 1))
    raise err


def txt(s):
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def kv_block(h, title):
    i = h.find(f'--ss-text-h4">{title}</div>')
    if i < 0:
        return {}
    blk = h[i:h.find("</ul>", i)]
    out = {}
    for li in re.findall(r"<li>(.*?)</li>", blk, re.S):
        spans = re.findall(r"<span>(.*?)(?=</span>|<span>|$)", li, re.S)
        if len(spans) >= 2:
            k, v = txt(spans[0]), txt(spans[1])
            if k:
                out[k] = v
    return out


def parse_variant(h):
    ld = None
    for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', h, re.S):
        if '"@type": "Product"' in m.group(1):
            try:
                ld = json.loads(m.group(1))
            except Exception:
                ld = {}
    ld = ld or {}
    code = txt((re.search(r'--product-code">(.*?)</h5>', h, re.S) or [None, ""])[1])
    short = txt((re.search(r'--product-description">(.*?)</p>', h, re.S) or [None, ""])[1])
    mats = {}
    for m in re.finditer(r'--product-material"><span>(.*?)</span>: <span>(.*?)</span></p>', h, re.S):
        mats[txt(m.group(1))] = txt(m.group(2))
    pre = h[: h.find("--layer-descriptions")]
    gal = h[h.find("--layer-gallery"): h.find("--layer-specifications")]
    imgs = list(dict.fromkeys(re.findall(IMG_RX, pre + gal)))
    offer = ld.get("offers") or {}
    return {
        "code": code,
        "ean": ld.get("sku", ""),
        "price": offer.get("price", ""),
        "availability": offer.get("availability", ""),
        "short": short,
        "materials": mats,
        "specs": kv_block(h, "Specifiche"),
        "features": kv_block(h, "Caratteristiche"),
        "packaging": kv_block(h, "Imballo"),
        "images": imgs,
    }


def parse_product(url):
    h = get(url)
    name = txt((re.search(r'--product-name">(.*?)</h1>', h, re.S) or [None, ""])[1])
    crumbs = []
    for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', h, re.S):
        if "BreadcrumbList" in m.group(1):
            try:
                crumbs = [e["item"]["name"] for e in json.loads(m.group(1))["itemListElement"]]
            except Exception:
                pass
    d = h.find("--layer-descriptions")
    desc_html = ""
    if d > 0:
        blk = h[d: h.find("--layer-gallery", d)]
        parts = re.findall(r'(<p class="--ss-text">.*?</p>|<ul class="--ss-text --ss-ul">.*?</ul>)', blk, re.S)
        desc_html = "".join(parts)
    vblk = h[h.find("--layer-variances"):]
    vurls = list(dict.fromkeys(re.findall(r'href="(' + re.escape(url) + r'/[A-Za-z0-9]+)"', vblk)))
    thumbs = {}
    for m in re.finditer(r'href="' + re.escape(url) + r'/([A-Za-z0-9]+)"(.*?)</a>', vblk, re.S):
        im = re.search(IMG_RX, m.group(2))
        if im:
            thumbs.setdefault(m.group(1).upper(), im.group(0))
    variants = [parse_variant(h)]
    seen = {variants[0]["code"].upper()}
    for vu in vurls:
        c = vu.rsplit("/", 1)[1].upper()
        if c in seen:
            continue
        seen.add(c)
        try:
            variants.append(parse_variant(get(vu)))
        except Exception as e:
            variants.append({"code": c, "error": str(e)})
    return {"url": url, "handle": url.rsplit("/", 1)[1], "name": name, "crumbs": crumbs,
            "description_html": desc_html, "thumbs": thumbs, "variants": variants}


def main():
    # elenco completo dal catalogo (la sitemap ACT non contiene le novità)
    h = get(BASE + "products/limit=2000")
    urls = list(dict.fromkeys(re.findall(r'data-model="element">\s*<a href="(https://www\.act-distribuzione\.it/[^"/]+)"', h)))
    if len(sys.argv) > 2:
        urls = json.load(open(sys.argv[2])) if sys.argv[2].endswith(".json") else urls[: int(sys.argv[2])]
    res = []

    def work(u):
        try:
            return parse_product(u)
        except Exception as e:
            return {"url": u, "error": str(e)}

    with ThreadPoolExecutor(6) as ex:
        for i, r in enumerate(ex.map(work, urls), 1):
            res.append(r)
            if i % 25 == 0:
                print(i, "/", len(urls), flush=True)
                json.dump(res, open(OUT, "w"), ensure_ascii=False)
    json.dump(res, open(OUT, "w"), ensure_ascii=False, indent=1)
    print("done", len(res))


main()

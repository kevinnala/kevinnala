"""Infer Shopify standard-category attribute values from existing product text.

Usage: python3 -I infer_attrs.py <all3.json> <out_prefix>
Writes <out_prefix>.csv (preview for the merchant) and <out_prefix>.json (machine plan).
Only proposes a value when an explicit word is present; never guesses.
"""
import csv, json, re, sys, collections

P = json.load(open(sys.argv[1]))
OUT = sys.argv[2]

def cat_of(p):
    return p['cat'].rsplit('/', 1)[-1]

# Which attribute applies to which category (from the taxonomy queries).
NO_COLOR = {'ae-2-1-2-10-1', 'ae-2-1-2-5-1-3', 'ae-2-1-4-4-1-1', 'ae-2-1-2-10', 'ae-2-1-4-13-2',
            'hg-10-9-21', 'ae-2-1-2-5-1-4', 'ae-2-1-4-13-5', 'vp-1-8-2'}
UPHOLSTERY = {'fr-7-9-1', 'fr-22', 'fr-7-1-1', 'fr-7-1-2', 'fr-22-7', 'fr-22-4', 'fr-7-3-2', 'fr-22-1',
              'fr-14', 'fr-3-1-7', 'fr-7-10-1'}
FURNITURE = {'fr-24-1-1', 'fr-24-4-2', 'fr-7-12-2', 'fr-2-2', 'fr-19-1', 'fr-24-6', 'fr-4-3-6', 'fr-12-2',
             'fr-4-10', 'fr-12-1', 'fr-4-3-3', 'fr-23-4', 'fr-7-12-3', 'fr-4-5', 'fr-24-1-4', 'fr-24-1-5',
             'fr-24-4', 'fr-4-12-2', 'hg-3-18', 'fr-3', 'fr-19-2', 'fr-4-12-3', 'fr-4-4', 'fr-5-1-3',
             'fr-3-1-7', 'fr-7-12'}
FABRIC = {'ae-2-1-2-14-2', 'vp-1-4-2-8', 'ae-2-1-2-6-2-7', 'hg-3-74-1', 'hg-3-74-1-1', 'hg-3-74-1-2',
          'hg-15-1-8'}
MATERIAL4 = {'ae-2-1-2-11'}
HARDWARE = {'hg-3-73-2', 'hg-3-73', 'ha-6-16', 'ha-6-14-2-13', 'ha-15-49-2', 'ha-6-14-2', 'ha-15-39', 'ha-6-16-3'}

# --- value dictionaries: (regex on lowercased text) -> (taxonomy value id, label)
W = r'(?<![a-zà-ù])'   # left word boundary that also works for accented letters
E = r'(?![a-zà-ù])'

COLORS = [
    (r'ner[oaie]', 1, 'Nero'),
    (r'bianc(?:o|a|hi|he)', 3, 'Bianco'),
    (r'grigi(?:o|a|e)?|antracite|grafite|ardesia', 8, 'Grigio'),
    (r'beige|sabbia|crema|avorio|panna|[eé]cru', 6, 'Beige'),
    (r'marron[ei]|moka|cioccolato|cognac|tabacco|camel|testa di moro', 7, 'Marrone'),
    (r'blu navy|blu notte|navy', 15, 'Blu navy'),
    (r'blu|azzurr[oaie]', 2, 'Blu'),
    (r'verd[ei]|salvia|oliva', 9, 'Verde'),
    (r'ross[oaie]|bordeaux|bordò', 13, 'Rosso'),
    (r'giall[oaie]|ocra|senape', 14, 'Giallo'),
    (r'arancion[ei]|arancio|terracotta', 10, 'Arancione'),
    (r'rosa', 11, 'Rosa'),
    (r'viola|lilla|prugna', 12, 'Viola'),
    (r'dorat[oaie]|oro', 4, 'Gold'),
    (r'argent(?:o|ato|ata|ati|ate)', 5, 'Silver'),
    (r'bronzo', 657, 'Bronzo'),
    (r'trasparent[ei]', 17, 'Trasparente'),
]

UPH = [  # attr 2797 Materiale di rivestimento
    (r'similpelle|finta ?pelle|pelle sintetica|pelle artificiale|eco-?pelle', 811, 'Similpelle'),
    (r'(?<!finta )(?<!finta)pelle(?! sintetica| artificiale)', 17033, 'Pelle'),
    (r'velluto', 17040, 'Velluto'),
    (r'microfibra', 615, 'Microfibra'),
    (r'poliestere', 17036, 'Poliestere'),
    (r'cotone', 17031, 'Cotone'),
    (r'lino', 17034, 'Lino'),
    (r'lana', 17042, 'Lana'),
    (r'poliuretano|\bpu\b', 17037, 'Poliuretano (PU)'),
    (r'scamosciat[oa]', 17039, 'Pelle scamosciata'),
]

FUR = [  # attr 2786 Materiale per mobili/infissi
    (r'vetro', 21875, 'Vetro'),
    (r'marmo', 21881, 'Marmo'),
    (r'acciaio inox|acciaio inossidabile', 21894, 'Acciaio inossidabile'),
    (r'acciaio', 21895, 'Acciaio'),
    (r'alluminio', 21863, 'Alluminio'),
    (r'ferro', 21878, 'Ferro'),
    (r'ottone', 21866, 'Ottone'),
    (r'metallo|metallic[oa]', 21884, 'Metallo'),
    (r'rovere|quercia', 21885, 'Legno di quercia'),
    (r'noce', 21897, 'Legno di noce'),
    (r'faggio', 21865, 'Legno di faggio'),
    (r'pino', 21887, 'Legno di pino'),
    (r'teak', 21896, 'Legno di teak'),
    (r'legno|acacia|mango|frassino|massello', 21899, 'Legno'),
    (r'mdf', 21882, 'Pannello di fibra a media densità (MDF)'),
    (r'truciolare', 21886, 'Pannello truciolare'),
    (r'melamin(?:a|ico|ica)|melammina', 21883, 'Melammina'),
    (r'ceramica', 21868, 'Ceramica'),
    (r'rattan', 21892, 'Rattan'),
    (r'vimini', 21898, 'Vimini'),
    (r'polipropilene|plastica', 21888, 'Plastica'),
    (r'cemento|calcestruzzo', 21870, 'Calcestruzzo'),
    (r'similpelle|finta ?pelle|pelle sintetica|eco-?pelle', 21872, 'Ecopelle'),
    (r'(?<!finta )pelle(?! sintetica)', 21879, 'Pelle'),
    (r'velluto', 22578, 'Velluto'),
    (r'tessuto|boucl[eé]', 21871, 'Tessuto'),
]

FAB = [  # attr 2777 Tessuto
    (r'poliestere|\bpl\b', 16993, 'Poliestere'),
    (r'cotone', 16984, 'Cotone'),
    (r'lino', 16989, 'Lino'),
    (r'acrilic[oa]', 16980, 'Acrilico'),
    (r'velluto', 563, 'Velluto'),
    (r'viscosa', 55, 'Viscosa'),
    (r'lana', 16999, 'Lana'),
    (r'nylon|poliammide', 16990, 'Nylon'),
    (r'iuta|juta', 613, 'Iuta'),
    (r'seta', 16997, 'Seta'),
    (r'pvc|vinile', 16998, 'Vinile'),
]

MAT4 = [  # attr 4 Materiale (pelle e vinile)
    (r'\bpvc\b', 617, 'Cloruro di polivinile (PVC)'),
    (r'poliuretano|\bpu\b', 1817, 'Poliuretano (PU)'),
    (r'vinile', 624, 'Vinile'),
    (r'similpelle|finta ?pelle|eco-?pelle', 52, 'Ecopelle'),
    (r'(?<!finta )(?<!finta)\bpelle\b(?! sintetica)', 558, 'Pelle'),
]

HW = [  # attr 2790 Materiale dell'hardware
    (r'acciaio inox|acciaio inossidabile', 18312, 'Acciaio inossidabile'),
    (r'acciaio', 18313, 'Acciaio'),
    (r'alluminio', 18299, 'Alluminio'),
    (r'ghisa', 18303, 'Ghisa'),
    (r'ferro', 18306, 'Ferro'),
    (r'ottone', 18300, 'Ottone'),
    (r'bronzo', 18301, 'Bronzo'),
    (r'zinco|zama', 18316, 'Zinco'),
    (r'\bpvc\b', 18311, 'Cloruro di polivinile (PVC)'),
    (r'plastica|nylon', 18310, 'Plastica'),
]

NEG = r'(?:(?:effetto|aspetto|look|stile|tipo|finto|finta|simil|imitazione|color[e]?|tinta)\s+(?:\w+\s+){0,1}|scala de[il]\s+)$'
CROSS = r'(?:abbina\w*|abbinare|con le nostre|insieme a|si sposa|compatibil\w*)'


def strip_boiler(text):
    # Remove the shop boilerplate that mentions other products / generic claims.
    text = re.split(r'Perch[eé] scegliere Ariel Italia', text)[0]
    text = re.sub(r'^.*?distribuita in Italia da Ariel Italia\.[^.]*?\.', '', text, flags=re.S)
    return text


INNER = r'(?:imbottit\w*|schiuma|espanso|fodera|interno|interna|riempit\w*|ovatta|piuma)'
UPH_CTX = r'(?:rivest\w*|tessuto|seduta|sfoderabil\w*|ricopert\w*)'


def materials_section(text):
    """Actona sheets carry 'Materiali Seduta: X Gambe: Y ... Scheda tecnica'. Return {part: text}."""
    m = re.search(r'Materiali\s+(.*?)(?:Scheda tecnica|Finiture disponibili|$)', text, flags=re.S)
    if not m:
        return {}
    parts = re.findall(r'([A-ZÀ-Ù][a-zà-ù]+(?: [a-zà-ù]+)?):\s*(.*?)(?=\s+[A-ZÀ-Ù][a-zà-ù]+(?: [a-zà-ù]+)?:|$)', m.group(1))
    return {k.strip(): v.strip() for k, v in parts}


def find(rules, text, neg=True, multi=True, ctx=None):
    """Return list of (value_id, label, snippet). Skips matches preceded by 'effetto', etc.
    ctx: if given, a regex that must appear in the 40 chars before the match."""
    low = text.lower()
    out, seen = [], set()
    for pat, vid, label in rules:
        for m in re.finditer(W + '(?:' + pat + ')' + E, low):
            before = low[max(0, m.start() - 25):m.start()]
            before40 = low[max(0, m.start() - 40):m.start()]
            sentence_start = max(low.rfind('.', 0, m.start()), 0)
            sentence = low[sentence_start:m.end() + 40]
            if neg and re.search(NEG, before):
                continue
            if re.search(CROSS, sentence):
                continue
            if ctx is not None and (not re.search(ctx, before40) or re.search(INNER, before40)):
                continue
            if vid not in seen:
                seen.add(vid)
                s = text[max(0, m.start() - 40):m.end() + 30].replace('\n', ' ').strip()
                out.append((vid, label, '…' + s + '…'))
            break
        if out and not multi:
            break
    return out


def option_values(p, names):
    vals = []
    for o in p['vopts']:
        if o['name'].strip().lower() in names:
            vals.append(o['value'])
    return sorted(set(vals))


COLOR_OPTS = {'colore', 'color', 'colori', 'finitura'}
rows, plan = [], collections.defaultdict(dict)
stats = collections.Counter()

for p in P:
    c = cat_of(p)
    p['cat_name'] = (p['category'] or {}).get('fullName', '').split(' > ')[-1] or p['productType']
    title = p['title']
    desc = strip_boiler(p['full'] or '')
    have = {m['key'] for m in p['metafields']['nodes']}
    sect = materials_section(p['full'] or '')
    sect_text = ' | '.join(f'{k}: {v}' for k, v in sect.items())

    # ---- Color
    if c not in NO_COLOR and 'color-pattern' not in have:
        opts = option_values(p, COLOR_OPTS)
        hits, src, conf = [], '', ''
        if sect and len(opts) <= 1:
            # Colour of the main visible part only (seat / top / body), not of legs or hardware.
            main = next((v for k, v in sect.items()
                         if re.match(r'(Seduta|Primario|Piano|Struttura|Rivestimento|Corpo|Ante|Frontale)', k)),
                        next(iter(sect.values())))
            hits = find(COLORS, main, neg=False)
            src, conf = 'scheda Materiali', 'alta'
        if not hits and opts:
            hits = find(COLORS, ' | '.join(opts), neg=False)
            src, conf = 'varianti', 'alta'
            # A product with many colour variants: only keep if every variant names a colour
            named = [o for o in opts if find(COLORS, o, neg=False)]
            if len(named) < len(opts):
                hits = []
        if not hits:
            hits = find(COLORS, title, neg=False)
            src, conf = 'titolo', 'alta'
        if not hits and desc and not opts:
            hits = find(COLORS, desc[:400])
            src, conf = 'descrizione', 'media'
            if len(hits) > 3:   # "available from neutral to bright colours like…": a range, not the product
                hits = []
        if hits:
            plan[p['id']]['1'] = {'conf': conf, 'vals': [h[0] for h in hits]}
            for h in hits:
                shown = {'descrizione': h[2], 'scheda Materiali': sect_text[:160]}.get(src, ', '.join(opts) or title)
                rows.append([title, p['cat_name'], 'Colore', h[1], conf, src, shown])
            stats['Colore/' + conf] += 1

    # ---- Material attributes
    for attr, cats, rules, label, multi in [
        ('2797', UPHOLSTERY, UPH, 'Materiale di rivestimento', True),
        ('2786', FURNITURE, FUR, 'Materiale (mobile)', True),
        ('2777', FABRIC, FAB, 'Tessuto', True),
        ('4', MATERIAL4, MAT4, 'Materiale', False),
        ('2790', HARDWARE, HW, "Materiale dell'hardware", True),
    ]:
        if c not in cats:
            continue
        text = title + '. ' + desc
        hits, conf, src = [], '', 'testo'
        if sect:
            # Structured Actona sheet: authoritative.
            if attr == '2797':
                cover = ' | '.join(v for k, v in sect.items()
                                   if re.match(r'(Seduta|Rivestimento|Schienale|Cuscin|Imbottit|Primario|Struttura)', k))
                hits = find(rules, cover, neg=False, multi=multi)
            else:
                hits = find(rules, sect_text, neg=False, multi=multi)
            conf, src = 'alta', 'scheda Materiali'
            if hits:
                hits = [(v, l, sect_text[:160]) for v, l, _ in hits]
        if not sect:
            # Fabric/leather composition lines are the most reliable source.
            comp = re.search(r'(composizione|rivestimento|materiale)\s*:?\s*([^.]{0,80})', text, flags=re.I)
            if comp and attr in ('2777', '4'):
                hits = find(rules, comp.group(2), neg=False, multi=multi)
                conf = 'alta'
            if not hits:
                if attr == '2797':
                    # Narrative text: only words right after "rivestito in / tessuto / seduta",
                    # never inner padding or linings; PU in prose is almost always foam.
                    rules_n = [r for r in rules if r[2] != 'Poliuretano (PU)']
                    hits = find(rules_n, text, multi=multi, ctx=UPH_CTX)
                else:
                    hits = find(rules, text, multi=multi)
                conf = 'alta' if attr in ('2777', '4', '2790') else 'media'
        if hits:
            plan[p['id']][attr] = {'conf': conf, 'vals': [h[0] for h in hits]}
            for h in hits:
                rows.append([title, p['cat_name'], label, h[1], conf, src, h[2]])
            stats[label + '/' + conf] += 1

with open(OUT + '.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f, delimiter=';')
    w.writerow(['Prodotto', 'Categoria', 'Attributo', 'Valore proposto', 'Affidabilità', 'Fonte', 'Da dove l\'ho preso'])
    w.writerows(sorted(rows, key=lambda r: (r[2], r[4], r[0])))
json.dump(plan, open(OUT + '.json', 'w'))
print('righe', len(rows), 'prodotti con almeno un valore', len(plan), 'su', len(P))
for k, v in sorted(stats.items()):
    print(f'{v:5d}  {k}')

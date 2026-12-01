"""Build the Shopify writes for high-confidence attribute values.

Usage: python3 -I build_writes.py <attr_dir> <existing_metaobjects.json>
Step 1 (no ids file yet): prints the metaobjects to create -> <attr_dir>/mo_create.gql
Step 2: after creation, metaobject ids are read from existing_metaobjects.json -> metafieldsSet docs.
"""
import json, re, sys, collections

D = sys.argv[1]
existing = json.load(open(sys.argv[2]))   # {type: {taxonomy_value_id: metaobject_gid}}
plan = json.load(open(D + '/preview.json'))
P = {p['id']: p for p in json.load(open(D + '/all3.json'))}

ATTR = {  # taxonomy attribute -> (metaobject type, product metafield key)
    '1': ('shopify--color-pattern', 'color-pattern'),
    '2786': ('shopify--furniture-fixture-material', 'furniture-fixture-material'),
    '2797': ('shopify--upholstery-material', 'upholstery-material'),
    '2777': ('shopify--fabric', 'fabric'),
    '4': ('shopify--material', 'material'),
    '2790': ('shopify--hardware-material', 'hardware-material'),
}
# Label for each taxonomy value id, read from the inference script's dictionaries.
src = open(D + '/../infer_attrs.py').read()
LABEL = {}
for m in re.finditer(r"\(r'[^']*', (\d+), '([^']+)'\)", src):
    LABEL.setdefault(m.group(1), m.group(2))
HEX = {'1': '#000000', '3': '#FFFFFF', '8': '#808080', '6': '#EAD8AB', '7': '#9A5630', '15': '#282099',
       '2': '#005BD3', '9': '#05AA3D', '13': '#F61F1F', '14': '#FFE500', '10': '#FF8A00', '11': '#FFC0CB',
       '12': '#8A2BE2', '4': '#D49A06', '5': '#D3D3D3', '657': '#CD7F32', '17': '#FFFFFF'}

writes, need, skipped = [], collections.defaultdict(set), collections.Counter()
for pid, attrs in plan.items():
    have = {m['key'] for m in P[pid]['metafields']['nodes']}
    for a, v in attrs.items():
        if v['conf'] != 'alta':
            continue
        mtype, key = ATTR[a]
        if key in have:            # never overwrite what the merchant already filled in
            skipped[key] += 1
            continue
        vals = list(dict.fromkeys(str(x) for x in v['vals']))
        for x in vals:
            if x not in existing.get(mtype, {}):
                need[mtype].add(x)
        writes.append((pid, key, mtype, vals))

print('metafield da scrivere', len(writes), 'saltati (già compilati)', dict(skipped))
if any(need.values()):
    parts = []
    i = 0
    for mtype, vals in need.items():
        for x in sorted(vals, key=int):
            label = LABEL[x]
            handle = re.sub(r'[^a-z0-9]+', '-', label.lower().replace('à', 'a').replace('è', 'e')).strip('-')
            fields = [f'{{key:"label",value:{json.dumps(label)}}}']
            if mtype == 'shopify--color-pattern':
                fields += [f'{{key:"color",value:"{HEX.get(x, "#808080")}"}}',
                           f'{{key:"color_taxonomy_reference",value:"[\\"gid://shopify/TaxonomyValue/{x}\\"]"}}',
                           '{key:"pattern_taxonomy_reference",value:"gid://shopify/TaxonomyValue/2874"}']
            else:
                fields += [f'{{key:"taxonomy_reference",value:"gid://shopify/TaxonomyValue/{x}"}}']
            parts.append(f'm{i}:metaobjectUpsert(handle:{{type:"{mtype}",handle:"{handle}"}},'
                         f'metaobject:{{fields:[{",".join(fields)}]}}){{metaobject{{id type '
                         f'field(key:"taxonomy_reference"){{value}} c:field(key:"color_taxonomy_reference"){{value}}}}'
                         f'userErrors{{field message}}}}')
            i += 1
    open(D + '/mo_create.gql', 'w').write('mutation{' + ' '.join(parts) + '}')
    print('metaoggetti da creare', i, {k: len(v) for k, v in need.items()})
    sys.exit(0)

# All metaobjects exist: build metafieldsSet documents, 25 per call, 8 calls per document.
entries = [{'ownerId': pid, 'namespace': 'shopify', 'key': key,
            'type': 'list.metaobject_reference',
            'value': json.dumps([existing[mtype][x] for x in vals])} for pid, key, mtype, vals in writes]
docs = []
for d in range(0, len(entries), 200):
    chunk = entries[d:d + 200]
    calls = []
    for j in range(0, len(chunk), 25):
        arr = ','.join('{ownerId:%s,namespace:"shopify",key:%s,type:"list.metaobject_reference",value:%s}'
                       % (json.dumps(e['ownerId']), json.dumps(e['key']), json.dumps(e['value'])) for e in chunk[j:j + 25])
        calls.append(f's{j // 25}:metafieldsSet(metafields:[{arr}]){{userErrors{{field message code}}}}')
    docs.append('mutation{' + ' '.join(calls) + '}')
for n, doc in enumerate(docs):
    open(f'{D}/mf_set_{n}.gql', 'w').write(doc)
json.dump(entries, open(D + '/mf_entries.json', 'w'))
print('documenti metafieldsSet', len(docs), 'metafield totali', len(entries))

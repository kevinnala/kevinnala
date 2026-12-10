"""Caricamento massivo del listino fornitore: CSV, Excel (XLSX) e JSON, con foto opzionali in uno ZIP."""
import csv
import io
import json
import zipfile

from openpyxl import Workbook, load_workbook

# colonna standard -> nomi alternativi accettati nel file
COLONNE = {
    "nome": ["nome", "nome prodotto", "articolo", "descrizione breve", "name", "product"],
    "codice": ["codice", "sku", "codice articolo", "code", "ref"],
    "descrizione": ["descrizione", "description", "dettagli"],
    "categoria": ["categoria", "category"],
    "prezzo": ["prezzo", "prezzo unitario", "price", "prezzo netto"],
    "unita": ["unita", "unità", "um", "unit"],
    "quantita_minima": ["quantita minima", "quantità minima", "moq", "minimo", "ordine minimo"],
    "disponibilita": ["disponibilita", "disponibilità", "stock", "giacenza", "quantita", "quantità"],
    "peso_kg": ["peso", "peso kg", "peso_kg", "weight"],
    "campioni": ["campioni", "campione", "samples"],
    "prezzo_campione": ["prezzo campione", "prezzo_campione", "sample price"],
    "paesi_spedizione": ["paesi spedizione", "spedisce in", "paesi"],
    "foto": ["foto", "immagini", "images", "image"],
}
OBBLIGATORIE = ["nome", "prezzo", "quantita_minima", "disponibilita", "peso_kg"]

ESEMPIO = [
    {"nome": "Lastra poliuretano D30 200x160x10", "codice": "PU30-10", "descrizione": "Poliuretano espanso per sedute",
     "categoria": "Espansi e poliuretani", "prezzo": "18.50", "unita": "lastra", "quantita_minima": "20",
     "disponibilita": "600", "peso_kg": "9.6", "campioni": "gratis", "prezzo_campione": "",
     "paesi_spedizione": "UE", "foto": "pu30_1.jpg;pu30_2.jpg",
     "tipo": "poliuretano", "densita": "30", "portanza": "3,5", "dimensioni": "200 x 160 x 10",
     "ignifugo": "Classe 1 IM"},
    {"nome": "Velluto Lisbona 140", "codice": "VL140", "descrizione": "Velluto per imbottito, 24 colori",
     "categoria": "Tessuti di rivestimento", "prezzo": "7.90", "unita": "m", "quantita_minima": "50",
     "disponibilita": "4000", "peso_kg": "0.5", "campioni": "gratis", "prezzo_campione": "",
     "paesi_spedizione": "UE", "foto": "velluto.jpg",
     "composizione": "100% poliestere", "altezza": "140", "grammatura": "380", "martindale": "60000",
     "colori": "24", "ignifugo": "BS 5852 Crib 5"},
]
# colonne di base del modello; le altre sono i campi della scheda tecnica della categoria
COLONNE_BASE = ["nome", "codice", "descrizione", "categoria", "prezzo", "unita", "quantita_minima",
                "disponibilita", "peso_kg", "campioni", "prezzo_campione", "paesi_spedizione", "foto"]


def _normalizza(testo):
    """'Densità (kg/m³)' -> 'densita'"""
    t = testo.lower().split("(")[0].strip()
    for a, b in (("à", "a"), ("è", "e"), ("é", "e"), ("ì", "i"), ("ò", "o"), ("ù", "u")):
        t = t.replace(a, b)
    return t.replace(" ", "_")


def specifiche_da_extra(extra, campi):
    """Abbina le colonne non standard del listino ai campi della scheda tecnica della categoria
    (per chiave, es. 'densita', o per etichetta, es. 'Densita (kg/m³)')."""
    spec = {}
    for chiave, etichetta, _s in campi:
        for nome in (chiave, _normalizza(etichetta)):
            if extra.get(nome):
                spec[chiave] = extra[nome]
                break
    return spec


def _chiave(intestazione):
    h = (intestazione or "").strip().lower().replace("_", " ")
    for std, alias in COLONNE.items():
        if h == std.replace("_", " ") or h in alias:
            return std
    return None


def _righe_da_file(nome_file, dati):
    nome = nome_file.lower()
    if nome.endswith(".xlsx"):
        wb = load_workbook(io.BytesIO(dati), read_only=True, data_only=True)
        ws = wb.active
        righe = list(ws.iter_rows(values_only=True))
        if not righe:
            return []
        intest = [str(c) if c is not None else "" for c in righe[0]]
        return [dict(zip(intest, r)) for r in righe[1:] if any(c not in (None, "") for c in r)]
    if nome.endswith(".json"):
        contenuto = json.loads(dati.decode("utf-8-sig"))
        if isinstance(contenuto, dict):
            contenuto = contenuto.get("prodotti") or contenuto.get("products") or []
        return contenuto
    if nome.endswith((".csv", ".txt")):
        testo = dati.decode("utf-8-sig", errors="replace")
        try:
            dialetto = csv.Sniffer().sniff(testo[:4096], delimiters=";,\t|")
        except csv.Error:
            dialetto = csv.excel
            dialetto.delimiter = ";"
        return list(csv.DictReader(io.StringIO(testo), dialect=dialetto))
    raise ValueError("Formato non supportato: usa CSV, XLSX o JSON.")


def _numero(v, intero=False):
    if v is None or str(v).strip() == "":
        raise ValueError("vuoto")
    s = str(v).strip().replace("€", "").replace(" ", "")
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".")
    else:
        s = s.replace(",", ".")
    n = float(s)
    if n < 0:
        raise ValueError("negativo")
    return int(round(n)) if intero else n


def leggi_listino(nome_file, dati):
    """Ritorna (prodotti_validi, errori). Ogni errore e (numero_riga, messaggio)."""
    grezze = _righe_da_file(nome_file, dati)
    validi, errori = [], []
    for i, grezza in enumerate(grezze, start=2):
        r, extra = {}, {}
        for k, v in grezza.items():
            std = _chiave(str(k))
            if std:
                r[std] = v
            elif k is not None and v not in (None, ""):
                extra[_normalizza(str(k))] = str(v).strip()
        mancanti = [c for c in OBBLIGATORIE if r.get(c) in (None, "")]
        if mancanti:
            errori.append((i, "campi mancanti: " + ", ".join(mancanti)))
            continue
        try:
            campioni = str(r.get("campioni") or "no").strip().lower()
            campioni = {"si": "gratis", "sì": "gratis", "gratuiti": "gratis", "gratuito": "gratis",
                        "a pagamento": "pagamento", "free": "gratis", "paid": "pagamento",
                        "": "no", "none": "no"}.get(campioni, campioni)
            if campioni not in ("no", "gratis", "pagamento"):
                raise ValueError("campioni deve essere no, gratis o pagamento")
            p = {
                "nome": str(r["nome"]).strip(),
                "codice": str(r.get("codice") or "").strip(),
                "descrizione": str(r.get("descrizione") or "").strip(),
                "categoria": str(r.get("categoria") or "").strip(),
                "prezzo": _numero(r["prezzo"]),
                "unita": str(r.get("unita") or "pz").strip(),
                "quantita_minima": max(1, _numero(r["quantita_minima"], intero=True)),
                "disponibilita": _numero(r["disponibilita"], intero=True),
                "peso_kg": _numero(r["peso_kg"]),
                "campioni": campioni,
                "prezzo_campione": _numero(r["prezzo_campione"]) if r.get("prezzo_campione") not in (None, "") else 0,
                "paesi_spedizione": str(r.get("paesi_spedizione") or "UE").strip(),
                "foto": [f.strip() for f in str(r.get("foto") or "").replace(",", ";").split(";") if f.strip()],
                "extra": extra,
            }
            if p["prezzo"] <= 0:
                raise ValueError("il prezzo deve essere maggiore di zero")
            validi.append(p)
        except (ValueError, TypeError) as e:
            errori.append((i, str(e)))
    return validi, errori


def leggi_zip_foto(dati):
    """Ritorna {nome_file_minuscolo: bytes} delle immagini contenute nello ZIP."""
    foto = {}
    with zipfile.ZipFile(io.BytesIO(dati)) as z:
        for info in z.infolist():
            nome = info.filename.rsplit("/", 1)[-1].lower()
            if info.is_dir() or not nome.endswith((".jpg", ".jpeg", ".png", ".webp")):
                continue
            if info.file_size > 15 * 1024 * 1024:
                continue
            foto[nome] = z.read(info)
    return foto


def modello_xlsx():
    wb = Workbook()
    ws = wb.active
    ws.title = "Listino"
    intest = COLONNE_BASE + [k for r in ESEMPIO for k in r if k not in COLONNE_BASE]
    intest = list(dict.fromkeys(intest))
    ws.append(intest)
    for r in ESEMPIO:
        ws.append([r.get(k, "") for k in intest])
    note = wb.create_sheet("Istruzioni")
    for riga in [
        ["Colonna", "Obbligatoria", "Note"],
        ["nome", "si", "Il vostro nome dell'articolo (non verra mostrato ai clienti)"],
        ["prezzo", "si", "Prezzo unitario in EUR, IVA esclusa"],
        ["quantita_minima", "si", "Quantita minima che spedite per ordine"],
        ["disponibilita", "si", "Unita disponibili"],
        ["peso_kg", "si", "Peso di una unita imballata, in kg"],
        ["campioni", "no", "no / gratis / pagamento"],
        ["prezzo_campione", "no", "Se i campioni sono a pagamento"],
        ["foto", "no", "Nomi dei file separati da ; (caricare le foto in un file ZIP)"],
        ["categoria", "consigliata", "Nome della categoria (es. Espansi e poliuretani, Tessuti di rivestimento)"],
        ["altre colonne", "no", "Scheda tecnica: densita, portanza, martindale, grammatura, altezza, ignifugo, ..."],
    ]:
        note.append(riga)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def modello_csv():
    buf = io.StringIO()
    campi = list(dict.fromkeys(COLONNE_BASE + [k for r in ESEMPIO for k in r]))
    w = csv.DictWriter(buf, fieldnames=campi, delimiter=";", restval="")
    w.writeheader()
    w.writerows(ESEMPIO)
    return buf.getvalue().encode("utf-8-sig")

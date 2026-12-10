"""Regole di business: prezzi, provvigione, IVA, nomi anonimi, P.IVA, foto, stati di spedizione."""
import io
import json
import os
import random
import re
import secrets
import string
import urllib.request
import uuid
from datetime import datetime, timedelta

from PIL import Image

from db import impostazione

PAESI_UE = {
    "AT": "Austria", "BE": "Belgio", "BG": "Bulgaria", "CY": "Cipro", "CZ": "Rep. Ceca",
    "DE": "Germania", "DK": "Danimarca", "EE": "Estonia", "EL": "Grecia", "ES": "Spagna",
    "FI": "Finlandia", "FR": "Francia", "HR": "Croazia", "HU": "Ungheria", "IE": "Irlanda",
    "IT": "Italia", "LT": "Lituania", "LU": "Lussemburgo", "LV": "Lettonia", "MT": "Malta",
    "NL": "Paesi Bassi", "PL": "Polonia", "PT": "Portogallo", "RO": "Romania", "SE": "Svezia",
    "SI": "Slovenia", "SK": "Slovacchia",
}

# Formato della partita IVA per paese (senza prefisso del paese)
FORMATI_PIVA = {
    "AT": r"U\d{8}", "BE": r"[01]\d{9}", "BG": r"\d{9,10}", "CY": r"\d{8}[A-Z]",
    "CZ": r"\d{8,10}", "DE": r"\d{9}", "DK": r"\d{8}", "EE": r"\d{9}", "EL": r"\d{9}",
    "ES": r"[A-Z0-9]\d{7}[A-Z0-9]", "FI": r"\d{8}", "FR": r"[A-Z0-9]{2}\d{9}",
    "HR": r"\d{11}", "HU": r"\d{8}", "IE": r"\d{7}[A-Z]{1,2}|\d[A-Z+*]\d{5}[A-Z]",
    "IT": r"\d{11}", "LT": r"\d{9}|\d{12}", "LU": r"\d{8}", "LV": r"\d{11}", "MT": r"\d{8}",
    "NL": r"\d{9}B\d{2}", "PL": r"\d{10}", "PT": r"\d{9}", "RO": r"\d{2,10}",
    "SE": r"\d{12}", "SI": r"\d{8}", "SK": r"\d{10}",
}

TIPI_DOCUMENTO = {
    "visura": "Visura camerale (meno di 6 mesi)",
    "identita": "Documento d'identita del legale rappresentante",
    "piva": "Certificato di attribuzione P.IVA",
    "iban": "Attestazione IBAN / estratto conto intestato",
    "certificazioni": "Certificazioni di prodotto (CE, ISO, ecc.)",
    "altro": "Altro documento",
}
DOCUMENTI_OBBLIGATORI = ["visura", "identita", "piva"]


# ---------------------------------------------------------------- P.IVA

def normalizza_piva(paese, piva):
    piva = re.sub(r"[\s.\-]", "", (piva or "").upper())
    if piva.startswith(paese):
        piva = piva[len(paese):]
    if paese == "EL" and piva.startswith("GR"):
        piva = piva[2:]
    return piva


def piva_italiana_valida(piva):
    if not re.fullmatch(r"\d{11}", piva):
        return False
    s = 0
    for i, c in enumerate(piva[:10]):
        n = int(c)
        if i % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        s += n
    return (10 - s % 10) % 10 == int(piva[10])


def controlla_formato_piva(paese, piva):
    """Ritorna (ok, messaggio). Controllo offline del formato."""
    if paese not in PAESI_UE:
        return False, "Paese non UE: la piattaforma lavora solo con aziende dell'Unione Europea."
    formato = FORMATI_PIVA.get(paese)
    if formato and not re.fullmatch(formato, piva):
        return False, f"Formato P.IVA non valido per {PAESI_UE[paese]}."
    if paese == "IT" and not piva_italiana_valida(piva):
        return False, "P.IVA italiana non valida (cifra di controllo errata)."
    return True, "Formato corretto"


def verifica_vies(paese, piva, timeout=8):
    """Interroga il servizio VIES della Commissione Europea.
    Ritorna (esito, dettagli) con esito in {'valida','non valida','non verificata'}."""
    url = "https://ec.europa.eu/taxation_customs/vies/rest-api/check-vat-number"
    corpo = json.dumps({"countryCode": paese, "vatNumber": piva}).encode()
    req = urllib.request.Request(url, data=corpo, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            dati = json.loads(r.read().decode())
        if dati.get("valid"):
            return "valida", {"nome": dati.get("name"), "indirizzo": dati.get("address")}
        return "non valida", {}
    except Exception as e:  # rete assente, servizio VIES non raggiungibile, ecc.
        return "non verificata", {"errore": str(e)[:200]}


# ---------------------------------------------------------------- Prezzi e provvigione

def provvigione_prodotto(prodotto, categoria=None, db=None):
    """Percentuale da applicare: prodotto > categoria > generale."""
    if prodotto["provvigione"] is not None:
        return float(prodotto["provvigione"])
    if categoria is not None and categoria["provvigione"] is not None:
        return float(categoria["provvigione"])
    return float(impostazione("provvigione", db))


def prezzo_vendita(prezzo_fornitore, perc, db=None):
    """Prezzo al cliente (IVA esclusa) a partire dal prezzo del fornitore.
    modo 'venduto': la provvigione e la percentuale esatta del prezzo di vendita.
    modo 'costo'  : ricarico percentuale sul prezzo del fornitore."""
    modo = impostazione("modo_provvigione", db)
    if modo == "costo":
        p = prezzo_fornitore * (1 + perc / 100)
    else:
        p = prezzo_fornitore / (1 - perc / 100)
    return round(p, 2)


def costo_spedizione(peso_kg, paese_cliente, db=None):
    base = float(impostazione("sped_base", db))
    per_kg = float(impostazione("sped_kg", db))
    extra = 0.0 if paese_cliente == impostazione("paese_sede", db) else float(impostazione("sped_estero_extra", db))
    return round(base + per_kg * peso_kg + extra, 2)


def regime_iva(paese_cliente, vies_esito, db=None):
    """Venditore con sede in Italia, clienti aziende UE.
    - cliente italiano: IVA 22%
    - cliente UE con P.IVA valida in VIES: non imponibile, inversione contabile
    - altrimenti: IVA 22% (cessione senza requisiti per il regime intracomunitario)"""
    if paese_cliente == impostazione("paese_sede", db):
        return 22.0, "IVA ordinaria 22%"
    if vies_esito == "valida":
        return 0.0, "Non imponibile art. 41 D.L. 331/1993 - inversione contabile"
    return 22.0, "IVA 22% (P.IVA del cliente non verificata in VIES)"


def euro(v):
    s = f"{v:,.2f}"
    return "€ " + s.replace(",", "X").replace(".", ",").replace("X", ".")


# ---------------------------------------------------------------- Nomi anonimi

NOMI_A = [
    "Aurora", "Vela", "Orione", "Altea", "Brezza", "Cometa", "Delta", "Eclisse", "Fenice",
    "Ginestra", "Iride", "Lince", "Maestrale", "Nadir", "Ombra", "Perla", "Quarzo", "Rubino",
    "Sirio", "Tramonto", "Ulivo", "Vesta", "Zefiro", "Atlante", "Borea", "Corallo", "Diana",
    "Elba", "Faro", "Granito", "Levante", "Marea", "Nettuno", "Onda", "Polaris", "Rugiada",
    "Scirocco", "Tirreno", "Vega", "Zenit", "Agata", "Brina", "Cedro", "Dune", "Etna",
]
NOMI_B = [
    "Classic", "Pro", "Plus", "Prime", "Select", "Essential", "Premium", "Natura", "Terra",
    "Studio", "Linea", "Forte", "Pura", "Viva", "Nova", "Max", "Eco", "One", "Lux", "Basic",
]


def sigla_categoria(nome_categoria):
    lettere = re.sub(r"[^A-Z]", "", (nome_categoria or "GEN").upper())
    return (lettere + "XXX")[:3]


def genera_nome_pubblico(db, nome_categoria=None):
    """Genera nome commerciale e codice articolo pubblici, entrambi univoci.
    Il vincolo UNIQUE del database impedisce comunque qualsiasi sovrapposizione."""
    sigla = sigla_categoria(nome_categoria)

    def libero(campo, valore):
        return not db.execute(f"SELECT 1 FROM prodotti WHERE {campo} = ?", (valore,)).fetchone()

    nome = None
    for tentativo in range(2000):
        candidato = f"{random.choice(NOMI_A)} {random.choice(NOMI_B)}"
        if tentativo > 300:  # combinazioni quasi esaurite: aggiunge una serie numerica
            candidato += f" {random.randint(2, 99)}"
        if libero("nome_pubblico", candidato):
            nome = candidato
            break
    for _ in range(2000):
        codice = f"{sigla}-{random.randint(1000, 99999 if _ > 500 else 9999)}"
        if libero("codice_pubblico", codice):
            break
    if not nome:
        raise RuntimeError("Impossibile generare un nome univoco")
    return nome, codice


# ---------------------------------------------------------------- Foto

def salva_foto_anonima(dati, cartella, max_lato=1600):
    """Ricodifica la foto: rimuove EXIF/GPS e qualsiasi metadato del fornitore."""
    img = Image.open(io.BytesIO(dati))
    img = img.convert("RGB")
    img.thumbnail((max_lato, max_lato))
    nome = f"{uuid.uuid4().hex}.jpg"
    pulita = Image.new("RGB", img.size)
    pulita.paste(img)
    pulita.save(os.path.join(cartella, nome), "JPEG", quality=85)
    return nome


# ---------------------------------------------------------------- Ordini e spedizioni

def codice_ordine():
    return "ORD-" + datetime.now().strftime("%y%m") + "-" + "".join(random.choices(string.digits, k=5))


def codice_tracking():
    return "TRK" + "".join(random.choices(string.ascii_uppercase + string.digits, k=9))


def token_scan():
    return secrets.token_urlsafe(12)


def pin_consegna():
    return f"{random.randint(0, 999999):06d}"


# stato -> (etichetta interna, etichetta per il cliente)
STATI_SPEDIZIONE = {
    "da_preparare": ("Da preparare dal fornitore", "Ordine in preparazione"),
    "pronta_ritiro": ("Pronta per il ritiro", "Ordine in preparazione"),
    "ritirata": ("Ritirata, in viaggio verso il magazzino", "In transito verso il nostro magazzino"),
    "in_magazzino": ("Arrivata al magazzino, da controllare", "Arrivata al nostro magazzino"),
    "conforme": ("Controllata: conforme, da spedire al cliente", "Controllo qualita superato"),
    "non_conforme": ("Controllata: NON conforme", "Controllo qualita in corso"),
    "in_consegna": ("Partita dal magazzino, in consegna", "In consegna"),
    "consegnata": ("Consegnata al cliente", "Consegnata"),
    "reso_fornitore": ("Respinta e resa al fornitore", "Spedizione annullata - verrai contattato"),
}

# chi puo portare la spedizione da uno stato all'altro
TRANSIZIONI = {
    "fornitore": {"da_preparare": ["pronta_ritiro"]},
    "magazzino": {
        "pronta_ritiro": ["ritirata"],
        "ritirata": ["in_magazzino"],
        "in_magazzino": ["conforme", "non_conforme"],
        "conforme": ["in_consegna"],
        "in_consegna": ["consegnata"],
    },
}
TRANSIZIONI["admin"] = {
    **{k: list(v) for k, v in TRANSIZIONI["magazzino"].items()},
    "da_preparare": ["pronta_ritiro"],
    "non_conforme": ["conforme", "reso_fornitore"],
}


def stati_successivi(ruolo, stato):
    return TRANSIZIONI.get(ruolo, {}).get(stato, [])


def scadenza_pagamento(db=None):
    giorni = int(impostazione("giorni_pagamento", db))
    return (datetime.now() + timedelta(days=giorni)).strftime("%Y-%m-%d")

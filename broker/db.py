"""Database SQLite: schema e funzioni di accesso."""
import os
import sqlite3

from flask import g

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("BROKER_DB", os.path.join(BASE_DIR, "broker.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS impostazioni (
    chiave TEXT PRIMARY KEY,
    valore TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS utenti (
    id INTEGER PRIMARY KEY,
    email TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    ruolo TEXT NOT NULL CHECK (ruolo IN ('admin','fornitore','cliente','magazzino')),
    creato TEXT DEFAULT (datetime('now','localtime'))
);

-- Aziende: fornitori e clienti (entrambi B2B)
CREATE TABLE IF NOT EXISTS fornitori (
    id INTEGER PRIMARY KEY,
    utente_id INTEGER UNIQUE REFERENCES utenti(id),
    ragione_sociale TEXT NOT NULL,
    piva TEXT NOT NULL,
    paese TEXT NOT NULL,
    regione TEXT,
    indirizzo TEXT, citta TEXT, cap TEXT,
    pec TEXT, telefono TEXT, iban TEXT,
    legale_rappresentante TEXT,
    vies_esito TEXT,                -- valida / non valida / non verificata
    stato TEXT NOT NULL DEFAULT 'bozza'
        CHECK (stato IN ('bozza','in_verifica','approvato','rifiutato','sospeso')),
    note_admin TEXT,
    creato TEXT DEFAULT (datetime('now','localtime')),
    UNIQUE (paese, piva)
);

CREATE TABLE IF NOT EXISTS documenti_fornitore (
    id INTEGER PRIMARY KEY,
    fornitore_id INTEGER NOT NULL REFERENCES fornitori(id),
    tipo TEXT NOT NULL,
    file TEXT NOT NULL,
    nome_originale TEXT,
    stato TEXT NOT NULL DEFAULT 'da_controllare'
        CHECK (stato IN ('da_controllare','valido','non_valido')),
    caricato TEXT DEFAULT (datetime('now','localtime'))
);

CREATE TABLE IF NOT EXISTS clienti (
    id INTEGER PRIMARY KEY,
    utente_id INTEGER UNIQUE REFERENCES utenti(id),
    ragione_sociale TEXT NOT NULL,
    piva TEXT NOT NULL,
    paese TEXT NOT NULL,
    indirizzo TEXT, citta TEXT, cap TEXT,
    sdi_pec TEXT, telefono TEXT,
    vies_esito TEXT,
    creato TEXT DEFAULT (datetime('now','localtime'))
);

CREATE TABLE IF NOT EXISTS categorie (
    id INTEGER PRIMARY KEY,
    nome TEXT UNIQUE NOT NULL,
    slug TEXT UNIQUE NOT NULL,
    provvigione REAL               -- NULL = usa la provvigione generale
);

CREATE TABLE IF NOT EXISTS prodotti (
    id INTEGER PRIMARY KEY,
    fornitore_id INTEGER NOT NULL REFERENCES fornitori(id),
    categoria_id INTEGER REFERENCES categorie(id),
    -- dati interni del fornitore (mai mostrati al pubblico)
    nome_fornitore TEXT NOT NULL,
    codice_fornitore TEXT,
    descrizione TEXT,
    prezzo_fornitore REAL NOT NULL,       -- EUR per unita, IVA esclusa
    unita TEXT NOT NULL DEFAULT 'pz',
    quantita_minima INTEGER NOT NULL DEFAULT 1,
    disponibilita INTEGER NOT NULL DEFAULT 0,
    peso_kg REAL NOT NULL DEFAULT 0,      -- per unita
    giorni_preparazione INTEGER DEFAULT 3,
    campioni TEXT NOT NULL DEFAULT 'no' CHECK (campioni IN ('no','gratis','pagamento')),
    prezzo_campione REAL DEFAULT 0,
    paesi_spedizione TEXT DEFAULT 'UE',
    specifiche TEXT,                      -- scheda tecnica in JSON (campi della categoria)
    -- dati pubblici decisi dalla piattaforma
    nome_pubblico TEXT UNIQUE,
    codice_pubblico TEXT UNIQUE,
    descrizione_pubblica TEXT,
    provvigione REAL,                     -- NULL = usa categoria / generale
    stato TEXT NOT NULL DEFAULT 'in_revisione'
        CHECK (stato IN ('in_revisione','pubblicato','rifiutato','sospeso')),
    note_admin TEXT,
    creato TEXT DEFAULT (datetime('now','localtime'))
);

CREATE TABLE IF NOT EXISTS immagini_prodotto (
    id INTEGER PRIMARY KEY,
    prodotto_id INTEGER NOT NULL REFERENCES prodotti(id),
    file TEXT NOT NULL,
    ordine INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS ordini (
    id INTEGER PRIMARY KEY,
    codice TEXT UNIQUE NOT NULL,
    cliente_id INTEGER NOT NULL REFERENCES clienti(id),
    stato TEXT NOT NULL DEFAULT 'in_attesa_pagamento'
        CHECK (stato IN ('in_attesa_pagamento','pagato','in_lavorazione','consegnato','annullato')),
    metodo_pagamento TEXT,
    imponibile_merce REAL NOT NULL,
    spedizione REAL NOT NULL,
    aliquota_iva REAL NOT NULL,
    regime_iva TEXT,
    iva REAL NOT NULL,
    totale REAL NOT NULL,
    indirizzo_consegna TEXT,
    pin_consegna TEXT NOT NULL,
    creato TEXT DEFAULT (datetime('now','localtime')),
    pagato_il TEXT
);

CREATE TABLE IF NOT EXISTS righe_ordine (
    id INTEGER PRIMARY KEY,
    ordine_id INTEGER NOT NULL REFERENCES ordini(id),
    prodotto_id INTEGER NOT NULL REFERENCES prodotti(id),
    spedizione_id INTEGER REFERENCES spedizioni(id),
    quantita INTEGER NOT NULL,
    campione INTEGER NOT NULL DEFAULT 0,
    prezzo_fornitore REAL NOT NULL,       -- unitario, congelato al momento dell'ordine
    prezzo_vendita REAL NOT NULL,         -- unitario, congelato al momento dell'ordine
    provvigione REAL NOT NULL
);

-- Una spedizione per fornitore per ordine: fornitore -> magazzino -> cliente
CREATE TABLE IF NOT EXISTS spedizioni (
    id INTEGER PRIMARY KEY,
    ordine_id INTEGER NOT NULL REFERENCES ordini(id),
    fornitore_id INTEGER NOT NULL REFERENCES fornitori(id),
    tracking TEXT UNIQUE NOT NULL,
    token_scan TEXT UNIQUE NOT NULL,
    stato TEXT NOT NULL DEFAULT 'da_preparare',
    colli INTEGER DEFAULT 1,
    peso_kg REAL DEFAULT 0,
    vettore_ritiro TEXT, tracking_vettore_ritiro TEXT,
    vettore_consegna TEXT, tracking_vettore_consegna TEXT,
    aggiornato TEXT DEFAULT (datetime('now','localtime'))
);

CREATE TABLE IF NOT EXISTS eventi_tracking (
    id INTEGER PRIMARY KEY,
    spedizione_id INTEGER NOT NULL REFERENCES spedizioni(id),
    stato TEXT NOT NULL,
    luogo TEXT,
    nota TEXT,
    pubblico INTEGER NOT NULL DEFAULT 1,
    utente_id INTEGER REFERENCES utenti(id),
    quando TEXT DEFAULT (datetime('now','localtime'))
);

-- Pagamenti ai fornitori: bloccati finche la merce non e consegnata al cliente
CREATE TABLE IF NOT EXISTS pagamenti_fornitori (
    id INTEGER PRIMARY KEY,
    spedizione_id INTEGER UNIQUE NOT NULL REFERENCES spedizioni(id),
    fornitore_id INTEGER NOT NULL REFERENCES fornitori(id),
    importo REAL NOT NULL,
    stato TEXT NOT NULL DEFAULT 'bloccato'
        CHECK (stato IN ('bloccato','da_pagare','pagato','sospeso')),
    scadenza TEXT,
    pagato_il TEXT,
    riferimento TEXT
);
"""

IMPOSTAZIONI_PREDEFINITE = {
    "provvigione": "12",             # percentuale
    "modo_provvigione": "venduto",   # 'venduto' = 12% del prezzo di vendita; 'costo' = +12% sul costo
    "sped_base": "15",               # EUR per spedizione (per fornitore)
    "sped_kg": "0.60",               # EUR per kg
    "sped_estero_extra": "10",       # EUR in piu fuori dall'Italia
    "giorni_pagamento": "7",         # giorni dopo la consegna per pagare il fornitore
    "paese_sede": "IT",
    "magazzino": "Magazzino centrale",
}


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(conn=None):
    own = conn is None
    if own:
        conn = sqlite3.connect(DB_PATH)
    conn.executescript(SCHEMA)
    # aggiornamento dei database creati con versioni precedenti
    colonne = {r[1] for r in conn.execute("PRAGMA table_info(prodotti)")}
    if "specifiche" not in colonne:
        conn.execute("ALTER TABLE prodotti ADD COLUMN specifiche TEXT")
    for k, v in IMPOSTAZIONI_PREDEFINITE.items():
        conn.execute("INSERT OR IGNORE INTO impostazioni (chiave, valore) VALUES (?, ?)", (k, v))
    # categorie del settore, solo su un database nuovo
    if conn.execute("SELECT COUNT(*) FROM categorie").fetchone()[0] == 0:
        from settore import CATEGORIE
        for slug, nome, _u, _c in CATEGORIE:
            conn.execute("INSERT INTO categorie (nome, slug) VALUES (?, ?)", (nome, slug))
    conn.commit()
    if own:
        conn.close()


def impostazione(chiave, db=None):
    db = db or get_db()
    row = db.execute("SELECT valore FROM impostazioni WHERE chiave = ?", (chiave,)).fetchone()
    return row[0] if row else IMPOSTAZIONI_PREDEFINITE.get(chiave)

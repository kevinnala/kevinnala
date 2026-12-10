"""Crea un database dimostrativo con utenti, fornitori, categorie e prodotti.
Uso: python3 seed.py   (cancella e ricrea broker.db)"""
import os
import random
import sqlite3

from PIL import Image, ImageDraw
from werkzeug.security import generate_password_hash

import db as D
import logica as L

PASSWORD = "demo12345"


class _FintoDb:
    """Adattatore minimo per usare le funzioni di logica fuori da una richiesta Flask."""
    def __init__(self, conn):
        self.conn = conn

    def execute(self, *a):
        return self.conn.execute(*a)


def foto_demo(cartella, colore, testo):
    img = Image.new("RGB", (800, 600), colore)
    d = ImageDraw.Draw(img)
    for i in range(0, 800, 40):
        d.line([(i, 0), (i + 300, 600)], fill=tuple(min(255, c + 18) for c in colore), width=12)
    d.rectangle([250, 220, 550, 380], fill=(255, 255, 255))
    d.text((270, 290), testo[:34], fill=(30, 30, 30))
    nome = f"demo_{random.randint(10**8, 10**9)}.jpg"
    img.save(os.path.join(cartella, nome), "JPEG", quality=80)
    return nome


def main():
    if os.path.exists(D.DB_PATH):
        os.remove(D.DB_PATH)
    conn = sqlite3.connect(D.DB_PATH)
    conn.row_factory = sqlite3.Row
    D.init_db(conn)
    cartella_foto = os.path.join(D.BASE_DIR, "uploads", "foto")
    os.makedirs(cartella_foto, exist_ok=True)

    def utente(email, ruolo):
        return conn.execute("INSERT INTO utenti (email, password, ruolo) VALUES (?,?,?)",
                            (email, generate_password_hash(PASSWORD), ruolo)).lastrowid

    utente("admin@demo.it", "admin")
    utente("magazzino@demo.it", "magazzino")

    categorie = {}
    for nome, prov in [("Alimentari", None), ("Edilizia", 10), ("Imballaggi", None),
                       ("Tessile", 14), ("Arredo", None), ("Elettronica", 8)]:
        slug = nome.lower()
        categorie[nome] = conn.execute("INSERT INTO categorie (nome, slug, provvigione) VALUES (?,?,?)",
                                       (nome, slug, prov)).lastrowid

    fornitori = [
        ("fornitore1@demo.it", "Oleificio Demo S.r.l.", "IT", "01234567897", "Puglia", "Bari", "approvato"),
        ("fornitore2@demo.it", "Demo Baustoffe GmbH", "DE", "123456789", "Baviera", "Monaco", "approvato"),
        ("fornitore3@demo.it", "Textil Demo S.L.", "ES", "B1234567X", "Catalogna", "Barcellona", "in_verifica"),
    ]
    fid = {}
    for email, rs, paese, piva, reg, citta, stato in fornitori:
        uid = utente(email, "fornitore")
        fid[email] = conn.execute(
            """INSERT INTO fornitori (utente_id, ragione_sociale, piva, paese, regione, indirizzo, citta, cap,
               iban, legale_rappresentante, vies_esito, stato) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (uid, rs, piva, paese, reg, "Via Esempio 1", citta, "00000", "IT60X0542811101000000123456",
             "Mario Rossi", "non verificata", stato)).lastrowid

    uid = utente("cliente@demo.it", "cliente")
    conn.execute("""INSERT INTO clienti (utente_id, ragione_sociale, piva, paese, indirizzo, citta, cap, sdi_pec, vies_esito)
                    VALUES (?,?,?,?,?,?,?,?,?)""",
                 (uid, "Cliente Demo S.p.A.", "12345678903", "IT", "Via Roma 10", "Milano", "20100", "ABC1234", "valida"))
    uid = utente("cliente.fr@demo.it", "cliente")
    conn.execute("""INSERT INTO clienti (utente_id, ragione_sociale, piva, paese, indirizzo, citta, cap, vies_esito)
                    VALUES (?,?,?,?,?,?,?,?)""",
                 (uid, "Client Démo SARL", "AB123456789", "FR", "Rue de Paris 5", "Lione", "69001", "valida"))

    prodotti = [
        ("fornitore1@demo.it", "Alimentari", "Olio EVO latta 5L", "OEV5", "Olio extravergine di oliva, latta 5 litri.", 32.5, "latta", 20, 800, 4.8, "pagamento", 35, (95, 120, 40)),
        ("fornitore1@demo.it", "Alimentari", "Pasta di semola 5kg", "PS5", "Pasta di semola di grano duro, sacco 5 kg.", 7.9, "sacco", 50, 3000, 5.1, "gratis", 0, (210, 170, 80)),
        ("fornitore1@demo.it", "Alimentari", "Passata di pomodoro 680g", "PP680", "Passata di pomodoro, cartone da 12 bottiglie.", 11.4, "cartone", 40, 1500, 9.0, "gratis", 0, (180, 40, 40)),
        ("fornitore2@demo.it", "Edilizia", "Pannello isolante 120mm", "PI120", "Pannello isolante in lana di roccia 1200x600x120 mm.", 18.0, "pz", 100, 5000, 3.2, "pagamento", 25, (200, 200, 190)),
        ("fornitore2@demo.it", "Edilizia", "Adesivo per piastrelle C2TE 25kg", "AD25", "Adesivo cementizio C2TE, sacco 25 kg.", 9.6, "sacco", 60, 4000, 25.0, "no", 0, (130, 130, 140)),
        ("fornitore2@demo.it", "Imballaggi", "Scatola cartone doppia onda 60x40x40", "SC604040", "Scatola americana doppia onda, fascio da 20.", 21.0, "fascio", 25, 1200, 9.5, "gratis", 0, (170, 130, 90)),
        ("fornitore3@demo.it", "Tessile", "Tessuto cotone 150cm", "TC150", "Tessuto 100% cotone, altezza 150 cm, rotolo 50 m.", 140.0, "rotolo", 5, 300, 12.0, "pagamento", 20, (60, 90, 160)),
    ]
    fake = _FintoDb(conn)
    for email, cat, nome, codice, descr, prezzo, unita, moq, disp, peso, camp, pcamp, colore in prodotti:
        f_id = fid[email]
        approvato = conn.execute("SELECT stato FROM fornitori WHERE id = ?", (f_id,)).fetchone()[0] == "approvato"
        nome_pub, cod_pub = L.genera_nome_pubblico(fake, cat)
        pid = conn.execute(
            """INSERT INTO prodotti (fornitore_id, categoria_id, nome_fornitore, codice_fornitore, descrizione,
               prezzo_fornitore, unita, quantita_minima, disponibilita, peso_kg, campioni, prezzo_campione,
               nome_pubblico, codice_pubblico, descrizione_pubblica, stato)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (f_id, categorie[cat], nome, codice, descr, prezzo, unita, moq, disp, peso, camp, pcamp,
             nome_pub if approvato else None, cod_pub if approvato else None, descr,
             "pubblicato" if approvato else "in_revisione")).lastrowid
        conn.execute("INSERT INTO immagini_prodotto (prodotto_id, file, ordine) VALUES (?,?,0)",
                     (pid, foto_demo(cartella_foto, colore, nome_pub if approvato else nome)))
    conn.commit()
    conn.close()
    print("Database demo creato:", D.DB_PATH)
    print(f"Accessi (password per tutti: {PASSWORD}):")
    for e in ["admin@demo.it", "magazzino@demo.it", "fornitore1@demo.it", "fornitore2@demo.it",
              "fornitore3@demo.it (in verifica)", "cliente@demo.it (IT)", "cliente.fr@demo.it (FR)"]:
        print("  ", e)


if __name__ == "__main__":
    main()

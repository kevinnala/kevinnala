"""Crea un database dimostrativo con utenti, fornitori, categorie e prodotti.
Uso: python3 seed.py   (cancella e ricrea broker.db)"""
import os
import random
import sqlite3

from PIL import Image, ImageDraw, ImageFilter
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


def _schiarisci(c, f):
    return tuple(int(v + (255 - v) * f) for v in c)


def _scurisci(c, f):
    return tuple(int(v * (1 - f)) for v in c)


def foto_demo(cartella, colore, forma):
    """Foto dimostrativa: sagoma del prodotto su fondo morbido con ombra (disegnata a 2x e ridotta)."""
    W, H = 1600, 1200
    sfondo_a, sfondo_b = _schiarisci(colore, .86), _schiarisci(colore, .70)
    img = Image.new("RGB", (W, H), sfondo_a)
    d = ImageDraw.Draw(img)
    for y in range(H):  # gradiente verticale
        t = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(sfondo_a, sfondo_b)))
    d.rectangle([0, int(H * .74), W, H], fill=_schiarisci(colore, .62))
    ombra = Image.new("L", (W, H), 0)
    ImageDraw.Draw(ombra).ellipse([W * .26, H * .70, W * .74, H * .80], fill=110)
    ombra = ombra.filter(ImageFilter.GaussianBlur(40))
    img.paste(_scurisci(colore, .55), (0, 0), ombra)
    d = ImageDraw.Draw(img)
    base, luce, buio = colore, _schiarisci(colore, .25), _scurisci(colore, .25)
    cx = W // 2
    if forma == "latta":
        d.rounded_rectangle([cx - 230, 330, cx + 230, 900], 26, fill=base)
        d.rounded_rectangle([cx - 230, 330, cx - 150, 900], 26, fill=luce)
        d.rectangle([cx - 230, 520, cx + 230, 720], fill=_schiarisci(colore, .8))
        d.rectangle([cx - 230, 600, cx + 230, 612], fill=buio)
        d.rounded_rectangle([cx + 60, 270, cx + 150, 340], 12, fill=buio)
        d.arc([cx - 150, 190, cx + 60, 380], 180, 360, fill=buio, width=22)
    elif forma == "sacco":
        d.polygon([(cx - 250, 900), (cx - 300, 450), (cx - 220, 330), (cx + 220, 330), (cx + 300, 450), (cx + 250, 900)], fill=base)
        d.polygon([(cx - 250, 900), (cx - 300, 450), (cx - 220, 330), (cx - 150, 330), (cx - 200, 900)], fill=luce)
        d.rectangle([cx - 230, 300, cx + 230, 350], fill=buio)
        d.rounded_rectangle([cx - 160, 520, cx + 160, 720], 18, fill=_schiarisci(colore, .82))
        d.ellipse([cx - 40, 570, cx + 40, 650], fill=base)
    elif forma in ("cartone", "scatola"):
        fronte = [(cx - 330, 520), (cx + 120, 520), (cx + 120, 900), (cx - 330, 900)]
        lato = [(cx + 120, 520), (cx + 330, 420), (cx + 330, 790), (cx + 120, 900)]
        sopra = [(cx - 330, 520), (cx - 120, 420), (cx + 330, 420), (cx + 120, 520)]
        d.polygon(fronte, fill=base)
        d.polygon(lato, fill=buio)
        d.polygon(sopra, fill=luce)
        d.polygon([(cx - 130, 520), (cx + 80, 420), (cx + 130, 420), (cx - 80, 520)], fill=_schiarisci(colore, .55))
        d.rectangle([cx - 130, 520, cx - 80, 900], fill=_schiarisci(colore, .55) if forma == "scatola" else _schiarisci(colore, .35))
        if forma == "cartone":
            d.rounded_rectangle([cx - 290, 640, cx + 80, 780], 14, fill=_schiarisci(colore, .85))
    elif forma == "pannelli":
        for i in range(5):
            y = 860 - i * 95
            d.polygon([(cx - 380, y), (cx + 200, y), (cx + 380, y - 120), (cx - 200, y - 120)], fill=luce if i == 4 else base)
            d.rectangle([cx - 380, y, cx + 200, y + 80], fill=_scurisci(colore, .08 + i * .02))
            d.polygon([(cx + 200, y), (cx + 380, y - 120), (cx + 380, y - 40), (cx + 200, y + 80)], fill=buio)
    else:  # rotolo
        d.rectangle([cx - 300, 520, cx + 260, 880], fill=base)
        for k in range(6):
            d.line([(cx - 300 + k * 100, 520), (cx - 240 + k * 100, 880)], fill=luce, width=10)
        d.rectangle([cx - 300, 520, cx + 260, 580], fill=luce)
        d.ellipse([cx + 170, 520, cx + 350, 880], fill=buio)
        d.ellipse([cx + 225, 650, cx + 295, 750], fill=_schiarisci(colore, .7))
    img = img.resize((800, 600), Image.LANCZOS)
    nome = f"demo_{random.randint(10**8, 10**9)}.jpg"
    img.save(os.path.join(cartella, nome), "JPEG", quality=86)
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
        ("fornitore1@demo.it", "Alimentari", "Olio EVO latta 5L", "OEV5", "Olio extravergine di oliva, latta 5 litri.", 32.5, "latta", 20, 800, 4.8, "pagamento", 35, (92, 120, 52), "latta"),
        ("fornitore1@demo.it", "Alimentari", "Pasta di semola 5kg", "PS5", "Pasta di semola di grano duro, sacco 5 kg.", 7.9, "sacco", 50, 3000, 5.1, "gratis", 0, (196, 150, 70), "sacco"),
        ("fornitore1@demo.it", "Alimentari", "Passata di pomodoro 680g", "PP680", "Passata di pomodoro, cartone da 12 bottiglie.", 11.4, "cartone", 40, 1500, 9.0, "gratis", 0, (176, 64, 48), "cartone"),
        ("fornitore2@demo.it", "Edilizia", "Pannello isolante 120mm", "PI120", "Pannello isolante in lana di roccia 1200x600x120 mm.", 18.0, "pz", 100, 5000, 3.2, "pagamento", 25, (168, 160, 140), "pannelli"),
        ("fornitore2@demo.it", "Edilizia", "Adesivo per piastrelle C2TE 25kg", "AD25", "Adesivo cementizio C2TE, sacco 25 kg.", 9.6, "sacco", 60, 4000, 25.0, "no", 0, (108, 116, 128), "sacco"),
        ("fornitore2@demo.it", "Imballaggi", "Scatola cartone doppia onda 60x40x40", "SC604040", "Scatola americana doppia onda, fascio da 20.", 21.0, "fascio", 25, 1200, 9.5, "gratis", 0, (176, 132, 86), "scatola"),
        ("fornitore3@demo.it", "Tessile", "Tessuto cotone 150cm", "TC150", "Tessuto 100% cotone, altezza 150 cm, rotolo 50 m.", 140.0, "rotolo", 5, 300, 12.0, "pagamento", 20, (52, 86, 140), "rotolo"),
    ]
    fake = _FintoDb(conn)
    for email, cat, nome, codice, descr, prezzo, unita, moq, disp, peso, camp, pcamp, colore, forma in prodotti:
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
                     (pid, foto_demo(cartella_foto, colore, forma)))
    conn.commit()
    conn.close()
    print("Database demo creato:", D.DB_PATH)
    print(f"Accessi (password per tutti: {PASSWORD}):")
    for e in ["admin@demo.it", "magazzino@demo.it", "fornitore1@demo.it", "fornitore2@demo.it",
              "fornitore3@demo.it (in verifica)", "cliente@demo.it (IT)", "cliente.fr@demo.it (FR)"]:
        print("  ", e)


if __name__ == "__main__":
    main()

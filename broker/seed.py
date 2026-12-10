"""Crea un database dimostrativo con utenti, fornitori, categorie e prodotti.
Uso: python3 seed.py   (cancella e ricrea broker.db)"""
import json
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
    elif forma == "blocco":  # lastre di espanso impilate, angoli morbidi
        for i in range(3):
            y = 880 - i * 150
            d.rounded_rectangle([cx - 360, y - 130, cx + 220, y], 30, fill=_scurisci(colore, .04 * (2 - i)))
            d.polygon([(cx + 200, y - 128), (cx + 360, y - 210), (cx + 360, y - 70), (cx + 210, y)], fill=buio)
        d.polygon([(cx - 340, 432), (cx - 170, 350), (cx + 360, 350), (cx + 200, 432)], fill=luce)
        for x in range(cx - 330, cx + 200, 26):  # porosita
            for y in range(470, 880, 34):
                d.ellipse([x, y, x + 5, y + 5], fill=_scurisci(colore, .12))
    elif forma == "molle":  # pannello di molle insacchettate
        d.rounded_rectangle([cx - 380, 470, cx + 380, 880], 20, fill=_schiarisci(colore, .55))
        for r in range(4):
            for c in range(8):
                x0, y0 = cx - 350 + c * 88, 495 + r * 96
                d.rounded_rectangle([x0, y0, x0 + 76, y0 + 84], 22, fill=base)
                d.ellipse([x0 + 12, y0 + 10, x0 + 64, y0 + 30], fill=luce)
    elif forma == "piedini":
        for i, dx in enumerate((-260, 0, 260)):
            h = 420 if i != 1 else 470
            top = 880 - h
            d.rounded_rectangle([cx + dx - 70, top, cx + dx + 70, top + 40], 10, fill=luce)
            d.polygon([(cx + dx - 60, top + 40), (cx + dx + 60, top + 40), (cx + dx + 28, 880), (cx + dx - 28, 880)], fill=base)
            d.polygon([(cx + dx - 60, top + 40), (cx + dx - 30, top + 40), (cx + dx - 14, 880), (cx + dx - 28, 880)], fill=_schiarisci(colore, .3))
    elif forma == "bombola":
        for i, dx in enumerate((-190, 80)):
            d.rounded_rectangle([cx + dx - 110, 360 + i * 40, cx + dx + 110, 890], 40, fill=base)
            d.rectangle([cx + dx - 110, 520 + i * 40, cx + dx + 110, 700 + i * 40], fill=_schiarisci(colore, .8))
            d.rounded_rectangle([cx + dx - 60, 280 + i * 40, cx + dx + 60, 370 + i * 40], 14, fill=buio)
            d.rounded_rectangle([cx + dx - 110, 360 + i * 40, cx + dx - 70, 890], 30, fill=luce)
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

    categorie = {r[0]: r[1] for r in conn.execute("SELECT slug, id FROM categorie")}
    conn.execute("UPDATE categorie SET provvigione = 10 WHERE slug = 'meccanismi'")  # esempio di provvigione per categoria

    fornitori = [
        ("fornitore1@demo.it", "Espansi Demo S.r.l.", "IT", "01234567897", "Lombardia", "Monza", "approvato"),
        ("fornitore2@demo.it", "Tessiture Demo S.p.A.", "IT", "00743110157", "Toscana", "Prato", "approvato"),
        ("fornitore3@demo.it", "Federn Demo GmbH", "DE", "123456789", "Baviera", "Norimberga", "approvato"),
        ("fornitore4@demo.it", "Fibras Demo S.L.", "ES", "B1234567X", "Comunita Valenciana", "Valencia", "in_verifica"),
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
                 (uid, "Divani Demo S.r.l.", "12345678903", "IT", "Via dell'Industria 10", "Forli", "47122", "ABC1234", "valida"))
    uid = utente("cliente.fr@demo.it", "cliente")
    conn.execute("""INSERT INTO clienti (utente_id, ragione_sociale, piva, paese, indirizzo, citta, cap, vies_esito)
                    VALUES (?,?,?,?,?,?,?,?)""",
                 (uid, "Canapés Démo SARL", "AB123456789", "FR", "Rue de Paris 5", "Lione", "69001", "valida"))

    F1, F2, F3, F4 = (f"fornitore{i}@demo.it" for i in range(1, 5))
    # fornitore, categoria, nome, codice, descrizione, prezzo, unita, minimo, disponibili, peso, campioni, prezzo campione,
    # colore foto, forma foto, scheda tecnica
    prodotti = [
        (F1, "espansi", "Lastra poliuretano D30 200x160x10", "PU30-10", "Poliuretano espanso per sedute e schienali.",
         18.5, "lastra", 20, 600, 9.6, "gratis", 0, (226, 196, 112), "blocco",
         {"tipo": "Poliuretano", "densita": "30", "portanza": "3,5", "dimensioni": "200 x 160 x 10", "ignifugo": "Classe 1 IM"}),
        (F1, "espansi", "Memory foam D50 200x160x5", "MEM50-5", "Memory viscoelastico per topper e cuscini.",
         42.0, "lastra", 10, 250, 8.0, "pagamento", 15, (150, 170, 196), "blocco",
         {"tipo": "Memory", "densita": "50", "portanza": "1,2", "dimensioni": "200 x 160 x 5"}),
        (F1, "espansi", "Poliuretano HR D35 ignifugo 200x160x10", "HR35-CME", "Alta resilienza per il contract, certificato Crib 5.",
         27.4, "lastra", 20, 400, 11.2, "gratis", 0, (196, 196, 200), "blocco",
         {"tipo": "Poliuretano HR", "densita": "35", "portanza": "4,0", "dimensioni": "200 x 160 x 10", "ignifugo": "BS 5852 Crib 5"}),
        (F1, "colle", "Colla spray per espansi 500 ml", "CS500", "Adesivo spray a presa rapida, cartone da 12 bombole.",
         6.8, "bombola", 48, 3000, 0.5, "no", 0, (186, 72, 54), "bombola",
         {"tipo": "Colla spray", "formato": "Bombola 500 ml, cartone 12 pz", "impiego": "Espanso su espanso e su legno"}),
        (F2, "tessuti", "Velluto Lisbona h140", "VL140", "Velluto per imbottito, mano morbida, 24 colori.",
         7.9, "m", 50, 4000, 0.5, "gratis", 0, (120, 46, 58), "rotolo",
         {"composizione": "100% poliestere", "altezza": "140", "grammatura": "380", "martindale": "60.000", "colori": "24", "ignifugo": "BS 5852 Crib 5"}),
        (F2, "tessuti", "Boucle Oslo h140", "BO140", "Boucle in lana e poliestere, effetto riccio.",
         9.4, "m", 50, 2200, 0.6, "gratis", 0, (214, 204, 186), "rotolo",
         {"composizione": "60% poliestere, 40% lana", "altezza": "140", "grammatura": "520", "martindale": "40.000", "colori": "12"}),
        (F2, "pelle", "Ecopelle Milano h140", "EP140", "Ecopelle PU per sedute, facile da pulire.",
         5.6, "m", 100, 5000, 0.45, "gratis", 0, (64, 56, 52), "rotolo",
         {"tipo": "Ecopelle PU", "spessore": "1,1", "formato": "Altezza 140 cm, rotolo 30 m", "finitura": "Opaca", "ignifugo": "Classe 1 IM"}),
        (F3, "molleggi", "Pannello molle insacchettate 190x150 h14", "TFK-14", "Molle insacchettate per sedute e materassi.",
         39.0, "pannello", 10, 300, 12.0, "pagamento", 45, (150, 160, 168), "molle",
         {"tipo": "Molle insacchettate", "filo": "2,0 mm", "altezza": "14", "formato": "Pannello 190 x 150"}),
        (F3, "molleggi", "Cinghia elastica 60 mm", "GU60", "Cinghia elastica per sedute e schienali, rotolo 50 m.",
         24.0, "rotolo", 10, 800, 2.5, "gratis", 0, (58, 62, 70), "rotolo",
         {"tipo": "Cinghia elastica", "filo": "Larghezza 60 mm", "formato": "Rotolo 50 m"}),
        (F3, "componenti", "Piedino metallo conico h15", "FU15", "Piedino conico in acciaio verniciato, vite M8.",
         2.9, "pz", 200, 20000, 0.15, "gratis", 0, (40, 42, 46), "piedini",
         {"materiale": "Acciaio", "altezza": "15", "finitura": "Nero opaco", "fissaggio": "Vite M8"}),
        (F3, "meccanismi", "Meccanismo relax motorizzato", "RM-24", "Meccanismo relax a un motore per poltrone e divani.",
         145.0, "pz", 4, 120, 28.0, "no", 0, (96, 100, 110), "scatola",
         {"tipo": "Relax motorizzato", "portata": "150", "alimentazione": "24 V, alimentatore incluso"}),
        (F4, "fibre", "Ovatta poliestere 200 g/m²", "OV200", "Ovatta termolegata, rotolo h150 cm x 50 m.",
         38.0, "rotolo", 10, 500, 15.0, "gratis", 0, (230, 230, 226), "rotolo",
         {"composizione": "100% poliestere", "grammatura": "200", "formato": "Rotolo h150 cm x 50 m"}),
    ]
    fake = _FintoDb(conn)
    for email, cat, nome, codice, descr, prezzo, unita, moq, disp, peso, camp, pcamp, colore, forma, spec in prodotti:
        f_id = fid[email]
        approvato = conn.execute("SELECT stato FROM fornitori WHERE id = ?", (f_id,)).fetchone()[0] == "approvato"
        nome_cat = conn.execute("SELECT nome FROM categorie WHERE slug = ?", (cat,)).fetchone()[0]
        nome_pub, cod_pub = L.genera_nome_pubblico(fake, nome_cat)
        pid = conn.execute(
            """INSERT INTO prodotti (fornitore_id, categoria_id, nome_fornitore, codice_fornitore, descrizione,
               prezzo_fornitore, unita, quantita_minima, disponibilita, peso_kg, campioni, prezzo_campione,
               nome_pubblico, codice_pubblico, descrizione_pubblica, stato, specifiche)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (f_id, categorie[cat], nome, codice, descr, prezzo, unita, moq, disp, peso, camp, pcamp,
             nome_pub if approvato else None, cod_pub if approvato else None, descr,
             "pubblicato" if approvato else "in_revisione", json.dumps(spec, ensure_ascii=False))).lastrowid
        conn.execute("INSERT INTO immagini_prodotto (prodotto_id, file, ordine) VALUES (?,?,0)",
                     (pid, foto_demo(cartella_foto, colore, forma)))
    conn.commit()
    conn.close()
    print("Database demo creato:", D.DB_PATH)
    print(f"Accessi (password per tutti: {PASSWORD}):")
    for e in ["admin@demo.it", "magazzino@demo.it", "fornitore1@demo.it (espansi)", "fornitore2@demo.it (tessuti)",
              "fornitore3@demo.it (molleggi e componenti)", "fornitore4@demo.it (in verifica)",
              "cliente@demo.it (IT)", "cliente.fr@demo.it (FR)"]:
        print("  ", e)


if __name__ == "__main__":
    main()

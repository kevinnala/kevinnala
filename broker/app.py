"""Piattaforma di brokeraggio B2B: fornitori verificati e anonimi, catalogo pubblico,
ordini con provvigione, magazzino di controllo e tracciamento con QR code."""
import io
import os
import secrets
from datetime import datetime
from functools import wraps

import qrcode
from flask import (Flask, abort, flash, g, redirect, render_template, request,
                   send_file, send_from_directory, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

import importa
import json
import logica as L
import settore
from db import BASE_DIR, close_db, get_db, impostazione, init_db

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("BROKER_SECRET", "cambia-questa-chiave-in-produzione")
app.config["MAX_CONTENT_LENGTH"] = 100 * 1024 * 1024
CARTELLA_FOTO = os.path.join(BASE_DIR, "uploads", "foto")
CARTELLA_DOC = os.path.join(BASE_DIR, "uploads", "documenti")   # privata: mai servita in pubblico
os.makedirs(CARTELLA_FOTO, exist_ok=True)
os.makedirs(CARTELLA_DOC, exist_ok=True)
app.teardown_appcontext(close_db)

app.jinja_env.filters["euro"] = L.euro
app.jinja_env.globals.update(NOME=os.environ.get("BROKER_NOME", "Broker"), PAESI=L.PAESI_UE,
                             campi_categoria=settore.campi_categoria, unita_categoria=settore.unita_categoria, STATI=L.STATI_SPEDIZIONE, TIPI_DOC=L.TIPI_DOCUMENTO)


# ======================================================================= Sicurezza di base

@app.before_request
def carica_utente():
    g.utente = None
    if "uid" in session:
        g.utente = get_db().execute("SELECT * FROM utenti WHERE id = ?", (session["uid"],)).fetchone()
    session.setdefault("csrf", secrets.token_hex(16))
    if request.method == "POST":
        token = request.form.get("csrf")
        if not token or token != session["csrf"]:
            abort(400, "Token di sicurezza mancante o scaduto: ricarica la pagina.")


@app.context_processor
def contesto():
    carrello = session.get("carrello", [])
    return {"utente": g.get("utente"), "csrf": session.get("csrf"), "n_carrello": len(carrello)}


def richiede(*ruoli):
    def decor(f):
        @wraps(f)
        def wrapper(*a, **kw):
            if not g.utente:
                return redirect(url_for("login", next=request.path))
            if g.utente["ruolo"] not in ruoli:
                abort(403)
            return f(*a, **kw)
        return wrapper
    return decor


def fornitore_corrente():
    return get_db().execute("SELECT * FROM fornitori WHERE utente_id = ?", (g.utente["id"],)).fetchone()


def cliente_corrente():
    return get_db().execute("SELECT * FROM clienti WHERE utente_id = ?", (g.utente["id"],)).fetchone()


# ======================================================================= Accesso

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = get_db().execute("SELECT * FROM utenti WHERE email = ?",
                             (request.form["email"].strip().lower(),)).fetchone()
        if u and check_password_hash(u["password"], request.form["password"]):
            session["uid"] = u["id"]
            dest = request.args.get("next")
            if dest and dest.startswith("/"):
                return redirect(dest)
            return redirect({"admin": url_for("admin_home"), "fornitore": url_for("fornitore_home"),
                             "cliente": url_for("catalogo"), "magazzino": url_for("scan_home")}[u["ruolo"]])
        flash("Email o password errati.", "errore")
    return render_template("pubblico/login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


def _crea_utente(email, password, ruolo):
    db = get_db()
    email = email.strip().lower()
    if len(password) < 8:
        raise ValueError("La password deve avere almeno 8 caratteri.")
    if db.execute("SELECT 1 FROM utenti WHERE email = ?", (email,)).fetchone():
        raise ValueError("Esiste gia un account con questa email.")
    cur = db.execute("INSERT INTO utenti (email, password, ruolo) VALUES (?, ?, ?)",
                     (email, generate_password_hash(password), ruolo))
    return cur.lastrowid


@app.route("/registrati/<tipo>", methods=["GET", "POST"])
def registrati(tipo):
    if tipo not in ("fornitore", "cliente"):
        abort(404)
    if request.method == "POST":
        f = request.form
        db = get_db()
        paese = f["paese"]
        piva = L.normalizza_piva(paese, f["piva"])
        ok, msg = L.controlla_formato_piva(paese, piva)
        if not ok:
            flash(msg, "errore")
            return render_template("pubblico/registrati.html", tipo=tipo, f=f)
        tabella = "fornitori" if tipo == "fornitore" else "clienti"
        if db.execute(f"SELECT 1 FROM {tabella} WHERE paese = ? AND piva = ?", (paese, piva)).fetchone():
            flash("Questa partita IVA e gia registrata.", "errore")
            return render_template("pubblico/registrati.html", tipo=tipo, f=f)
        try:
            uid = _crea_utente(f["email"], f["password"], tipo)
        except ValueError as e:
            flash(str(e), "errore")
            return render_template("pubblico/registrati.html", tipo=tipo, f=f)
        esito, _ = L.verifica_vies(paese, piva)
        if tipo == "fornitore":
            db.execute("""INSERT INTO fornitori (utente_id, ragione_sociale, piva, paese, vies_esito)
                          VALUES (?, ?, ?, ?, ?)""", (uid, f["ragione_sociale"].strip(), piva, paese, esito))
        else:
            db.execute("""INSERT INTO clienti (utente_id, ragione_sociale, piva, paese, indirizzo, citta, cap,
                          sdi_pec, telefono, vies_esito) VALUES (?,?,?,?,?,?,?,?,?,?)""",
                       (uid, f["ragione_sociale"].strip(), piva, paese, f.get("indirizzo"), f.get("citta"),
                        f.get("cap"), f.get("sdi_pec"), f.get("telefono"), esito))
        db.commit()
        session["uid"] = uid
        if tipo == "fornitore":
            flash("Account creato. Completa i dati aziendali e carica i documenti per la verifica.", "ok")
            return redirect(url_for("fornitore_profilo"))
        flash("Account aziendale creato. Ora puoi ordinare.", "ok")
        return redirect(url_for("catalogo"))
    return render_template("pubblico/registrati.html", tipo=tipo, f={})


# ======================================================================= Area pubblica

SQL_PUBBLICATI = """
    SELECT p.*, c.nome AS categoria, c.slug, c.provvigione AS prov_cat, f.paese, f.regione,
           (SELECT file FROM immagini_prodotto i WHERE i.prodotto_id = p.id ORDER BY ordine LIMIT 1) AS foto
    FROM prodotti p
    JOIN fornitori f ON f.id = p.fornitore_id
    LEFT JOIN categorie c ON c.id = p.categoria_id
    WHERE p.stato = 'pubblicato' AND f.stato = 'approvato'
"""


def scheda_tecnica(slug, testo_json):
    """Lista [(etichetta, valore)] dei campi compilati, nell'ordine della categoria."""
    try:
        valori = json.loads(testo_json or "{}")
    except ValueError:
        valori = {}
    return [(etichetta, valori[k]) for k, etichetta, _s in settore.campi_categoria(slug) if valori.get(k)]


def leggi_specifiche(form, slug):
    """Dal modulo del fornitore: solo i campi della categoria scelta."""
    valori = {k: form.get(f"spec_{k}", "").strip() for k, _e, _s in settore.campi_categoria(slug)}
    return json.dumps({k: v for k, v in valori.items() if v}, ensure_ascii=False)


def _con_prezzo(righe):
    db = get_db()
    out = []
    for r in righe:
        d = dict(r)
        cat = {"provvigione": r["prov_cat"]}
        d["perc"] = L.provvigione_prodotto(r, cat, db)
        d["prezzo"] = L.prezzo_vendita(r["prezzo_fornitore"], d["perc"], db)
        d["prezzo_campione_cliente"] = (L.prezzo_vendita(r["prezzo_campione"], d["perc"], db)
                                       if r["campioni"] == "pagamento" else 0)
        d["origine"] = L.PAESI_UE.get(r["paese"], r["paese"]) + (f" – {r['regione']}" if r["regione"] else "")
        d["scheda"] = scheda_tecnica(r["slug"], r["specifiche"])
        out.append(d)
    return out


@app.route("/")
def home():
    db = get_db()
    categorie = db.execute("""SELECT c.*, (SELECT COUNT(*) FROM prodotti p JOIN fornitori f ON f.id = p.fornitore_id
                              WHERE p.categoria_id = c.id AND p.stato='pubblicato' AND f.stato='approvato') AS n
                              FROM categorie c ORDER BY nome""").fetchall()
    ultimi = _con_prezzo(db.execute(SQL_PUBBLICATI + " ORDER BY p.id DESC LIMIT 8").fetchall())
    stats = db.execute("""SELECT COUNT(DISTINCT f.id) AS fornitori, COUNT(DISTINCT f.paese) AS paesi, COUNT(p.id) AS prodotti
                          FROM fornitori f LEFT JOIN prodotti p ON p.fornitore_id = f.id AND p.stato = 'pubblicato'
                          WHERE f.stato = 'approvato'""").fetchone()
    return render_template("pubblico/home.html", categorie=categorie, prodotti=ultimi, stats=stats)


@app.route("/catalogo")
def catalogo():
    db = get_db()
    sql, par = SQL_PUBBLICATI, []
    cat = request.args.get("cat")
    q = request.args.get("q", "").strip()
    paese = request.args.get("paese")
    if cat:
        sql += " AND c.slug = ?"
        par.append(cat)
    if q:
        sql += " AND (p.nome_pubblico LIKE ? OR p.descrizione_pubblica LIKE ? OR p.codice_pubblico LIKE ?)"
        par += [f"%{q}%"] * 3
    if paese:
        sql += " AND f.paese = ?"
        par.append(paese)
    prodotti = _con_prezzo(db.execute(sql + " ORDER BY p.nome_pubblico", par).fetchall())
    categorie = db.execute("SELECT * FROM categorie ORDER BY nome").fetchall()
    return render_template("pubblico/catalogo.html", prodotti=prodotti, categorie=categorie,
                           cat=cat, q=q, paese=paese)


@app.route("/prodotto/<codice>")
def prodotto(codice):
    db = get_db()
    righe = db.execute(SQL_PUBBLICATI + " AND p.codice_pubblico = ?", (codice,)).fetchall()
    if not righe:
        abort(404)
    p = _con_prezzo(righe)[0]
    foto = db.execute("SELECT file FROM immagini_prodotto WHERE prodotto_id = ? ORDER BY ordine", (p["id"],)).fetchall()
    return render_template("pubblico/prodotto.html", p=p, foto=foto)


@app.route("/media/<nome>")
def media(nome):
    return send_from_directory(CARTELLA_FOTO, secure_filename(nome))


@app.route("/tracking")
def tracking():
    codice = request.args.get("codice", "").strip().upper()
    sped, eventi = None, []
    if codice:
        db = get_db()
        sped = db.execute("SELECT * FROM spedizioni WHERE tracking = ?", (codice,)).fetchone()
        if sped:
            eventi = db.execute("""SELECT * FROM eventi_tracking WHERE spedizione_id = ? AND pubblico = 1
                                   ORDER BY quando DESC, id DESC""", (sped["id"],)).fetchall()
        else:
            flash("Codice di tracking non trovato.", "errore")
    return render_template("pubblico/tracking.html", codice=codice, sped=sped, eventi=eventi)


# ======================================================================= Carrello e ordini (clienti)

def _prodotto_vendibile(pid):
    righe = get_db().execute(SQL_PUBBLICATI + " AND p.id = ?", (pid,)).fetchall()
    return _con_prezzo(righe)[0] if righe else None


@app.route("/carrello/aggiungi", methods=["POST"])
@richiede("cliente")
def carrello_aggiungi():
    pid = int(request.form["prodotto_id"])
    campione = request.form.get("campione") == "1"
    p = _prodotto_vendibile(pid)
    if not p:
        abort(404)
    carrello = session.get("carrello", [])
    if campione:
        if p["campioni"] == "no":
            flash("Per questo prodotto non sono disponibili campioni.", "errore")
            return redirect(url_for("prodotto", codice=p["codice_pubblico"]))
        qta = 1
    else:
        qta = int(request.form.get("quantita") or 0)
        if qta < p["quantita_minima"]:
            flash(f"La quantita minima ordinabile e {p['quantita_minima']} {p['unita']}.", "errore")
            return redirect(url_for("prodotto", codice=p["codice_pubblico"]))
        if qta > p["disponibilita"]:
            flash(f"Disponibili solo {p['disponibilita']} {p['unita']}.", "errore")
            return redirect(url_for("prodotto", codice=p["codice_pubblico"]))
    carrello = [r for r in carrello if not (r["pid"] == pid and r["campione"] == campione)]
    carrello.append({"pid": pid, "qta": qta, "campione": campione})
    session["carrello"] = carrello
    flash("Aggiunto al carrello.", "ok")
    return redirect(url_for("carrello"))


@app.route("/carrello/rimuovi/<int:indice>", methods=["POST"])
@richiede("cliente")
def carrello_rimuovi(indice):
    carrello = session.get("carrello", [])
    if 0 <= indice < len(carrello):
        carrello.pop(indice)
    session["carrello"] = carrello
    return redirect(url_for("carrello"))


def _calcola_carrello(cliente):
    db = get_db()
    righe, per_fornitore = [], {}
    for r in session.get("carrello", []):
        p = _prodotto_vendibile(r["pid"])
        if not p:
            continue
        if r["campione"]:
            unit_f = p["prezzo_campione"] if p["campioni"] == "pagamento" else 0.0
            unit_v = p["prezzo_campione_cliente"]
        else:
            unit_f, unit_v = p["prezzo_fornitore"], p["prezzo"]
        peso = p["peso_kg"] * r["qta"]
        righe.append({"p": p, "qta": r["qta"], "campione": r["campione"], "unit_f": unit_f,
                      "unit_v": unit_v, "totale": round(unit_v * r["qta"], 2), "peso": peso})
        per_fornitore[p["fornitore_id"]] = per_fornitore.get(p["fornitore_id"], 0) + peso
    merce = round(sum(r["totale"] for r in righe), 2)
    spedizione = round(sum(L.costo_spedizione(peso, cliente["paese"], db) for peso in per_fornitore.values()), 2)
    aliquota, regime = L.regime_iva(cliente["paese"], cliente["vies_esito"], db)
    iva = round((merce + spedizione) * aliquota / 100, 2)
    return {"righe": righe, "merce": merce, "spedizione": spedizione, "aliquota": aliquota,
            "regime": regime, "iva": iva, "totale": round(merce + spedizione + iva, 2),
            "n_spedizioni": len(per_fornitore)}


@app.route("/carrello")
@richiede("cliente")
def carrello():
    cliente = cliente_corrente()
    return render_template("cliente/carrello.html", c=_calcola_carrello(cliente), cliente=cliente)


@app.route("/carrello/conferma", methods=["POST"])
@richiede("cliente")
def carrello_conferma():
    db = get_db()
    cliente = cliente_corrente()
    c = _calcola_carrello(cliente)
    if not c["righe"]:
        flash("Il carrello e vuoto.", "errore")
        return redirect(url_for("carrello"))
    for r in c["righe"]:
        if not r["campione"] and r["qta"] > r["p"]["disponibilita"]:
            flash(f"Disponibilita insufficiente per {r['p']['nome_pubblico']}.", "errore")
            return redirect(url_for("carrello"))
    indirizzo = request.form.get("indirizzo_consegna") or \
        f"{cliente['ragione_sociale']}, {cliente['indirizzo'] or ''}, {cliente['cap'] or ''} {cliente['citta'] or ''}, {cliente['paese']}"
    codice = L.codice_ordine()
    cur = db.execute("""INSERT INTO ordini (codice, cliente_id, metodo_pagamento, imponibile_merce, spedizione,
                        aliquota_iva, regime_iva, iva, totale, indirizzo_consegna, pin_consegna)
                        VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                     (codice, cliente["id"], request.form.get("metodo", "bonifico"), c["merce"], c["spedizione"],
                      c["aliquota"], c["regime"], c["iva"], c["totale"], indirizzo, L.pin_consegna()))
    oid = cur.lastrowid
    for r in c["righe"]:
        db.execute("""INSERT INTO righe_ordine (ordine_id, prodotto_id, quantita, campione, prezzo_fornitore,
                      prezzo_vendita, provvigione) VALUES (?,?,?,?,?,?,?)""",
                   (oid, r["p"]["id"], r["qta"], int(r["campione"]), r["unit_f"], r["unit_v"], r["p"]["perc"]))
    db.commit()
    session["carrello"] = []
    flash(f"Ordine {codice} creato.", "ok")
    return redirect(url_for("cliente_ordine", codice=codice))


@app.route("/cliente/ordini")
@richiede("cliente")
def cliente_ordini():
    ordini = get_db().execute("SELECT * FROM ordini WHERE cliente_id = ? ORDER BY id DESC",
                              (cliente_corrente()["id"],)).fetchall()
    return render_template("cliente/ordini.html", ordini=ordini)


@app.route("/cliente/ordini/<codice>")
@richiede("cliente")
def cliente_ordine(codice):
    db = get_db()
    o = db.execute("SELECT * FROM ordini WHERE codice = ? AND cliente_id = ?",
                   (codice, cliente_corrente()["id"])).fetchone()
    if not o:
        abort(404)
    righe = db.execute("""SELECT r.*, p.nome_pubblico, p.codice_pubblico, p.unita, s.tracking
                          FROM righe_ordine r JOIN prodotti p ON p.id = r.prodotto_id
                          LEFT JOIN spedizioni s ON s.id = r.spedizione_id WHERE r.ordine_id = ?""",
                       (o["id"],)).fetchall()
    spedizioni = db.execute("SELECT * FROM spedizioni WHERE ordine_id = ?", (o["id"],)).fetchall()
    return render_template("cliente/ordine.html", o=o, righe=righe, spedizioni=spedizioni)


@app.route("/cliente/ordini/<codice>/paga", methods=["POST"])
@richiede("cliente")
def cliente_paga(codice):
    """Pagamento con carta SIMULATO: in produzione qui si apre il checkout Stripe
    e l'ordine diventa 'pagato' solo alla conferma del webhook."""
    db = get_db()
    o = db.execute("SELECT * FROM ordini WHERE codice = ? AND cliente_id = ?",
                   (codice, cliente_corrente()["id"])).fetchone()
    if not o or o["stato"] != "in_attesa_pagamento":
        abort(400)
    segna_pagato(o["id"])
    flash("Pagamento ricevuto. Il fornitore sta preparando la merce.", "ok")
    return redirect(url_for("cliente_ordine", codice=codice))


def segna_pagato(ordine_id):
    """Ordine pagato: crea una spedizione per ogni fornitore, scala le giacenze
    e prepara i pagamenti ai fornitori (bloccati fino alla consegna)."""
    db = get_db()
    o = db.execute("SELECT * FROM ordini WHERE id = ?", (ordine_id,)).fetchone()
    if o["stato"] != "in_attesa_pagamento":
        return
    righe = db.execute("""SELECT r.*, p.fornitore_id, p.peso_kg FROM righe_ordine r
                          JOIN prodotti p ON p.id = r.prodotto_id WHERE r.ordine_id = ?""", (ordine_id,)).fetchall()
    gruppi = {}
    for r in righe:
        gruppi.setdefault(r["fornitore_id"], []).append(r)
    for fid, rr in gruppi.items():
        peso = sum(r["peso_kg"] * r["quantita"] for r in rr)
        cur = db.execute("""INSERT INTO spedizioni (ordine_id, fornitore_id, tracking, token_scan, peso_kg)
                            VALUES (?,?,?,?,?)""", (ordine_id, fid, L.codice_tracking(), L.token_scan(), peso))
        sid = cur.lastrowid
        dovuto = round(sum(r["prezzo_fornitore"] * r["quantita"] for r in rr), 2)
        db.execute("INSERT INTO pagamenti_fornitori (spedizione_id, fornitore_id, importo) VALUES (?,?,?)",
                   (sid, fid, dovuto))
        for r in rr:
            db.execute("UPDATE righe_ordine SET spedizione_id = ? WHERE id = ?", (sid, r["id"]))
            if not r["campione"]:
                db.execute("UPDATE prodotti SET disponibilita = MAX(0, disponibilita - ?) WHERE id = ?",
                           (r["quantita"], r["prodotto_id"]))
        registra_evento(sid, "da_preparare", nota="Ordine confermato e pagato")
    db.execute("UPDATE ordini SET stato = 'in_lavorazione', pagato_il = ? WHERE id = ?",
               (datetime.now().strftime("%Y-%m-%d %H:%M"), ordine_id))
    db.commit()


def registra_evento(sid, stato, luogo=None, nota=None, pubblico=True):
    db = get_db()
    db.execute("""INSERT INTO eventi_tracking (spedizione_id, stato, luogo, nota, pubblico, utente_id)
                  VALUES (?,?,?,?,?,?)""",
               (sid, stato, luogo, nota, int(pubblico), g.utente["id"] if g.get("utente") else None))
    db.execute("UPDATE spedizioni SET stato = ?, aggiornato = datetime('now','localtime') WHERE id = ?", (stato, sid))


def cambia_stato_spedizione(sped, nuovo, luogo=None, nota=None, pin=None):
    """Applica il passaggio di stato con tutte le sue conseguenze. Ritorna (ok, messaggio)."""
    db = get_db()
    ruolo = g.utente["ruolo"]
    if nuovo not in L.stati_successivi(ruolo, sped["stato"]):
        return False, "Passaggio di stato non consentito."
    if nuovo == "consegnata":
        o = db.execute("SELECT pin_consegna FROM ordini WHERE id = ?", (sped["ordine_id"],)).fetchone()
        if (pin or "").strip() != o["pin_consegna"]:
            return False, "PIN di consegna errato: chiedilo al destinatario."
    if nuovo == "non_conforme" and not nota:
        return False, "Descrivi il problema di conformita nella nota."
    # la nota sul controllo qualita resta interna; il cliente vede solo lo stato
    registra_evento(sped["id"], nuovo, luogo, nota, pubblico=nuovo not in ("non_conforme",))
    if nuovo == "consegnata":
        db.execute("""UPDATE pagamenti_fornitori SET stato = 'da_pagare', scadenza = ?
                      WHERE spedizione_id = ? AND stato = 'bloccato'""", (L.scadenza_pagamento(db), sped["id"]))
        aperte = db.execute("""SELECT COUNT(*) FROM spedizioni WHERE ordine_id = ?
                               AND stato NOT IN ('consegnata','reso_fornitore')""", (sped["ordine_id"],)).fetchone()[0]
        if aperte == 0:
            db.execute("UPDATE ordini SET stato = 'consegnato' WHERE id = ?", (sped["ordine_id"],))
    if nuovo == "non_conforme":
        db.execute("UPDATE pagamenti_fornitori SET stato = 'sospeso' WHERE spedizione_id = ?", (sped["id"],))
    if nuovo == "conforme":
        db.execute("UPDATE pagamenti_fornitori SET stato = 'bloccato' WHERE spedizione_id = ? AND stato = 'sospeso'",
                   (sped["id"],))
    db.commit()
    return True, f"Stato aggiornato: {L.STATI_SPEDIZIONE[nuovo][0]}"


# ======================================================================= Area fornitore

@app.route("/fornitore")
@richiede("fornitore")
def fornitore_home():
    db = get_db()
    f = fornitore_corrente()
    docs = db.execute("SELECT tipo FROM documenti_fornitore WHERE fornitore_id = ?", (f["id"],)).fetchall()
    mancanti = [t for t in L.DOCUMENTI_OBBLIGATORI if t not in {d["tipo"] for d in docs}]
    conti = {
        "prodotti": db.execute("SELECT COUNT(*) FROM prodotti WHERE fornitore_id = ?", (f["id"],)).fetchone()[0],
        "pubblicati": db.execute("SELECT COUNT(*) FROM prodotti WHERE fornitore_id = ? AND stato='pubblicato'",
                                 (f["id"],)).fetchone()[0],
        "da_preparare": db.execute("SELECT COUNT(*) FROM spedizioni WHERE fornitore_id = ? AND stato='da_preparare'",
                                   (f["id"],)).fetchone()[0],
        "bloccati": db.execute("SELECT COALESCE(SUM(importo),0) FROM pagamenti_fornitori WHERE fornitore_id = ? AND stato IN ('bloccato','sospeso')",
                               (f["id"],)).fetchone()[0],
        "da_ricevere": db.execute("SELECT COALESCE(SUM(importo),0) FROM pagamenti_fornitori WHERE fornitore_id = ? AND stato='da_pagare'",
                                  (f["id"],)).fetchone()[0],
    }
    return render_template("fornitore/home.html", f=f, mancanti=mancanti, conti=conti)


@app.route("/fornitore/profilo", methods=["GET", "POST"])
@richiede("fornitore")
def fornitore_profilo():
    db = get_db()
    f = fornitore_corrente()
    if request.method == "POST":
        if f["stato"] == "approvato":
            flash("Dopo l'approvazione i dati aziendali si modificano solo tramite l'assistenza.", "errore")
            return redirect(url_for("fornitore_profilo"))
        d = request.form
        db.execute("""UPDATE fornitori SET ragione_sociale=?, regione=?, indirizzo=?, citta=?, cap=?, pec=?,
                      telefono=?, iban=?, legale_rappresentante=? WHERE id=?""",
                   (d["ragione_sociale"], d["regione"], d["indirizzo"], d["citta"], d["cap"], d["pec"],
                    d["telefono"], d["iban"].replace(" ", "").upper(), d["legale_rappresentante"], f["id"]))
        db.commit()
        flash("Dati salvati.", "ok")
        return redirect(url_for("fornitore_profilo"))
    docs = db.execute("SELECT * FROM documenti_fornitore WHERE fornitore_id = ? ORDER BY caricato DESC",
                      (f["id"],)).fetchall()
    mancanti = [t for t in L.DOCUMENTI_OBBLIGATORI if t not in {d["tipo"] for d in docs}]
    return render_template("fornitore/profilo.html", f=f, docs=docs, mancanti=mancanti)


@app.route("/fornitore/documenti", methods=["POST"])
@richiede("fornitore")
def fornitore_documenti():
    f = fornitore_corrente()
    tipo = request.form["tipo"]
    file = request.files.get("file")
    if tipo not in L.TIPI_DOCUMENTO or not file or not file.filename:
        flash("Scegli il tipo di documento e il file.", "errore")
        return redirect(url_for("fornitore_profilo"))
    est = os.path.splitext(file.filename)[1].lower()
    if est not in (".pdf", ".jpg", ".jpeg", ".png"):
        flash("Formati accettati: PDF, JPG, PNG.", "errore")
        return redirect(url_for("fornitore_profilo"))
    nome = f"f{f['id']}_{tipo}_{secrets.token_hex(6)}{est}"
    file.save(os.path.join(CARTELLA_DOC, nome))
    db = get_db()
    db.execute("INSERT INTO documenti_fornitore (fornitore_id, tipo, file, nome_originale) VALUES (?,?,?,?)",
               (f["id"], tipo, nome, secure_filename(file.filename)))
    db.commit()
    flash("Documento caricato.", "ok")
    return redirect(url_for("fornitore_profilo"))


@app.route("/fornitore/invia-verifica", methods=["POST"])
@richiede("fornitore")
def fornitore_invia_verifica():
    db = get_db()
    f = fornitore_corrente()
    tipi = {d["tipo"] for d in db.execute("SELECT tipo FROM documenti_fornitore WHERE fornitore_id = ?", (f["id"],))}
    mancanti = [L.TIPI_DOCUMENTO[t] for t in L.DOCUMENTI_OBBLIGATORI if t not in tipi]
    campi = [c for c in ("indirizzo", "citta", "iban", "legale_rappresentante") if not f[c]]
    if mancanti or campi:
        flash("Prima di inviare completa: " + ", ".join(mancanti + campi), "errore")
        return redirect(url_for("fornitore_profilo"))
    db.execute("UPDATE fornitori SET stato = 'in_verifica' WHERE id = ? AND stato IN ('bozza','rifiutato')", (f["id"],))
    db.commit()
    flash("Richiesta inviata: ti avviseremo al termine della verifica.", "ok")
    return redirect(url_for("fornitore_home"))


@app.route("/fornitore/prodotti")
@richiede("fornitore")
def fornitore_prodotti():
    prodotti = get_db().execute("""SELECT p.*, c.nome AS categoria,
            (SELECT file FROM immagini_prodotto i WHERE i.prodotto_id = p.id ORDER BY ordine LIMIT 1) AS foto
            FROM prodotti p LEFT JOIN categorie c ON c.id = p.categoria_id
            WHERE fornitore_id = ? ORDER BY p.id DESC""", (fornitore_corrente()["id"],)).fetchall()
    return render_template("fornitore/prodotti.html", prodotti=prodotti)


def _salva_foto_caricate(pid, files):
    db = get_db()
    n = db.execute("SELECT COUNT(*) FROM immagini_prodotto WHERE prodotto_id = ?", (pid,)).fetchone()[0]
    for file in files:
        if file and file.filename:
            try:
                nome = L.salva_foto_anonima(file.read(), CARTELLA_FOTO)
            except Exception:
                flash(f"Immagine non valida: {file.filename}", "errore")
                continue
            db.execute("INSERT INTO immagini_prodotto (prodotto_id, file, ordine) VALUES (?,?,?)", (pid, nome, n))
            n += 1


def _valori_prodotto(d):
    return (d["nome_fornitore"].strip(), d.get("codice_fornitore"), d.get("descrizione"),
            int(d["categoria_id"]) if d.get("categoria_id") else None, float(d["prezzo_fornitore"]),
            d.get("unita") or "pz", max(1, int(d["quantita_minima"])), int(d["disponibilita"]),
            float(d["peso_kg"]), int(d.get("giorni_preparazione") or 3), d["campioni"],
            float(d.get("prezzo_campione") or 0), d.get("paesi_spedizione") or "UE")


@app.route("/fornitore/prodotti/nuovo", methods=["GET", "POST"])
@app.route("/fornitore/prodotti/<int:pid>", methods=["GET", "POST"])
@richiede("fornitore")
def fornitore_prodotto(pid=None):
    db = get_db()
    f = fornitore_corrente()
    p = None
    if pid:
        p = db.execute("SELECT * FROM prodotti WHERE id = ? AND fornitore_id = ?", (pid, f["id"])).fetchone()
        if not p:
            abort(404)
    if request.method == "POST":
        try:
            valori = _valori_prodotto(request.form)
        except (ValueError, KeyError):
            flash("Controlla i campi numerici.", "errore")
            return redirect(request.path)
        cat = db.execute("SELECT slug FROM categorie WHERE id = ?", (valori[3],)).fetchone() if valori[3] else None
        spec = leggi_specifiche(request.form, cat["slug"] if cat else None)
        if p:
            # una modifica del fornitore rimanda il prodotto in revisione
            db.execute("""UPDATE prodotti SET nome_fornitore=?, codice_fornitore=?, descrizione=?, categoria_id=?,
                          prezzo_fornitore=?, unita=?, quantita_minima=?, disponibilita=?, peso_kg=?,
                          giorni_preparazione=?, campioni=?, prezzo_campione=?, paesi_spedizione=?,
                          stato = CASE WHEN stato='pubblicato' AND (prezzo_fornitore != ? OR descrizione IS NOT ?)
                                       THEN 'in_revisione' ELSE stato END
                          WHERE id=?""", valori + (valori[4], valori[2], p["id"]))
            nuovo_id = p["id"]
            db.execute("UPDATE prodotti SET specifiche = ? WHERE id = ?", (spec, nuovo_id))
        else:
            cur = db.execute("""INSERT INTO prodotti (nome_fornitore, codice_fornitore, descrizione, categoria_id,
                                prezzo_fornitore, unita, quantita_minima, disponibilita, peso_kg, giorni_preparazione,
                                campioni, prezzo_campione, paesi_spedizione, fornitore_id, specifiche)
                                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", valori + (f["id"], spec))
            nuovo_id = cur.lastrowid
        _salva_foto_caricate(nuovo_id, request.files.getlist("foto"))
        db.commit()
        flash("Prodotto salvato. Sara visibile ai clienti dopo la nostra revisione.", "ok")
        return redirect(url_for("fornitore_prodotti"))
    foto = db.execute("SELECT * FROM immagini_prodotto WHERE prodotto_id = ? ORDER BY ordine", (pid,)).fetchall() if pid else []
    categorie = db.execute("SELECT * FROM categorie ORDER BY nome").fetchall()
    spec = json.loads(p["specifiche"] or "{}") if p else {}
    return render_template("fornitore/prodotto.html", p=p, foto=foto, categorie=categorie, spec=spec)


@app.route("/fornitore/importa", methods=["GET", "POST"])
@richiede("fornitore")
def fornitore_importa():
    db = get_db()
    f = fornitore_corrente()
    esito = None
    if request.method == "POST":
        listino = request.files.get("listino")
        if not listino or not listino.filename:
            flash("Scegli il file del listino.", "errore")
            return redirect(url_for("fornitore_importa"))
        try:
            prodotti, errori = importa.leggi_listino(listino.filename, listino.read())
        except Exception as e:
            flash(f"Impossibile leggere il file: {e}", "errore")
            return redirect(url_for("fornitore_importa"))
        zip_foto = request.files.get("foto_zip")
        foto = importa.leggi_zip_foto(zip_foto.read()) if zip_foto and zip_foto.filename else {}
        righe_cat = db.execute("SELECT id, nome, slug FROM categorie").fetchall()
        categorie = {c["nome"].lower(): c for c in righe_cat}
        categorie.update({c["slug"]: c for c in righe_cat})
        foto_mancanti = []
        for p in prodotti:
            cat = categorie.get(p["categoria"].lower())
            spec = importa.specifiche_da_extra(p["extra"], settore.campi_categoria(cat["slug"] if cat else None))
            cur = db.execute("""INSERT INTO prodotti (fornitore_id, nome_fornitore, codice_fornitore, descrizione,
                                categoria_id, prezzo_fornitore, unita, quantita_minima, disponibilita, peso_kg,
                                campioni, prezzo_campione, paesi_spedizione, specifiche) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                             (f["id"], p["nome"], p["codice"], p["descrizione"], cat["id"] if cat else None,
                              p["prezzo"], p["unita"], p["quantita_minima"], p["disponibilita"], p["peso_kg"],
                              p["campioni"], p["prezzo_campione"], p["paesi_spedizione"], json.dumps(spec, ensure_ascii=False)))
            for i, nome_foto in enumerate(p["foto"]):
                dati = foto.get(nome_foto.lower())
                if dati:
                    db.execute("INSERT INTO immagini_prodotto (prodotto_id, file, ordine) VALUES (?,?,?)",
                               (cur.lastrowid, L.salva_foto_anonima(dati, CARTELLA_FOTO), i))
                else:
                    foto_mancanti.append(nome_foto)
        db.commit()
        esito = {"importati": len(prodotti), "errori": errori, "foto_mancanti": foto_mancanti}
    return render_template("fornitore/importa.html", esito=esito, colonne=importa.COLONNE,
                           obbligatorie=importa.OBBLIGATORIE)


@app.route("/fornitore/modello.<formato>")
@richiede("fornitore", "admin")
def fornitore_modello(formato):
    if formato == "xlsx":
        return send_file(io.BytesIO(importa.modello_xlsx()), download_name="modello_listino.xlsx", as_attachment=True)
    if formato == "csv":
        return send_file(io.BytesIO(importa.modello_csv()), download_name="modello_listino.csv", as_attachment=True)
    abort(404)


@app.route("/fornitore/spedizioni")
@richiede("fornitore")
def fornitore_spedizioni():
    sped = get_db().execute("""SELECT s.*, o.codice AS ordine, o.creato AS data_ordine,
            (SELECT importo FROM pagamenti_fornitori WHERE spedizione_id = s.id) AS importo
            FROM spedizioni s JOIN ordini o ON o.id = s.ordine_id
            WHERE s.fornitore_id = ? ORDER BY s.id DESC""", (fornitore_corrente()["id"],)).fetchall()
    return render_template("fornitore/spedizioni.html", spedizioni=sped)


def _righe_spedizione(sid):
    return get_db().execute("""SELECT r.*, p.nome_fornitore, p.codice_fornitore, p.nome_pubblico, p.codice_pubblico,
                               p.unita FROM righe_ordine r JOIN prodotti p ON p.id = r.prodotto_id
                               WHERE r.spedizione_id = ?""", (sid,)).fetchall()


@app.route("/fornitore/spedizioni/<int:sid>", methods=["GET", "POST"])
@richiede("fornitore")
def fornitore_spedizione(sid):
    db = get_db()
    s = db.execute("SELECT * FROM spedizioni WHERE id = ? AND fornitore_id = ?", (sid, fornitore_corrente()["id"])).fetchone()
    if not s:
        abort(404)
    if request.method == "POST":
        db.execute("UPDATE spedizioni SET colli = ? WHERE id = ?", (max(1, int(request.form.get("colli") or 1)), sid))
        ok, msg = cambia_stato_spedizione(s, "pronta_ritiro", nota="Merce imballata ed etichettata dal fornitore")
        flash(msg, "ok" if ok else "errore")
        return redirect(url_for("fornitore_spedizione", sid=sid))
    pagamento = db.execute("SELECT * FROM pagamenti_fornitori WHERE spedizione_id = ?", (sid,)).fetchone()
    return render_template("fornitore/spedizione.html", s=s, righe=_righe_spedizione(sid), pagamento=pagamento)


@app.route("/etichetta/<int:sid>/<tratta>")
@richiede("fornitore", "admin", "magazzino")
def etichetta(sid, tratta):
    """tratta 'ritiro': fornitore -> magazzino (nessun dato del cliente).
    tratta 'consegna': magazzino -> cliente (nessun dato del fornitore)."""
    db = get_db()
    s = db.execute("SELECT * FROM spedizioni WHERE id = ?", (sid,)).fetchone()
    if not s or tratta not in ("ritiro", "consegna"):
        abort(404)
    if g.utente["ruolo"] == "fornitore":
        if tratta != "ritiro" or s["fornitore_id"] != fornitore_corrente()["id"]:
            abort(403)
    o = db.execute("SELECT * FROM ordini WHERE id = ?", (s["ordine_id"],)).fetchone()
    f = db.execute("SELECT * FROM fornitori WHERE id = ?", (s["fornitore_id"],)).fetchone()
    return render_template("magazzino/etichetta.html", s=s, o=o, f=f, tratta=tratta,
                           magazzino=impostazione("magazzino"))


@app.route("/qr/<token>.png")
def qr(token):
    img = qrcode.make(url_for("scan_spedizione", token=token, _external=True), box_size=8, border=2)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return send_file(buf, mimetype="image/png")


@app.route("/fornitore/pagamenti")
@richiede("fornitore")
def fornitore_pagamenti():
    pag = get_db().execute("""SELECT pf.*, s.tracking, s.stato AS stato_sped, o.codice AS ordine
            FROM pagamenti_fornitori pf JOIN spedizioni s ON s.id = pf.spedizione_id
            JOIN ordini o ON o.id = s.ordine_id WHERE pf.fornitore_id = ? ORDER BY pf.id DESC""",
                           (fornitore_corrente()["id"],)).fetchall()
    return render_template("fornitore/pagamenti.html", pagamenti=pag)


# ======================================================================= Magazzino / scansione QR

@app.route("/scan", methods=["GET", "POST"])
@richiede("magazzino", "admin")
def scan_home():
    if request.method == "POST":
        codice = request.form["codice"].strip()
        s = get_db().execute("SELECT token_scan FROM spedizioni WHERE tracking = ? OR token_scan = ?",
                             (codice.upper(), codice)).fetchone()
        if s:
            return redirect(url_for("scan_spedizione", token=s["token_scan"]))
        flash("Spedizione non trovata.", "errore")
    da_lavorare = get_db().execute("""SELECT s.*, o.codice AS ordine FROM spedizioni s JOIN ordini o ON o.id = s.ordine_id
            WHERE s.stato NOT IN ('consegnata','reso_fornitore','da_preparare') ORDER BY s.aggiornato""").fetchall()
    return render_template("magazzino/scan.html", spedizioni=da_lavorare)


@app.route("/s/<token>", methods=["GET", "POST"])
@richiede("magazzino", "admin")
def scan_spedizione(token):
    db = get_db()
    s = db.execute("SELECT * FROM spedizioni WHERE token_scan = ?", (token,)).fetchone()
    if not s:
        abort(404)
    if request.method == "POST":
        ok, msg = cambia_stato_spedizione(s, request.form["stato"], request.form.get("luogo"),
                                          request.form.get("nota"), request.form.get("pin"))
        flash(msg, "ok" if ok else "errore")
        return redirect(url_for("scan_spedizione", token=token))
    o = db.execute("SELECT * FROM ordini WHERE id = ?", (s["ordine_id"],)).fetchone()
    eventi = db.execute("SELECT * FROM eventi_tracking WHERE spedizione_id = ? ORDER BY quando DESC, id DESC",
                        (s["id"],)).fetchall()
    return render_template("magazzino/spedizione.html", s=s, o=o, righe=_righe_spedizione(s["id"]), eventi=eventi,
                           successivi=L.stati_successivi(g.utente["ruolo"], s["stato"]),
                           magazzino=impostazione("magazzino"))


# ======================================================================= Amministrazione

@app.route("/admin")
@richiede("admin")
def admin_home():
    db = get_db()
    q = lambda sql: db.execute(sql).fetchone()[0]
    conti = {
        "fornitori_verifica": q("SELECT COUNT(*) FROM fornitori WHERE stato = 'in_verifica'"),
        "prodotti_revisione": q("SELECT COUNT(*) FROM prodotti WHERE stato = 'in_revisione'"),
        "ordini_da_pagare": q("SELECT COUNT(*) FROM ordini WHERE stato = 'in_attesa_pagamento'"),
        "non_conformi": q("SELECT COUNT(*) FROM spedizioni WHERE stato = 'non_conforme'"),
        "in_magazzino": q("SELECT COUNT(*) FROM spedizioni WHERE stato IN ('in_magazzino','conforme')"),
        "pagamenti_da_fare": q("SELECT COALESCE(SUM(importo),0) FROM pagamenti_fornitori WHERE stato = 'da_pagare'"),
        "venduto": q("SELECT COALESCE(SUM(imponibile_merce),0) FROM ordini WHERE stato IN ('in_lavorazione','consegnato')"),
        "provvigioni": q("""SELECT COALESCE(SUM((r.prezzo_vendita - r.prezzo_fornitore) * r.quantita),0)
                            FROM righe_ordine r JOIN ordini o ON o.id = r.ordine_id
                            WHERE o.stato IN ('in_lavorazione','consegnato')"""),
    }
    return render_template("admin/home.html", conti=conti)


@app.route("/admin/fornitori")
@richiede("admin")
def admin_fornitori():
    stato = request.args.get("stato")
    sql = """SELECT f.*, u.email, (SELECT COUNT(*) FROM documenti_fornitore d WHERE d.fornitore_id = f.id) AS n_doc,
             (SELECT COUNT(*) FROM prodotti p WHERE p.fornitore_id = f.id) AS n_prod
             FROM fornitori f JOIN utenti u ON u.id = f.utente_id"""
    righe = get_db().execute(sql + (" WHERE f.stato = ?" if stato else "") + " ORDER BY f.id DESC",
                             (stato,) if stato else ()).fetchall()
    return render_template("admin/fornitori.html", fornitori=righe, stato=stato)


@app.route("/admin/fornitori/<int:fid>", methods=["GET", "POST"])
@richiede("admin")
def admin_fornitore(fid):
    db = get_db()
    f = db.execute("SELECT f.*, u.email FROM fornitori f JOIN utenti u ON u.id = f.utente_id WHERE f.id = ?",
                   (fid,)).fetchone()
    if not f:
        abort(404)
    if request.method == "POST":
        azione = request.form["azione"]
        if azione == "vies":
            esito, dettagli = L.verifica_vies(f["paese"], f["piva"])
            db.execute("UPDATE fornitori SET vies_esito = ? WHERE id = ?", (esito, fid))
            flash(f"VIES: {esito} {dettagli.get('nome') or dettagli.get('errore') or ''}", "ok")
        elif azione in ("approvato", "rifiutato", "sospeso", "in_verifica"):
            db.execute("UPDATE fornitori SET stato = ?, note_admin = ? WHERE id = ?",
                       (azione, request.form.get("note_admin"), fid))
            flash(f"Fornitore: {azione}.", "ok")
        elif azione == "documento":
            db.execute("UPDATE documenti_fornitore SET stato = ? WHERE id = ? AND fornitore_id = ?",
                       (request.form["stato_doc"], int(request.form["doc_id"]), fid))
        elif azione == "regione":
            db.execute("UPDATE fornitori SET regione = ? WHERE id = ?", (request.form["regione"], fid))
        db.commit()
        return redirect(url_for("admin_fornitore", fid=fid))
    docs = db.execute("SELECT * FROM documenti_fornitore WHERE fornitore_id = ? ORDER BY caricato DESC", (fid,)).fetchall()
    prodotti = db.execute("SELECT * FROM prodotti WHERE fornitore_id = ? ORDER BY id DESC", (fid,)).fetchall()
    tipi = {d["tipo"] for d in docs}
    mancanti = [t for t in L.DOCUMENTI_OBBLIGATORI if t not in tipi]
    return render_template("admin/fornitore.html", f=f, docs=docs, prodotti=prodotti, mancanti=mancanti)


@app.route("/admin/documenti/<int:did>")
@richiede("admin")
def admin_documento(did):
    d = get_db().execute("SELECT * FROM documenti_fornitore WHERE id = ?", (did,)).fetchone()
    if not d:
        abort(404)
    return send_from_directory(CARTELLA_DOC, d["file"], download_name=d["nome_originale"])


@app.route("/admin/prodotti")
@richiede("admin")
def admin_prodotti():
    stato = request.args.get("stato", "in_revisione")
    righe = get_db().execute("""SELECT p.*, f.ragione_sociale, f.stato AS stato_fornitore, c.nome AS categoria,
            (SELECT file FROM immagini_prodotto i WHERE i.prodotto_id = p.id ORDER BY ordine LIMIT 1) AS foto
            FROM prodotti p JOIN fornitori f ON f.id = p.fornitore_id LEFT JOIN categorie c ON c.id = p.categoria_id
            WHERE (? = 'tutti' OR p.stato = ?) ORDER BY p.id DESC""", (stato, stato)).fetchall()
    return render_template("admin/prodotti.html", prodotti=righe, stato=stato)


@app.route("/admin/prodotti/<int:pid>", methods=["GET", "POST"])
@richiede("admin")
def admin_prodotto(pid):
    db = get_db()
    p = db.execute("""SELECT p.*, f.ragione_sociale, f.stato AS stato_fornitore, c.nome AS categoria, c.slug,
                      c.provvigione AS prov_cat FROM prodotti p JOIN fornitori f ON f.id = p.fornitore_id
                      LEFT JOIN categorie c ON c.id = p.categoria_id WHERE p.id = ?""", (pid,)).fetchone()
    if not p:
        abort(404)
    if request.method == "POST":
        d = request.form
        azione = d["azione"]
        if azione == "genera_nome":
            nome, codice = L.genera_nome_pubblico(db, p["categoria"])
            db.execute("UPDATE prodotti SET nome_pubblico = ?, codice_pubblico = ? WHERE id = ?", (nome, codice, pid))
            db.commit()
            return redirect(url_for("admin_prodotto", pid=pid))
        nome_pub = d["nome_pubblico"].strip() or None
        if nome_pub and db.execute("SELECT 1 FROM prodotti WHERE nome_pubblico = ? AND id != ?", (nome_pub, pid)).fetchone():
            flash("Nome pubblico gia usato da un altro prodotto: scegline un altro.", "errore")
            return redirect(url_for("admin_prodotto", pid=pid))
        prov = d.get("provvigione", "").strip()
        db.execute("""UPDATE prodotti SET nome_pubblico=?, descrizione_pubblica=?, categoria_id=?, provvigione=?,
                      note_admin=? WHERE id=?""",
                   (nome_pub, d["descrizione_pubblica"], int(d["categoria_id"]) if d.get("categoria_id") else None,
                    float(prov.replace(",", ".")) if prov else None, d.get("note_admin"), pid))
        if azione == "pubblica":
            p2 = db.execute("SELECT * FROM prodotti WHERE id = ?", (pid,)).fetchone()
            if not p2["nome_pubblico"] or not p2["codice_pubblico"]:
                flash("Genera prima nome e codice pubblici.", "errore")
            elif not p2["categoria_id"]:
                flash("Assegna una categoria prima di pubblicare.", "errore")
            else:
                db.execute("UPDATE prodotti SET stato = 'pubblicato' WHERE id = ?", (pid,))
                flash("Prodotto pubblicato.", "ok")
        elif azione in ("rifiutato", "sospeso"):
            db.execute("UPDATE prodotti SET stato = ? WHERE id = ?", (azione, pid))
            flash(f"Prodotto {azione}.", "ok")
        else:
            flash("Salvato.", "ok")
        db.commit()
        return redirect(url_for("admin_prodotto", pid=pid))
    foto = db.execute("SELECT * FROM immagini_prodotto WHERE prodotto_id = ? ORDER BY ordine", (pid,)).fetchall()
    categorie = db.execute("SELECT * FROM categorie ORDER BY nome").fetchall()
    perc = L.provvigione_prodotto(p, {"provvigione": p["prov_cat"]}, db)
    prezzo = L.prezzo_vendita(p["prezzo_fornitore"], perc, db)
    return render_template("admin/prodotto.html", p=p, foto=foto, categorie=categorie, perc=perc, prezzo=prezzo,
                           scheda=scheda_tecnica(p["slug"], p["specifiche"]))


@app.route("/admin/categorie", methods=["GET", "POST"])
@richiede("admin")
def admin_categorie():
    db = get_db()
    if request.method == "POST":
        d = request.form
        prov = d.get("provvigione", "").strip()
        prov = float(prov.replace(",", ".")) if prov else None
        if d.get("id"):
            db.execute("UPDATE categorie SET nome = ?, provvigione = ? WHERE id = ?", (d["nome"], prov, int(d["id"])))
        else:
            slug = "".join(ch if ch.isalnum() else "-" for ch in d["nome"].lower()).strip("-")
            try:
                db.execute("INSERT INTO categorie (nome, slug, provvigione) VALUES (?,?,?)", (d["nome"].strip(), slug, prov))
            except Exception:
                flash("Categoria gia esistente.", "errore")
        db.commit()
        return redirect(url_for("admin_categorie"))
    cat = db.execute("""SELECT c.*, (SELECT COUNT(*) FROM prodotti p WHERE p.categoria_id = c.id) AS n
                        FROM categorie c ORDER BY nome""").fetchall()
    return render_template("admin/categorie.html", categorie=cat, generale=impostazione("provvigione"))


@app.route("/admin/ordini")
@richiede("admin")
def admin_ordini():
    ordini = get_db().execute("""SELECT o.*, c.ragione_sociale, c.paese,
            (SELECT COALESCE(SUM((r.prezzo_vendita - r.prezzo_fornitore) * r.quantita),0)
             FROM righe_ordine r WHERE r.ordine_id = o.id) AS margine
            FROM ordini o JOIN clienti c ON c.id = o.cliente_id ORDER BY o.id DESC""").fetchall()
    return render_template("admin/ordini.html", ordini=ordini)


@app.route("/admin/ordini/<int:oid>", methods=["GET", "POST"])
@richiede("admin")
def admin_ordine(oid):
    db = get_db()
    o = db.execute("""SELECT o.*, c.ragione_sociale, c.piva, c.paese, c.vies_esito FROM ordini o
                      JOIN clienti c ON c.id = o.cliente_id WHERE o.id = ?""", (oid,)).fetchone()
    if not o:
        abort(404)
    if request.method == "POST":
        if request.form["azione"] == "pagato":
            segna_pagato(oid)
            flash("Pagamento registrato: spedizioni create e inviate ai fornitori.", "ok")
        elif request.form["azione"] == "annulla" and o["stato"] == "in_attesa_pagamento":
            db.execute("UPDATE ordini SET stato = 'annullato' WHERE id = ?", (oid,))
            db.commit()
        return redirect(url_for("admin_ordine", oid=oid))
    righe = db.execute("""SELECT r.*, p.nome_pubblico, p.nome_fornitore, p.unita, f.ragione_sociale
                          FROM righe_ordine r JOIN prodotti p ON p.id = r.prodotto_id
                          JOIN fornitori f ON f.id = p.fornitore_id WHERE r.ordine_id = ?""", (oid,)).fetchall()
    spedizioni = db.execute("""SELECT s.*, f.ragione_sociale, pf.importo, pf.stato AS stato_pag
                               FROM spedizioni s JOIN fornitori f ON f.id = s.fornitore_id
                               LEFT JOIN pagamenti_fornitori pf ON pf.spedizione_id = s.id
                               WHERE s.ordine_id = ?""", (oid,)).fetchall()
    margine = sum((r["prezzo_vendita"] - r["prezzo_fornitore"]) * r["quantita"] for r in righe)
    return render_template("admin/ordine.html", o=o, righe=righe, spedizioni=spedizioni, margine=margine)


@app.route("/admin/spedizioni")
@richiede("admin")
def admin_spedizioni():
    sped = get_db().execute("""SELECT s.*, o.codice AS ordine, f.ragione_sociale FROM spedizioni s
            JOIN ordini o ON o.id = s.ordine_id JOIN fornitori f ON f.id = s.fornitore_id
            ORDER BY s.aggiornato DESC""").fetchall()
    return render_template("admin/spedizioni.html", spedizioni=sped)


@app.route("/admin/pagamenti", methods=["GET", "POST"])
@richiede("admin")
def admin_pagamenti():
    db = get_db()
    if request.method == "POST":
        db.execute("""UPDATE pagamenti_fornitori SET stato = 'pagato', pagato_il = ?, riferimento = ?
                      WHERE id = ? AND stato = 'da_pagare'""",
                   (datetime.now().strftime("%Y-%m-%d"), request.form.get("riferimento"), int(request.form["id"])))
        db.commit()
        flash("Pagamento registrato.", "ok")
        return redirect(url_for("admin_pagamenti"))
    pag = db.execute("""SELECT pf.*, f.ragione_sociale, f.iban, s.tracking, s.stato AS stato_sped, o.codice AS ordine
            FROM pagamenti_fornitori pf JOIN fornitori f ON f.id = pf.fornitore_id
            JOIN spedizioni s ON s.id = pf.spedizione_id JOIN ordini o ON o.id = s.ordine_id
            ORDER BY CASE pf.stato WHEN 'da_pagare' THEN 0 WHEN 'sospeso' THEN 1 WHEN 'bloccato' THEN 2 ELSE 3 END,
                     pf.scadenza""").fetchall()
    return render_template("admin/pagamenti.html", pagamenti=pag)


@app.route("/admin/impostazioni", methods=["GET", "POST"])
@richiede("admin")
def admin_impostazioni():
    db = get_db()
    chiavi = ["provvigione", "modo_provvigione", "sped_base", "sped_kg", "sped_estero_extra",
              "giorni_pagamento", "magazzino"]
    if request.method == "POST":
        for k in chiavi:
            if k in request.form:
                db.execute("UPDATE impostazioni SET valore = ? WHERE chiave = ?",
                           (request.form[k].strip().replace(",", ".") if k != "magazzino" else request.form[k].strip(), k))
        db.commit()
        flash("Impostazioni salvate.", "ok")
        return redirect(url_for("admin_impostazioni"))
    valori = {k: impostazione(k) for k in chiavi}
    esempio = {m: (L.prezzo_vendita(1000, float(valori["provvigione"]), db) if m == valori["modo_provvigione"] else None)
               for m in ("venduto", "costo")}
    return render_template("admin/impostazioni.html", v=valori, esempio=esempio)


@app.route("/admin/utenti", methods=["GET", "POST"])
@richiede("admin")
def admin_utenti():
    db = get_db()
    if request.method == "POST":
        try:
            _crea_utente(request.form["email"], request.form["password"], request.form["ruolo"])
            db.commit()
            flash("Utente creato.", "ok")
        except ValueError as e:
            flash(str(e), "errore")
        return redirect(url_for("admin_utenti"))
    utenti = db.execute("SELECT * FROM utenti WHERE ruolo IN ('admin','magazzino') ORDER BY id").fetchall()
    return render_template("admin/utenti.html", utenti=utenti)


@app.errorhandler(403)
def vietato(_e):
    return render_template("pubblico/errore.html", codice=403, msg="Non hai accesso a questa pagina."), 403


@app.errorhandler(404)
def non_trovato(_e):
    return render_template("pubblico/errore.html", codice=404, msg="Pagina non trovata."), 404


with app.app_context():
    init_db()

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))

"""Settore della piattaforma: materiali per l'imbottito (divani, poltrone, letti imbottiti).

Ogni categoria ha una scheda tecnica: i campi che il fornitore compila per i suoi prodotti
e che il cliente vede nella scheda pubblica. Le chiavi dei campi valgono anche come
colonne del listino importato da Excel / CSV / JSON.
"""

IGNIFUGO = ("ignifugo", "Certificazione ignifuga", "es. Classe 1 IM, BS 5852 Crib 5, UNI 9175")

# slug, nome, unita consigliata, [(chiave, etichetta, suggerimento)]
CATEGORIE = [
    ("espansi", "Espansi e poliuretani", "lastra", [
        ("tipo", "Tipo", "poliuretano, HR, memory, lattice"),
        ("densita", "Densita (kg/m³)", "es. 30"),
        ("portanza", "Portanza (kPa)", "es. 3,5"),
        ("dimensioni", "Dimensioni (cm)", "es. 200 x 160 x 10"),
        IGNIFUGO,
    ]),
    ("fibre", "Fibre e imbottiture", "rotolo", [
        ("composizione", "Composizione", "es. 100% poliestere siliconato"),
        ("grammatura", "Grammatura (g/m²)", "es. 200"),
        ("formato", "Formato", "es. rotolo h150 cm x 50 m, sacco 15 kg"),
        IGNIFUGO,
    ]),
    ("tessuti", "Tessuti di rivestimento", "m", [
        ("composizione", "Composizione", "es. 100% poliestere"),
        ("altezza", "Altezza (cm)", "es. 140"),
        ("grammatura", "Grammatura (g/m²)", "es. 380"),
        ("martindale", "Resistenza Martindale (cicli)", "es. 60.000"),
        ("colori", "Colori disponibili", "es. 24 varianti"),
        IGNIFUGO,
    ]),
    ("pelle", "Pelle ed ecopelle", "m", [
        ("tipo", "Tipo", "pelle pieno fiore, crosta, ecopelle PU/PVC"),
        ("spessore", "Spessore (mm)", "es. 1,1"),
        ("formato", "Formato", "es. altezza 140 cm, pelle intera ~5 m²"),
        ("finitura", "Finitura", "es. anilina, pigmentata, opaca"),
        IGNIFUGO,
    ]),
    ("molleggi", "Molleggi e cinghie", "pz", [
        ("tipo", "Tipo", "molle insacchettate, bonnel, serpentine, cinghia elastica"),
        ("filo", "Filo / larghezza", "es. filo 2,0 mm, cinghia 60 mm"),
        ("altezza", "Altezza (cm)", "es. 14"),
        ("formato", "Formato", "es. pannello 190 x 150, rotolo 50 m"),
    ]),
    ("telai", "Telai e semilavorati in legno", "pz", [
        ("materiale", "Materiale", "abete, faggio, multistrato, OSB"),
        ("dimensioni", "Dimensioni (cm)", "es. 210 x 95 x 80"),
        ("lavorazione", "Lavorazione", "es. grezzo, da disegno cliente"),
    ]),
    ("meccanismi", "Meccanismi", "pz", [
        ("tipo", "Tipo", "relax manuale/motorizzato, letto, alzatesta"),
        ("portata", "Portata (kg)", "es. 150"),
        ("alimentazione", "Alimentazione", "es. 24 V, manuale"),
        ("dimensioni", "Dimensioni (cm)", ""),
    ]),
    ("componenti", "Piedini e componenti", "pz", [
        ("materiale", "Materiale", "metallo, legno, plastica"),
        ("altezza", "Altezza (cm)", "es. 15"),
        ("finitura", "Finitura", "es. nero opaco, cromato, rovere"),
        ("fissaggio", "Fissaggio", "es. vite M8, piastra"),
    ]),
    ("colle", "Colle e minuteria", "pz", [
        ("tipo", "Tipo", "colla spray, a pennello, punti metallici, cerniere"),
        ("formato", "Formato", "es. bombola 500 ml, cartone 10.000 punti"),
        ("impiego", "Impiego", "es. espanso su espanso, espanso su legno"),
    ]),
    ("tnt", "Tessuto non tessuto e feltri", "rotolo", [
        ("composizione", "Composizione", "es. polipropilene"),
        ("grammatura", "Grammatura (g/m²)", "es. 70"),
        ("formato", "Formato", "es. rotolo h160 cm x 500 m"),
        ("colore", "Colore", ""),
    ]),
]

# Ultima scelta per le categorie create a mano dall'admin
SPECIFICHE_GENERICHE = [("materiale", "Materiale", ""), ("formato", "Formato", ""), IGNIFUGO]


def campi_categoria(slug):
    for s, _n, _u, campi in CATEGORIE:
        if s == slug:
            return campi
    return SPECIFICHE_GENERICHE


def unita_categoria(slug):
    for s, _n, u, _c in CATEGORIE:
        if s == slug:
            return u
    return "pz"

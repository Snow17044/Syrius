import datetime as dt
import os
import struct
import time

import recherche as r

MAINTENANT = dt.datetime(2026, 12, 3, 15, 0)


def test_comprendre_papier_que_je_lisais():
    d = r.comprendre("Where's the paper I was just reading", MAINTENANT)
    assert d.extensions == r.EXT_TOUS_DOCS
    assert d.recent and d.mots_cles == []


def test_comprendre_francais():
    d = r.comprendre("Où est le PDF de biologie que j'ai ouvert tout à l'heure ?", MAINTENANT)
    assert d.extensions == {".pdf"}
    assert d.mots_cles == ["biologie"]
    assert d.recent


def test_comprendre_hier_et_photos():
    d = r.comprendre("mes photos d'hier", MAINTENANT)
    assert d.extensions == r.EXT_IMAGE
    assert d.depuis == dt.datetime(2026, 12, 2).timestamp()
    assert d.jusqu_a == dt.datetime(2026, 12, 3).timestamp()


def test_aujourdhui_ne_devient_pas_un_mot_cle():
    d = r.comprendre("la présentation d'aujourd'hui", MAINTENANT)
    assert d.extensions == r.EXT_PRES and d.mots_cles == []


def _fichier(tmp_path, nom, age_h, ouvert_h=None):
    p = tmp_path / nom
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("x")
    t = time.time() - age_h * 3600
    os.utime(p, (t, t))
    f = r.Fichier(str(p), t)
    if ouvert_h is not None:
        f.ouvert = time.time() - ouvert_h * 3600
    return f


def test_le_document_ouvert_recemment_gagne(tmp_path):
    fichiers = [
        _fichier(tmp_path, "vieux_rapport.docx", 24 * 20),
        _fichier(tmp_path, "Histoire - la guerre froide.pdf", 24 * 5, ouvert_h=0.2),
        _fichier(tmp_path, "photo.jpg", 0.1),
    ]
    res = r.chercher(r.comprendre("where's the paper I was just reading"), fichiers)
    assert res[0].fichier.nom == "Histoire - la guerre froide.pdf"
    assert all(x.fichier.nom != "photo.jpg" for x in res)


def test_mots_cles_accents_et_faute(tmp_path):
    fichiers = [
        _fichier(tmp_path, "Cours_Économie_ch3.pdf", 24 * 40),
        _fichier(tmp_path, "autre.pdf", 1),
    ]
    assert r.chercher(r.comprendre("mon cours d'economie"), fichiers)[0].fichier.nom.startswith("Cours_")
    res = r.chercher(r.comprendre("le fichier economei"), fichiers)  # faute de frappe
    assert res and res[0].fichier.nom.startswith("Cours_")


def _lnk(cible: str) -> bytes:
    """Raccourci Windows minimal (LinkInfo avec chemin local ANSI)."""
    entete = bytearray(0x4C)
    struct.pack_into("<I", entete, 0, 0x4C)
    struct.pack_into("<I", entete, 0x14, 0x02)  # HasLinkInfo
    base = cible.encode("cp1252") + b"\0"
    suffixe = b"\0"
    taille_entete = 0x1C
    volume = struct.pack("<IIII", 0x11, 3, 0, 0x10) + b"\0"
    off_volume = taille_entete
    off_base = off_volume + len(volume)
    off_suffixe = off_base + len(base)
    total = off_suffixe + len(suffixe)
    info = struct.pack("<IIIIIII", total, taille_entete, 1, off_volume, off_base, 0, off_suffixe)
    return bytes(entete) + info + volume + base + suffixe


def test_lire_raccourci(tmp_path):
    p = tmp_path / "devoir.pdf.lnk"
    p.write_bytes(_lnk(r"C:\Users\Morgane\Documents\devoir é.pdf"))
    assert r.lire_raccourci(str(p)) == r"C:\Users\Morgane\Documents\devoir é.pdf"


def test_collecter(tmp_path):
    _fichier(tmp_path, "Documents/sous/dossier/notes.txt", 2)
    _fichier(tmp_path, "Documents/node_modules/ignore.txt", 2)
    noms = {f.nom for f in r.collecter([str(tmp_path)], recents={})}
    assert noms == {"notes.txt"}


def test_il_y_a():
    t = time.time()
    assert r.il_y_a(t - 30, t) == "à l'instant"
    assert r.il_y_a(t - 600, t) == "il y a 10 min"
    assert r.il_y_a(t - 86400 * 1.5, t) == "hier"

"""Moteur de recherche de Minou : comprend une phrase (« où est le PDF que je lisais ? »)
et retrouve les fichiers correspondants sur l'ordinateur.

Tout reste sur le PC : rien n'est envoyé sur Internet.
"""
from __future__ import annotations

import datetime as _dt
import os
import re
import struct
import sys
import unicodedata
from dataclasses import dataclass, field

# ---------------------------------------------------------------- types de fichiers

EXT_DOC = {".pdf", ".doc", ".docx", ".odt", ".rtf", ".txt", ".md", ".pages", ".epub", ".tex"}
EXT_PRES = {".ppt", ".pptx", ".odp", ".key"}
EXT_TABLE = {".xls", ".xlsx", ".ods", ".csv", ".numbers"}
EXT_IMAGE = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".heic", ".tif", ".tiff", ".svg"}
EXT_VIDEO = {".mp4", ".mov", ".avi", ".mkv", ".webm", ".wmv", ".m4v"}
EXT_AUDIO = {".mp3", ".wav", ".flac", ".m4a", ".ogg", ".aac", ".wma"}
EXT_ARCHIVE = {".zip", ".rar", ".7z", ".tar", ".gz"}
EXT_CODE = {".py", ".js", ".ts", ".html", ".css", ".java", ".c", ".cpp", ".h", ".cs", ".json", ".ipynb"}
EXT_TOUS_DOCS = EXT_DOC | EXT_PRES | EXT_TABLE

# mot (sans accents, en minuscules) -> extensions acceptées
CATEGORIES: dict[str, set[str]] = {}


def _cat(mots: str, exts: set[str]) -> None:
    for m in mots.split():
        CATEGORIES[m] = exts


_cat("pdf pdfs", {".pdf"})
_cat("word docx", {".doc", ".docx", ".odt", ".rtf"})
_cat("document documents doc docs papier papiers paper papers fichier texte textes devoir devoirs "
     "dissertation dissert dissertations essay essays essai rapport rapports report cours lecture "
     "article articles memoire these thesis homework assignment notes note fiche fiches livre book "
     "polycopie poly td tp exposé expose cv lettre letter", EXT_TOUS_DOCS)
_cat("presentation presentations powerpoint ppt pptx diapo diapos diaporama slides slide", EXT_PRES)
_cat("excel tableur tableau tableaux spreadsheet spreadsheets xlsx csv", EXT_TABLE)
_cat("photo photos image images picture pictures pic pics capture captures screenshot screenshots "
     "selfie selfies dessin wallpaper fond", EXT_IMAGE)
_cat("video videos film films clip clips", EXT_VIDEO)
_cat("musique musiques music son sons chanson chansons song songs audio audios podcast mp3 vocal", EXT_AUDIO)
_cat("archive archives zip compresse", EXT_ARCHIVE)
_cat("code script scripts programme program", EXT_CODE)

# Mots de temps -> (fenêtre en heures, poids « je l'ai ouvert récemment »)
MOTS_RECENT = set(
    "just juste instant tout heure recemment recent recents recente recentes dernier derniere derniers "
    "last latest lisais lire lu read reading regardais ouvert ouvrais opened open was etais "
    "travaillais working modifie edited".split()
)
MOTS_AUJOURDHUI = {"aujourd", "aujourdhui", "today", "matin", "morning", "soir", "tonight", "tantot"}
MOTS_HIER = {"hier", "yesterday"}
MOTS_SEMAINE = {"semaine", "week"}

MOTS_VIDES = set(
    """ou est sont le la les l un une des de du d au aux a à en dans sur sous pour par avec sans que qui quoi
    quel quelle quels quelles ce cet cette ces mon ma mes ton ta tes son sa ses notre nos votre vos leur leurs
    je j tu il elle on nous vous ils elles me m te t se s y moi toi lui c qu n ne pas plus et ou donc car mais
    peux pourrais trouve trouver trouves retrouve retrouver cherche chercher montre montrer donne ouvre ouvrir
    veux voudrais besoin stp svp sil plait merci minou chat est-ce estce avais avait ai as a eu etait
    where wheres what whats is are the a an my your of in on at to for from with that this which i me find
    show open give get please can could you was were did do does it its im ive just thing truc machin
    fichier fichiers file files dossier folder hui ecran""".split()
)


def sans_accents(texte: str) -> str:
    t = unicodedata.normalize("NFKD", texte)
    return "".join(c for c in t if not unicodedata.combining(c)).lower()


def mots(texte: str) -> list[str]:
    return [m for m in re.split(r"[^a-z0-9]+", sans_accents(texte)) if m]


@dataclass
class Demande:
    texte: str
    extensions: set[str] | None = None   # None = tous types
    mots_cles: list[str] = field(default_factory=list)
    recent: bool = False                  # « que je viens de lire »
    depuis: float | None = None           # horodatage minimum (aujourd'hui, hier…)
    jusqu_a: float | None = None
    categorie: str = ""


def comprendre(texte: str, maintenant: _dt.datetime | None = None) -> Demande:
    maintenant = maintenant or _dt.datetime.now()
    d = Demande(texte=texte)
    liste = mots(texte)
    debut_jour = maintenant.replace(hour=0, minute=0, second=0, microsecond=0)
    exts: set[str] | None = None
    for m in liste:
        # pluriels simples (« photos », « vidéos ») déjà listés ; on tente aussi sans « s »
        cle = m if m in CATEGORIES else (m[:-1] if m.endswith("s") and m[:-1] in CATEGORIES else None)
        if cle:
            nouvelles = CATEGORIES[cle]
            # le mot le plus précis gagne (« le pdf de mon devoir » -> pdf)
            if exts is None or len(nouvelles) < len(exts):
                exts, d.categorie = nouvelles, cle
            continue
        if m in MOTS_RECENT:
            d.recent = True
        elif m in MOTS_AUJOURDHUI:
            d.depuis = debut_jour.timestamp()
        elif m in MOTS_HIER:
            d.depuis = (debut_jour - _dt.timedelta(days=1)).timestamp()
            d.jusqu_a = debut_jour.timestamp()
        elif m in MOTS_SEMAINE:
            d.depuis = (maintenant - _dt.timedelta(days=7)).timestamp()
        elif m not in MOTS_VIDES and len(m) >= 2:
            d.mots_cles.append(m)
    # Expressions entre guillemets : gardées telles quelles
    for phrase in re.findall(r"[\"«“]\s*([^\"»”]+?)\s*[\"»”]", texte):
        d.mots_cles.append(sans_accents(phrase).strip())
    d.extensions = exts
    # « le papier que je lisais » sans précision de date = plutôt récent
    if exts is not None and not d.mots_cles and d.depuis is None:
        d.recent = True
    return d


# ---------------------------------------------------------------- collecte des fichiers


@dataclass
class Fichier:
    chemin: str
    modifie: float
    ouvert: float = 0.0  # dernière ouverture connue (dossier « Récents » de Windows)

    @property
    def nom(self) -> str:
        return os.path.basename(self.chemin)

    @property
    def quand(self) -> float:
        return max(self.modifie, self.ouvert)


def lire_raccourci(chemin_lnk: str) -> str | None:
    """Lit la cible d'un raccourci Windows (.lnk) sans bibliothèque externe."""
    try:
        with open(chemin_lnk, "rb") as f:
            data = f.read(64 * 1024)
    except OSError:
        return None
    if len(data) < 0x4C or struct.unpack_from("<I", data, 0)[0] != 0x4C:
        return None
    drapeaux = struct.unpack_from("<I", data, 0x14)[0]
    pos = 0x4C
    if drapeaux & 0x01:  # HasLinkTargetIDList
        if pos + 2 > len(data):
            return None
        pos += 2 + struct.unpack_from("<H", data, pos)[0]
    if not drapeaux & 0x02:  # HasLinkInfo
        return None
    if pos + 0x1C > len(data):
        return None
    taille_entete = struct.unpack_from("<I", data, pos + 4)[0]
    info_flags = struct.unpack_from("<I", data, pos + 8)[0]
    if not info_flags & 0x01:  # pas de chemin local (lecteur réseau)
        return None
    off_base = struct.unpack_from("<I", data, pos + 16)[0]
    off_suffixe = struct.unpack_from("<I", data, pos + 24)[0]

    def chaine_ansi(o: int) -> str:
        fin = data.index(b"\0", pos + o)
        brut = data[pos + o:fin]
        try:
            return brut.decode("mbcs")
        except LookupError:
            return brut.decode("cp1252", "replace")

    def chaine_unicode(o: int) -> str:
        i = pos + o
        fin = i
        while fin + 1 < len(data) and data[fin:fin + 2] != b"\0\0":
            fin += 2
        return data[i:fin].decode("utf-16-le", "replace")

    try:
        if taille_entete >= 0x24:
            off_base_u = struct.unpack_from("<I", data, pos + 28)[0]
            off_suffixe_u = struct.unpack_from("<I", data, pos + 32)[0]
            base = chaine_unicode(off_base_u) if off_base_u else chaine_ansi(off_base)
            suffixe = chaine_unicode(off_suffixe_u) if off_suffixe_u else chaine_ansi(off_suffixe)
        else:
            base, suffixe = chaine_ansi(off_base), chaine_ansi(off_suffixe)
    except (ValueError, struct.error):
        return None
    if suffixe and not base.endswith("\\"):
        base += "\\"
    return base + suffixe


def dossier_recents() -> str | None:
    appdata = os.environ.get("APPDATA")
    if not appdata:
        return None
    d = os.path.join(appdata, "Microsoft", "Windows", "Recent")
    return d if os.path.isdir(d) else None


def fichiers_recents(dossier: str | None = None) -> dict[str, float]:
    """Fichiers ouverts récemment (dossier « Récents » de Windows) -> date d'ouverture."""
    dossier = dossier or dossier_recents()
    resultat: dict[str, float] = {}
    if not dossier:
        return resultat
    try:
        entrees = list(os.scandir(dossier))
    except OSError:
        return resultat
    for e in entrees:
        if not e.name.lower().endswith(".lnk"):
            continue
        cible = lire_raccourci(e.path)
        if not cible or not os.path.isfile(cible):
            continue
        try:
            quand = e.stat().st_mtime
        except OSError:
            continue
        cle = os.path.normcase(cible)
        resultat[cle] = max(quand, resultat.get(cle, 0.0))
    return resultat


DOSSIERS_IGNORES = {"appdata", "node_modules", "$recycle.bin", "__pycache__", "venv", ".venv", "site-packages",
                    "cache", "caches", "temp", "tmp", "windows", "program files", "program files (x86)"}


def dossiers_perso() -> list[str]:
    maison = os.path.expanduser("~")
    noms = ["Desktop", "Bureau", "Documents", "Downloads", "Téléchargements", "Pictures", "Images",
            "Videos", "Vidéos", "Music", "Musique"]
    candidats = [os.path.join(maison, n) for n in noms]
    # OneDrive (souvent : Bureau et Documents y sont déplacés)
    for var in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial"):
        od = os.environ.get(var)
        if od and os.path.isdir(od):
            candidats.append(od)
    vus, res = set(), []
    for c in candidats:
        if os.path.isdir(c):
            cle = os.path.normcase(os.path.realpath(c))
            if cle not in vus:
                vus.add(cle)
                res.append(c)
    return res


def parcourir(racines: list[str], profondeur_max: int = 6, limite: int = 60000) -> list[Fichier]:
    res: list[Fichier] = []
    vus: set[str] = set()
    pile = [(r, 0) for r in racines]
    while pile and len(res) < limite:
        dossier, prof = pile.pop()
        try:
            entrees = list(os.scandir(dossier))
        except OSError:
            continue
        for e in entrees:
            nom = e.name
            if nom.startswith(".") or nom.startswith("~$"):
                continue
            try:
                if e.is_dir(follow_symlinks=False):
                    if prof < profondeur_max and nom.lower() not in DOSSIERS_IGNORES:
                        pile.append((e.path, prof + 1))
                elif e.is_file(follow_symlinks=False):
                    cle = os.path.normcase(e.path)
                    if cle in vus:
                        continue
                    vus.add(cle)
                    res.append(Fichier(e.path, e.stat().st_mtime))
            except OSError:
                continue
    return res


def collecter(racines: list[str] | None = None, recents: dict[str, float] | None = None) -> list[Fichier]:
    racines = dossiers_perso() if racines is None else racines
    recents = fichiers_recents() if recents is None else recents
    tous = {os.path.normcase(f.chemin): f for f in parcourir(racines)}
    for cle, quand in recents.items():
        if cle in tous:
            tous[cle].ouvert = quand
        else:
            try:
                tous[cle] = Fichier(cle, os.path.getmtime(cle), quand)
            except OSError:
                pass
    return list(tous.values())


# ---------------------------------------------------------------- classement


@dataclass
class Resultat:
    fichier: Fichier
    score: float


def _correspond(mot: str, nom: str, mots_nom: list[str]) -> float:
    if " " in mot:
        return 3.0 if mot in nom else 0.0
    if mot in mots_nom:
        return 3.0
    if any(m.startswith(mot) for m in mots_nom) and len(mot) >= 3:
        return 2.0
    if len(mot) >= 4 and mot in nom:
        return 1.5
    # petite faute de frappe : un seul caractère de différence
    if len(mot) >= 5:
        for m in mots_nom:
            if abs(len(m) - len(mot)) <= 1 and _distance1(m, mot):
                return 1.0
    return 0.0


def _distance1(a: str, b: str) -> bool:
    if a == b:
        return True
    if len(a) == len(b):
        diff = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
        if len(diff) == 1:
            return True
        # deux lettres inversées (« economei » pour « economie »)
        return len(diff) == 2 and diff[1] == diff[0] + 1 and a[diff[0]] == b[diff[1]] and a[diff[1]] == b[diff[0]]
    if len(a) > len(b):
        a, b = b, a
    for i in range(len(b)):
        if b[:i] + b[i + 1:] == a:
            return True
    return False


def chercher(demande: Demande, fichiers: list[Fichier], maintenant: float | None = None,
             nombre: int = 5) -> list[Resultat]:
    import time
    maintenant = maintenant or time.time()
    res: list[Resultat] = []
    for f in fichiers:
        ext = os.path.splitext(f.nom)[1].lower()
        if ext in {".lnk", ".ini", ".tmp", ".db", ".crdownload", ".part"}:
            continue
        if demande.extensions is not None and ext not in demande.extensions:
            continue
        quand = f.quand
        if demande.depuis is not None and quand < demande.depuis:
            continue
        if demande.jusqu_a is not None and quand >= demande.jusqu_a:
            continue
        score = 0.0
        if demande.mots_cles:
            nom = sans_accents(os.path.splitext(f.nom)[0])
            mots_nom = mots(nom)
            dossier = sans_accents(os.path.basename(os.path.dirname(f.chemin)))
            total = 0.0
            for mc in demande.mots_cles:
                s = _correspond(mc, nom, mots_nom)
                if not s and len(mc) >= 3 and mc in dossier:
                    s = 0.8
                total += s
            if total == 0:
                continue
            score += total * 10
        # récence : 0 à 10 points, décroît sur ~3 jours (ou ~30 jours sans « récemment »)
        age_h = max(0.0, (maintenant - quand) / 3600)
        demi_vie = 12 if demande.recent else 24 * 10
        score += 10 * 0.5 ** (age_h / demi_vie)
        if f.ouvert:
            score += 6 if demande.recent else 2
        if demande.extensions is None and ext in EXT_TOUS_DOCS:
            score += 1
        res.append(Resultat(f, score))
    res.sort(key=lambda r: (r.score, r.fichier.quand), reverse=True)
    return res[:nombre]


def il_y_a(horodatage: float, maintenant: float | None = None) -> str:
    import time
    s = max(0, int((maintenant or time.time()) - horodatage))
    if s < 60:
        return "à l'instant"
    if s < 3600:
        return f"il y a {s // 60} min"
    if s < 86400:
        return f"il y a {s // 3600} h"
    j = s // 86400
    if j == 1:
        return "hier"
    if j < 30:
        return f"il y a {j} jours"
    return _dt.datetime.fromtimestamp(horodatage).strftime("le %d/%m/%Y")


if __name__ == "__main__":  # essai rapide : python recherche.py "où est mon pdf d'hier"
    q = " ".join(sys.argv[1:]) or "le document que je lisais"
    dem = comprendre(q)
    print(dem)
    for r in chercher(dem, collecter()):
        print(f"{r.score:6.1f}  {il_y_a(r.fichier.quand):>16}  {r.fichier.chemin}")

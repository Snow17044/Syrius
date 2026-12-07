"""Moustache : un chat qui vit sur le Bureau de Windows.

Il se promène au-dessus de la barre des tâches, dort, joue avec la souris,
se laisse attraper, et range les fichiers du Bureau dans des dossiers
(Images, Documents, Musique...) pendant qu'un petit vinyle tourne.

Aucune bibliothèque à installer : seulement Python (tkinter) et Windows.
Lancer :  pythonw moustache.py      (ou l'appli Moustache.exe)
Test   :  python moustache.py --test
"""

from __future__ import annotations

import json
import math
import os
import random
import shutil
import sys
import time
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox

WINDOWS = sys.platform == "win32"
NOM = "Moustache"
CLE = "#010203"  # couleur rendue transparente (invisible et « traversable » par la souris)

# Couleurs du chat (tigré roux)
PELAGE = "#c58a4f"
PELAGE_LOIN = "#a8713d"
RAYURES = "#6e4423"
VENTRE = "#f1dcb9"
CONTOUR = "#3b2414"
ROSE = "#e89a9a"
YEUX = "#7fbf4d"


# ---------------------------------------------------------------- réglages


def dossier_appli() -> Path:
    base = os.environ.get("APPDATA") if WINDOWS else None
    d = Path(base) / NOM if base else Path.home() / ".moustache"
    d.mkdir(parents=True, exist_ok=True)
    return d


REGLAGES_DEFAUT = {
    "taille": 1.0,
    "vinyle": True,
    "vinyle_pos": None,
    "rangement_auto": False,
    "dossier_musique": "",
}


def lire_reglages() -> dict:
    r = dict(REGLAGES_DEFAUT)
    try:
        r.update(json.loads((dossier_appli() / "reglages.json").read_text("utf-8")))
    except (OSError, ValueError):
        pass
    return r


def ecrire_reglages(r: dict) -> None:
    try:
        (dossier_appli() / "reglages.json").write_text(json.dumps(r, indent=2), "utf-8")
    except OSError:
        pass


# ---------------------------------------------------------------- Windows


def rendre_net() -> None:
    """Coordonnées exactes sur les écrans à zoom (125 %, 150 %...)."""
    if WINDOWS:
        try:
            import ctypes

            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass


def deja_lance() -> bool:
    if not WINDOWS:
        return False
    import ctypes

    k = ctypes.windll.kernel32
    deja_lance._mutex = k.CreateMutexW(None, False, "MoustacheChatDeBureau")  # type: ignore[attr-defined]
    return k.GetLastError() == 183  # ERROR_ALREADY_EXISTS


def zone_de_travail(root: tk.Tk) -> tuple[int, int, int, int]:
    """Écran sans la barre des tâches : (gauche, haut, droite, bas)."""
    if WINDOWS:
        try:
            import ctypes
            from ctypes import wintypes

            r = wintypes.RECT()
            ctypes.windll.user32.SystemParametersInfoW(0x30, 0, ctypes.byref(r), 0)
            if r.right > r.left and r.bottom > r.top:
                return r.left, r.top, r.right, r.bottom
        except Exception:
            pass
    return 0, 0, root.winfo_screenwidth(), root.winfo_screenheight() - 48


def dossier_bureau() -> Path:
    """Le vrai Bureau, même s'il est dans OneDrive ou s'appelle « Bureau »."""
    if WINDOWS:
        try:
            import ctypes
            import uuid
            from ctypes import wintypes

            class GUID(ctypes.Structure):
                _fields_ = [("d1", wintypes.DWORD), ("d2", wintypes.WORD),
                            ("d3", wintypes.WORD), ("d4", ctypes.c_ubyte * 8)]

            u = uuid.UUID("{B4BFCC3A-DB2C-424C-B029-7FE99A87C641}")  # FOLDERID_Desktop
            g = GUID(u.fields[0], u.fields[1], u.fields[2],
                     (ctypes.c_ubyte * 8).from_buffer_copy(u.bytes[8:]))
            p = ctypes.c_wchar_p()
            if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(g), 0, None, ctypes.byref(p)) == 0:
                chemin = p.value
                ctypes.windll.ole32.CoTaskMemFree(p)
                if chemin:
                    return Path(chemin)
        except Exception:
            pass
    for nom in ("Desktop", "Bureau"):
        if (Path.home() / nom).is_dir():
            return Path.home() / nom
    return Path.home() / "Desktop"


def commande_de_lancement() -> str:
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    pyw = Path(sys.executable).with_name("pythonw.exe")
    return f'"{pyw if pyw.exists() else sys.executable}" "{Path(__file__).resolve()}"'


def demarrage_auto(activer: bool | None = None) -> bool:
    """Lit (activer=None) ou change le lancement avec Windows."""
    if not WINDOWS:
        return False
    import winreg

    chemin = r"Software\Microsoft\Windows\CurrentVersion\Run"
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, chemin, 0,
                        winreg.KEY_READ | winreg.KEY_SET_VALUE) as k:
        if activer is True:
            winreg.SetValueEx(k, NOM, 0, winreg.REG_SZ, commande_de_lancement())
        elif activer is False:
            try:
                winreg.DeleteValue(k, NOM)
            except FileNotFoundError:
                pass
        try:
            winreg.QueryValueEx(k, NOM)
            return True
        except FileNotFoundError:
            return False


# ---------------------------------------------------------------- rangement

CATEGORIES = {
    "Images": "jpg jpeg png gif bmp webp heic heif svg ico tif tiff raw cr2 nef psd ai jfif avif",
    "Documents": "pdf doc docx odt rtf txt md xls xlsx xlsm ods csv ppt pptx odp epub pages key numbers one",
    "Musique": "mp3 wav flac aac ogg m4a wma opus mid midi",
    "Vidéos": "mp4 mkv avi mov wmv webm flv m4v mpg mpeg 3gp",
    "Archives": "zip rar 7z tar gz tgz bz2 xz iso cab",
    "Installateurs": "exe msi msix msixbundle appx appxbundle",
    "Code": "py js ts html htm css json xml yml yaml java c cpp h cs php rb go rs sh bat ps1 ipynb sql",
}
EXTENSION_VERS_DOSSIER = {
    "." + ext: dossier for dossier, exts in CATEGORIES.items() for ext in exts.split()
}
AUTRES = "Autres"
# Ce qu'on ne touche jamais : raccourcis, fichiers système, téléchargements en cours.
A_LAISSER = {".lnk", ".url", ".ini", ".tmp", ".crdownload", ".part", ".partial", ".download"}


def categorie(fichier: Path) -> str:
    return EXTENSION_VERS_DOSSIER.get(fichier.suffix.lower(), AUTRES)


def fichiers_a_ranger(bureau: Path) -> list[Path]:
    moi = Path(sys.executable).resolve() if getattr(sys, "frozen", False) else Path(__file__).resolve()
    res = []
    try:
        entrees = list(bureau.iterdir())
    except OSError:
        return []
    for f in entrees:
        try:
            if not f.is_file() or f.is_symlink():
                continue
            if f.name.startswith((".", "~$")) or f.suffix.lower() in A_LAISSER:
                continue
            if f.resolve() == moi:
                continue
            attrs = getattr(f.stat(), "st_file_attributes", 0)
            if attrs & 0x6:  # caché ou système
                continue
            if time.time() - f.stat().st_mtime < 60:  # peut-être en cours d'écriture
                continue
        except OSError:
            continue
        res.append(f)
    return sorted(res, key=lambda p: p.name.lower())


def destination_libre(dossier: Path, nom: str) -> Path:
    cible = dossier / nom
    p = Path(nom)
    n = 2
    while cible.exists():
        cible = dossier / f"{p.stem} ({n}){p.suffix}"
        n += 1
    return cible


def ranger_un(f: Path, bureau: Path) -> tuple[str, str] | None:
    """Déplace un fichier dans son dossier ; renvoie (avant, après) ou None."""
    dossier = bureau / categorie(f)
    try:
        if dossier.exists() and not dossier.is_dir():
            return None
        dossier.mkdir(exist_ok=True)
        cible = destination_libre(dossier, f.name)
        shutil.move(str(f), str(cible))
        return str(f), str(cible)
    except OSError:  # fichier ouvert dans une autre appli, droits...
        return None


def historique_chemin() -> Path:
    return dossier_appli() / "historique.json"


def ajouter_historique(deplacements: list[tuple[str, str]]) -> None:
    if not deplacements:
        return
    try:
        h = json.loads(historique_chemin().read_text("utf-8"))
    except (OSError, ValueError):
        h = []
    h.append({"date": time.strftime("%Y-%m-%d %H:%M"), "fichiers": deplacements})
    historique_chemin().write_text(json.dumps(h[-20:], indent=1, ensure_ascii=False), "utf-8")


def annuler_dernier() -> int:
    try:
        h = json.loads(historique_chemin().read_text("utf-8"))
    except (OSError, ValueError):
        return 0
    if not h:
        return 0
    dernier = h.pop()
    remis = 0
    dossiers = set()
    for avant, apres in reversed(dernier["fichiers"]):
        a, b = Path(avant), Path(apres)
        if b.exists():
            try:
                shutil.move(str(b), str(destination_libre(a.parent, a.name)))
                remis += 1
                dossiers.add(b.parent)
            except OSError:
                pass
    for d in dossiers:  # on enlève les dossiers redevenus vides
        try:
            d.rmdir()
        except OSError:
            pass
    historique_chemin().write_text(json.dumps(h, indent=1, ensure_ascii=False), "utf-8")
    return remis


# ---------------------------------------------------------------- musique


class Musique:
    """Lit les morceaux d'un dossier avec le lecteur intégré à Windows (MCI)."""

    EXTS = {".mp3", ".wav", ".wma", ".m4a", ".aac"}

    def __init__(self) -> None:
        self.morceaux: list[Path] = []
        self.i = 0
        self.etat = "arret"  # arret / lecture / pause
        self.ouvert = False

    def _mci(self, cmd: str) -> str:
        if not WINDOWS:
            return ""
        import ctypes

        buf = ctypes.create_unicode_buffer(256)
        ctypes.windll.winmm.mciSendStringW(cmd, buf, 255, 0)
        return buf.value

    def charger(self, dossier: str) -> int:
        d = Path(dossier) if dossier else Path.home() / "Music"
        try:
            self.morceaux = [p for p in d.rglob("*") if p.suffix.lower() in self.EXTS][:2000]
        except OSError:
            self.morceaux = []
        random.shuffle(self.morceaux)
        self.i = 0
        return len(self.morceaux)

    def titre(self) -> str:
        return self.morceaux[self.i % len(self.morceaux)].stem if self.morceaux else ""

    def jouer(self) -> bool:
        if not self.morceaux:
            return False
        self.fermer()
        f = self.morceaux[self.i % len(self.morceaux)]
        self._mci(f'open "{f}" type mpegvideo alias moustache')
        self.ouvert = True
        self._mci("play moustache")
        self.etat = "lecture"
        return True

    def basculer(self) -> None:
        if self.etat == "lecture":
            self._mci("pause moustache")
            self.etat = "pause"
        elif self.etat == "pause":
            self._mci("resume moustache")
            self.etat = "lecture"
        else:
            self.jouer()

    def suivant(self) -> None:
        if self.morceaux:
            self.i = (self.i + 1) % len(self.morceaux)
            self.jouer()

    def surveiller(self) -> bool:
        """À appeler régulièrement : enchaîne le morceau suivant. Vrai si ça a changé."""
        if self.etat == "lecture" and WINDOWS and self._mci("status moustache mode") in ("stopped", ""):
            self.suivant()
            return True
        return False

    def fermer(self) -> None:
        if self.ouvert:
            self._mci("close moustache")
            self.ouvert = False
        self.etat = "arret"


# ---------------------------------------------------------------- dessin du chat


class Pinceau:
    """Dessine dans un repère « chat » : x vers l'avant, y vers le haut, en pixels × taille."""

    def __init__(self, canvas: tk.Canvas, ox: float, oy: float, s: float, sens: int) -> None:
        self.c, self.ox, self.oy, self.s, self.d = canvas, ox, oy, s, sens

    def p(self, x: float, y: float) -> tuple[float, float]:
        return self.ox + self.d * x * self.s, self.oy - y * self.s

    def pts(self, *xy: tuple[float, float]) -> list[float]:
        out: list[float] = []
        for x, y in xy:
            out.extend(self.p(x, y))
        return out

    def ovale(self, x1, y1, x2, y2, fill, outline=CONTOUR, w=1.5):
        a, b = self.p(x1, y1)
        c, d = self.p(x2, y2)
        self.c.create_oval(min(a, c), min(b, d), max(a, c), max(b, d),
                           fill=fill, outline=outline or fill, width=w * self.s)

    def trait(self, *xy, fill=CONTOUR, w=1.5, lisse=False):
        self.c.create_line(*self.pts(*xy), fill=fill, width=max(1, w * self.s),
                           capstyle=tk.ROUND, joinstyle=tk.ROUND, smooth=lisse)

    def forme(self, *xy, fill, outline=CONTOUR, w=1.5, lisse=False):
        self.c.create_polygon(*self.pts(*xy), fill=fill, outline=outline or fill,
                              width=w * self.s, smooth=lisse)

    def patte(self, x1, y1, x2, y2, couleur=PELAGE):
        self.trait((x1, y1), (x2, y2), fill=CONTOUR, w=9)
        self.trait((x1, y1), (x2, y2), fill=couleur, w=6.5)

    def queue(self, *xy):
        self.trait(*xy, fill=CONTOUR, w=9, lisse=True)
        self.trait(*xy, fill=PELAGE, w=6.5, lisse=True)
        self.trait(xy[-2], xy[-1], fill=RAYURES, w=6.5)


def tete(pc: Pinceau, hx: float, hy: float, yeux: str = "ouverts", bouche: bool = False,
         clin: bool = False) -> None:
    """Tête de trois quarts, tournée vers l'avant (x positif)."""
    # oreilles
    pc.forme((hx - 13, hy + 6), (hx - 10, hy + 23), (hx - 1, hy + 12), fill=PELAGE)
    pc.forme((hx - 10, hy + 9), (hx - 8.5, hy + 18), (hx - 4, hy + 12), fill=ROSE, outline="")
    pc.forme((hx + 2, hy + 12), (hx + 11, hy + 23), (hx + 14, hy + 6), fill=PELAGE)
    pc.forme((hx + 5, hy + 12), (hx + 10, hy + 18), (hx + 11.5, hy + 9), fill=ROSE, outline="")
    # crâne
    pc.ovale(hx - 16, hy - 13, hx + 16, hy + 14, PELAGE)
    for dx in (-4, 0, 4):  # rayures du front
        pc.trait((hx + dx, hy + 13), (hx + dx * 0.6, hy + 6), fill=RAYURES, w=2)
    pc.trait((hx - 16, hy + 1), (hx - 11, hy + 2), fill=RAYURES, w=2)
    # museau
    pc.ovale(hx - 1, hy - 12, hx + 15, hy - 1, VENTRE, outline="")
    pc.forme((hx + 6, hy - 2), (hx + 10, hy - 2), (hx + 8, hy - 5), fill=ROSE, outline=CONTOUR, w=1)
    if bouche:
        pc.ovale(hx + 4, hy - 11, hx + 11, hy - 6, "#7a2e2e")
    else:
        pc.trait((hx + 8, hy - 5), (hx + 6, hy - 8), (hx + 4, hy - 7), w=1.2)
        pc.trait((hx + 8, hy - 5), (hx + 10, hy - 8), (hx + 12, hy - 7), w=1.2)
    # moustaches
    for dy in (-4, -7):
        pc.trait((hx + 13, hy + dy), (hx + 26, hy + dy * 1.2 + 1), fill="#fff8ee", w=0.8)
        pc.trait((hx - 1, hy + dy), (hx - 12, hy + dy * 1.2 + 1), fill="#fff8ee", w=0.8)
    # yeux
    for ex in (hx - 5, hx + 8):
        if yeux == "fermes" or clin:
            pc.trait((ex - 3, hy + 3), (ex, hy + 1), (ex + 3, hy + 3), w=1.6, lisse=True)
        elif yeux == "contents":
            pc.trait((ex - 3, hy + 1), (ex, hy + 4), (ex + 3, hy + 1), w=1.6, lisse=True)
        else:
            pc.ovale(ex - 3, hy - 1, ex + 3, hy + 6, YEUX, w=1)
            pc.ovale(ex - 0.8, hy, ex + 1.2, hy + 5, "#111", outline="")
            pc.ovale(ex + 0.5, hy + 3.5, ex + 1.8, hy + 5, "white", outline="")


def feuille(pc: Pinceau, x: float, y: float) -> None:
    pc.forme((x, y), (x + 13, y + 2), (x + 11, y + 17), (x - 2, y + 15), fill="white", w=1)
    for k in range(3):
        pc.trait((x + 2, y + 5 + k * 3.5), (x + 9, y + 6 + k * 3.5), fill="#8aa0c8", w=1)


def chat_marche(pc: Pinceau, t: float, porte: bool = False, clin: bool = False) -> None:
    ph = t * 2 * math.pi
    bob = abs(math.sin(ph)) * 1.5
    sway = math.sin(ph / 2) * 5
    pc.queue((-30, 34), (-46, 40), (-54 + sway * 0.3, 54), (-48 + sway, 68))
    # pattes du fond (plus sombres)
    for x, dec in ((-20, math.pi), (24, 0)):
        o = 7 * math.sin(ph + dec)
        pc.patte(x, 24, x + o, 3 + max(0, 3 * math.cos(ph + dec)), PELAGE_LOIN)
    # corps
    pc.ovale(-35, 16 + bob, 32, 45 + bob, PELAGE)
    pc.ovale(-22, 15 + bob, 22, 26 + bob, VENTRE, outline="")
    for x in (-22, -12, -2, 8):
        pc.trait((x, 45 + bob), (x - 4, 35 + bob), fill=RAYURES, w=3)
    # pattes de devant (plus claires)
    for x, dec in ((-26, 0), (18, math.pi)):
        o = 7 * math.sin(ph + dec)
        pc.patte(x, 24 + bob, x + o, 3 + max(0, 3 * math.cos(ph + dec)))
    tete(pc, 38, 47 + bob, clin=clin)
    if porte:
        feuille(pc, 45, 25 + bob)


def chat_assis(pc: Pinceau, t: float, yeux: str = "ouverts", bouche: bool = False,
               clin: bool = False) -> None:
    sway = math.sin(t * 1.3) * 4
    pc.queue((-14, 4), (-32, 3), (-42, 9 + sway * 0.4), (-36, 17 + sway))
    pc.forme((-20, 2), (-25, 22), (-14, 44), (4, 50), (16, 38), (19, 3), fill=PELAGE, lisse=True)
    pc.ovale(1, 12, 17, 42, VENTRE, outline="")
    pc.ovale(-26, 0, 2, 24, PELAGE)
    pc.trait((-18, 20), (-12, 10), fill=RAYURES, w=3)
    pc.trait((-10, 22), (-6, 12), fill=RAYURES, w=3)
    pc.patte(6, 28, 6, 3)
    pc.patte(13, 28, 14, 3)
    tete(pc, 8, 62, yeux=yeux, bouche=bouche, clin=clin)


def chat_dort(pc: Pinceau, t: float) -> None:
    souffle = math.sin(t * 1.2) * 1.2
    pc.ovale(-36, 0, 30, 30 + souffle, PELAGE)
    for x in (-24, -14, -4, 6):
        pc.trait((x, 29 + souffle), (x - 3, 20), fill=RAYURES, w=3)
    tete(pc, 22, 17 + souffle * 0.5, yeux="fermes")
    pc.queue((-34, 8), (-18, 1), (6, 0), (24, 3), (32, 8))


def chat_attrape(pc: Pinceau, t: float) -> None:
    """Tenu par la peau du cou : tout pendouille."""
    bal = math.sin(t * 5) * 4
    pc.queue((0, 34), (3 + bal, 18), (-2 + bal * 1.5, 2))
    pc.patte(-8, 40, -10 + bal * 0.5, 22, PELAGE_LOIN)
    pc.patte(8, 40, 10 + bal * 0.5, 22, PELAGE_LOIN)
    pc.ovale(-13, 30, 13, 84, PELAGE)
    pc.ovale(-7, 36, 7, 74, VENTRE, outline="")
    pc.patte(-9, 74, -12 + bal * 0.3, 56)
    pc.patte(9, 74, 12 + bal * 0.3, 56)
    tete(pc, 0, 96, bouche=True)


def chat_saute(pc: Pinceau, t: float) -> None:
    pc.queue((-30, 40), (-48, 48), (-60, 50))
    pc.patte(-22, 30, -38, 22, PELAGE_LOIN)
    pc.patte(22, 32, 40, 26, PELAGE_LOIN)
    pc.ovale(-35, 22, 32, 48, PELAGE)
    for x in (-22, -12, -2, 8):
        pc.trait((x, 48), (x - 4, 38), fill=RAYURES, w=3)
    pc.patte(-26, 30, -44, 20)
    pc.patte(18, 32, 38, 22)
    tete(pc, 38, 52, bouche=True)


# ---------------------------------------------------------------- l'appli


class Moustache:
    TICK = 50  # ms

    def __init__(self, root: tk.Tk, test: bool = False) -> None:
        self.root = root
        self.test = test
        self.reglages = lire_reglages()
        self.s = float(self.reglages.get("taille", 1.0))
        self.zl, self.zh, self.zr, self.zb = zone_de_travail(root)
        self.musique = Musique()
        self.musique.charger(self.reglages.get("dossier_musique", ""))

        self.x = random.uniform(self.zl + 150, max(self.zl + 151, self.zr - 300))
        self.y = float(self.zb)  # position des pattes
        self.sens = random.choice((-1, 1))
        self.etat = "marche"
        self.fin_etat = time.time() + 4
        self.cible = self._cible_au_hasard()
        self.t = 0.0
        self.vy = 0.0
        self.bulle = ""
        self.fin_bulle = 0.0
        self.coeur = 0.0
        self.clin = 0.0
        self.porte = False
        self.file: list[list[Path]] = []
        self.ranges: list[tuple[str, str]] = []
        self.bureau = dossier_bureau()
        self.prochain_auto = time.time() + 3600
        self.angle = 0.0
        self.cache_jusqua = 0.0

        self._taille_fenetre()
        root.overrideredirect(True)
        root.attributes("-topmost", True)
        root.configure(bg=CLE)
        try:
            root.attributes("-transparentcolor", CLE)
        except tk.TclError:
            pass  # hors Windows : fond visible, sans gravité
        self.canvas = tk.Canvas(root, width=self.W, height=self.H, bg=CLE, highlightthickness=0)
        self.canvas.pack()
        self.canvas.bind("<ButtonPress-1>", self._presse)
        self.canvas.bind("<B1-Motion>", self._glisse)
        self.canvas.bind("<ButtonRelease-1>", self._lache)
        self.canvas.bind("<Double-Button-1>", lambda e: self.demander_rangement())
        self.canvas.bind("<Button-3>", self._menu)
        self._appui = None
        self._traine = False

        self._creer_vinyle()
        self.dire("Miaou ! Je suis Moustache. Clic droit pour mon menu.", 5)
        self.root.after(self.TICK, self._boucle)
        self.root.after(1000, self._lent)

    # ---- fenêtres

    def _taille_fenetre(self) -> None:
        self.W = int(max(240, 170 * self.s))
        self.H = int(70 + 120 * self.s)

    def _placer(self) -> None:
        x = int(self.x - self.W / 2)
        y = int(self.y - self.H + 4)
        self.root.geometry(f"{self.W}x{self.H}+{x}+{y}")

    def _creer_vinyle(self) -> None:
        self.v = tk.Toplevel(self.root)
        self.v.overrideredirect(True)
        self.v.attributes("-topmost", True)
        self.v.configure(bg=CLE)
        try:
            self.v.attributes("-transparentcolor", CLE)
        except tk.TclError:
            pass
        self.VW, self.VH = 150, 122
        self.vc = tk.Canvas(self.v, width=self.VW, height=self.VH, bg=CLE, highlightthickness=0)
        self.vc.pack()
        pos = self.reglages.get("vinyle_pos")
        if pos:
            vx, vy = pos
        else:
            vx, vy = self.zr - self.VW - 24, self.zb - self.VH - 2
        self.v.geometry(f"{self.VW}x{self.VH}+{int(vx)}+{int(vy)}")
        self.vc.bind("<ButtonPress-1>", self._v_presse)
        self.vc.bind("<B1-Motion>", self._v_glisse)
        self.vc.bind("<ButtonRelease-1>", self._v_lache)
        self.vc.bind("<Button-3>", self._v_menu)
        self._v_appui = None
        if not self.reglages.get("vinyle", True):
            self.v.withdraw()

    # ---- paroles

    def dire(self, texte: str, secondes: float = 3.0) -> None:
        self.bulle = texte
        self.fin_bulle = time.time() + secondes

    # ---- comportement

    def _cible_au_hasard(self) -> float:
        return random.uniform(self.zl + 70, self.zr - 70)

    def _changer(self, etat: str, duree: float) -> None:
        self.etat = etat
        self.fin_etat = time.time() + duree
        self.t = 0.0

    def _choisir_activite(self) -> None:
        if self.file:
            return self._prochain_voyage()
        r = random.random()
        if self.musique.etat == "lecture" and self.reglages.get("vinyle", True) and r < 0.35:
            self.cible = self.v.winfo_x() - 40
            self.cible = min(max(self.cible, self.zl + 60), self.zr - 60)
            return self._changer("vers_vinyle", 30)
        if r < 0.40:
            self.cible = self._cible_au_hasard()
            self._changer("marche", 30)
        elif r < 0.62:
            self._changer("assis", random.uniform(4, 10))
        elif r < 0.80:
            self._changer("dort", random.uniform(15, 40))
        else:
            self._changer("chasse", random.uniform(6, 12))

    def _prochain_voyage(self) -> None:
        self.porte = True
        self.cible = self._cible_au_hasard()
        self._changer("range", 60)

    def _avancer(self, vitesse: float) -> bool:
        """Marche vers self.cible ; vrai une fois arrivé."""
        ecart = self.cible - self.x
        if abs(ecart) <= vitesse:
            self.x = self.cible
            return True
        self.sens = 1 if ecart > 0 else -1
        self.x += self.sens * vitesse
        return False

    def _boucle(self) -> None:
        try:
            self._etape()
            self._dessiner()
            self._dessiner_vinyle()
        finally:
            self.root.after(self.TICK, self._boucle)

    def _etape(self) -> None:
        dt = self.TICK / 1000
        self.t += dt
        maintenant = time.time()
        if self.cache_jusqua and maintenant >= self.cache_jusqua:
            self.cache_jusqua = 0.0
            self.root.deiconify()
            if self.reglages.get("vinyle", True):
                self.v.deiconify()
            self.dire("Coucou, revoilà Moustache !")
        if random.random() < 0.01:
            self.clin = maintenant + 0.15
        if self.musique.etat == "lecture" or self.etat == "range":
            self.angle = (self.angle + 9) % 360

        e = self.etat
        if e == "attrape":
            return
        if e == "chute":
            self.vy += 2.2 * self.s
            self.y += self.vy
            if self.y >= self.zb:
                self.y = float(self.zb)
                self.vy = 0
                self.dire(random.choice(["Hé ! Doucement !", "Retombé sur mes pattes.", "Pfff…"]))
                self._changer("assis", 4)
        elif e in ("marche", "vers_vinyle"):
            if self._avancer(2.2 * self.s):
                if e == "vers_vinyle":
                    self.sens = 1
                    self._changer("ecoute", random.uniform(12, 25))
                else:
                    self._choisir_activite()
        elif e == "chasse":
            px = self.root.winfo_pointerx()
            self.cible = min(max(px, self.zl + 60), self.zr - 60)
            if abs(self.cible - self.x) < 25:
                self.sens = 1 if px >= self.x else -1
                self.t = 0
            else:
                self._avancer(4.0 * self.s)
            if maintenant > self.fin_etat:
                self._changer("assis", 4)
        elif e == "range":
            if self._avancer(4.2 * self.s):
                self._deposer()
        elif e == "pose":
            if maintenant > self.fin_etat:
                self._prochain_voyage() if self.file else self._fin_rangement()
        elif maintenant > self.fin_etat:  # assis, dort, ecoute, content
            self._choisir_activite()

        if (self.etat in ("marche", "chasse", "assis") and not self.file
                and maintenant > self.fin_bulle + 20 and random.random() < 0.002):
            self.dire(random.choice(["Miaou.", "J'ai faim…", "Tu travailles bien !",
                                     "Ce Bureau mériterait un petit rangement…", "Prrrt ?"]))

    def _lent(self) -> None:
        """Toutes les secondes : rester au-dessus, musique, rangement automatique."""
        try:
            if not self.cache_jusqua:
                self.root.attributes("-topmost", True)
                if self.reglages.get("vinyle", True):
                    self.v.attributes("-topmost", True)
            if self.musique.surveiller():
                self.dire("♪ " + self.musique.titre()[:40], 4)
            if (self.reglages.get("rangement_auto") and time.time() > self.prochain_auto
                    and not self.file and self.etat not in ("attrape", "chute")):
                self.prochain_auto = time.time() + 3600
                self.lancer_rangement(fichiers_a_ranger(self.bureau), silencieux=True)
        finally:
            self.root.after(1000, self._lent)

    # ---- rangement

    def demander_rangement(self) -> None:
        if self.file:
            self.dire("Je range déjà, patience !")
            return
        fichiers = fichiers_a_ranger(self.bureau)
        if not fichiers:
            self.dire("Ton Bureau est déjà tout propre ✨", 4)
            return
        compte: dict[str, int] = {}
        for f in fichiers:
            compte[categorie(f)] = compte.get(categorie(f), 0) + 1
        detail = "\n".join(f"  • {n} → dossier « {c} »" for c, n in sorted(compte.items()))
        ok = messagebox.askyesno(
            NOM,
            f"Je vais ranger {len(fichiers)} fichier(s) du Bureau :\n\n{detail}\n\n"
            "Les dossiers sont créés sur le Bureau. Les raccourcis et les dossiers ne bougent pas.\n"
            "Tu pourras tout remettre en place avec « Annuler le dernier rangement ».\n\nOn y va ?",
            parent=self.root,
        )
        if ok:
            self.lancer_rangement(fichiers)

    def lancer_rangement(self, fichiers: list[Path], silencieux: bool = False) -> None:
        if not fichiers:
            return
        par_voyage = max(1, math.ceil(len(fichiers) / 15))
        self.file = [fichiers[i:i + par_voyage] for i in range(0, len(fichiers), par_voyage)]
        self.ranges = []
        if self.musique.etat != "lecture" and self.musique.morceaux and not silencieux:
            self.musique.basculer()
        self.dire("C'est parti, je range !", 2)
        self._prochain_voyage()

    def _deposer(self) -> None:
        lot = self.file.pop(0)
        faits = [r for r in (ranger_un(f, self.bureau) for f in lot) if r]
        self.ranges.extend(faits)
        self.porte = False
        if faits:
            nom = Path(faits[0][0]).name
            nom = nom if len(nom) <= 22 else nom[:19] + "…"
            plus = f" (+{len(faits) - 1})" if len(faits) > 1 else ""
            self.dire(f"{nom}{plus} → {Path(faits[0][1]).parent.name}", 1.6)
        self._changer("pose", 0.9)

    def _fin_rangement(self) -> None:
        ajouter_historique(self.ranges)
        n = len(self.ranges)
        self.ranges = []
        self.dire(f"Bureau rangé ! {n} fichier(s) ✨" if n else "Rien n'a pu bouger (fichiers ouverts ?)", 5)
        self.coeur = time.time() + 3
        self._changer("content", 5)

    def annuler(self) -> None:
        if self.file:
            self.dire("Attends que j'aie fini !")
            return
        n = annuler_dernier()
        self.dire(f"J'ai tout remis comme avant ({n} fichier(s))." if n else "Rien à annuler.", 4)

    # ---- souris sur le chat

    def _presse(self, e) -> None:
        self._appui = (e.x_root, e.y_root, self.x, self.y)
        self._traine = False

    def _glisse(self, e) -> None:
        if not self._appui:
            return
        x0, y0, cx, cy = self._appui
        if not self._traine and abs(e.x_root - x0) + abs(e.y_root - y0) > 6:
            self._traine = True
            self.etat = "attrape"
            self.dire(random.choice(["Miaaaou !", "Pose-moi !", "Je vole !"]), 2)
        if self._traine:
            # on tient le chat par la peau du cou (en haut de la tête)
            self.x = e.x_root
            self.y = e.y_root + 112 * self.s

    def _lache(self, e) -> None:
        if self._traine:
            self.y = min(self.y, float(self.zb))
            self.x = min(max(self.x, self.zl + 40), self.zr - 40)
            self._changer("chute", 10)
            self.vy = 0
        else:
            if self.etat == "dort":
                self.dire("Mmh… quoi ? Je dormais…", 3)
            else:
                self.dire(random.choice(["Rrrrr… ♥", "Prrrrt ♥", "Encore !", "Miaou ♥"]), 2.5)
            self.coeur = time.time() + 2.5
            if self.etat != "range":
                self._changer("content", 3)
        self._appui = None
        self._traine = False

    def _menu(self, e) -> None:
        m = tk.Menu(self.root, tearoff=0)
        m.add_command(label="🧹  Ranger le Bureau maintenant", command=self.demander_rangement)
        m.add_command(label="↩  Annuler le dernier rangement", command=self.annuler)
        auto = tk.BooleanVar(value=bool(self.reglages.get("rangement_auto")))
        m.add_checkbutton(label="Ranger tout seul toutes les heures", variable=auto,
                          command=lambda: self._regle_auto(auto.get()))
        m.add_separator()
        m.add_command(label="🐟  Viens jouer (suis la souris)", command=lambda: self._changer("chasse", 15))
        m.add_command(label="💤  Fais dodo", command=lambda: self._changer("dort", 120))
        vin = tk.BooleanVar(value=bool(self.reglages.get("vinyle", True)))
        m.add_checkbutton(label="💿  Platine vinyle", variable=vin, command=lambda: self._regle_vinyle(vin.get()))
        taille = tk.Menu(m, tearoff=0)
        self._var_taille = tk.DoubleVar(value=self.s)
        for nom, val in (("Petit", 0.75), ("Moyen", 1.0), ("Grand", 1.4)):
            taille.add_radiobutton(label=nom, command=lambda v=val: self._regle_taille(v),
                                   value=val, variable=self._var_taille)
        m.add_cascade(label="Taille", menu=taille)
        if WINDOWS:
            dem = tk.BooleanVar(value=demarrage_auto())
            m.add_checkbutton(label="Lancer avec Windows", variable=dem,
                              command=lambda: demarrage_auto(dem.get()))
        m.add_separator()
        m.add_command(label="Cacher 10 minutes", command=self._cacher)
        m.add_command(label="Quitter", command=self.quitter)
        m.tk_popup(e.x_root, e.y_root)

    def _regle_auto(self, val: bool) -> None:
        self.reglages["rangement_auto"] = val
        ecrire_reglages(self.reglages)
        self.prochain_auto = time.time() + 3600
        self.dire("Je rangerai le Bureau toutes les heures." if val else "D'accord, je ne range plus tout seul.", 4)

    def _regle_vinyle(self, val: bool) -> None:
        self.reglages["vinyle"] = val
        ecrire_reglages(self.reglages)
        if val:
            self.v.deiconify()
        else:
            self.musique.fermer()
            self.v.withdraw()

    def _regle_taille(self, val: float) -> None:
        self.s = val
        self.reglages["taille"] = val
        ecrire_reglages(self.reglages)
        self._taille_fenetre()
        self.canvas.config(width=self.W, height=self.H)

    def _cacher(self) -> None:
        self.cache_jusqua = time.time() + 600
        self.root.withdraw()
        self.v.withdraw()

    def quitter(self) -> None:
        self.musique.fermer()
        if self.file:  # on note ce qui a déjà été rangé, pour pouvoir annuler
            ajouter_historique(self.ranges)
        self.root.destroy()

    # ---- souris sur le vinyle

    def _v_presse(self, e) -> None:
        self._v_appui = (e.x_root, e.y_root, self.v.winfo_x(), self.v.winfo_y(), False)

    def _v_glisse(self, e) -> None:
        if not self._v_appui:
            return
        x0, y0, vx, vy, _ = self._v_appui
        if abs(e.x_root - x0) + abs(e.y_root - y0) > 6:
            self._v_appui = (x0, y0, vx, vy, True)
            self.v.geometry(f"+{vx + e.x_root - x0}+{vy + e.y_root - y0}")

    def _v_lache(self, e) -> None:
        if self._v_appui and self._v_appui[4]:
            self.reglages["vinyle_pos"] = [self.v.winfo_x(), self.v.winfo_y()]
            ecrire_reglages(self.reglages)
        elif self._v_appui:
            self._v_clic()
        self._v_appui = None

    def _v_clic(self) -> None:
        if not self.musique.morceaux:
            self._choisir_musique()
            return
        self.musique.basculer()
        if self.musique.etat == "lecture":
            self.dire("♪ " + self.musique.titre()[:40], 4)

    def _choisir_musique(self) -> None:
        d = filedialog.askdirectory(parent=self.root, title="Où est ta musique ? (mp3, wav, m4a…)")
        if not d:
            return
        n = self.musique.charger(d)
        self.reglages["dossier_musique"] = d
        ecrire_reglages(self.reglages)
        if n:
            self.musique.jouer()
            self.dire(f"{n} morceaux trouvés ! ♪ " + self.musique.titre()[:30], 4)
        else:
            self.dire("Aucune musique dans ce dossier…", 4)

    def _v_menu(self, e) -> None:
        m = tk.Menu(self.root, tearoff=0)
        m.add_command(label="⏯  Lecture / pause", command=self._v_clic)
        m.add_command(label="⏭  Morceau suivant", command=self.musique.suivant)
        m.add_command(label="📂  Choisir le dossier de musique…", command=self._choisir_musique)
        m.add_separator()
        m.add_command(label="Cacher la platine", command=lambda: self._regle_vinyle(False))
        m.tk_popup(e.x_root, e.y_root)

    # ---- dessin

    def _dessiner(self) -> None:
        c = self.canvas
        c.delete("all")
        self._placer()
        sol = self.H - 4
        pc = Pinceau(c, self.W / 2, sol, self.s, self.sens)
        e = self.etat
        clin = time.time() < self.clin
        if e == "attrape":
            chat_attrape(pc, self.t)
        elif e == "chute":
            chat_saute(pc, self.t)
        elif e in ("marche", "vers_vinyle", "range") or (e == "chasse" and self.t > 0):
            chat_marche(pc, self.t * (1.6 if e in ("range", "chasse") else 1.1),
                        porte=self.porte and e == "range", clin=clin)
        elif e == "dort":
            chat_dort(pc, self.t)
            for k in range(3):
                ph = (self.t * 0.6 + k / 3) % 1
                x, y = pc.p(30 + ph * 25, 40 + ph * 40)
                c.create_text(x, y, text="z", fill="#5b7bd5",
                              font=("Segoe UI", int((9 + ph * 8) * self.s), "bold"))
        elif e == "ecoute":
            chat_assis(pc, self.t, yeux="fermes" if int(self.t) % 6 < 4 else "contents")
            for k in range(2):
                ph = (self.t * 0.5 + k / 2) % 1
                x, y = pc.p(20 + math.sin(ph * 6) * 8, 80 + ph * 30)
                c.create_text(x, y, text="♪" if k else "♫", fill="#8a5cc7",
                              font=("Segoe UI", int(14 * self.s), "bold"))
        else:  # assis, pose, content, chasse à l'arrêt
            chat_assis(pc, self.t, yeux="contents" if e == "content" else "ouverts",
                       bouche=(e == "pose"), clin=clin)
            if e == "pose" and self.porte is False and self.t < 0.4:
                feuille(pc, 22, 2)
        if time.time() < self.coeur:
            ph = (self.coeur - time.time()) % 1
            x, y = pc.p(10, 85 + (1 - ph) * 20)
            c.create_text(x, y, text="♥", fill="#e0457b", font=("Segoe UI", int(16 * self.s), "bold"))
        if self.bulle and time.time() < self.fin_bulle:
            self._dessiner_bulle(self.bulle)

    def _dessiner_bulle(self, texte: str) -> None:
        c = self.canvas
        t = c.create_text(self.W / 2, 8, text=texte, width=self.W - 24, anchor="n",
                          font=("Segoe UI", 10), fill="#222")
        x1, y1, x2, y2 = c.bbox(t)
        x1, y1, x2, y2 = x1 - 8, y1 - 5, x2 + 8, y2 + 5
        r = 9
        pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2, x2 - r, y2,
               self.W / 2 + 8, y2, self.W / 2, y2 + 9, self.W / 2 - 4, y2,
               x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
        b = c.create_polygon(pts, smooth=True, fill="#fffdf6", outline="#555", width=1.2)
        c.tag_lower(b, t)

    def _dessiner_vinyle(self) -> None:
        if self.cache_jusqua or not self.reglages.get("vinyle", True):
            return
        c = self.vc
        c.delete("all")
        W, H = self.VW, self.VH
        # socle
        c.create_rectangle(4, 6, W - 4, H - 4, fill="#e9e4dc", outline="#9d968b", width=2)
        c.create_rectangle(4, H - 14, W - 4, H - 4, fill="#cfc8bc", outline="#9d968b", width=2)
        cx, cy, r = 62, 56, 47
        c.create_oval(cx - r - 3, cy - r - 3, cx + r + 3, cy + r + 3, fill="#b9b2a7", outline="")
        c.create_oval(cx - r, cy - r, cx + r, cy + r, fill="#141414", outline="#000")
        for k in range(8, r - 2, 5):
            c.create_oval(cx - k, cy - k, cx + k, cy + k, outline="#2a2a2a")
        # reflets qui tournent
        for dep in (self.angle, self.angle + 180):
            c.create_arc(cx - r + 5, cy - r + 5, cx + r - 5, cy + r - 5, start=dep, extent=28,
                         style=tk.ARC, outline="#5d5d5d", width=3)
        c.create_oval(cx - 16, cy - 16, cx + 16, cy + 16, fill="#e36a4c", outline="#b94a30")
        a = math.radians(self.angle)
        c.create_text(cx + 8 * math.cos(a), cy - 8 * math.sin(a), text="♪", fill="#fff3d6",
                      font=("Segoe UI", 9, "bold"))
        c.create_oval(cx - 3, cy - 3, cx + 3, cy + 3, fill="#ddd", outline="#888")
        # bras de lecture
        lit = self.musique.etat == "lecture" or self.etat == "range"
        px, py = W - 18, 18
        bx, by = (cx + 30, cy + 20) if lit else (W - 22, H - 26)
        c.create_oval(px - 9, py - 9, px + 9, py + 9, fill="#a7a7a7", outline="#666")
        c.create_line(px, py, bx, by, fill="#d9d9d9", width=4, capstyle=tk.ROUND)
        c.create_line(px, py, bx, by, fill="#8c8c8c", width=1)
        c.create_rectangle(bx - 4, by - 4, bx + 4, by + 4, fill="#444", outline="")
        # voyant
        c.create_oval(10, H - 12, 16, H - 6, fill="#5fd068" if self.musique.etat == "lecture" else "#777",
                      outline="")


# ---------------------------------------------------------------- test automatique


def autotest() -> None:
    """Vérifie, sans rien toucher à ton Bureau : dessins, classement, rangement, annulation."""
    import tempfile

    root = tk.Tk()
    app = Moustache(root, test=True)
    for e in ("marche", "assis", "dort", "ecoute", "attrape", "chute", "range", "pose", "content", "chasse"):
        app.etat = e
        for sens in (1, -1):
            app.sens = sens
            app._dessiner()
            app._dessiner_vinyle()
    root.update()

    with tempfile.TemporaryDirectory() as d:
        b = Path(d)
        noms = ["photo.JPG", "cours.pdf", "son.mp3", "film.mp4", "a.zip", "setup.exe",
                "script.py", "bizarre.xyz", "raccourci.lnk", "~$brouillon.docx", "photo (copie).png"]
        for n in noms:
            (b / n).write_text("x")
            os.utime(b / n, (time.time() - 3600, time.time() - 3600))
        (b / "Images").mkdir()
        (b / "Images" / "photo.JPG").write_text("déjà là")
        a_ranger = fichiers_a_ranger(b)
        assert {f.name for f in a_ranger} == set(noms) - {"raccourci.lnk", "~$brouillon.docx"}, a_ranger
        global historique_chemin
        ancien = historique_chemin
        historique_chemin = lambda: b / "hist.json"  # noqa: E731
        try:
            faits = [ranger_un(f, b) for f in a_ranger]
            assert all(faits), faits
            ajouter_historique([f for f in faits if f])
            assert (b / "Images" / "photo (2).JPG").exists()
            assert (b / "Documents" / "cours.pdf").exists()
            assert (b / "Vidéos" / "film.mp4").exists()
            assert (b / "Autres" / "bizarre.xyz").exists()
            assert (b / "raccourci.lnk").exists()
            assert annuler_dernier() == len(a_ranger)
            assert all((b / n).exists() for n in noms)
            assert not (b / "Documents").exists() and (b / "Images").exists()
        finally:
            historique_chemin = ancien
    root.destroy()
    if sys.stdout:  # absent dans Moustache.exe (pas de console)
        print("Moustache : tout fonctionne (OK)")


def main() -> None:
    if "--test" in sys.argv:
        autotest()
        return
    rendre_net()
    if deja_lance():
        return
    root = tk.Tk()
    root.title(NOM)
    Moustache(root)
    root.mainloop()


if __name__ == "__main__":
    main()

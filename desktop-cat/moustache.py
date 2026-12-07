"""Moustache : un chat qui vit sur le Bureau de Windows.

Il se promène au-dessus de la barre des tâches, dort, joue avec la souris,
se laisse attraper, et range les fichiers du Bureau dans des dossiers
(Images, Documents, Musique...) pendant qu'un petit vinyle tourne.

Les chats sont de vrais chats filmés sur fond vert (vidéos libres Pixabay), détourés
par outils/preparer_chats.py. Il faut Python, tkinter et Pillow.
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

from PIL import Image, ImageDraw, ImageFont

WINDOWS = sys.platform == "win32"
NOM = "Moustache"
CLE = "#010203"  # couleur rendue transparente (invisible et « traversable » par la souris)


# ---------------------------------------------------------------- réglages


def dossier_appli() -> Path:
    base = os.environ.get("APPDATA") if WINDOWS else None
    d = Path(base) / NOM if base else Path.home() / ".moustache"
    d.mkdir(parents=True, exist_ok=True)
    return d


REGLAGES_DEFAUT = {
    "chat": "bengal",
    "taille": 0.75,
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


# ---------------------------------------------------------------- les chats (vraies vidéos)


def dossier_ressources() -> Path:
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))


def chats_disponibles() -> dict[str, dict]:
    res = {}
    base = dossier_ressources() / "chats"
    for d in sorted(base.iterdir()) if base.is_dir() else []:
        try:
            res[d.name] = json.loads((d / "chat.json").read_text("utf-8"))
        except (OSError, ValueError):
            pass
    return res


# vitesse de marche naturelle (pixels par seconde, à la taille d'origine des images)
VITESSE = {"bengal": 120.0, "chaton": 70.0}


class Chat:
    """Les animations d'un chat, découpées en images, mises à la bonne taille et retournées si besoin."""

    def __init__(self, ident: str, echelle: float) -> None:
        self.ident = ident
        d = dossier_ressources() / "chats" / ident
        self.meta = json.loads((d / "chat.json").read_text("utf-8"))
        self.nom = self.meta["nom"]
        self.anims: dict[str, list[Image.Image]] = {}
        self.fps: dict[str, float] = {}
        for nom, m in self.meta["animations"].items():
            planche = Image.open(d / f"{nom}.png").convert("RGBA")
            w, h = m["largeur"], m["hauteur"]
            nw, nh = max(1, round(w * echelle)), max(1, round(h * echelle))
            self.anims[nom] = [planche.crop((k * w, 0, k * w + w, h)).resize((nw, nh), Image.LANCZOS)
                               for k in range(m["images"])]
            self.fps[nom] = float(m["fps"])
        self._miroirs: dict[tuple[str, int], Image.Image] = {}
        self.marche = "marche" in self.anims
        self.vitesse = VITESSE.get(ident, 90.0) * echelle
        self.repos = next(a for a in ("assis", "debout", "marche") if a in self.anims)
        self.couche = "couche" if "couche" in self.anims else self.repos
        self.largeur = max(im.width for ims in self.anims.values() for im in ims)
        self.hauteur = max(im.height for ims in self.anims.values() for im in ims)

    def image(self, anim: str, k: int, sens: int) -> Image.Image:
        if anim not in self.anims:
            anim = self.repos
        ims = self.anims[anim]
        k %= len(ims)
        if sens > 0:
            return ims[k]
        cle = (anim, k)
        if cle not in self._miroirs:
            self._miroirs[cle] = ims[k].transpose(Image.FLIP_LEFT_RIGHT)
        return self._miroirs[cle]

    def nb(self, anim: str) -> int:
        return len(self.anims.get(anim, self.anims[self.repos]))


# ---------------------------------------------------------------- polices et petits dessins


def police(taille: int, symboles: bool = False) -> ImageFont.ImageFont:
    noms = (["seguisym.ttf", "seguiemj.ttf"] if symboles else ["segoeui.ttf"]) + \
        ["DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "arial.ttf"]
    for n in noms:
        try:
            return ImageFont.truetype(n, taille)
        except OSError:
            continue
    return ImageFont.load_default()


def couper_lignes(dessin: ImageDraw.ImageDraw, texte: str, f, largeur: int) -> list[str]:
    lignes, cur = [], ""
    for mot in texte.split():
        essai = f"{cur} {mot}".strip()
        if dessin.textlength(essai, font=f) <= largeur or not cur:
            cur = essai
        else:
            lignes.append(cur)
            cur = mot
    if cur:
        lignes.append(cur)
    return lignes


def dessiner_feuille(img: Image.Image, x: int, y: int, s: float) -> None:
    d = ImageDraw.Draw(img)
    w, h = int(16 * s) + 6, int(20 * s) + 7
    d.polygon([(x, y + 2), (x + w, y), (x + w + 2, y + h), (x + 2, y + h + 2)], fill=(255, 255, 255, 255),
              outline=(120, 120, 120, 255))
    for k in range(3):
        yy = y + 5 + k * (h - 6) // 3
        d.line([(x + 4, yy + 1), (x + w - 3, yy)], fill=(120, 150, 205, 255), width=1)


# ---------------------------------------------------------------- affichage avec vraie transparence


class AffichageCouche:
    """Fenêtre Windows « en couche » : chaque pixel a sa propre transparence (bords doux du pelage).

    Les clics passent à travers les zones transparentes et arrivent à Tk sur le chat.
    """

    def __init__(self, root: tk.Tk) -> None:
        import ctypes
        from ctypes import wintypes as W

        self.ct = ctypes
        self.W = W
        u, g = ctypes.windll.user32, ctypes.windll.gdi32
        self.u, self.g = u, g
        u.GetAncestor.restype = W.HWND
        u.GetAncestor.argtypes = [W.HWND, W.UINT]
        u.GetWindowLongW.restype = ctypes.c_long
        u.GetWindowLongW.argtypes = [W.HWND, ctypes.c_int]
        u.SetWindowLongW.restype = ctypes.c_long
        u.SetWindowLongW.argtypes = [W.HWND, ctypes.c_int, ctypes.c_long]
        u.GetDC.restype = W.HDC
        u.GetDC.argtypes = [W.HWND]
        u.ReleaseDC.argtypes = [W.HWND, W.HDC]
        g.CreateCompatibleDC.restype = W.HDC
        g.CreateCompatibleDC.argtypes = [W.HDC]
        g.CreateDIBSection.restype = W.HBITMAP
        g.CreateDIBSection.argtypes = [W.HDC, ctypes.c_void_p, W.UINT, ctypes.POINTER(ctypes.c_void_p),
                                       W.HANDLE, W.DWORD]
        g.SelectObject.restype = W.HGDIOBJ
        g.SelectObject.argtypes = [W.HDC, W.HGDIOBJ]
        g.DeleteObject.argtypes = [W.HGDIOBJ]
        g.DeleteDC.argtypes = [W.HDC]
        u.UpdateLayeredWindow.restype = W.BOOL
        u.UpdateLayeredWindow.argtypes = [W.HWND, W.HDC, ctypes.POINTER(W.POINT), ctypes.POINTER(W.SIZE),
                                          W.HDC, ctypes.POINTER(W.POINT), W.COLORREF, ctypes.c_void_p, W.DWORD]

        class BIH(ctypes.Structure):
            _fields_ = [("biSize", W.DWORD), ("biWidth", W.LONG), ("biHeight", W.LONG),
                        ("biPlanes", W.WORD), ("biBitCount", W.WORD), ("biCompression", W.DWORD),
                        ("biSizeImage", W.DWORD), ("biXPelsPerMeter", W.LONG), ("biYPelsPerMeter", W.LONG),
                        ("biClrUsed", W.DWORD), ("biClrImportant", W.DWORD)]

        class BLEND(ctypes.Structure):
            _fields_ = [("op", ctypes.c_ubyte), ("flags", ctypes.c_ubyte), ("alpha", ctypes.c_ubyte),
                        ("fmt", ctypes.c_ubyte)]

        self.BIH, self.blend = BIH, BLEND(0, 0, 255, 1)  # AC_SRC_OVER, opacité 255, AC_SRC_ALPHA
        root.update_idletasks()
        root.update()
        self.hwnd = u.GetAncestor(W.HWND(root.winfo_id()), 2)  # GA_ROOT
        st = u.GetWindowLongW(self.hwnd, -20)  # GWL_EXSTYLE
        u.SetWindowLongW(self.hwnd, -20, st | 0x80000 | 0x80)  # WS_EX_LAYERED | WS_EX_TOOLWINDOW
        self.montrer(Image.new("RGBA", (8, 8)), 0, 0)  # vérifie tout de suite que ça marche

    def montrer(self, img: Image.Image, x: int, y: int) -> None:
        ct, W, u, g = self.ct, self.W, self.u, self.g
        w, h = img.size
        r, gg, b, a = img.split()
        from PIL import ImageChops

        donnees = Image.merge("RGBA", (ImageChops.multiply(b, a), ImageChops.multiply(gg, a),
                                       ImageChops.multiply(r, a), a)).tobytes()  # BGRA prémultiplié
        ecran = u.GetDC(None)
        mem = g.CreateCompatibleDC(ecran)
        bih = self.BIH(ct.sizeof(self.BIH), w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
        bits = ct.c_void_p()
        bmp = g.CreateDIBSection(mem, ct.byref(bih), 0, ct.byref(bits), None, 0)
        try:
            if not bmp or not bits:
                raise OSError("CreateDIBSection")
            ct.memmove(bits, donnees, len(donnees))
            ancien = g.SelectObject(mem, bmp)
            ok = u.UpdateLayeredWindow(self.hwnd, ecran, ct.byref(W.POINT(x, y)), ct.byref(W.SIZE(w, h)),
                                       mem, ct.byref(W.POINT(0, 0)), 0, ct.byref(self.blend), 2)  # ULW_ALPHA
            g.SelectObject(mem, ancien)
            if not ok:
                raise OSError("UpdateLayeredWindow")
        finally:
            if bmp:
                g.DeleteObject(bmp)
            g.DeleteDC(mem)
            u.ReleaseDC(None, ecran)


class AffichageTk:
    """Repli : image dans un canevas (bords nets sous Windows avec la couleur transparente)."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.cle = (1, 2, 3)
        self.transparent = False
        try:
            root.attributes("-transparentcolor", CLE)
            self.transparent = True
        except tk.TclError:
            pass
        self.canvas = tk.Canvas(root, bg=CLE if self.transparent else "#2d4a73", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.photo = None

    def montrer(self, img: Image.Image, x: int, y: int) -> None:
        from PIL import ImageTk

        if self.transparent:
            fond = Image.new("RGB", img.size, self.cle)
            fond.paste(img, (0, 0), img.getchannel("A").point(lambda a: 255 if a > 110 else 0))
            img = fond
        self.photo = ImageTk.PhotoImage(img)
        self.canvas.config(width=img.width, height=img.height)
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, image=self.photo, anchor="nw")


# ---------------------------------------------------------------- l'appli


TAILLES = (("Petit", 0.55), ("Moyen", 0.75), ("Grand", 1.0))


class Moustache:
    TICK = 50  # ms

    def __init__(self, root: tk.Tk, test: bool = False) -> None:
        self.root = root
        self.test = test
        self.reglages = lire_reglages()
        self.s = float(self.reglages.get("taille", 0.75))
        self.zl, self.zh, self.zr, self.zb = zone_de_travail(root)
        self.musique = Musique()
        self.musique.charger(self.reglages.get("dossier_musique", ""))
        self.choix = chats_disponibles()
        if not self.choix:
            raise SystemExit("Aucun chat trouvé (dossier « chats » manquant).")
        ident = self.reglages.get("chat")
        self.chat = Chat(ident if ident in self.choix else next(iter(self.choix)), self.s)
        self.f_bulle = police(14)
        self.f_symb = police(int(20 * max(self.s, 0.7)), symboles=True)

        self.x = random.uniform(self.zl + 150, max(self.zl + 151, self.zr - 300))
        self.y = float(self.zb)  # position des pattes
        self.sens = random.choice((-1, 1))
        self.etat = "repos"
        self.fin_etat = time.time() + 3
        self.cible = self.x
        self.t = 0.0
        self.pas = 0.0  # avancement de l'animation
        self.vy = 0.0
        self.bulle = ""
        self.fin_bulle = 0.0
        self.coeur = 0.0
        self.porte = False
        self.file: list[list[Path]] = []
        self.ranges: list[tuple[str, str]] = []
        self.bureau = dossier_bureau()
        self.prochain_auto = time.time() + 3600
        self.angle = 0.0
        self.cache_jusqua = 0.0
        self.caresses = 0

        root.overrideredirect(True)
        root.attributes("-topmost", True)
        self._dimensions()
        root.geometry(f"{self.W}x{self.H}+{int(self.x - self.W / 2)}+{int(self.y - self.H)}")
        self.affichage = None
        if WINDOWS:
            try:
                self.affichage = AffichageCouche(root)
            except Exception:
                self.affichage = None
        if self.affichage is None:
            self.affichage = AffichageTk(root)
        root.bind("<ButtonPress-1>", self._presse)
        root.bind("<B1-Motion>", self._glisse)
        root.bind("<ButtonRelease-1>", self._lache)
        root.bind("<Double-Button-1>", lambda e: self.demander_rangement())
        root.bind("<Button-3>", self._menu)
        self._appui = None
        self._traine = False

        self._creer_vinyle()
        self.dire(f"Miaou ! Clic droit sur moi pour mon menu.", 5)
        self.root.after(self.TICK, self._boucle)
        self.root.after(1000, self._lent)

    # ---- fenêtres

    def _dimensions(self) -> None:
        self.W = int(max(250, self.chat.largeur + 70))
        self.H = int(self.chat.hauteur * 1.35 + 80)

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
        vx, vy = pos if pos else (self.zr - self.VW - 24, self.zb - self.VH - 2)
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
        return random.uniform(self.zl + 90, self.zr - 90)

    def _changer(self, etat: str, duree: float) -> None:
        self.etat = etat
        self.fin_etat = time.time() + duree
        self.t = 0.0

    def _choisir_activite(self) -> None:
        if self.file:
            return self._prochain_voyage()
        r = random.random()
        if not self.chat.marche:  # chat casanier : il reste où on le pose
            if r < 0.55:
                self._changer("repos", random.uniform(8, 20))
            elif r < 0.85:
                self._changer("dort", random.uniform(15, 40))
            elif "roulade" in self.chat.anims:
                self._changer("roulade", 60)
            else:
                self._changer("repos", 10)
            return
        if self.musique.etat == "lecture" and self.reglages.get("vinyle", True) and r < 0.35:
            self.cible = min(max(self.v.winfo_x() - 60, self.zl + 80), self.zr - 80)
            return self._changer("vers_vinyle", 40)
        if r < 0.45:
            self.cible = self._cible_au_hasard()
            self._changer("marche", 40)
        elif r < 0.65:
            self._changer("repos", random.uniform(4, 10))
        elif r < 0.80 and "couche" in self.chat.anims:
            self._changer("dort", random.uniform(15, 40))
        elif r < 0.80:
            self._changer("repos", random.uniform(4, 10))
        elif r < 0.88 and "roulade" in self.chat.anims:
            self._changer("roulade", 60)
        else:
            self._changer("chasse", random.uniform(6, 12))

    def _prochain_voyage(self) -> None:
        self.porte = True
        if self.chat.marche:
            self.cible = self._cible_au_hasard()
            self._changer("range", 60)
        else:
            self._changer("pose", 0.6)  # chat casanier : il « supervise » sur place
            self.root.after(500, lambda: self.file and self._deposer())

    def _avancer(self, vitesse: float) -> bool:
        """Marche vers self.cible (vitesse en pixels par seconde) ; vrai une fois arrivé."""
        pas = vitesse * self.TICK / 1000
        ecart = self.cible - self.x
        if abs(ecart) <= pas:
            self.x = self.cible
            return True
        self.sens = 1 if ecart > 0 else -1
        self.x += self.sens * pas
        # l'animation suit la vitesse : les pattes ne glissent pas
        self.pas += self.chat.fps["marche"] * self.TICK / 1000 * (vitesse / self.chat.vitesse)
        return False

    def _boucle(self) -> None:
        try:
            self._etape()
            self._afficher()
            self._dessiner_vinyle()
        except Exception:
            if self.test:
                raise
        finally:
            if not self.test:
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
            self.dire("Coucou, me revoilà !")
        if self.musique.etat == "lecture" or self.file:
            self.angle = (self.angle + 9) % 360

        e = self.etat
        v = self.chat.vitesse
        if e == "attrape":
            return
        if e == "chute":
            self.vy += 2.2 * self.s
            self.y += self.vy
            if self.y >= self.zb:
                self.y = float(self.zb)
                self.vy = 0
                self.dire(random.choice(["Hé ! Doucement !", "Retombé sur mes pattes.", "Pfff…"]))
                self._changer("repos", 4)
        elif e in ("marche", "vers_vinyle"):
            if self._avancer(v):
                if e == "vers_vinyle":
                    self.sens = 1
                    self._changer("ecoute", random.uniform(12, 25))
                else:
                    self._choisir_activite()
        elif e == "chasse":
            px = self.root.winfo_pointerx()
            self.cible = min(max(px, self.zl + 80), self.zr - 80)
            if abs(self.cible - self.x) < 30 * self.s + 10:
                self.sens = 1 if px >= self.x else -1
            else:
                self._avancer(v * 1.6)
            if maintenant > self.fin_etat:
                self._changer("repos", 4)
        elif e == "range":
            if self._avancer(v * 1.5):
                self._deposer()
        elif e == "roulade":
            if self.t * self.chat.fps.get("roulade", 10) >= self.chat.nb("roulade"):
                self._changer("dort", random.uniform(10, 20))
        elif e == "pose":
            if maintenant > self.fin_etat and not (self.file and not self.chat.marche):
                self._prochain_voyage() if self.file else self._fin_rangement()
        elif maintenant > self.fin_etat:  # repos, dort, ecoute, content
            self._choisir_activite()

        if (e in ("marche", "repos") and not self.file and maintenant > self.fin_bulle + 25
                and random.random() < 0.002):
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
            self.dire("Ton Bureau est déjà tout propre !", 4)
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
        if not self.file:
            return
        lot = self.file.pop(0)
        faits = [r for r in (ranger_un(f, self.bureau) for f in lot) if r]
        self.ranges.extend(faits)
        self.porte = False
        if faits:
            nom = Path(faits[0][0]).name
            nom = nom if len(nom) <= 22 else nom[:19] + "…"
            plus = f" (+{len(faits) - 1})" if len(faits) > 1 else ""
            self.dire(f"{nom}{plus} → {Path(faits[0][1]).parent.name}", 1.6)
        if self.chat.marche:
            self._changer("pose", 0.9)
        elif self.file:
            self.root.after(1300, self._deposer)
        else:
            self.root.after(1300, self._fin_rangement)

    def _fin_rangement(self) -> None:
        ajouter_historique(self.ranges)
        n = len(self.ranges)
        self.ranges = []
        self.dire(f"Bureau rangé ! {n} fichier(s) ♥" if n else "Rien n'a pu bouger (fichiers ouverts ?)", 5)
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
            self.x = e.x_root
            self.y = e.y_root + self.chat.hauteur * 0.85

    def _lache(self, e) -> None:
        if self._traine:
            self.y = min(self.y, float(self.zb))
            self.x = min(max(self.x, self.zl + 60), self.zr - 60)
            self._changer("chute", 10)
            self.vy = 0
        else:
            self.caresses += 1
            if self.etat == "dort":
                self.dire("Mmh… quoi ? Je dormais…", 3)
            else:
                self.dire(random.choice(["Rrrrr… ♥", "Prrrrt ♥", "Encore !", "Miaou ♥"]), 2.5)
            self.coeur = time.time() + 2.5
            if self.etat not in ("range", "pose"):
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
        chats = tk.Menu(m, tearoff=0)
        self._var_chat = tk.StringVar(value=self.chat.ident)
        for ident, meta in self.choix.items():
            bouge = "" if "marche" in meta["animations"] else " (reste assis)"
            chats.add_radiobutton(label=f"{meta['nom']}{bouge}", value=ident, variable=self._var_chat,
                                  command=lambda i=ident: self.changer_chat(i))
        m.add_cascade(label="🐈  Choisir le chat", menu=chats)
        if self.chat.marche:
            m.add_command(label="🐟  Viens jouer (suis la souris)", command=lambda: self._changer("chasse", 15))
        if self.chat.couche != "marche":
            m.add_command(label="💤  Fais dodo", command=lambda: self._changer("dort", 120))
        vin = tk.BooleanVar(value=bool(self.reglages.get("vinyle", True)))
        m.add_checkbutton(label="💿  Platine vinyle", variable=vin, command=lambda: self._regle_vinyle(vin.get()))
        taille = tk.Menu(m, tearoff=0)
        self._var_taille = tk.DoubleVar(value=self.s)
        for nom, val in TAILLES:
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

    def changer_chat(self, ident: str) -> None:
        self.chat = Chat(ident, self.s)
        self.reglages["chat"] = ident
        ecrire_reglages(self.reglages)
        self._dimensions()
        self._changer("repos", 3)
        self.pas = 0
        self.dire(f"Miaou ! Je suis {self.chat.meta['description'].lower()}.", 4)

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
        self.chat = Chat(self.chat.ident, self.s)
        self.f_symb = police(int(20 * max(self.s, 0.7)), symboles=True)
        self._dimensions()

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

    # ---- image du chat

    def _image_du_chat(self) -> tuple[Image.Image, float]:
        """L'image à montrer maintenant, et l'angle (pour le chat qu'on tient en l'air)."""
        c, e = self.chat, self.etat
        if c.marche and e in ("marche", "vers_vinyle", "range", "chasse"):
            return c.image("marche", int(self.pas), self.sens), 0.0
        if e in ("attrape", "chute"):
            angle = math.sin(self.t * 6) * 10 if e == "attrape" else 0.0
            return c.image(c.repos, 0, self.sens), angle
        if e == "roulade" and "roulade" in c.anims:
            k = min(int(self.t * c.fps["roulade"]), c.nb("roulade") - 1)
            return c.image("roulade", k, self.sens), 0.0
        if e == "dort":
            return c.image(c.couche, int(self.t * c.fps.get(c.couche, 8) * 0.5), self.sens), 0.0
        # repos, ecoute, content, pose, chasse à l'arrêt
        anim = c.repos
        if anim == "marche":  # le Bengal : debout immobile quand il ne marche pas
            return c.image("marche", 0, self.sens), 0.0
        return c.image(anim, int(self.t * c.fps.get(anim, 8)), self.sens), 0.0

    def composer(self) -> Image.Image:
        """Toute la fenêtre du chat en une image transparente : chat, bulle, cœurs, zzz, notes."""
        W, H = self.W, self.H
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        chat, angle = self._image_du_chat()
        if angle:
            chat = chat.rotate(angle, resample=Image.BICUBIC, expand=True)
        cx = W // 2 - chat.width // 2
        cy = H - 2 - chat.height
        img.alpha_composite(chat, (max(0, cx), max(0, cy)))
        d = ImageDraw.Draw(img)
        haut = max(0, cy)
        if self.porte and self.etat == "range":
            bx = cx + (int(chat.width * 0.86) if self.sens > 0 else int(chat.width * 0.14) - 20)
            dessiner_feuille(img, bx, cy + int(chat.height * 0.36), self.s)
        if self.etat == "dort":
            for k in range(3):
                ph = (self.t * 0.6 + k / 3) % 1
                d.text((W // 2 + 20 + ph * 30, haut + 10 - ph * 40), "z", fill=(90, 120, 215, int(255 * (1 - ph))),
                       font=police(int(14 + ph * 10)))
        if self.etat == "ecoute":
            for k in range(2):
                ph = (self.t * 0.5 + k / 2) % 1
                d.text((W // 2 + math.sin(ph * 6) * 14, haut + 5 - ph * 40), "♪" if k else "♫",
                       fill=(150, 90, 210, int(255 * (1 - ph))), font=self.f_symb)
        if time.time() < self.coeur:
            ph = (self.coeur - time.time()) % 1
            d.text((W // 2 - 8, haut - 5 - (1 - ph) * 25), "♥", fill=(230, 70, 125, 255), font=self.f_symb)
        if self.bulle and time.time() < self.fin_bulle:
            self._bulle(img, d, self.bulle, haut)
        return img

    def _bulle(self, img: Image.Image, d: ImageDraw.ImageDraw, texte: str, haut: int) -> None:
        f = self.f_bulle if all(ord(ch) < 0x2190 for ch in texte) else police(14, symboles=True)
        lignes = couper_lignes(d, texte, f, self.W - 40)[:3]
        hl = 19
        larg = max(d.textlength(li, font=f) for li in lignes)
        x1 = int(self.W / 2 - larg / 2 - 10)
        x2 = int(self.W / 2 + larg / 2 + 10)
        y2 = max(len(lignes) * hl + 14, haut - 26)
        y1 = y2 - len(lignes) * hl - 12
        d.rounded_rectangle((x1, y1, x2, y2), radius=10, fill=(255, 253, 246, 245), outline=(90, 90, 90, 255))
        m = self.W // 2
        d.polygon([(m - 7, y2 - 1), (m + 7, y2 - 1), (m, y2 + 10)], fill=(255, 253, 246, 245))
        d.line([(m - 7, y2), (m, y2 + 10), (m + 7, y2)], fill=(90, 90, 90, 255), width=1)
        for i, li in enumerate(lignes):
            d.text((self.W / 2, y1 + 7 + i * hl), li, fill=(34, 34, 34, 255), font=f, anchor="ma")

    def _afficher(self) -> None:
        if self.cache_jusqua:
            return
        img = self.composer()
        x, y = int(self.x - self.W / 2), int(self.y - self.H)
        self.root.geometry(f"{self.W}x{self.H}+{x}+{y}")
        self.affichage.montrer(img, x, y)

    def _dessiner_vinyle(self) -> None:
        if self.cache_jusqua or not self.reglages.get("vinyle", True):
            return
        c = self.vc
        c.delete("all")
        W, H = self.VW, self.VH
        c.create_rectangle(4, 6, W - 4, H - 4, fill="#e9e4dc", outline="#9d968b", width=2)
        c.create_rectangle(4, H - 14, W - 4, H - 4, fill="#cfc8bc", outline="#9d968b", width=2)
        cx, cy, r = 62, 56, 47
        c.create_oval(cx - r - 3, cy - r - 3, cx + r + 3, cy + r + 3, fill="#b9b2a7", outline="")
        c.create_oval(cx - r, cy - r, cx + r, cy + r, fill="#141414", outline="#000")
        for k in range(8, r - 2, 5):
            c.create_oval(cx - k, cy - k, cx + k, cy + k, outline="#2a2a2a")
        for dep in (self.angle, self.angle + 180):
            c.create_arc(cx - r + 5, cy - r + 5, cx + r - 5, cy + r - 5, start=dep, extent=28,
                         style=tk.ARC, outline="#5d5d5d", width=3)
        c.create_oval(cx - 16, cy - 16, cx + 16, cy + 16, fill="#e36a4c", outline="#b94a30")
        a = math.radians(self.angle)
        c.create_text(cx + 8 * math.cos(a), cy - 8 * math.sin(a), text="♪", fill="#fff3d6",
                      font=("Segoe UI", 9, "bold"))
        c.create_oval(cx - 3, cy - 3, cx + 3, cy + 3, fill="#ddd", outline="#888")
        lit = self.musique.etat == "lecture" or bool(self.file)
        px, py = W - 18, 18
        bx, by = (cx + 30, cy + 20) if lit else (W - 22, H - 26)
        c.create_oval(px - 9, py - 9, px + 9, py + 9, fill="#a7a7a7", outline="#666")
        c.create_line(px, py, bx, by, fill="#d9d9d9", width=4, capstyle=tk.ROUND)
        c.create_line(px, py, bx, by, fill="#8c8c8c", width=1)
        c.create_rectangle(bx - 4, by - 4, bx + 4, by + 4, fill="#444", outline="")
        c.create_oval(10, H - 12, 16, H - 6, fill="#5fd068" if self.musique.etat == "lecture" else "#777",
                      outline="")


# ---------------------------------------------------------------- tests


ETATS = ("marche", "repos", "dort", "ecoute", "attrape", "chute", "range", "pose", "content", "chasse",
         "roulade", "vers_vinyle")


def autotest() -> None:
    """Vérifie, sans rien toucher à ton Bureau : chats, images, classement, rangement, annulation."""
    import tempfile

    root = tk.Tk()
    app = Moustache(root, test=True)
    assert len(app.choix) >= 2, app.choix
    for ident in app.choix:
        for _, taille in TAILLES:
            app.s = taille
            app.changer_chat(ident)
            for e in ETATS:
                app.etat = e
                app.porte = e == "range"
                app.coeur = time.time() + 1
                app.dire("Bonjour ♥ un petit test de bulle un peu longue pour voir", 1)
                for sens in (1, -1):
                    app.sens = sens
                    for t in (0.0, 0.7, 3.1):
                        app.t, app.pas = t, t * 10
                        img = app.composer()
                        assert img.size == (app.W, app.H)
                        assert img.getchannel("A").getbbox(), (ident, e)
    app._afficher()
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
    mode = type(app.affichage).__name__
    root.destroy()
    if sys.stdout:  # absent dans Moustache.exe (pas de console)
        print(f"Moustache : tout fonctionne (OK, affichage {mode})")


def demo(dossier: str) -> None:
    """Pour la vérification automatique sous Windows : lance l'appli, prend des captures d'écran
    de chaque chat, clique sur le chat et vérifie que le clic arrive bien."""
    from PIL import ImageGrab

    sortie = Path(dossier)
    sortie.mkdir(parents=True, exist_ok=True)
    os.environ["APPDATA"] = str(sortie / "appdata")
    root = tk.Tk()
    app = Moustache(root)
    rapport = {"affichage": type(app.affichage).__name__, "chats": [], "clic": None}
    chats = list(app.choix)
    etapes: list = []
    for i, ident in enumerate(chats):
        etapes.append((1.0 + i * 4.0, lambda i=ident: (app.changer_chat(i), app._changer("marche", 30)
                                                        if app.chat.marche else None)))
        etapes.append((3.5 + i * 4.0, lambda i=ident: (ImageGrab.grab(include_layered_windows=True).save(
            sortie / f"ecran_{i}.png"), rapport["chats"].append(i))))
    fin = 1.0 + len(chats) * 4.0

    def cliquer():
        import ctypes

        avant = app.caresses
        app._changer("repos", 30)
        root.update()
        img = app.composer()
        bx = img.getchannel("A").getbbox()
        px = int(app.x - app.W / 2) + (bx[0] + bx[2]) // 2
        py = int(app.y - app.H) + (bx[1] * 1 + bx[3] * 3) // 4
        ctypes.windll.user32.SetCursorPos(px, py)
        ctypes.windll.user32.mouse_event(2, 0, 0, 0, 0)
        ctypes.windll.user32.mouse_event(4, 0, 0, 0, 0)
        root.after(800, lambda: rapport.__setitem__("clic", app.caresses > avant))

    etapes.append((fin, cliquer))
    etapes.append((fin + 1.5, lambda: ImageGrab.grab(include_layered_windows=True).save(sortie / "ecran_clic.png")))
    for t, f in etapes:
        root.after(int(t * 1000), f)

    def finir():
        (sortie / "rapport.json").write_text(json.dumps(rapport, indent=1), "utf-8")
        app.quitter()

    root.after(int((fin + 2.5) * 1000), finir)
    root.mainloop()


def main() -> None:
    if "--test" in sys.argv:
        autotest()
        return
    rendre_net()
    if "--demo" in sys.argv:
        demo(sys.argv[sys.argv.index("--demo") + 1])
        return
    if deja_lance():
        return
    root = tk.Tk()
    root.title(NOM)
    Moustache(root)
    root.mainloop()


if __name__ == "__main__":
    main()

"""Minou : un chat qui vit sur ton bureau et retrouve tes fichiers.

Clique sur le chat (ou Ctrl+Alt+M) et demande-lui :
« où est le PDF que je lisais ? », « mes photos d'hier », « mon cours d'histoire »…
Clic droit : menu (sieste, promenade, lancement au démarrage, quitter).
Tout reste sur ton PC : rien n'est envoyé sur Internet.
"""
from __future__ import annotations

import json
import math
import os
import queue
import random
import subprocess
import sys
import threading
import time
import tkinter as tk

import recherche

WINDOWS = sys.platform == "win32"
NOM = "Minou"
VERSION = "1.0"

# ---------------------------------------------------------------- couleurs

TRANSPARENT = "#ff00fe"  # couleur rendue invisible par Windows
PELAGE = "#f2a654"
RAYURES = "#c8762c"
VENTRE = "#fde6c8"
CONTOUR = "#4a2e17"
OREILLE = "#f6b3c0"
NEZ = "#e9879a"
YEUX = "#2a2420"

BULLE = "#1e2230"
BULLE_BORD = "#343a4f"
TEXTE = "#f3f4f8"
TEXTE_DOUX = "#9aa1b5"
SURVOL = "#2b3144"
ACCENT = "#f2a654"

BADGES = [
    ({".pdf"}, "#e5484d"),
    ({".doc", ".docx", ".odt", ".rtf"}, "#3e7bfa"),
    (recherche.EXT_PRES, "#f76b15"),
    (recherche.EXT_TABLE, "#30a46c"),
    (recherche.EXT_IMAGE, "#8e4ec6"),
    (recherche.EXT_VIDEO, "#d6409f"),
    (recherche.EXT_AUDIO, "#12a594"),
]

# ---------------------------------------------------------------- réglages


def dossier_donnees() -> str:
    base = os.environ.get("APPDATA") or os.path.expanduser("~/.config")
    d = os.path.join(base, NOM)
    os.makedirs(d, exist_ok=True)
    return d


def lire_reglages() -> dict:
    try:
        with open(os.path.join(dossier_donnees(), "reglages.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def ecrire_reglages(r: dict) -> None:
    try:
        with open(os.path.join(dossier_donnees(), "reglages.json"), "w", encoding="utf-8") as f:
            json.dump(r, f, ensure_ascii=False, indent=1)
    except OSError:
        pass


# ---------------------------------------------------------------- Windows


def rendre_net_sur_ecran_hd() -> None:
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
    global _VERROU
    _VERROU = ctypes.windll.kernel32.CreateMutexW(None, False, "Local\\MinouChatDeBureau")
    return ctypes.windll.kernel32.GetLastError() == 183  # ERROR_ALREADY_EXISTS


def zone_de_travail(root: tk.Tk) -> tuple[int, int, int, int]:
    """Écran sans la barre des tâches : (gauche, haut, droite, bas)."""
    if WINDOWS:
        try:
            import ctypes
            from ctypes import wintypes
            rect = wintypes.RECT()
            ctypes.windll.user32.SystemParametersInfoW(0x30, 0, ctypes.byref(rect), 0)
            return rect.left, rect.top, rect.right, rect.bottom
        except Exception:
            pass
    return 0, 0, root.winfo_screenwidth(), root.winfo_screenheight() - 48


def commande_demarrage() -> str:
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    pythonw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    return f'"{pythonw if os.path.exists(pythonw) else sys.executable}" "{os.path.abspath(__file__)}"'


CLE_RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"


def demarrage_actif() -> bool:
    if not WINDOWS:
        return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CLE_RUN) as k:
            winreg.QueryValueEx(k, NOM)
            return True
    except OSError:
        return False


def regler_demarrage(actif: bool) -> None:
    if not WINDOWS:
        return
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CLE_RUN, 0, winreg.KEY_SET_VALUE) as k:
        if actif:
            winreg.SetValueEx(k, NOM, 0, winreg.REG_SZ, commande_demarrage())
        else:
            try:
                winreg.DeleteValue(k, NOM)
            except OSError:
                pass


def ecouter_raccourci(rappel) -> None:
    """Ctrl+Alt+M n'importe où : ouvre la bulle de Minou."""
    if not WINDOWS:
        return

    def boucle():
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        if not user32.RegisterHotKey(None, 1, 0x0002 | 0x0001 | 0x4000, ord("M")):  # Ctrl+Alt, sans répétition
            return
        msg = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
            if msg.message == 0x0312:  # WM_HOTKEY
                rappel()

    threading.Thread(target=boucle, daemon=True).start()


def ouvrir(chemin: str) -> None:
    if WINDOWS:
        os.startfile(chemin)  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.Popen(["open", chemin])
    else:
        subprocess.Popen(["xdg-open", chemin])


def montrer_dans_dossier(chemin: str) -> None:
    if WINDOWS:
        subprocess.Popen(["explorer", "/select,", os.path.normpath(chemin)])
    else:
        ouvrir(os.path.dirname(chemin))


# ---------------------------------------------------------------- outils de dessin


def rectangle_arrondi(c: tk.Canvas, x1, y1, x2, y2, r, **kw):
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
           x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return c.create_polygon(pts, smooth=True, **kw)


def rendre_transparent(fenetre: tk.Misc) -> bool:
    try:
        fenetre.wm_attributes("-transparentcolor", TRANSPARENT)
        return True
    except tk.TclError:
        return False


# ---------------------------------------------------------------- le chat


class Minou:
    L, H = 130, 124  # taille logique de la fenêtre du chat

    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title(NOM)
        self.S = max(1.0, self.root.winfo_fpixels("1i") / 96)
        self.w, self.h = int(self.L * self.S), int(self.H * self.S)
        self.police = "Segoe UI" if WINDOWS else "DejaVu Sans"

        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.transparent = rendre_transparent(self.root)
        fond = TRANSPARENT if self.transparent else "#cfe3c0"
        self.root.configure(bg=fond)
        self.c = tk.Canvas(self.root, width=self.w, height=self.h, bg=fond, highlightthickness=0, bd=0,
                           cursor="hand2")
        self.c.pack()

        self.reglages = lire_reglages()
        g, haut, d, b = zone_de_travail(self.root)
        self.x = int(self.reglages.get("x", d - self.w - 60))
        self.y = int(self.reglages.get("y", b - self.h))
        self.x = min(max(g, self.x), d - self.w)
        self.y = min(max(haut, self.y), b - self.h)
        self.placer()

        # état
        self.etat = "assis"          # assis, dort, reflechit, content, marche
        self.etat_jusqua = 0.0
        self.image = 0
        self.prochain_clignement = time.time() + 3
        self.cligne_jusqua = 0.0
        self.derniere_activite = time.time()
        self.cible_x: int | None = None
        self.direction = 1
        self.prochaine_promenade = time.time() + random.uniform(25, 50)
        self.promenade = self.reglages.get("promenade", True)
        self.caresses: list[float] = []
        self.coeurs: list[list[float]] = []
        self.glisse = None

        # recherche en arrière-plan
        self.fichiers: list[recherche.Fichier] = []
        self.fichiers_quand = 0.0
        self.indexation = False
        self.file: queue.Queue = queue.Queue()
        self.bulle: Bulle | None = None

        self.c.bind("<ButtonPress-1>", self.appui)
        self.c.bind("<B1-Motion>", self.deplacement)
        self.c.bind("<ButtonRelease-1>", self.relache)
        self.c.bind("<Button-3>", self.menu)
        self.c.bind("<Motion>", self.caresse)
        self.root.bind("<Control-q>", lambda e: self.quitter())

        self.indexer()
        ecouter_raccourci(lambda: self.file.put(("raccourci", None)))
        self.root.after(80, self.animer)
        if not self.reglages.get("deja_vu"):
            self.reglages["deja_vu"] = True
            ecrire_reglages(self.reglages)
            self.root.after(900, lambda: self.ouvrir_bulle(
                "Miaou ! Je suis Minou. Clique sur moi (ou Ctrl+Alt+M) et demande-moi un fichier : "
                "« le PDF que je lisais », « mes photos d'hier », « mon cours d'histoire »…\n"
                "Clic droit sur moi pour le menu."))

    # ------------------------------------------------ fenêtre

    def placer(self) -> None:
        self.root.geometry(f"{self.w}x{self.h}+{int(self.x)}+{int(self.y)}")

    def appui(self, e) -> None:
        self.glisse = (e.x_root, e.y_root, self.x, self.y, False)

    def deplacement(self, e) -> None:
        if not self.glisse:
            return
        x0, y0, cx, cy, bouge = self.glisse
        if bouge or abs(e.x_root - x0) + abs(e.y_root - y0) > 4:
            self.glisse = (x0, y0, cx, cy, True)
            self.x, self.y = cx + e.x_root - x0, cy + e.y_root - y0
            self.cible_x = None
            self.placer()
            if self.bulle:
                self.bulle.positionner()

    def relache(self, e) -> None:
        bouge = self.glisse and self.glisse[4]
        self.glisse = None
        self.reveiller()
        if bouge:
            self.reglages.update(x=int(self.x), y=int(self.y))
            ecrire_reglages(self.reglages)
        elif self.bulle:
            self.fermer_bulle()
        else:
            self.ouvrir_bulle()

    def menu(self, e) -> None:
        m = tk.Menu(self.root, tearoff=0)
        m.add_command(label="Discuter avec Minou", command=self.ouvrir_bulle)
        if self.etat == "dort":
            m.add_command(label="Réveiller Minou", command=self.reveiller)
        else:
            m.add_command(label="Faire la sieste", command=self.dormir)
        vp = tk.BooleanVar(value=self.promenade)
        m.add_checkbutton(label="Se promener sur la barre des tâches", variable=vp,
                          command=lambda: self.regler_promenade(vp.get()))
        if WINDOWS:
            vd = tk.BooleanVar(value=demarrage_actif())
            m.add_checkbutton(label="Lancer Minou au démarrage de Windows", variable=vd,
                              command=lambda: regler_demarrage(vd.get()))
        m.add_separator()
        m.add_command(label="Au revoir Minou", command=self.quitter)
        m.tk_popup(e.x_root, e.y_root)

    def regler_promenade(self, v: bool) -> None:
        self.promenade = v
        self.reglages["promenade"] = v
        ecrire_reglages(self.reglages)

    def quitter(self) -> None:
        self.reglages.update(x=int(self.x), y=int(self.y))
        ecrire_reglages(self.reglages)
        self.root.destroy()

    # ------------------------------------------------ humeur

    def reveiller(self) -> None:
        self.derniere_activite = time.time()
        if self.etat == "dort":
            self.etat = "assis"

    def dormir(self) -> None:
        self.fermer_bulle()
        self.etat, self.cible_x = "dort", None

    def humeur(self, etat: str, duree: float) -> None:
        self.etat, self.etat_jusqua = etat, time.time() + duree

    def caresse(self, e) -> None:
        t = time.time()
        self.caresses = [x for x in self.caresses if t - x < 1.5] + [t]
        if len(self.caresses) > 18 and self.etat != "reflechit":
            self.caresses.clear()
            self.reveiller()
            self.humeur("content", 2.5)
            self.coeurs.append([random.uniform(30, 100), 30, 0])

    # ------------------------------------------------ bulle et recherche

    def ouvrir_bulle(self, message: str | None = None) -> None:
        self.reveiller()
        if self.bulle is None:
            self.bulle = Bulle(self)
        self.bulle.message(message or random.choice([
            "Miaou ? Qu'est-ce que tu cherches ?",
            "Je t'écoute ! Quel fichier ?",
            "Dis-moi ce que tu as perdu.",
        ]))
        self.bulle.focus()

    def fermer_bulle(self) -> None:
        if self.bulle:
            self.bulle.fenetre.destroy()
            self.bulle = None

    def indexer(self) -> None:
        if self.indexation:
            return
        self.indexation = True

        def travail():
            try:
                fichiers = recherche.collecter()
            except Exception:
                fichiers = []
            self.file.put(("index", fichiers))

        threading.Thread(target=travail, daemon=True).start()

    def demander(self, texte: str) -> None:
        self.reveiller()
        t = recherche.sans_accents(texte).strip(" !?.")
        mots = set(recherche.mots(t))
        if not mots:
            return
        if mots & {"bonjour", "salut", "coucou", "hello", "hey", "yo", "bonsoir"} and len(mots) <= 3:
            self.humeur("content", 2)
            self.bulle.message("Miaou ! Demande-moi où est un fichier, je le retrouve.")
            return
        if mots & {"merci", "thanks", "thank"} and len(mots) <= 3:
            self.humeur("content", 2.5)
            self.coeurs.append([65, 30, 0])
            self.bulle.message("Avec plaisir ! Ronron...")
            return
        if mots & {"dors", "sieste", "dodo", "dormir", "sleep"}:
            self.bulle.message("Bonne idée... zzz")
            self.root.after(1200, self.dormir)
            return
        if t in {"aide", "help", "?"} or mots == {"aide"}:
            self.bulle.message(
                "Demande-moi par exemple :\n• où est le papier que je lisais ?\n• mes photos d'hier\n"
                "• le pdf de biologie\n• la présentation de cette semaine")
            return
        self.etat = "reflechit"
        self.bulle.message("Je cherche...", attente=True)
        demande = recherche.comprendre(texte)
        if not (demande.extensions or demande.mots_cles or demande.depuis):
            demande.recent = True
        self.attente = demande
        if time.time() - self.fichiers_quand > 120:
            self.indexer()
            if not self.fichiers:
                return  # la réponse arrivera à la fin de l'indexation
        self.root.after(350, self.repondre)

    def repondre(self) -> None:
        demande = getattr(self, "attente", None)
        if demande is None or self.bulle is None:
            return
        self.attente = None
        resultats = recherche.chercher(demande, self.fichiers)
        if resultats:
            self.humeur("content", 2.5)
            phrase = random.choice(["Trouvé !", "Le voilà !", "Je l'ai !"]) if len(resultats) == 1 or \
                resultats[0].score - resultats[1].score > 4 else "J'ai trouvé ça :"
            self.bulle.message(phrase, resultats)
        else:
            self.humeur("assis", 0)
            self.bulle.message("Hmm... je n'ai rien trouvé. Essaie avec un mot du nom du fichier "
                               "(par exemple « histoire » ou « devoir »).")

    # ------------------------------------------------ animation

    def animer(self) -> None:
        try:
            self.tic()
        finally:
            self.root.after(80, self.animer)

    def tic(self) -> None:
        maintenant = time.time()
        self.image += 1
        while not self.file.empty():
            genre, val = self.file.get()
            if genre == "index":
                self.fichiers, self.fichiers_quand, self.indexation = val, maintenant, False
                if getattr(self, "attente", None) is not None:
                    self.repondre()
            elif genre == "raccourci":
                self.ouvrir_bulle()
                self.root.after(50, lambda: self.bulle and self.bulle.focus())
        if maintenant - self.fichiers_quand > 300 and not self.indexation:
            self.indexer()

        if self.etat_jusqua and maintenant > self.etat_jusqua:
            self.etat, self.etat_jusqua = "assis", 0.0
        if self.etat in ("assis", "marche") and not self.bulle and maintenant - self.derniere_activite > 90:
            self.etat, self.cible_x = "dort", None

        # promenade le long de la barre des tâches
        if self.etat == "assis" and self.promenade and not self.bulle and not self.glisse \
                and maintenant > self.prochaine_promenade:
            g, _, d, _ = zone_de_travail(self.root)
            self.cible_x = int(min(max(g, self.x + random.choice([-1, 1]) * random.uniform(80, 300)),
                                   d - self.w))
            self.prochaine_promenade = maintenant + random.uniform(25, 60)
        if self.cible_x is not None and self.etat in ("assis", "marche"):
            ecart = self.cible_x - self.x
            if abs(ecart) < 3:
                self.cible_x, self.etat = None, "assis"
                self.reglages.update(x=int(self.x), y=int(self.y))
                ecrire_reglages(self.reglages)
            else:
                self.etat = "marche"
                self.direction = 1 if ecart > 0 else -1
                self.x += self.direction * min(abs(ecart), 3 * self.S)
                self.placer()

        if maintenant > self.prochain_clignement:
            self.cligne_jusqua = maintenant + 0.15
            self.prochain_clignement = maintenant + random.uniform(2.5, 6)
        self.dessiner(maintenant)

    def dessiner(self, t: float) -> None:
        c, S, i = self.c, self.S, self.image
        c.delete("all")

        def P(*pts):
            return [v * S for v in pts]

        etat = self.etat
        dort = etat == "dort"
        respire = math.sin(t * (1.6 if dort else 2.4))
        saut = -abs(math.sin(i * 0.55)) * 5 if etat == "marche" else 0
        tete = (2.5 + respire * 0.8 if dort else respire * 0.8) + saut
        corps = saut

        # queue
        if dort:
            c.create_line(P(86, 114 + corps, 104, 118, 118, 112, 112, 104), smooth=True, width=9 * S,
                          fill=CONTOUR, capstyle="round")
            c.create_line(P(86, 114 + corps, 104, 118, 118, 112, 112, 104), smooth=True, width=6.5 * S,
                          fill=PELAGE, capstyle="round")
        else:
            balance = math.sin(t * (6 if etat in ("content", "marche") else 2.2)) * (7 if etat == "content" else 5)
            pts = P(84, 110 + corps, 108, 114 + corps, 118 + balance * 0.4, 96 + corps,
                    112 + balance, 78 + corps)
            c.create_line(pts, smooth=True, width=10 * S, fill=CONTOUR, capstyle="round")
            c.create_line(pts, smooth=True, width=7 * S, fill=PELAGE, capstyle="round")
            c.create_line(P(116 + balance * 0.9, 84 + corps, 112 + balance, 78 + corps), width=7 * S,
                          fill=RAYURES, capstyle="round")

        # corps
        c.create_oval(P(34, 58 + corps, 96, 120 + corps), fill=PELAGE, outline=CONTOUR, width=2 * S)
        c.create_oval(P(50, 74 + corps, 80, 118 + corps), fill=VENTRE, outline="")
        for dx in (0, 6, 12):
            c.create_line(P(37 + dx * 0.3, 82 + dx + corps, 44 + dx * 0.2, 84 + dx + corps), fill=RAYURES,
                          width=2.5 * S, capstyle="round")
            c.create_line(P(93 - dx * 0.3, 82 + dx + corps, 86 - dx * 0.2, 84 + dx + corps), fill=RAYURES,
                          width=2.5 * S, capstyle="round")
        # pattes (marche : elles alternent)
        lev = (math.sin(i * 0.55) * 3) if etat == "marche" else 0
        c.create_oval(P(41, 108 + corps - max(0, lev), 61, 121 + corps - max(0, lev)), fill=VENTRE,
                      outline=CONTOUR, width=2 * S)
        c.create_oval(P(69, 108 + corps - max(0, -lev), 89, 121 + corps - max(0, -lev)), fill=VENTRE,
                      outline=CONTOUR, width=2 * S)

        # oreilles
        y = tete
        oreille = math.sin(t * 9) * 1.5 if etat == "content" else 0
        for sens in (-1, 1):
            cx = 65 + sens * 31
            c.create_polygon(P(cx - sens * 0, 38 + y, cx + sens * -2 + oreille * sens, 6 + y, 65 + sens * 7, 26 + y),
                             fill=PELAGE, outline=CONTOUR, width=2 * S, joinstyle="round")
            c.create_polygon(P(cx - sens * 4, 32 + y, cx - sens * 4 + oreille * sens, 14 + y, 65 + sens * 13, 27 + y),
                             fill=OREILLE, outline="")
        # tête
        c.create_oval(P(28, 20 + y, 102, 78 + y), fill=PELAGE, outline=CONTOUR, width=2 * S)
        for dx, h in ((-7, 9), (0, 11), (7, 9)):
            c.create_line(P(65 + dx, 22 + y, 65 + dx * 0.8, 22 + h + y), fill=RAYURES, width=2.6 * S,
                          capstyle="round")
        c.create_oval(P(48, 54 + y, 82, 76 + y), fill=VENTRE, outline="")

        # yeux
        regard_x, regard_y = 0.0, 0.0
        if etat == "reflechit":
            regard_x, regard_y = 2.5, -2.5
        elif etat == "marche":
            regard_x = 2.5 * self.direction
        else:
            px, py = self.root.winfo_pointerxy()
            cx, cy = self.x + 65 * S, self.y + 46 * S
            dist = math.hypot(px - cx, py - cy) or 1
            force = min(1.0, dist / (150 * S))
            regard_x, regard_y = (px - cx) / dist * 2.8 * force, (py - cy) / dist * 2.5 * force
        fermes = dort or t < self.cligne_jusqua
        for ox in (52, 78):
            if etat == "content":
                c.create_line(P(ox - 6, 47 + y, ox, 41 + y, ox + 6, 47 + y), fill=YEUX, width=2.6 * S,
                              capstyle="round", joinstyle="round")
            elif fermes:
                c.create_line(P(ox - 6, 45 + y, ox, 48 + y, ox + 6, 45 + y), smooth=True, fill=YEUX,
                              width=2.4 * S, capstyle="round")
            else:
                c.create_oval(P(ox - 7, 37 + y, ox + 7, 53 + y), fill="#fffaf0", outline=CONTOUR, width=1.5 * S)
                c.create_oval(P(ox - 4.5 + regard_x, 40 + y + regard_y, ox + 4.5 + regard_x, 51 + y + regard_y),
                              fill=YEUX, outline="")
                c.create_oval(P(ox - 2.5 + regard_x, 41.5 + y + regard_y, ox + 0.5 + regard_x, 44.5 + y + regard_y),
                              fill="white", outline="")
        # joues
        if etat == "content":
            for ox in (44, 86):
                c.create_oval(P(ox - 6, 53 + y, ox + 6, 59 + y), fill="#f7a5a5", outline="")
        # nez, bouche, moustaches
        c.create_polygon(P(61, 56 + y, 69, 56 + y, 65, 60.5 + y), fill=NEZ, outline=CONTOUR, width=1 * S)
        if etat == "content":
            c.create_arc(P(57, 56 + y, 73, 70 + y), start=200, extent=140, style="chord", fill="#c5506a",
                         outline=CONTOUR, width=1.5 * S)
        else:
            c.create_line(P(65, 60.5 + y, 65, 63 + y), fill=CONTOUR, width=1.5 * S)
            c.create_arc(P(58, 58 + y, 65, 66 + y), start=200, extent=140, style="arc", outline=CONTOUR,
                         width=1.5 * S)
            c.create_arc(P(65, 58 + y, 72, 66 + y), start=200, extent=140, style="arc", outline=CONTOUR,
                         width=1.5 * S)
        for sens in (-1, 1):
            for dy in (-2, 2):
                c.create_line(P(65 + sens * 14, 60 + y + dy, 65 + sens * 32, 57 + y + dy * 2.2),
                              fill=CONTOUR, width=1 * S)

        # bulles d'humeur
        if dort:
            for k in range(3):
                phase = (t * 0.5 + k / 3) % 1
                c.create_text(P(100 + phase * 18, 26 - phase * 22), text="z", fill="#5b6b8c",
                              font=(self.police, int((7 + phase * 7) * S), "bold"))
        elif etat == "reflechit":
            for k in range(3):
                actif = int(t * 4) % 3 == k
                c.create_oval(P(103 + k * 8, 10, 108 + k * 8, 15), fill=ACCENT if actif else "#c9b8a6",
                              outline="")
        vivants = []
        for coeur in self.coeurs:
            cx, cy, age = coeur
            coeur[2] += 1
            if age < 18:
                c.create_text(P(cx + math.sin(age / 3) * 4, cy - age * 1.4), text="♥", fill="#ef5b7a",
                              font=(self.police, int(12 * S)))
                vivants.append(coeur)
        self.coeurs = vivants

    def lancer(self) -> None:
        self.root.mainloop()


# ---------------------------------------------------------------- bulle de discussion


class Bulle:
    LARGEUR = 380

    def __init__(self, minou: Minou) -> None:
        self.m = minou
        S = minou.S
        self.l = int(self.LARGEUR * S)
        f = self.fenetre = tk.Toplevel(minou.root)
        f.overrideredirect(True)
        f.attributes("-topmost", True)
        self.transparent = rendre_transparent(f)
        fond = TRANSPARENT if self.transparent else BULLE
        f.configure(bg=fond)
        self.c = tk.Canvas(f, width=self.l, height=100, bg=fond, highlightthickness=0, bd=0)
        self.c.pack()
        p = minou.police
        self.f_texte = (p, 11)
        self.f_petit = (p, 9)
        self.f_gras = (p, 10, "bold")

        self.zone = tk.Frame(self.c, bg=BULLE)
        haut = tk.Frame(self.zone, bg=BULLE)
        haut.pack(fill="x")
        fermer = tk.Label(haut, text="✕", bg=BULLE, fg=TEXTE_DOUX, font=self.f_texte, cursor="hand2", padx=4)
        fermer.pack(side="right", anchor="n")
        self.texte = tk.Label(haut, text="", bg=BULLE, fg=TEXTE, font=self.f_texte, justify="left",
                              anchor="w", wraplength=self.l - int(70 * S))
        self.texte.pack(side="left", fill="x", expand=True)
        fermer.bind("<Button-1>", lambda e: minou.fermer_bulle())

        self.liste = tk.Frame(self.zone, bg=BULLE)
        self.liste.pack(fill="x", pady=(int(6 * S), 0))

        ligne = tk.Frame(self.zone, bg=BULLE_BORD, padx=1, pady=1)
        ligne.pack(fill="x", pady=(int(8 * S), 0))
        dedans = tk.Frame(ligne, bg="#151823")
        dedans.pack(fill="x")
        self.champ = tk.Entry(dedans, bg="#151823", fg=TEXTE, insertbackground=TEXTE, relief="flat",
                              font=self.f_texte, highlightthickness=0)
        self.champ.pack(side="left", fill="x", expand=True, padx=(int(8 * S), 0), pady=int(7 * S))
        envoyer = tk.Label(dedans, text="↵", bg="#151823", fg=ACCENT, font=(p, 13, "bold"), cursor="hand2",
                           padx=int(8 * S))
        envoyer.pack(side="right")
        envoyer.bind("<Button-1>", lambda e: self.envoyer())
        self.champ.bind("<Return>", lambda e: self.envoyer())
        self.champ.bind("<Escape>", lambda e: minou.fermer_bulle())
        self.champ.bind("<Up>", lambda e: self.precedent())
        self.historique: list[str] = []
        self.indice_historique = 0

        self.fen_zone = self.c.create_window(int(18 * S), int(14 * S), window=self.zone, anchor="nw",
                                             width=self.l - int(36 * S))
        self.resultats: list[recherche.Resultat] = []

    def precedent(self) -> None:
        if self.historique:
            self.indice_historique = (self.indice_historique - 1) % len(self.historique)
            self.champ.delete(0, "end")
            self.champ.insert(0, self.historique[self.indice_historique])

    def focus(self) -> None:
        self.fenetre.lift()
        self.fenetre.focus_force()
        self.champ.focus_set()

    def envoyer(self) -> None:
        texte = self.champ.get().strip()
        if not texte:
            if self.resultats:  # Entrée sur un champ vide : ouvre le premier résultat
                self.ouvrir(self.resultats[0])
            return
        self.historique.append(texte)
        self.indice_historique = len(self.historique)
        self.champ.delete(0, "end")
        self.m.demander(texte)

    def ouvrir(self, r: recherche.Resultat) -> None:
        try:
            ouvrir(r.fichier.chemin)
            self.m.humeur("content", 2)
            self.m.coeurs.append([65, 30, 0])
        except OSError:
            self.message("Oups, je n'arrive pas à l'ouvrir. Il a peut-être été déplacé.")

    def message(self, texte: str, resultats: list | None = None, attente: bool = False) -> None:
        self.texte.configure(text=texte, fg=TEXTE_DOUX if attente else TEXTE)
        for w in self.liste.winfo_children():
            w.destroy()
        self.resultats = resultats or []
        for k, r in enumerate(self.resultats):
            self.ligne_resultat(r, premier=k == 0)
        self.redimensionner()

    def ligne_resultat(self, r: recherche.Resultat, premier: bool) -> None:
        S = self.m.S
        fond = SURVOL if premier else BULLE
        ligne = tk.Frame(self.liste, bg=fond, cursor="hand2", padx=int(6 * S), pady=int(4 * S))
        ligne.pack(fill="x", pady=1)
        ext = os.path.splitext(r.fichier.nom)[1].lower()
        couleur = next((c for exts, c in BADGES if ext in exts), "#6b7280")
        badge = tk.Label(ligne, text=(ext[1:5] or "?").upper(), bg=couleur, fg="white", font=(self.m.police, 7, "bold"),
                         width=4)
        badge.pack(side="left", padx=(0, int(8 * S)))
        bloc = tk.Frame(ligne, bg=fond)
        bloc.pack(side="left", fill="x", expand=True)
        nom = r.fichier.nom if len(r.fichier.nom) <= 44 else r.fichier.nom[:41] + "…"
        l1 = tk.Label(bloc, text=nom, bg=fond, fg=TEXTE, font=self.f_gras, anchor="w")
        l1.pack(fill="x")
        dossier = os.path.basename(os.path.dirname(r.fichier.chemin))
        quand = recherche.il_y_a(r.fichier.quand)
        verbe = "ouvert" if r.fichier.ouvert and r.fichier.ouvert >= r.fichier.modifie else "modifié"
        l2 = tk.Label(bloc, text=f"{verbe} {quand} · {dossier}", bg=fond, fg=TEXTE_DOUX, font=self.f_petit, anchor="w")
        l2.pack(fill="x")
        dossier_btn = tk.Label(ligne, text="Dossier", bg=fond, fg=ACCENT, font=self.f_petit, cursor="hand2")
        dossier_btn.pack(side="right")
        dossier_btn.bind("<Button-1>", lambda e: montrer_dans_dossier(r.fichier.chemin))
        elems = (ligne, badge, bloc, l1, l2)
        for w in elems:
            w.bind("<Button-1>", lambda e: self.ouvrir(r))
        if not premier:
            def survol(couleur_fond):
                for w in (ligne, bloc, l1, l2, dossier_btn):
                    w.configure(bg=couleur_fond)
            for w in elems + (dossier_btn,):
                w.bind("<Enter>", lambda e: survol(SURVOL), add="+")
                w.bind("<Leave>", lambda e: survol(BULLE), add="+")

    def redimensionner(self) -> None:
        S = self.m.S
        self.zone.update_idletasks()
        h_zone = self.zone.winfo_reqheight()
        self.h = h_zone + int(28 * S) + int(14 * S)  # + pointe de la bulle
        c = self.c
        c.configure(width=self.l, height=self.h)
        c.delete("forme")
        bas = self.h - int(14 * S)
        if self.transparent:
            rectangle_arrondi(c, 2, 2, self.l - 2, bas, int(18 * S), fill=BULLE, outline=BULLE_BORD, width=2,
                              tags="forme")
        else:
            c.create_rectangle(0, 0, self.l, bas, fill=BULLE, outline=BULLE_BORD, tags="forme")
        self.pointe_x = self.l - int(80 * S)
        c.create_polygon(self.pointe_x - 12 * S, bas - 2, self.pointe_x + 12 * S, bas - 2, self.pointe_x + 4 * S,
                         self.h - 1, fill=BULLE, outline="", tags="forme")
        c.tag_lower("forme")
        self.positionner()

    def positionner(self) -> None:
        m, S = self.m, self.m.S
        g, haut, d, b = zone_de_travail(m.root)
        x = int(m.x + 62 * S - self.pointe_x)
        y = int(m.y + 6 * S - self.h)
        x = min(max(g + 4, x), d - self.l - 4)
        y = max(haut + 4, y)
        self.fenetre.geometry(f"{self.l}x{self.h}+{x}+{y}")


def main() -> None:
    rendre_net_sur_ecran_hd()
    if deja_lance():
        return
    Minou().lancer()


if __name__ == "__main__":
    main()

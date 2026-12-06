"""Selbst-Aktualisierung: holt neue Spieldateien aus dem GitHub-Repository und ersetzt die alten.
Spielstand und Einstellungen liegen woanders (siehe pfade.py) und bleiben unberührt."""
import io, re, threading, urllib.request, zipfile
from pathlib import Path

REPO = "thanasspotify-cmyk/rotbarts-vermaechtnis."
BRANCH = "main"
ORDNER = Path(__file__).parent
ERLAUBT = re.compile(r"^[A-Za-z0-9_\-]+\.(py|txt|bat)$")

def lokale_version():
    try:
        return re.search(r'VERSION\s*=\s*"([^"]+)"', (ORDNER / "version.py").read_text(encoding="utf-8")).group(1)
    except Exception:
        return "0"

def _holen(url, grenze=30_000_000):
    r = urllib.request.Request(url, headers={"User-Agent": "RotbartsVermaechtnis"})
    with urllib.request.urlopen(r, timeout=20) as a: return a.read(grenze)

def neueste_version():
    t = _holen(f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/version.py", 2000).decode("utf-8", "ignore")
    return re.search(r'VERSION\s*=\s*"([^"]+)"', t).group(1)

def installieren():
    """Lädt das Archiv und schreibt die Spieldateien. Gibt die Zahl der aktualisierten Dateien zurück."""
    z = zipfile.ZipFile(io.BytesIO(_holen(f"https://github.com/{REPO}/archive/refs/heads/{BRANCH}.zip")))
    neu = {}
    for n in z.namelist():
        teile = n.split("/")
        if len(teile) == 2 and ERLAUBT.match(teile[1]): neu[teile[1]] = z.read(n)
    if "spiel.py" not in neu or "version.py" not in neu: raise RuntimeError("Archiv unvollständig")
    sicher = ORDNER / "_vor_update"; sicher.mkdir(exist_ok=True)
    for name, daten in neu.items():
        ziel = ORDNER / name
        if ziel.exists(): (sicher / name).write_bytes(ziel.read_bytes())
        ziel.write_bytes(daten)
    return len(neu)

class Aktualisierer:
    def __init__(self):
        self.status = f"Version {lokale_version()}"; self.neu = False; self.arbeitet = False; self.fertig = False
    def pruefen(self):
        if self.arbeitet: return
        self.arbeitet = True; self.status = "Suche nach Updates ..."
        def lauf():
            try:
                v = neueste_version()
                if v != lokale_version(): self.neu = True; self.status = f"Update {v} verfügbar (installiert: {lokale_version()})"
                else: self.neu = False; self.status = f"Aktuell (Version {v})"
            except Exception:
                self.status = "Update-Suche nicht möglich (keine Verbindung?)"
            self.arbeitet = False
        threading.Thread(target=lauf, daemon=True).start()
    def installieren(self):
        if self.arbeitet or not self.neu: return
        self.arbeitet = True; self.status = "Lade Update ..."
        def lauf():
            try:
                n = installieren(); self.fertig = True; self.neu = False
                self.status = f"{n} Dateien aktualisiert. Bitte das Spiel neu starten."
            except Exception as e:
                self.status = f"Update fehlgeschlagen: {e}"
            self.arbeitet = False
        threading.Thread(target=lauf, daemon=True).start()

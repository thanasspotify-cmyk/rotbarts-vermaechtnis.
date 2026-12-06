"""Spielstand, Einstellungen und Spotify-Daten liegen in einem festen Ordner, unabhängig davon, wo das Spiel entpackt wird.
So bleibt alles erhalten, wenn du eine neue Version des Spiels irgendwohin entpackst."""
import os, shutil, sys
from pathlib import Path

def daten_ordner():
    if os.name == "nt": basis = Path(os.environ.get("APPDATA") or Path.home())
    elif sys.platform == "darwin": basis = Path.home() / "Library" / "Application Support"
    else: basis = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    o = basis / "RotbartsVermaechtnis"
    try: o.mkdir(parents=True, exist_ok=True)
    except OSError: return Path(__file__).parent
    return o

def datei(name):
    """Pfad im festen Ordner. Beim ersten Mal wird ein vorhandener Stand aus einem Spielordner daneben übernommen."""
    ziel = daten_ordner() / name
    if not ziel.exists():
        hier = Path(__file__).parent
        for alt in (hier / name, hier.parent / "Schatz-des-Kapitaens" / name, hier.parent / "Rotbarts-Vermaechtnis" / name):
            if alt.exists() and alt.resolve() != ziel.resolve():
                try: shutil.copy2(alt, ziel); break
                except OSError: pass
    return ziel

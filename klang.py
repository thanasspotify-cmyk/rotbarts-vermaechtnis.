"""Rap-Beats und Soundeffekte, komplett im Programm berechnet (nur numpy, keine fremden Dateien)."""
import wave
from pathlib import Path
import numpy as np

SR = 32000
VERSION = "v2"
ORDNER = Path(__file__).with_name("ton")

def _t(d): return np.arange(int(d * SR)) / SR
def _midi(m): return 440.0 * 2 ** ((m - 69) / 12)
def _rauschen(rng, n): return rng.standard_normal(n)

# ---------------- Instrumente ----------------
def kick(rng, tief=48, laenge=.5):
    t = _t(laenge); f = tief + 120 * np.exp(-t * 32)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 6.2)
    y += _rauschen(rng, len(t)) * np.exp(-t * 400) * .25
    return np.tanh(1.5 * y) * .95

def snare(rng):
    t = _t(.32); n = np.diff(_rauschen(rng, len(t) + 1))
    return n * np.exp(-t * 15) * .5 + np.sin(2 * np.pi * 188 * t) * np.exp(-t * 26) * .55 + np.sin(2 * np.pi * 320 * t) * np.exp(-t * 36) * .22

def klatschen(rng):
    t = _t(.35); n = np.diff(_rauschen(rng, len(t) + 1)); y = np.zeros(len(t))
    for v in (0, .011, .024):
        i = int(v * SR); y[i:] += n[:len(t) - i] * np.exp(-t[:len(t) - i] * 90) * .5
    return y + n * np.exp(-t * 16) * .3

def hat(rng, offen=False):
    t = _t(.32 if offen else .08); n = np.diff(_rauschen(rng, len(t) + 2), 2)
    return n * np.exp(-t * (11 if offen else 85)) * .33

def bass808(f, d, rutsch=0.0):
    t = _t(d); fl = f * (1 + .9 * np.exp(-t * 45)) * (1 + rutsch * np.clip(t / d, 0, 1))
    y = np.tanh(2.4 * np.sin(2 * np.pi * np.cumsum(fl) / SR)) * .85
    e = np.exp(-t * 1.5) * (1 - np.exp(-t * 500)); e[-int(.03 * SR):] *= np.linspace(1, 0, int(.03 * SR))
    return y * e

def zupfen(f, d=.9, hell=1.0):
    t = _t(d); y = np.zeros(len(t))
    for k, a, z in ((1, 1, 3.2), (2.0, .5, 5), (3.01, .3 * hell, 7), (4.2, .18 * hell, 11), (5.4, .1 * hell, 14)):
        y += a * np.sin(2 * np.pi * f * k * t) * np.exp(-t * z)
    return y * .5

def glocke(f, d=1.4):
    t = _t(d); y = np.zeros(len(t))
    for k, a, z in ((1, 1, 2.4), (2.76, .5, 3.4), (5.4, .3, 5), (8.9, .15, 8)):
        y += a * np.sin(2 * np.pi * f * k * t) * np.exp(-t * z)
    return y * .32

def klavier(f, d=1.1):
    t = _t(d); y = np.zeros(len(t))
    for k, a in ((1, 1), (2, .45), (3, .25), (4, .12)):
        y += a * np.sin(2 * np.pi * f * k * t + .3 * np.sin(2 * np.pi * 5 * t) * 0)
    e = np.exp(-t * 2.8) * (1 - np.exp(-t * 300)); return y * e * .22

def flaeche(f, d):
    t = _t(d); y = np.zeros(len(t))
    for k in range(1, 9):
        y += np.sin(2 * np.pi * f * k * t + k) / k
    e = np.minimum(t / .2, 1) * np.minimum((d - t) / .25, 1); return y * e * .11

def knistern(rng, dauer):
    n = int(dauer * SR); y = (rng.random(n) > .9993) * _rauschen(rng, n) * .35
    return y + _rauschen(rng, n) * .004

def hall(x, rng, anteil=.16, laenge=.55):
    ir = _rauschen(rng, int(laenge * SR)) * np.exp(-_t(laenge) * 8); ir[0] = 0
    n = 1 << int(np.ceil(np.log2(len(x) + len(ir))))
    nass = np.fft.irfft(np.fft.rfft(x, n) * np.fft.rfft(ir, n), n)[:len(x)]
    return x + nass * anteil / (np.abs(nass).max() + 1e-9) * np.abs(x).max()

def legen(puffer, ton, sek, gain=1.0):
    i = int(sek * SR)
    if i >= len(puffer): return
    n = min(len(ton), len(puffer) - i); puffer[i:i + n] += ton[:n] * gain

# ---------------- Stücke ----------------
def _ausgeben(x, name):
    x = np.tanh(x * 1.15); x = x / (np.abs(x).max() + 1e-9) * .88
    n = int(1.8 * SR); x[-n:] *= np.linspace(1, 0, n)          # Ausblenden am Ende
    daten = (x * 32767).astype("<i2")
    with wave.open(str(ORDNER / name), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(daten.tobytes())

def _stueck(rng, bpm, takte, akkorde, bass, stil, name, schwung=.14, tonart=57):
    """Setzt ein Stück aus Schlagzeug, Bass, Akkorden und Melodie zusammen."""
    st = 60 / bpm / 4; dauer = takte * 16 * st + 3
    buf = np.zeros(int(dauer * SR))
    K, S, C, H, HO = kick(rng), snare(rng), klatschen(rng), hat(rng), hat(rng, True)
    def zeit(takt, schritt):
        return (takt * 16 + schritt + (schwung if schritt % 2 else 0)) * st
    pent = [0, 3, 5, 7, 10, 12, 15, 17, 19]                      # Moll-Pentatonik
    pos = 4
    for tkt in range(takte):
        a = akkorde[(tkt // 2) % len(akkorde)]; b = bass[(tkt // 2) % len(bass)]
        schleife = tkt // 8; im = tkt % 8
        schlagzeug = tkt >= 2 if stil != "trap" else tkt >= 2
        voll = tkt >= 4
        # --- Akkorde ---
        if stil == "boombap":
            for s_ in (0, 6, 10):
                for m in a: legen(buf, klavier(_midi(m)), zeit(tkt, s_), .85 if s_ else 1)
        elif stil == "trap":
            if tkt % 2 == 0:
                for m in a: legen(buf, flaeche(_midi(m - 12), 16 * st * 2), zeit(tkt, 0), .6)
            for s_ in (0, 3, 6, 9, 12, 14):
                if rng.random() < .55: legen(buf, glocke(_midi(a[(s_ // 3) % len(a)] + 12), 1.2), zeit(tkt, s_), .7)
        else:
            for s_ in (0, 3, 6, 8, 11, 14):
                for m in a[1:]: legen(buf, zupfen(_midi(m), .5), zeit(tkt, s_), .55)
        # --- Bass ---
        if stil == "trap":
            for s_, rs in ((0, 0), (7, 0), (10, .5), (13, 0)):
                if voll or s_ == 0: legen(buf, bass808(_midi(b), 5 * st, rs), zeit(tkt, s_), 1.0)
        elif stil == "boombap":
            for s_, ok in ((0, 1), (3, im % 2), (7, 1), (10, 1), (14, im == 7)):
                if ok: legen(buf, bass808(_midi(b + (12 if s_ == 14 else 0)), 3 * st, 0), zeit(tkt, s_), .85)
        else:
            for s_, o in ((0, 0), (3, 12), (6, 0), (8, 0), (11, 12), (14, 7)):
                legen(buf, bass808(_midi(b + o), 2.2 * st), zeit(tkt, s_), .8)
        # --- Schlagzeug ---
        if schlagzeug:
            if stil == "trap":
                for s_ in ((0, 10) if not voll else (0, 7, 10, 13) if im != 7 else (0, 3, 7, 10, 13, 15)):
                    legen(buf, K, zeit(tkt, s_), .95)
                legen(buf, S, zeit(tkt, 8), 1.0); legen(buf, C, zeit(tkt, 8), .6)
                for s_ in range(0, 16, 2):
                    legen(buf, H, zeit(tkt, s_), .8 if s_ % 4 == 0 else .5)
                    if voll and rng.random() < .3: legen(buf, H, zeit(tkt, s_) + st / 2, .4)
                if voll and im in (3, 7):
                    for k in range(6): legen(buf, H, zeit(tkt, 12) + k * st / 3, .3 + k * .1)
            else:
                ks = (0, 7, 10) if im % 4 != 3 else (0, 7, 10, 14)
                if stil == "bounce": ks = (0, 6, 8, 11) if im % 4 != 3 else (0, 6, 8, 11, 14)
                for s_ in ks: legen(buf, K, zeit(tkt, s_), 1.0)
                legen(buf, S, zeit(tkt, 4), 1.0); legen(buf, S, zeit(tkt, 12), 1.0)
                if stil == "boombap" and im % 2 == 1: legen(buf, S, zeit(tkt, 15), .25)
                for s_ in range(0, 16, 2): legen(buf, H, zeit(tkt, s_), .85 if s_ % 4 == 0 else .55)
                if voll: legen(buf, HO, zeit(tkt, 14), .5)
                if stil == "bounce":
                    for s_ in (3, 7, 11, 15): legen(buf, H, zeit(tkt, s_), .3)
        # --- Melodie ---
        if tkt >= 2 and (schleife >= 1 or im >= 4):
            for s_ in sorted(rng.choice([0, 3, 6, 8, 10, 11, 14], 3, replace=False)):
                pos = int(np.clip(pos + rng.choice([-2, -1, 0, 1, 2]), 0, len(pent) - 1))
                m = tonart + 12 + pent[pos]
                ton = glocke(_midi(m)) if stil != "bounce" else zupfen(_midi(m), 1.0, 1.4)
                legen(buf, ton, zeit(tkt, s_), .8)
    buf += knistern(rng, dauer) * (.7 if stil == "boombap" else .25)
    return hall(buf, rng, .17)

STUECKE = [
    ("01 Hafenkante", dict(bpm=90, takte=24, stil="boombap", tonart=57,
        akkorde=[[57, 60, 64, 67], [53, 57, 60, 64], [60, 64, 67, 71], [55, 59, 62, 64]], bass=[33, 29, 36, 31], schwung=.17)),
    ("02 Nachtschicht", dict(bpm=140, takte=36, stil="trap", tonart=62,
        akkorde=[[62, 65, 69, 72], [58, 62, 65, 69], [65, 69, 72, 76], [60, 64, 67, 71]], bass=[38, 34, 29, 36], schwung=0)),
    ("03 Sonnendeck", dict(bpm=98, takte=24, stil="bounce", tonart=60,
        akkorde=[[60, 64, 67, 71], [57, 60, 64, 67], [53, 57, 60, 64], [55, 59, 62, 65]], bass=[36, 33, 29, 31], schwung=.2)),
]

# ---------------- Effekte ----------------
def _sfx(rng):
    s = {}
    t = _t(.16); s["graben"] = (np.diff(_rauschen(rng, len(t) + 1)) * np.exp(-t * 32) * .8 + np.sin(2 * np.pi * 95 * t) * np.exp(-t * 38) * .6) * .8
    def ping(f, d=.3, z=9): t = _t(d); return np.sin(2 * np.pi * f * t) * np.exp(-t * z) + .3 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * z * 1.6)
    y = np.zeros(int(.35 * SR)); legen(y, ping(1318), 0); legen(y, ping(1760), .07); s["muenze"] = y * .5
    y = np.zeros(int(.8 * SR))
    for k in range(9): legen(y, ping(1100 + rng.integers(0, 900), .25, 12), k * .055 + rng.random() * .02, .4)
    s["verkauf"] = y
    y = np.zeros(int(1.0 * SR))
    for k, m in enumerate((72, 76, 79, 84, 88)): legen(y, ping(_midi(m), .6, 5), k * .08, .5)
    t = _t(1.0); y += np.diff(_rauschen(rng, len(t) + 1)) * np.exp(-t * 6) * .12 * np.minimum(t * 8, 1)
    s["kiste_auf"] = y
    y = np.zeros(int(.9 * SR))
    legen(y, ping(2500, .35, 11), 0); legen(y, ping(3300, .45, 9), .09); legen(y, ping(1318, .3), .2, .6); s["kauf"] = y * .55
    y = np.zeros(int(1.4 * SR))
    for k, ms in enumerate(((60, 64, 67), (64, 67, 72), (67, 72, 76), (72, 76, 79, 84))):
        for m in ms: legen(y, ping(_midi(m + 12), .8, 3.5), k * .13, .28)
    s["erfolg"] = y
    t = _t(1.8); w = np.diff(_rauschen(rng, len(t) + 1)) * np.sin(np.pi * t / 1.8) ** 2 * .25
    horn = sum(np.sin(2 * np.pi * 98 * k * t) / k for k in range(1, 6)) * np.exp(-((t - .9) / .7) ** 2) * .22
    s["segeln"] = w + horn
    y = np.zeros(int(.8 * SR)); legen(y, ping(2093, .7, 5), 0, .6); legen(y, ping(2794, .6, 6), 0, .3); s["flasche"] = y
    t = _t(.22); s["fehler"] = np.sin(2 * np.pi * np.cumsum(180 - 80 * t / .22) / SR) * np.exp(-t * 9) * .5
    y = np.zeros(int(.5 * SR))
    for k, m in enumerate((76, 81)): legen(y, ping(_midi(m), .3, 8), k * .06, .5)
    s["tier"] = y
    t = _t(.05); s["klick"] = np.sin(2 * np.pi * 1500 * t) * np.exp(-t * 90) * .5
    t = _t(.4); s["kiste_fund"] = (np.sin(2 * np.pi * np.cumsum(300 + 900 * t / .4) / SR) * np.exp(-t * 4) * .4)
    return s

def erzeugen(melde=print):
    """Legt Musik und Effekte im Ordner ton/ ab, falls sie dort noch nicht liegen."""
    ORDNER.mkdir(exist_ok=True)
    marke = ORDNER / f"fertig_{VERSION}.txt"
    if marke.exists(): return
    rng = np.random.default_rng(2024)
    melde("Erzeuge Soundeffekte ...")
    for name, daten in _sfx(rng).items():
        x = np.clip(daten, -1, 1) * .9
        with wave.open(str(ORDNER / f"{name}.wav"), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype("<i2").tobytes())
    for name, p in STUECKE:
        melde(f"Erzeuge Beat: {name[3:]} ...")
        _ausgeben(_stueck(np.random.default_rng(sum(map(ord, name))), name=name, **p), f"{name}.wav")
    marke.write_text("ok")

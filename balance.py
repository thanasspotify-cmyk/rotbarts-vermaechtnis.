"""Simuliert einen fleissigen Spieler und legt die Preise der Überfahrten fest.
Aufruf:  python balance.py [Stunden]   (Standard: 300)"""
import math, sys, re
sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regeln as R

STUNDEN = float(sys.argv[1]) if len(sys.argv) > 1 else 300.0
N = len(R.INSELN)

def haustiere_setzen(s):
    """Nimmt an, dass der Spieler über die Zeit passende Haustiere sammelt."""
    stufe = min(3, s.insel // 8); lv = 1 + s.insel // 3
    wahl = [6, 1, 0, 5, 2, 4, 3]
    s.haustiere = {f"{f}:{stufe}": lv for f in wahl}
    s.ausgeruestet = [f"{f}:{stufe}" for f in wahl[:s.plaetze()]]

def einkommen(s):
    """Erwartetes Gold pro Sekunde."""
    c = s.insel
    hp = [R.haerte(d, c) for d in range(1, 7)]
    w = sum(R.fundwert(d, c) for d in range(1, 7))
    def brueche(p, rate): return rate * 6 / sum(max(1, math.ceil(h / p)) for h in hp)
    p = s.kraft() * (1 + s.krit_chance() * (s.krit_faktor() - 1))
    f = brueche(p, .85 / s.pause())          # 85 % der Zeit wird gegraben
    for _, n, k, t in s.helfer():
        if n: f += brueche(k, n / t)
    if s.lv("kanone"): f += 36 / s.kanonenzeit()
    if not s.lv("moewe"):
        trip = 40 / s.lauftempo()
        f = s.platz() / (s.platz() / f + trip)
    return f * w / 6 * s.verkaufsfaktor() * s.beutefaktor()

def kauf_runde(s):
    while True:
        jetzt = einkommen(s); beste = None
        for u in R.UPGRADES:
            k = u[0]
            if s.lv(k) >= s.grenze(k): continue
            c = s.preis(k)
            if c > s.geld: continue
            s.stufen[k] = s.lv(k) + 1; gewinn = einkommen(s) - jetzt; s.stufen[k] -= 1
            if k in ("detektor", "lupe", "papagei", "kompass", "stiefel") and c < s.geld * .05:
                gewinn = max(gewinn, jetzt * .02)
            if gewinn > 0 and c / gewinn < 3600 and (beste is None or c / gewinn < beste[0]): beste = (c / gewinn, k)
        t = s.schaufel + 1                       # nächste Schaufel
        if t < len(R.SCHAUFELN) and s.insel >= R.SCHAUFELN[t][2] and s.schaufel_preis(t) <= s.geld:
            c = s.schaufel_preis(t); s.schaufel = t; gewinn = einkommen(s) - jetzt; s.schaufel = t - 1
            if gewinn > 0 and (beste is None or c / gewinn < beste[0]): beste = (c / gewinn, "_schaufel")
        if not beste: return
        if beste[1] == "_schaufel": s.schaufel_kaufen()
        else: s.kaufen(beste[1])

gewicht = [(i + 1) ** 1.4 for i in range(N)]
ziel = [STUNDEN * 3600 * g / sum(gewicht) for g in gewicht]

def runden(x):
    e = 10 ** max(0, int(math.log10(max(x, 10))) - 1)
    return int(round(x / e) * e)

def lauf(preise=None, schritte=700):
    s = R.Spiel(laden=False); s.stufen = {}; t = 0; neu = []; stunden = []
    for c in range(N):
        s.insel = c; s.erfolge = [0] * min(len(R.ERFOLGE), int(12 + c * 1.5)); haustiere_setzen(s)
        dt = ziel[c] / schritte
        for i in range(schritte):
            s.geld += einkommen(s) * dt; t += dt
            if i < schritte * .7: kauf_runde(s)
        if c < N - 1:
            if preise is None:
                preis = runden(s.geld); neu.append(preis); s.geld -= preis
            else:
                s.geld = max(0, s.geld - preise[c])
        stunden.append(t / 3600)
        print(f"Insel {c+1:2d}  bis Stunde {t/3600:7.2f}  Gold/s {R.zahl(einkommen(s)):>10}  Schaufel {s.schaufel+1:2d}  Stufen {sum(s.stufen.values())}", flush=True)
    return neu, t / 3600

if __name__ == "__main__":
    preise, h = lauf()
    datei = Path(__file__).with_name('regeln.py')
    txt = datei.read_text(encoding='utf-8')
    txt = re.sub(r"UEBERFAHRT = \[.*?\]", f"UEBERFAHRT = {preise}", txt, flags=re.S)
    datei.write_text(txt, encoding='utf-8')
    print("Gesamtstunden", round(h, 1), "Stufen möglich", sum(u[6] for u in R.UPGRADES))

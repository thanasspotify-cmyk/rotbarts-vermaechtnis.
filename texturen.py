"""Alle Texturen werden hier selbst berechnet (kachelbar, ohne fremde Bilddateien)."""
import numpy as np
from panda3d.core import Texture, SamplerState

rng = np.random.default_rng(11)
GROSS, MITTEL = 1024, 512

def noise(power, sx=1.0, sy=1.0, n=MITTEL):
    """Kachelbares Rauschen zwischen 0 und 1. Grösseres power = weichere Formen."""
    fy = np.fft.fftfreq(n)[:, None] * n * sy
    fx = np.fft.fftfreq(n)[None, :] * n * sx
    f = np.hypot(fx, fy)
    f[0, 0] = 1
    a = np.fft.ifft2(np.fft.fft2(rng.standard_normal((n, n))) / f ** power).real
    lo, hi = np.percentile(a, [1, 99])
    return np.clip((a - lo) / (hi - lo), 0, 1)

def mix(c1, c2, t):
    t = t[..., None]
    return np.array(c1, float) * (1 - t) + np.array(c2, float) * t

def licht(h, staerke, r=2):
    """Streiflicht von links oben aus einer Höhenkarte (Relief und Schatten in den Spalten)."""
    d = (h - np.roll(h, (r, r), (0, 1))) * staerke
    return 1 + d

def kuppeln(n, anzahl, rmin, rmax, farben=None):
    """Zufällige Kiesel: Höhe (0 bis 1, Kuppelform) und Farbe je Kiesel, kachelbar."""
    hoehe = np.zeros((n, n)); farbe = np.ones((n, n, 3)) * .5
    for _ in range(anzahl):
        cx, cy, r = rng.integers(0, n), rng.integers(0, n), rng.uniform(rmin, rmax)
        w = int(r) + 2
        ys = (np.arange(cy - w, cy + w + 1) % n)[:, None]; xs = (np.arange(cx - w, cx + w + 1) % n)[None, :]
        dy, dx = np.arange(-w, w + 1)[:, None], np.arange(-w, w + 1)[None, :]
        q = 1 - (dx * dx * rng.uniform(.8, 1.3) + dy * dy) / (r * r)
        k = np.sqrt(np.clip(q, 0, 1))
        alt = hoehe[ys, xs]; sieger = k > alt
        hoehe[ys, xs] = np.where(sieger, k, alt)
        c = np.array(farben[rng.integers(0, len(farben))]) / 255 * rng.uniform(.88, 1.1) if farben else np.ones(3) * .5
        f = farbe[ys, xs]; farbe[ys, xs] = np.where(sieger[..., None], c, f)
    return hoehe, farbe

def to_tex(img, name):
    n = img.shape[0]
    if name != "wellen":     # kräftigere Farben und mehr Kontrast, damit nichts stumpf wirkt
        g = img.mean(axis=2, keepdims=True); img = g + (img - g) * 1.32
        img = (img - 128) * 1.12 + 128 + 6
    data = np.clip(img, 0, 255).astype(np.uint8)
    t = Texture(name)
    t.setup2dTexture(n, n, Texture.T_unsigned_byte, Texture.F_rgb8)
    t.setRamImageAs(np.ascontiguousarray(data[::-1]).tobytes(), "RGB")
    t.setMinfilter(SamplerState.FT_linear_mipmap_linear)
    t.setMagfilter(SamplerState.FT_linear)
    t.setAnisotropicDegree(16)
    return t

def sand(dunkel, hell, name, kies=0.0):
    n = GROSS
    y, x = np.mgrid[0:n, 0:n] / n
    gross = noise(1.8, n=n); korn = noise(0.18, n=n); mittel = noise(0.9, n=n)
    wellen = np.abs(np.sin(2 * np.pi * (6 * y + 1.5 * x + noise(2.2, n=n) * 7))) ** .7
    h = wellen * .45 * (1 - kies) + korn * .25 + mittel * .3
    farbe = mix(dunkel, hell, np.clip(gross * .55 + mittel * .25 + korn * .2, 0, 1))
    if kies > 0:
        hoehe, kc = kuppeln(n, int(500 * kies), 5, 16, [(120,108,92),(150,136,112),(98,92,86),(170,150,120),(80,86,90)])
        m = (hoehe > .08)[..., None]
        farbe = np.where(m, kc * 255 * (.75 + .5 * mittel[..., None]) * (.55 + .45 * hoehe[..., None]), farbe)
        h = np.where(hoehe > .08, .5 + hoehe * .9, h)
    img = farbe * licht(h, .55 if kies else .38, 2)[..., None]
    z = rng.random((n, n))
    img[z > .9965] *= .62                      # dunkle Mineralkörner
    img[z < .0025] = np.minimum(img[z < .0025] * 1.22, 255)   # glitzernde Körner
    ms = noise(.5, n=n) > .985                 # vereinzelte Muschelsplitter
    img[ms] = np.minimum(img[ms] * 1.18 + 14, 255)
    return to_tex(img, name)

def holz(dunkel, hell, name, bretter=4, astloecher=True):
    n = GROSS
    y, x = np.mgrid[0:n, 0:n]
    maser = noise(1.25, 1.0, 11.0, n)
    verzug = noise(2.0, n=n) * 6
    if astloecher:
        for _ in range(3):
            cx, cy = rng.integers(0, n), rng.integers(0, n)
            d = np.hypot((x - cx) / 1.0, (y - cy) / 2.6)
            verzug += 40 * np.exp(-(d / 16) ** 2)
    ringe = np.abs(np.sin((maser * 22 + verzug) * 1.0)) ** .6
    farbe = mix(dunkel, hell, np.clip(ringe * .55 + noise(1.6, n=n) * .45, 0, 1))
    b = n // bretter
    farbe *= rng.uniform(.8, 1.12, bretter)[x // b][..., None]
    h = ringe * .4 + noise(.3, n=n) * .15
    img = farbe * licht(h, .5, 1)[..., None]
    fuge = (x % b) < 6
    img[fuge] *= .35
    img[((x % b) >= 6) & ((x % b) < 9)] *= 1.12
    for k in range(bretter):                   # Nagelköpfe
        for yy in (70, n - 90):
            cx = k * b + b // 2
            d = np.hypot(x - cx, y - yy); m = d < 7
            img[m] = np.array(dunkel) * .45 + 30 * (1 - d[m, None] / 7)
    return to_tex(img, name)

def rinde(name):
    n = GROSS
    y, x = np.mgrid[0:n, 0:n]
    wulst = np.abs(np.sin(y * 2 * np.pi * 14 / n + noise(1.8, n=n) * 5)) ** .8
    risse = noise(1.1, 6.0, 1.0, n)
    farbe = mix((70, 52, 36), (150, 122, 86), np.clip(wulst * .5 + noise(1.4, n=n) * .5, 0, 1))
    img = farbe * licht(wulst * .6 + risse * .4, .75, 2)[..., None]
    img[risse < .12] *= .55
    return to_tex(img, name)

def stein(name):
    n = GROSS
    hoehe, farbe = kuppeln(n, 650, 14, 42, [(104,108,106),(138,134,124),(86,92,96),(150,146,134),(118,112,100)])
    fuge = noise(1.2, n=n)
    img = farbe * 255 * (.8 + .4 * noise(1.3, n=n)[..., None])
    img = img * licht(hoehe * 1.4 + noise(.4, n=n) * .15, .9, 3)[..., None]
    img *= (.3 + .7 * np.clip(hoehe * 3, 0, 1))[..., None]      # dunkle Fugen
    moos = (noise(1.5, n=n) > .8) & (hoehe > .1)
    img[moos] = img[moos] * .6 + np.array([40, 70, 28]) * .4
    return to_tex(img, name)

def anstrich(farbe, name):
    """Verwitterter Anstrich auf Mauerwerk mit Ausbesserungen."""
    n = MITTEL
    y, x = np.mgrid[0:n, 0:n]
    reihe = y // 64
    fuge = ((y % 64) < 4) | (((x + (reihe % 2) * 64) % 128) < 4)
    rau = noise(.9, n=n); fleck = noise(1.8, n=n)
    img = np.array(farbe, float) * (.82 + .3 * fleck)[..., None]
    img *= licht(rau * .5 + fuge * -.8, .6, 1)[..., None]
    img[fuge] *= .78
    abgeplatzt = (noise(1.4, n=n) > .93)
    img[abgeplatzt] = img[abgeplatzt] * .45 + np.array([140, 128, 110]) * .55
    return to_tex(img, name)

def stoff(farbe, name, falten=.35, samt=False):
    n = MITTEL
    y, x = np.mgrid[0:n, 0:n]
    webart = np.sin(x * np.pi / 3) * np.sin(y * np.pi / 3)
    f = noise(1.3, 1.0, 4.0, n)
    g = (.82 + falten * (f - .5) + .06 * webart + .1 * noise(.5, n=n))
    img = np.array(farbe, float) * g[..., None]
    if samt: img = img + 14 * noise(.3, n=n)[..., None]
    return to_tex(img, name)

def segel(name):
    n = MITTEL
    y, x = np.mgrid[0:n, 0:n]
    webart = np.sin(x * np.pi / 2) * np.sin(y * np.pi / 2)
    img = mix((190, 176, 146), (232, 222, 196), noise(1.4, n=n)) * (.95 + .05 * webart)[..., None]
    img *= (1 - .35 * noise(2.0, n=n) * (y / n))[..., None]    # Wasserflecken unten
    for k in range(1, 4):
        img[np.abs(y - k * n // 4) < 2] *= .62                    # Nähte
    for cx, cy in ((120, 150), (380, 340)):                       # Flicken
        m = (np.abs(x - cx) < 40) & (np.abs(y - cy) < 34)
        img[m] = img[m] * .8 + np.array([150, 110, 80]) * .2
        rand = m & ((np.abs(x - cx) > 36) | (np.abs(y - cy) > 30)); img[rand] *= .6
    return to_tex(img, name)

def haut(name):
    n = MITTEL
    img = mix((214, 156, 120), (236, 186, 148), noise(1.5, n=n))
    img = img * (1 + .05 * (noise(.25, n=n) - .5))[..., None]
    poren = rng.random((n, n)) > .993
    img[poren] *= .82
    img[:, :, 0] = np.minimum(img[:, :, 0] * (1 + .06 * noise(1.8, n=n)), 255)
    return to_tex(img, name)

def metall(dunkel, hell, name, gold=False):
    n = MITTEL
    y, x = np.mgrid[0:n, 0:n]
    gebuerstet = noise(.6, 24.0, 1.0, n)
    verlauf = .5 + .5 * np.sin(x / n * 2 * np.pi * 3 + noise(2.5, n=n) * 3)
    t = np.clip(gebuerstet * .35 + verlauf * .65, 0, 1)
    img = mix(dunkel, hell, t)
    kratzer = noise(.9, 1.0, 30.0, n) > .93
    img[kratzer] = np.minimum(img[kratzer] * 1.25 + 14, 255)
    if gold: img *= (.92 + .16 * noise(1.8, n=n))[..., None]
    return to_tex(img, name)

def blatt(name):
    n = MITTEL
    y, x = np.mgrid[0:n, 0:n] / n
    adern = np.abs(np.sin(np.pi * (x * 22 + np.abs(y - 0.5) * 16)))
    img = mix((24, 82, 36), (112, 170, 60), np.clip(adern * .45 + noise(1.5, n=n) * .6, 0, 1))
    img *= licht(adern * .4, .5, 1)[..., None]
    img[np.abs(y - 0.5) < 0.022] = (158, 176, 84)
    return to_tex(img, name)

def _erzeuge():
    t = {
        "strand": sand((204, 168, 112), (248, 224, 168), "strand"),
        "holz": holz((70, 42, 22), (166, 114, 66), "holz"),
        "stamm": rinde("stamm"),
        "stein": stein("stein"),
        "rot": anstrich((184, 52, 60), "rot"),
        "weiss": anstrich((238, 232, 216), "weiss"),
        "blatt": blatt("blatt"),
        "hemd": stoff((240, 236, 222), "hemd", .25),
        "hose": stoff((48, 74, 112), "hose"),
        "haut": haut("haut"),
        "hut": stoff((180, 56, 74), "hut"),
        "leder": stoff((100, 66, 40), "leder", .5),
        "krabbe": stoff((214, 72, 44), "krabbe", .5),
        "metall": metall((92, 102, 112), (206, 216, 224), "metall"),
        "dunkel": stoff((30, 40, 46), "dunkel"),
        "licht": stoff((255, 224, 120), "licht", .1),
        "mantel": stoff((140, 28, 40), "mantel", .6, True),
        "schwarz": stoff((30, 28, 34), "schwarz", .4),
        "gold": metall((150, 100, 24), (255, 218, 110), "gold", True),
        "bart": stoff((62, 40, 28), "bart", .7),
        "segel": segel("segel"),
        "gruen": stoff((44, 164, 76), "gruen", .5),
        "affe": stoff((118, 78, 48), "affe", .8),
        "geist": stoff((150, 255, 220), "geist", .3),
    }
    schichten = [((204,168,112),(248,224,168),0), ((184,146,96),(228,192,134),0), ((148,110,70),(194,156,108),.25),
                 ((110,82,60),(158,124,96),.5), ((84,74,68),(132,116,106),.75), ((54,66,76),(100,114,124),1.0)]
    for i, (a, b, k) in enumerate(schichten):
        t[f"tiefe{i+1}"] = sand(a, b, f"tiefe{i+1}", k)
    t["wellen"] = to_tex(np.dstack([noise(1.7, n=MITTEL) * 255] * 3), "wellen")
    return t


VERSION = "v4"

def _filter(t):
    t.setMinfilter(SamplerState.FT_linear_mipmap_linear)
    t.setMagfilter(SamplerState.FT_linear)
    t.setAnisotropicDegree(16)
    return t

def alle():
    """Beim ersten Start berechnen und im Ordner texturen_cache ablegen, danach nur noch laden."""
    from pathlib import Path
    from panda3d.core import Filename
    ordner = Path(__file__).with_name("texturen_cache")
    namen = ["strand","holz","stamm","stein","rot","weiss","blatt","hemd","hose","haut","hut","leder","krabbe","metall",
             "dunkel","licht","mantel","schwarz","gold","bart","segel","gruen","affe","geist","wellen"] + [f"tiefe{i}" for i in range(1, 7)]
    pfad = lambda n: ordner / f"{VERSION}_{n}.png"
    if all(pfad(n).exists() for n in namen):
        try:
            t = {}
            for n in namen:
                tex = Texture(n)
                if not tex.read(Filename.fromOsSpecific(str(pfad(n)))): raise OSError(n)
                t[n] = _filter(tex)
            return t
        except OSError:
            pass
    t = _erzeuge()
    try:
        ordner.mkdir(exist_ok=True)
        for n, tex in t.items():
            tex.write(Filename.fromOsSpecific(str(pfad(n))))
    except OSError:
        pass
    return t

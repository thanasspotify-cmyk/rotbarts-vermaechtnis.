"""Oberfläche, Menü, Einstellungen, Ton und Haustiere für 'Rotbarts Vermächtnis'."""
import json, math, os, random, sys
from pathlib import Path
import numpy as np
from direct.gui import DirectGuiGlobals as DGG
from direct.gui.DirectGui import DirectButton, DirectEntry, DirectFrame, DirectSlider
from direct.gui.OnscreenText import OnscreenText
from panda3d.core import AntialiasAttrib, Filename, TextNode, Texture, Vec3, WindowProperties
import traceback, time
import formen, klang, regeln, spotify, update

GOLD = (1, .82, .42, 1); WEISS = (1, 1, 1, 1); GRAU = (.62, .7, .86, 1); DUNKEL = (.05, .08, .17, .94)
PANEL = (.08, .13, .26, 1); KNOPF = (.17, .3, .5, 1); KNOPF_AN = (.95, .72, .25, 1); KNOPF_GRAU = (.25, .28, .36, 1)
GRUEN = (.25, .62, .38, 1)
TABS = ["Upgrades", "Schaufeln", "Kisten", "Haustiere", "Erfolge", "Musik", "Einstellungen"]
import pfade
EINST_DATEI = pfade.datei("einstellungen.json")
TAGE = [
 ("Tag", dict(amb=(.50, .57, .72), sonne=(1.5, 1.28, 1.0), dir=(.30, .55, .78), nebel=(.70, .83, .96), dichte=.0040, fackel=.0,
              zen=(.18, .42, .90), hor=(.80, .91, 1.0), stern=0.0, scheibe=(1.7, 1.5, 1.1), rad=.05, glow=(.9, .75, .4), wolken=1.0,
              flach=(.08, .60, .68), tief=(.02, .30, .52), fern=(.55, .78, .95), schaum=(.92, .98, 1.0), spec=(1., 1., .92))),
 ("Abend", dict(amb=(.46, .38, .50), sonne=(1.3, .72, .42), dir=(.30, .90, .22), nebel=(.85, .52, .42), dichte=.0055, fackel=.6,
                zen=(.16, .18, .45), hor=(1.0, .55, .30), stern=.25, scheibe=(1.8, .85, .45), rad=.07, glow=(1., .5, .25), wolken=.6,
                flach=(.18, .42, .55), tief=(.05, .16, .33), fern=(.80, .45, .38), schaum=(1., .85, .7), spec=(1., .6, .35))),
 ("Nacht", dict(amb=(.23, .28, .46), sonne=(.38, .47, .72), dir=(.34, 1.0, .17), nebel=(.06, .11, .21), dichte=.0070, fackel=1.0,
                zen=(.008, .012, .045), hor=(.075, .13, .25), stern=1.0, scheibe=(.98, .96, .86), rad=.034, glow=(.35, .45, .65), wolken=0.,
                flach=(.03, .19, .25), tief=(.008, .035, .09), fern=(.075, .13, .25), schaum=(.45, .62, .75), spec=(.75, .85, 1.))),
]

class Oberflaeche:
    # ---------------------------------------------------------------- Fehlerschutz
    def fehler_log(self):
        """Ein Fehler beendet das Spiel nicht mehr, sondern landet in fehler.log (im Datenordner)."""
        try:
            self._fehler_n = getattr(self, "_fehler_n", 0) + 1
            if self._fehler_n <= 30:
                with open(pfade.daten_ordner() / "fehler.log", "a", encoding="utf-8") as f:
                    f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + "Version " + update.lokale_version() + "\n" + traceback.format_exc() + "\n")
            self.s.log = "Ein Fehler ist aufgetreten, das Spiel läuft weiter (Datei fehler.log)."
        except Exception:
            pass

    def sicher(self, f):
        def g(*a, **k):
            try: return f(*a, **k)
            except Exception: self.fehler_log()
        return g

    def accept(self, event, method, extraArgs=[]):
        return super().accept(event, self.sicher(method), extraArgs)

    # ---------------------------------------------------------------- Grafikstufe
    def setze_grafik(self, i):
        i = int(i) % 3; self.einst["grafik"] = i
        self.render.setAntialias(AntialiasAttrib.MMultisample if i else AntialiasAttrib.MNone)
        if i == 0: self.sonne_licht.setShadowCaster(False)
        else:
            g = 1024 if i == 1 else 2048
            self.sonne_licht.setShadowCaster(True, g, g); self.sonne_licht.setCameraMask(self.schatten_maske)
        self.speichere_einstellungen()
        self.fackeln_schalten()

    def fackeln_schalten(self):
        """Fackellichter, die gerade nichts beitragen (Tag), werden ganz abgeschaltet: das spart viel Rechenzeit."""
        aus = self.fackel_faktor <= .01
        if aus == (not self.fackel_an[0]): return
        for k, n in enumerate(self.fackel_n):
            if aus: self.render.clearLight(n)
            else: self.render.setLight(n)
            self.fackel_an[k] = not aus

    # ---------------------------------------------------------------- Einstellungen
    def lade_einstellungen(self):
        self.einst = {"musik": .45, "effekte": .8, "maus": 1.0, "fov": 88, "tag": 0, "quelle": 0, "grafik": 1}
        try: self.einst.update(json.loads(EINST_DATEI.read_text(encoding="utf-8")))
        except (OSError, ValueError, TypeError): pass

    def speichere_einstellungen(self):
        try: EINST_DATEI.write_text(json.dumps(self.einst), encoding="utf-8")
        except OSError: pass

    # ---------------------------------------------------------------- Grundbausteine
    def rundtex(self, w, h, r=.04):
        key = (round(w, 2), round(h, 2))
        if key in self._rtex: return self._rtex[key]
        dichte = 220; px, py = max(8, int(w*dichte)), max(8, int(h*dichte)); rp = min(r*dichte, py/2 - 1, px/2 - 1)
        x = np.arange(px)[None, :] + .5; y = np.arange(py)[:, None] + .5
        qx = np.abs(x - px/2) - (px/2 - rp); qy = np.abs(y - py/2) - (py/2 - rp)
        sd = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - rp
        alpha = np.clip(.5 - sd, 0, 1)
        grad = (1.0 - .16*(y/py)) * np.ones_like(x)
        grad = grad + .10*np.clip(1 - sd.__abs__()/3.0, 0, 1) * (sd < 0)       # heller Rand
        bild = np.zeros((py, px, 4), np.float32)
        bild[..., 0] = bild[..., 1] = bild[..., 2] = np.clip(grad, 0, 1); bild[..., 3] = alpha
        bild = bild[::-1]                                                        # Textur-Ursprung ist unten
        daten = (bild[..., [2, 1, 0, 3]] * 255).astype(np.uint8)
        t = Texture(); t.setup2dTexture(px, py, Texture.T_unsigned_byte, Texture.F_rgba8); t.setRamImage(daten.tobytes())
        t.setMinfilter(Texture.FT_linear); t.setMagfilter(Texture.FT_linear)
        self._rtex[key] = t; return t

    def panel(self, parent, x0, x1, z0, z1, farbe=PANEL, rand=None):
        f = DirectFrame(parent=parent, frameSize=(x0, x1, z0, z1), frameTexture=self.rundtex(x1-x0, z1-z0), frameColor=rand or farbe, relief=DGG.FLAT)
        if rand:
            e = .010
            DirectFrame(parent=f, frameSize=(x0+e, x1-e, z0+e, z1-e), frameTexture=self.rundtex(x1-x0-2*e, z1-z0-2*e), frameColor=farbe, relief=DGG.FLAT)
        return f

    def f4(self, c):
        h = tuple(min(1, v + .13) for v in c[:3]) + (c[3],); d = tuple(v*.8 for v in c[:3]) + (c[3],)
        return (c, d, h, tuple(v*.6 for v in c[:3]) + (c[3],))

    def faerbe(self, b, c):
        if self._fc.get(id(b)) != c: self._fc[id(b)] = c; b["frameColor"] = self.f4(c)

    def knopf(self, parent, x0, x1, z0, z1, cmd, args=(), farbe=KNOPF, text="", scale=.042, fg=WEISS):
        b = DirectButton(parent=parent, frameSize=(x0, x1, z0, z1), frameTexture=self.rundtex(x1-x0, z1-z0), relief=DGG.FLAT,
                         frameColor=self.f4(farbe), command=self.sicher(cmd), extraArgs=list(args), pressEffect=0, rolloverSound=None,
                         clickSound=self.sfx.get("klick"), text="", text_scale=scale)
        self._fc[id(b)] = farbe
        if text: self.text(b, text, ((x0+x1)/2, (z0+z1)/2 - scale*.3), scale, fg, TextNode.ACenter)
        return b

    def text(self, parent, text, pos, scale=.04, fg=WEISS, align=TextNode.ALeft, **kw):
        return OnscreenText(parent=parent, text=text, pos=pos, scale=scale, fg=fg, align=align, mayChange=True, **kw)

    def setze(self, t, text, fg=None):
        if self._txt.get(id(t)) != (text, fg):
            self._txt[id(t)] = (text, fg); t.setText(text)
            if fg: t["fg"] = fg

    def balken(self, parent, x0, x1, z, h, farbe):
        DirectFrame(parent=parent, frameSize=(x0, x1, z, z+h), frameColor=(0, 0, 0, .45))
        f = DirectFrame(parent=parent, frameSize=(0, 1, z, z+h), frameColor=farbe, pos=(x0, 0, 0))
        f.setScale(x1-x0, 1, 1); f.setSx(.001); f.setPythonTag("breite", x1-x0); return f

    def fuelle(self, b, anteil):
        b.setSx(max(.001, min(1, anteil)) * b.getPythonTag("breite"))

    def ton(self, name, laut=1.0):
        s = self.sfx.get(name)
        if s: s.setVolume(laut * self.einst["effekte"]); s.play()

    # ---------------------------------------------------------------- Ton und Musik
    def baue_klang(self):
        self.upd = update.Aktualisierer(); self.upd.pruefen(); self.spot = spotify.Spotify(); self.sfx = {}; self.lieder = []; self.lied = -1; self.lied_name = "-"; self.musik_an = None
        try:
            klang.erzeugen(lambda m: print(m))
            for p in sorted(klang.ORDNER.glob("*.wav")):
                if p.stem[:2].isdigit(): self.lieder.append((p.stem[3:], self.loader.loadMusic(Filename.fromOsSpecific(str(p)).getFullpath())))
                else: self.sfx[p.stem] = self.loader.loadSfx(Filename.fromOsSpecific(str(p)).getFullpath())
            eigen = Path(__file__).with_name("musik")
            eigen.mkdir(exist_ok=True)
            for p in sorted(eigen.iterdir()):
                if p.suffix.lower() in (".ogg", ".wav", ".mp3", ".flac"):
                    self.lieder.append((p.stem, self.loader.loadMusic(Filename.fromOsSpecific(str(p)).getFullpath())))
        except Exception as e:
            print("Ton nicht verfügbar:", e)

    def naechstes_lied(self):
        if not self.lieder: return
        if self.musik_an: self.musik_an.stop()
        self.lied = (self.lied + 1) % len(self.lieder)
        self.lied_name, self.musik_an = self.lieder[self.lied]
        self.musik_an.setVolume(self.einst["musik"]); self.musik_an.play()

    def musik_schritt(self):
        if self.einst["quelle"] == 1: return
        if not self.lieder: return
        if self.musik_an is None or self.musik_an.status() != 2:      # 2 = spielt
            if self.musik_an is not None and self.musik_an.status() == 2: return
            self.naechstes_lied()
        else: self.musik_an.setVolume(self.einst["musik"])

    # ---------------------------------------------------------------- Tageszeit
    def setze_tageszeit(self, i):
        self.einst["tag"] = i % len(TAGE); d = TAGE[self.einst["tag"]][1]
        self.amb.setColor((*d["amb"], 1)); self.sonne_licht.setColor((*d["sonne"], 1))
        r = Vec3(*d["dir"]); r.normalize(); self.sonne_n.setPos(r*34); self.sonne_n.lookAt(0, 0, 0)
        self.nebel.setColor(*d["nebel"]); self.nebel.setExpDensity(d["dichte"])
        self.fackel_faktor = d["fackel"]; self.fackeln_schalten()
        for n, k in (("h_zen", "zen"), ("h_hor", "hor"), ("h_scheibe", "scheibe"), ("h_glow", "glow")):
            self.himmel.setShaderInput(n, Vec3(*d[k]))
        self.himmel.setShaderInput("h_dir", r)
        self.himmel.setShaderInput("h_par", Vec3(d["stern"], d["rad"], d["wolken"]))
        for n, k in (("c_flach", "flach"), ("c_tief", "tief"), ("c_fern", "fern"), ("c_schaum", "schaum"), ("c_spec", "spec")):
            self.meer.setShaderInput(n, Vec3(*d[k]))
        self.meer.setShaderInput("h_dir", r)
        self.speichere_einstellungen()

    # ---------------------------------------------------------------- HUD
    def baue_gui(self):
        schrift = None
        for p in ("C:/Windows/Fonts/segoeui.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf",
                  "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
            if os.path.exists(p):
                schrift = self.loader.loadFont(Filename.fromOsSpecific(p).getFullpath()); break
        if schrift: schrift.setPixelsPerUnit(90); TextNode.setDefaultFont(schrift)
        self._fc = {}; self._rtex = {}
        a = self.a2dTopLeft
        self.panel(a, .03, .98, -.43, -.03, DUNKEL, (.9, .7, .3, .9))
        self.text(a, "GOLD", (.09, -.10), .032, GRAU)
        self.t_gold = self.text(a, "", (.09, -.19), .075, GOLD)
        self.t_sack = self.text(a, "", (.09, -.255), .036, WEISS)
        self.b_sack = self.balken(a, .09, .92, -.285, .018, (.35, .8, .5, 1))
        self.t_insel = self.text(a, "", (.09, -.335), .036, WEISS)
        self.t_karte = self.text(a, "", (.09, -.385), .031, GRAU)
        r = self.a2dTopRight
        self.panel(r, -.98, -.03, -.43, -.03, DUNKEL, (.9, .7, .3, .9))
        self.t_schaufel = self.text(r, "", (-.93, -.10), .04, GOLD)
        self.t_kraft = self.text(r, "", (-.93, -.165), .031, WEISS)
        self.t_pets = self.text(r, "", (-.93, -.225), .031, GRAU)
        self.t_inventar = self.text(r, "", (-.93, -.285), .031, GRAU)
        self.t_musik = self.text(r, "", (-.93, -.395), .027, GRAU)
        u = self.a2dBottomCenter
        self.panel(u, -1.05, 1.05, .03, .27, DUNKEL, (.9, .7, .3, .75))
        self.t_log = self.text(u, "", (0, .185), .041, WEISS, TextNode.ACenter, wordwrap=50)
        self.t_tipp = self.text(u, "", (0, .09), .042, GOLD, TextNode.ACenter)
        self.panel(self.a2dBottomLeft, .03, .74, .03, .13, DUNKEL, None)
        self.text(self.a2dBottomLeft, "Tab: Menü   E / Klick: benutzen   Shift: rennen", (.07, .062), .028, GRAU)
        self.panel(self.a2dBottomRight, -.5, -.03, .03, .13, DUNKEL, None)
        self.text(self.a2dBottomRight, "V: Ansicht   F11: Vollbild", (-.46, .062), .028, GRAU)
        self.kreuz = OnscreenText(text="+", pos=(0, -.015), scale=.06, fg=(1, 1, 1, .8), mayChange=False)
        self.baue_menue()
        self.baue_beute()

    # ---------------------------------------------------------------- Menü
    def baue_menue(self):
        self.menue_offen = False; self.menue_tab = 0; self.up_kat = 0; self.pet_seite = 0; self.erf_seite = 0
        self.loesch_bis = 0.0
        m = self.menue = DirectFrame(parent=self.aspect2d, frameColor=(0, 0, 0, .55), frameSize=(-3, 3, -1.3, 1.3), state=DGG.NORMAL)
        m.setBin("gui-popup", 30)
        self.panel(m, -1.57, 1.57, -.9, .9, DUNKEL, (.9, .7, .3, 1))
        self.text(m, "Rotbarts Vermächtnis", (-1.5, .80), .06, GOLD)
        self.t_mgold = self.text(m, "", (1.5, .80), .05, GOLD, TextNode.ARight)
        self.t_mlog = self.text(m, "", (0, -.845), .034, WEISS, TextNode.ACenter)
        self.tabknoepfe = [self.knopf(m, -1.5 + i*.43, -1.5 + i*.43 + .41, .58, .70, self.tab_waehlen, [i], text=n, scale=.037) for i, n in enumerate(TABS)]
        self.seiten = [DirectFrame(parent=m, frameColor=(0, 0, 0, 0)) for _ in TABS]
        self.baue_s_upgrades(self.seiten[0]); self.baue_s_schaufeln(self.seiten[1]); self.baue_s_kisten(self.seiten[2])
        self.baue_s_tiere(self.seiten[3]); self.baue_s_erfolge(self.seiten[4]); self.baue_s_musik(self.seiten[5]); self.baue_s_einst(self.seiten[6])
        m.hide()

    def zeile(self, parent, x0, x1, z1, h, cmd, args=(), links=.035, rechts=.035, gross=.04, klein=.028):
        z0 = z1 - h
        k = self.knopf(parent, x0, x1, z0, z1, cmd, args)
        z = {"k": k}
        z["l"] = self.text(k, "", (x0 + links, z1 - gross*1.05 - .012), gross, WEISS)
        z["u"] = self.text(k, "", (x0 + links, z0 + .014), klein, GRAU)
        z["r"] = self.text(k, "", (x1 - rechts, (z0+z1)/2 - gross*.3), gross, GOLD, TextNode.ARight)
        return z

    def setze_zeile(self, z, l, u, r, farbe, rfg=GOLD):
        self.setze(z["l"], l); self.setze(z["u"], u); self.setze(z["r"], r, rfg); self.faerbe(z["k"], farbe)

    # --- Upgrades
    def baue_s_upgrades(self, p):
        self.katknoepfe = [self.knopf(p, -1.5 + i*.76, -1.5 + i*.76 + .72, .44, .54, self.kat_waehlen, [i], text=n, scale=.036) for i, n in enumerate(regeln.KATEGORIEN)]
        self.up_zeilen = [self.zeile(p, -1.5, 1.5, .39 - i*.125, .115, self.kauf, [i]) for i in range(6)]
        self.t_stats = self.text(p, "", (-1.45, -.46), .033, GRAU, wordwrap=90)

    def kat_waehlen(self, i): self.up_kat = i

    def aktual_upgrades(self):
        s = self.s; laden = self.ort() == "laden"
        for k, b in enumerate(self.katknoepfe): self.faerbe(b, KNOPF_AN if k == self.up_kat else KNOPF)
        for n, e in enumerate(regeln.UPGRADES[self.up_kat*6:self.up_kat*6 + 6]):
            key = e[0]; lv = s.lv(key); frei = s.grenze(key)
            if lv >= e[6]: preis, ok, rf = "Maximum", False, GRUEN
            elif lv >= frei: preis, ok, rf = "spätere Insel", False, GRAU
            else: preis = regeln.zahl(s.preis(key)); ok = s.geld >= s.preis(key); rf = GOLD if ok else (1, .5, .5, 1)
            self.setze_zeile(self.up_zeilen[n], f"{e[2]}   Stufe {lv}/{e[6]}", e[3], preis, KNOPF if ok and laden else KNOPF_GRAU, rf)
        st = (f"Grabkraft {regeln.zahl(s.kraft())}   ·   Pause {s.pause():.2f} s   ·   Volltreffer {s.krit_chance()*100:.0f}% (x{s.krit_faktor():.1f})   ·   "
              f"Seesack {s.platz()}   ·   Tempo {s.lauftempo():.1f}\nVerkauf x{s.verkaufsfaktor():.1f}   ·   Flaschenchance {s.flaschen_chance(3)*100:.1f}% (Tiefe 3)   ·   "
              f"Kistenchance {s.kisten_chance(3)*100:.1f}% (Tiefe 3)   ·   Tiefer graben = mehr Wert und bessere Kisten")
        self.setze(self.t_stats, st if laden else "Kaufen geht nur am Händlerstand (links im Lager).\n" + st)

    # --- Schaufeln
    def baue_s_schaufeln(self, p):
        self.sch_zeilen = []
        for t in range(len(regeln.SCHAUFELN)):
            c, r = divmod(t, 8)
            self.sch_zeilen.append(self.zeile(p, -1.5 + c*1.52, -1.5 + c*1.52 + 1.48, .50 - r*.1, .092, self.schaufel_klick, [t], gross=.036, klein=.025))
        self.t_sinfo = self.text(p, "", (-1.45, -.35), .033, GRAU, wordwrap=90)

    def schaufel_klick(self, t):
        if self.ort() != "laden": self.s.log = "Schaufeln gibt es nur am Händlerstand."; self.ton("fehler"); return
        if t == self.s.schaufel + 1: self.s.schaufel_kaufen(); self.s.speichern()

    def aktual_schaufeln(self):
        s = self.s; laden = self.ort() == "laden"
        for t, (name, f, ab, tex, farbe, glanz) in enumerate(regeln.SCHAUFELN):
            z = self.sch_zeilen[t]; kraft = regeln.SCHAUFEL_FAKTOR ** t
            info = f"Kraft x{regeln.zahl(kraft)}  ·  ab Insel {ab + 1}"
            if t <= s.schaufel: self.setze_zeile(z, name, info, "AKTIV" if t == s.schaufel else "im Besitz", (.2, .45, .3, 1) if t == s.schaufel else KNOPF_GRAU, GRUEN if t == s.schaufel else GRAU)
            elif t == s.schaufel + 1:
                if s.insel < ab: self.setze_zeile(z, name, info, f"ab Insel {ab + 1}", KNOPF_GRAU, GRAU)
                else:
                    ok = s.geld >= s.schaufel_preis(t)
                    self.setze_zeile(z, name, info, regeln.zahl(s.schaufel_preis(t)), KNOPF if ok and laden else KNOPF_GRAU, GOLD if ok else (1, .5, .5, 1))
            else: self.setze_zeile(z, "???", info, "gesperrt", (.13, .16, .24, 1), GRAU)
        self.setze(self.t_sinfo, f"Aktuell: {regeln.SCHAUFELN[s.schaufel][0]} (Kraft x{regeln.zahl(regeln.SCHAUFEL_FAKTOR**s.schaufel)}).\n"
                    "Die nächste Schaufel kaufst du hier mit einem Klick. Seltene Kisten enthalten manchmal sogar eine Schaufel.")

    # --- Kisten
    def baue_s_kisten(self, p):
        self.kis_zeilen = []
        for r in range(len(regeln.KISTEN)):
            z1 = .50 - r*.15; z = {}
            z["k"] = self.panel(p, -1.5, .26, z1 - .135, z1, PANEL, regeln.KISTEN_FARBEN[r] + (1,))
            z["l"] = self.text(z["k"], "", (-1.44, z1 - .052), .042, regeln.KISTEN_FARBEN[r] + (1,))
            z["u"] = self.text(z["k"], "", (-1.44, z1 - .108), .027, GRAU)
            z["kauf"] = self.knopf(p, .31, .75, z1 - .135, z1, self.kiste_kaufen, [r]); z["kt"] = self.text(z["kauf"], "", (.53, z1 - .08), .036, GOLD, TextNode.ACenter)
            z["auf"] = self.knopf(p, .79, 1.13, z1 - .135, z1, self.kiste_auf, [r], text="Öffnen", scale=.036)
            z["alle"] = self.knopf(p, 1.17, 1.5, z1 - .135, z1, self.kiste_auf, [r, True], text="Alle", scale=.036)
            self.kis_zeilen.append(z)
        self.panel(p, -1.5, 1.5, -.80, -.30, (.04, .07, .15, 1), (.5, .4, .2, 1))
        self.text(p, "Letzte Beute", (-1.44, -.36), .033, GRAU)
        self.t_beute_k = self.text(p, "Öffne eine Kiste, um zu sehen, was drin ist.", (0, -.50), .045, GOLD, TextNode.ACenter, wordwrap=60)

    def kiste_kaufen(self, r):
        if self.ort() != "laden": self.s.log = "Kisten gibt es nur am Händlerstand."; self.ton("fehler"); return
        self.s.kiste_kaufen(r); self.s.speichern()

    def kiste_auf(self, r, alle=False):
        s = self.s; n = 0; gold0 = s.geld; tiere = []; schaufel0 = s.schaufel
        while s.kisten[r] > 0 and (alle or n < 1) and n < 200:
            res = s.kiste_oeffnen(r); n += 1
            if res and res["pet"]: tiere.append(regeln.pet_name(res["pet"]))
            if not alle and res: self.beute_zeigen(r, res["zeilen"]); break
        if not n: self.ton("fehler"); return
        if alle:
            zeilen = [f"{n} x {regeln.KISTEN[r][0]} geöffnet:  +{regeln.zahl(s.geld - gold0)} {regeln.MUENZE}"]
            if tiere: zeilen.append("Haustiere: " + ", ".join(tiere[:6]) + (" ..." if len(tiere) > 6 else ""))
            if s.schaufel > schaufel0: zeilen.append(f"Neue Schaufel: {regeln.SCHAUFELN[s.schaufel][0]}!")
            self.beute_zeigen(r, zeilen)
        self.ton("kiste_auf"); self.s.speichern()

    def baue_beute(self):
        self.beute_zeit = 0.0
        self.beute = self.panel(self.aspect2d, -.8, .8, -.2, .25, DUNKEL, (1, .85, .4, 1)); self.beute.setBin("gui-popup", 40)
        self.t_beute = self.text(self.beute, "", (0, .1), .06, GOLD, TextNode.ACenter, wordwrap=26)
        self.beute.hide()

    def beute_zeigen(self, r, zeilen):
        txt = "\n".join(zeilen); self.setze(self.t_beute_k, txt)

    def aktual_kisten(self):
        s = self.s; laden = self.ort() == "laden"
        for r, z in enumerate(self.kis_zeilen):
            name, _, goldf, petc, schc = regeln.KISTEN[r]
            self.setze(z["l"], f"{name}   x{s.kisten[r]}"); self.setze(z["u"], f"Haustier {petc*100:.0f}%  ·  Schaufel {schc*100:.0f}%  ·  Gold ca. {regeln.zahl(s.einheit()*goldf)}")
            ok = s.geld >= s.kisten_preis(r); self.faerbe(z["kauf"], KNOPF if ok and laden else KNOPF_GRAU)
            self.setze(z["kt"], f"Kaufen: {regeln.zahl(s.kisten_preis(r))}", GOLD if ok else (1, .5, .5, 1))
            self.faerbe(z["auf"], KNOPF_AN if s.kisten[r] else KNOPF_GRAU); self.faerbe(z["alle"], KNOPF if s.kisten[r] > 1 else KNOPF_GRAU)

    # --- Haustiere
    def baue_s_tiere(self, p):
        self.t_thead = self.text(p, "", (-1.45, .44), .036, WEISS)
        self.knopf(p, .78, 1.5, .40, .52, self.beste_tiere, text="Beste ausrüsten", scale=.036)
        self.tier_karten = []
        for i in range(12):
            c, r = i % 4, i // 4; x0 = -1.5 + c*.76; z1 = .35 - r*.33; z = {}
            z["k"] = self.knopf(p, x0, x0 + .72, z1 - .30, z1, self.tier_klick, [i]); z["l"] = self.text(z["k"], "", (x0 + .04, z1 - .08), .036, WEISS)
            z["u"] = self.text(z["k"], "", (x0 + .04, z1 - .16), .029, GRAU); z["r"] = self.text(z["k"], "", (x0 + .04, z1 - .235), .028, GOLD)
            self.tier_karten.append(z)
        self.knopf(p, -1.5, -1.1, -.78, -.66, self.tier_blaettern, [-1], text="Zurück", scale=.034)
        self.knopf(p, 1.1, 1.5, -.78, -.66, self.tier_blaettern, [1], text="Weiter", scale=.034)
        self.t_tseite = self.text(p, "", (0, -.755), .033, GRAU, TextNode.ACenter)

    def tier_liste(self):
        return sorted(self.s.haustiere, key=lambda p: (-int(p.split(":")[1]), int(p.split(":")[0])))

    def tier_blaettern(self, d):
        n = max(1, math.ceil(len(self.tier_liste())/12)); self.pet_seite = (self.pet_seite + d) % n

    def tier_klick(self, i):
        l = self.tier_liste(); j = self.pet_seite*12 + i
        if j < len(l): self.s.tier_tragen(l[j]); self.ton("tier")

    def beste_tiere(self):
        s = self.s; s.ausgeruestet = []; vergeben = set()
        for p in sorted(s.haustiere, key=lambda p: -s.pet_wert(p)):
            typ = regeln.PET_FORMEN[int(p.split(":")[0])][1]
            if len(s.ausgeruestet) < s.plaetze() and typ not in vergeben: s.ausgeruestet.append(p); vergeben.add(typ)
        for p in sorted(s.haustiere, key=lambda p: -s.pet_wert(p)):
            if len(s.ausgeruestet) < s.plaetze() and p not in s.ausgeruestet: s.ausgeruestet.append(p)
        self.ton("tier")

    def aktual_tiere(self):
        s = self.s; l = self.tier_liste(); n = max(1, math.ceil(len(l)/12)); self.pet_seite = min(self.pet_seite, n - 1)
        self.setze(self.t_thead, f"Ausgerüstet {len(s.ausgeruestet)}/{s.plaetze()}   ·   {len(l)} von {len(regeln.PET_FORMEN)*4} Arten   ·   Klick = ausrüsten / ablegen   ·   Doppelte Tiere erhöhen die Stufe")
        self.setze(self.t_tseite, f"Seite {self.pet_seite + 1}/{n}")
        for i, z in enumerate(self.tier_karten):
            j = self.pet_seite*12 + i
            if j >= len(l): self.setze(z["l"], ""); self.setze(z["u"], ""); self.setze(z["r"], ""); self.faerbe(z["k"], (.1, .13, .22, 1)); continue
            p = l[j]; f, st = (int(x) for x in p.split(":")); typ = regeln.PET_FORMEN[f][1]; an = p in s.ausgeruestet
            self.setze(z["l"], regeln.pet_name(p), tuple(regeln.PET_FARBEN[st]) + (1,))
            self.setze(z["u"], f"{regeln.PET_STUFEN[st][0]}  ·  Stufe {s.haustiere[p]}/{regeln.PET_MAXLV}")
            self.setze(z["r"], f"+{s.pet_wert(p)*100:.0f}% {regeln.PET_TEXT[typ]}" + ("   [getragen]" if an else ""))
            self.faerbe(z["k"], (.3, .42, .24, 1) if an else KNOPF)

    # --- Erfolge
    def baue_s_erfolge(self, p):
        self.t_ehead = self.text(p, "", (-1.45, .44), .036, GOLD)
        self.erf_zeilen = []
        for i in range(16):
            c, r = i // 8, i % 8; x0 = -1.5 + c*1.52; z1 = .38 - r*.135
            k = self.panel(p, x0, x0 + 1.48, z1 - .12, z1, PANEL)
            self.erf_zeilen.append((self.text(k, "", (x0 + .04, z1 - .05), .035, WEISS), self.text(k, "", (x0 + .04, z1 - .102), .026, GRAU), k))
        self.knopf(p, -1.5, -1.1, -.78, -.66, self.erf_blaettern, [-1], text="Zurück", scale=.034)
        self.knopf(p, 1.1, 1.5, -.78, -.66, self.erf_blaettern, [1], text="Weiter", scale=.034)
        self.t_eseite = self.text(p, "", (0, -.755), .033, GRAU, TextNode.ACenter)

    def erf_blaettern(self, d): self.erf_seite = (self.erf_seite + d) % math.ceil(len(regeln.ERFOLGE)/16)

    def aktual_erfolge(self):
        s = self.s; n = math.ceil(len(regeln.ERFOLGE)/16)
        self.setze(self.t_ehead, f"Erfolge {len(s.erfolge)}/{len(regeln.ERFOLGE)}   ·   Bonus +{len(s.erfolge)}% Gold")
        self.setze(self.t_eseite, f"Seite {self.erf_seite + 1}/{n}")
        for i, (t1, t2, k) in enumerate(self.erf_zeilen):
            j = self.erf_seite*16 + i
            if j >= len(regeln.ERFOLGE): k.hide(); continue
            k.show(); key, name, text, wert, ziel = regeln.ERFOLGE[j]; fertig = key in s.erfolge
            stand = "" if fertig or ziel == 1 else f"   ({regeln.zahl(min(s.fortschritt(wert), ziel))}/{regeln.zahl(ziel)})"
            self.setze(t1, f"{'* ' if fertig else ''}{name}{stand}", GOLD if fertig else WEISS); self.setze(t2, text)

    # --- Einstellungen
    def baue_s_einst(self, p):
        def regler(z, name, schluessel, bis, mini=0.0):
            self.text(p, name, (-1.45, z - .015), .04, WEISS)
            t = self.text(p, "", (1.45, z - .015), .04, GOLD, TextNode.ARight)
            sl = DirectSlider(parent=p, range=(mini, bis), value=self.einst[schluessel], pageSize=(bis-mini)/10, pos=(0, 0, z), scale=.55,
                              frameSize=(-1, 1, -.05, .05), frameColor=(.03, .05, .12, 1), relief=DGG.FLAT,
                              thumb_frameSize=(-.05, .05, -.14, .14), thumb_frameColor=GOLD, thumb_relief=DGG.FLAT,
                              command=self.regler_aendern, extraArgs=[schluessel])
            sl.setPythonTag("t", t); return sl
        self.regler = {"musik": regler(.40, "Musik", "musik", 1.0), "effekte": regler(.27, "Effekte", "effekte", 1.0),
                       "maus": regler(.14, "Mausempfindlichkeit", "maus", 3.0, .2), "fov": regler(.01, "Sichtfeld", "fov", 110, 60)}
        self.text(p, "Tageszeit", (-1.45, -.15), .04, WEISS)
        self.text(p, "Grafik", (-1.45, -.29), .04, WEISS)
        self.gfxknoepfe = [self.knopf(p, -.45 + i*.52, -.45 + i*.52 + .48, -.33, -.23, self.grafik_klick, [i], text=n, scale=.04) for i, n in enumerate(("Niedrig", "Mittel", "Hoch"))]
        self.text(p, "Niedrig = schnell (ohne Schatten, Tiere aus)", (1.1, -.29), .027, GRAU, TextNode.ALeft)
        self.tagknoepfe = [self.knopf(p, -.45 + i*.52, -.45 + i*.52 + .48, -.19, -.09, self.tag_klick, [i], text=n, scale=.04) for i, (n, d) in enumerate(TAGE)]
        self.knopf(p, -.73, -.01, -.47, -.37, self.vollbild, text="Vollbild an/aus", scale=.036)
        self.knopf(p, .04, .76, -.47, -.37, self.menue_zu, text="Weiterspielen", scale=.036)
        self.k_loesch = self.knopf(p, .81, 1.5, -.47, -.37, self.loeschen, farbe=(.5, .2, .2, 1), text="", scale=.036)
        self.t_loesch = self.text(self.k_loesch, "Spielstand löschen", (1.155, -.44), .034, WEISS, TextNode.ACenter)
        self.t_upd = self.text(p, "", (-1.45, -.71), .034, WEISS)
        self.k_upd = self.knopf(p, .1, .78, -.78, -.66, self.upd_klick, text="", scale=.032); self.t_upd_k = self.text(self.k_upd, "", (.44, -.758), .032, WEISS, TextNode.ACenter)
        self.knopf(p, -1.5, -.78, -.62, -.52, self.ende, farbe=(.4, .22, .22, 1), text="Speichern und Beenden", scale=.034)

    # --- Musik und Spotify
    def baue_s_musik(self, p):
        self.text(p, "Musikquelle", (-1.45, .44), .04, WEISS)
        self.qknoepfe = [self.knopf(p, -.35, .45, .40, .52, self.quelle_waehlen, [0], text="Eingebaute Beats", scale=.036),
                         self.knopf(p, .5, 1.3, .40, .52, self.quelle_waehlen, [1], text="Spotify", scale=.036)]
        self.t_lied = self.text(p, "", (-1.45, .27), .036, GOLD)
        self.knopf(p, 1.0, 1.5, .24, .34, self.naechstes_lied, text="Nächstes Lied", scale=.034)
        self.text(p, "Eigene Lieder (.mp3 .ogg .wav): in den Ordner 'musik' neben dem Spiel legen, Neustart nötig. Die Beats sind Instrumentals ohne Gesang.", (-1.45, .17), .027, GRAU, wordwrap=100)
        self.panel(p, -1.5, 1.5, -.78, .08, (.04, .07, .15, 1), (.12, .75, .35, 1))
        self.text(p, "Spotify verbinden", (-1.43, -.0), .042, (.3, .9, .5, 1))
        self.text(p, "1. Auf developer.spotify.com/dashboard eine App anlegen, als Redirect-URI eintragen:  http://127.0.0.1:8898/callback\n"
                     "2. Die Client-ID der App unten einfügen (Strg+V), 'Speichern' klicken, dann 'Mit Spotify verbinden'.\n"
                     "Das Spiel steuert deine Spotify-App fern (Premium nötig). Die App muss laufen und ein Song gestartet sein.", (-1.43, -.065), .026, GRAU, wordwrap=105)
        self.eingabe = DirectEntry(parent=p, pos=(-1.4, 0, -.26), scale=.04, width=24, numLines=1, initialText=self.spot.client_id, focus=0,
                                   frameColor=(.02, .03, .08, 1), text_fg=WEISS, relief=DGG.FLAT, suppressKeys=1)
        self.knopf(p, .45, .85, -.31, -.20, self.id_speichern, text="Speichern", scale=.034)
        self.k_spot = self.knopf(p, .9, 1.48, -.31, -.20, self.spot_verbinden, text="Mit Spotify verbinden", scale=.032)
        self.t_spot = self.text(p, "", (-1.43, -.40), .036, WEISS, wordwrap=80)
        self.t_spot_t = self.text(p, "", (-1.43, -.48), .04, (.3, .9, .5, 1), wordwrap=75)
        self.sp_knoepfe = [self.knopf(p, -1.43 + i*.5, -1.43 + i*.5 + .46, -.68, -.56, self.spot_cmd, [n], text=t, scale=.034)
                           for i, (n, t) in enumerate((("prev", "Zurück"), ("play", "Start / Pause"), ("next", "Weiter")))]
        self.k_trenn = self.knopf(p, 1.0, 1.48, -.68, -.56, self.spot_trennen, farbe=(.4, .22, .22, 1), text="Trennen", scale=.034)

    def quelle_waehlen(self, i):
        self.einst["quelle"] = i; self.speichere_einstellungen()
        if i == 1 and self.musik_an: self.musik_an.stop(); self.musik_an = None
        if i == 0 and self.spot.spielt: self.spot.befehl("pause")
    def id_speichern(self): self.spot.setze_id(self.eingabe.get()); self.spot.status = "Client-ID gespeichert."
    def spot_verbinden(self): self.spot.setze_id(self.eingabe.get()); self.spot.verbinden()
    def spot_cmd(self, n):
        if n == "play": self.spot.umschalten()
        else: self.spot.befehl(n)
    def spot_trennen(self): self.spot.trennen()

    def aktual_musik(self):
        for k, b in enumerate(self.qknoepfe): self.faerbe(b, KNOPF_AN if k == self.einst["quelle"] else KNOPF)
        self.setze(self.t_lied, f"Eingebaut: {self.lied_name}   ({len(self.lieder)} Lieder)")
        self.setze(self.t_spot, f"Status: {self.spot.status}")
        self.setze(self.t_spot_t, (("Läuft: " if self.spot.spielt else "Pausiert: ") + self.spot.titel) if self.spot.titel else "")
        for b in self.sp_knoepfe: self.faerbe(b, KNOPF if self.spot.verbunden else KNOPF_GRAU)
        self.faerbe(self.k_spot, GRUEN if not self.spot.verbunden else KNOPF_GRAU)

    def regler_aendern(self, schluessel):
        sl = self.regler[schluessel]; v = sl["value"]
        if schluessel == "fov": v = round(v)
        self.einst[schluessel] = v
        sl.getPythonTag("t").setText(f"{v:.0f}" if schluessel == "fov" else f"{v*100:.0f}%")
        if schluessel == "fov" and self.ego: self.camLens.setFov(v)

    def upd_klick(self):
        if self.upd.neu: self.upd.installieren()
        else: self.upd.pruefen()

    def grafik_klick(self, i): self.setze_grafik(i)

    def tag_klick(self, i): self.setze_tageszeit(i)

    def loeschen(self):
        jetzt = self.clock.getFrameTime()
        if jetzt < self.loesch_bis:
            self.s.neu(); self.s.speichern(); self.pos = Vec3(0, -8.5, 0); self.loesch_bis = 0; self.pruefzeit = 0; self.inselfarbe(); self.warteschlange.clear(); self.menue_zu()
        else: self.loesch_bis = jetzt + 4

    # --- Öffnen / Schließen / Anzeige
    def tab_waehlen(self, i): self.menue_tab = i
    def menue_auf(self, tab=None):
        self.menue_offen = True; self.tasten.clear()
        if tab is not None: self.menue_tab = tab
        for sl in self.regler.values(): pass
        self.fange_maus(False); self.menue.show()
    def menue_zu(self):
        self.menue_offen = False; self.menue.hide()
        if self.ego: self.fange_maus(True)
    def menue_umschalten(self):
        if self.menue_offen: self.menue_zu()
        else: self.menue_auf()

    def aktual_menue(self):
        s = self.s; i = self.menue_tab
        for k, b in enumerate(self.tabknoepfe): self.faerbe(b, KNOPF_AN if k == i else KNOPF)
        for k, sp in enumerate(self.seiten):
            if k == i: sp.show()
            else: sp.hide()
        self.setze(self.t_mgold, f"{regeln.zahl(s.geld)} {regeln.MUENZE}")
        self.setze(self.t_mlog, s.log)
        (self.aktual_upgrades, self.aktual_schaufeln, self.aktual_kisten, self.aktual_tiere, self.aktual_erfolge, self.aktual_musik, self.aktual_einst)[i]()

    def aktual_einst(self):
        for k, b in enumerate(self.gfxknoepfe): self.faerbe(b, KNOPF_AN if k == self.einst['grafik'] else KNOPF)
        for k, b in enumerate(self.tagknoepfe): self.faerbe(b, KNOPF_AN if k == self.einst["tag"] else KNOPF)
        for k, sl in self.regler.items():
            v = self.einst[k]; sl.getPythonTag("t").setText(f"{v:.0f}" if k == "fov" else f"{v*100:.0f}%")
        self.setze(self.t_upd, self.upd.status)
        self.setze(self.t_upd_k, "Jetzt aktualisieren" if self.upd.neu else "Nach Updates suchen")
        self.faerbe(self.k_upd, GRUEN if self.upd.neu else KNOPF)
        self.setze(self.t_loesch, "Wirklich löschen? Nochmal klicken" if self.clock.getFrameTime() < self.loesch_bis else "Spielstand löschen")

    # ---------------------------------------------------------------- HUD-Anzeige je Bild
    def anzeigen(self, i, o):
        s = self.s
        if self.upd.neu and not getattr(self, '_upd_gemeldet', False): self._upd_gemeldet = True; self.warteschlange.append('Update verfügbar! Menü, Einstellungen')
        stunden, minuten = int(s.zeit // 3600), int(s.zeit % 3600 // 60)
        self.gold_punch = max(0, self.gold_punch - self.clock.getDt()*3); self.t_gold.setScale(.075*(1 + .18*self.gold_punch)); self.setze(self.t_gold, f"{regeln.zahl(self.gold_anz)}")
        self.setze(self.t_sack, f"Seesack {regeln.zahl(s.funde)}/{s.platz()}   ·   Wert {regeln.zahl(s.wert)}")
        self.fuelle(self.b_sack, s.funde / max(1, s.platz()))
        self.setze(self.t_insel, f"Insel {s.insel+1}/{len(regeln.INSELN)}: {regeln.INSELN[s.insel]}")
        if s.gewonnen: karte = "Schatz gefunden!"
        elif s.karte: karte = f"Kartenstück da · Überfahrt {regeln.zahl(s.ueberfahrt())}"
        else: karte = f"Kartenstück: {s.auf_insel}/{s.noetig()} Flaschen gelesen"
        self.setze(self.t_karte, f"{karte}   ·   {stunden} h {minuten:02d} min")
        self.setze(self.t_schaufel, regeln.SCHAUFELN[s.schaufel][0])
        self.setze(self.t_kraft, f"Grabkraft {regeln.zahl(s.kraft())}   ·   Tiefe {s.felder[i][0] if i >= 0 else 1}")
        self.setze(self.t_pets, f"Haustiere {len(s.ausgeruestet)}/{s.plaetze()}   ·   Kisten {sum(s.kisten)}")
        self.setze(self.t_inventar, f"Flaschen {s.flaschen}   ·   Erfolge {len(s.erfolge)}/{len(regeln.ERFOLGE)}")
        self.setze(self.t_musik, ("Spotify: " + (self.spot.titel or self.spot.status)) if self.einst["quelle"] == 1 else f"Musik: {self.lied_name}")
        self.setze(self.t_log, s.log)
        self.setze(self.t_tipp, "Gewonnen! Im Menü (Tab) kannst du ein neues Spiel beginnen." if s.gewonnen else
            {"sand": f"E halten: graben (Tiefe {s.felder[i][0] if i >= 0 else 1})", "laden": "E: Beute verkaufen   ·   Tab: Laden öffnen",
             "turm": "E: Flasche lesen" if s.flaschen else "Hier liest du Flaschen. Du hast gerade keine.",
             "schiff": "E: zur nächsten Insel segeln" if s.karte else "Dein Schiff. Zum Segeln fehlt das Kartenstück.",
             "": "Sandfeld: graben · links: Händler · rechts: Leuchtturm · vorne: Schiff"}[o])
        if self.menue_offen: self.aktual_menue()

    # ---------------------------------------------------------------- Erfolge-Banner
    def baue_erfolge(self):
        self.banner = self.panel(self.aspect2d, -.75, .75, -.09, .09, DUNKEL, (1, .85, .4, 1)); self.banner.setPos(0, 0, .93)
        self.t_banner = self.text(self.banner, "", (0, -.014), .047, GOLD, TextNode.ACenter)
        self.banner.hide(); self.banner.setBin("gui-popup", 35); self.banner_zeit = 0.0; self.warteschlange = []; self.erfolgsuhr = 0.0
        self.erfolgsbild = False

    def zeige_erfolge(self):
        if self.menue_offen and self.menue_tab == 4: self.menue_zu()
        else: self.menue_auf(4)

    def erfolge_schritt(self, dt):
        self.erfolgsuhr += dt
        if self.erfolgsuhr >= .5:
            self.erfolgsuhr = 0
            neu = self.s.neue_erfolge()
            if len(neu) > 3: self.warteschlange.append(f"{len(neu)} Erfolge freigeschaltet!")
            else: self.warteschlange += [f"Erfolg: {e[1]}  (+1% Gold)" for e in neu]
            if neu: self.s.speichern(); self.ton("erfolg")
        self.banner_zeit -= dt
        if self.banner_zeit <= 0:
            if self.warteschlange:
                self.t_banner.setText(self.warteschlange.pop(0)); self.banner.show(); self.banner_zeit = 3.0
            else: self.banner.hide()

    # ---------------------------------------------------------------- Ereignisse aus den Spielregeln
    def ereignisse(self):
        s = self.s
        for e in s._ereignisse:
            if e[0] == "kiste":
                self.ton("kiste_fund"); self.popup(regeln.KISTEN[e[1]][0] + "!", regeln.KISTEN_FARBEN[e[1]] + (1,), z=.3); self.warteschlange.append(f"{regeln.KISTEN[e[1]][0]} gefunden!")
                self.fliegende_kiste(e[1], e[2])
            elif e[0] == "selten": self.ton("muenze")
            elif e[0] == "kauf": self.ton("kauf")
            elif e[0] == "segeln": self.ton("segeln")
        s._ereignisse.clear()

    def fliegende_kiste(self, r, feld):
        x, y = -6.0 + 1.0 + (feld % 6)*2.0, -6.0 + 1.0 + (feld // 6)*2.0; c = regeln.KISTEN_FARBEN[r]
        k = self.render.attachNewNode("kistenflug"); self.teil(formen.box(.5, .34, .26), "holz", k, (0, 0, .13))
        self.teil(formen.box(.52, .36, .12), "holz", k, (0, 0, .32)); self.teil(formen.box(.08, .37, .3), "gold", k, (0, 0, .2))
        k.setColorScale(c[0]*1.3, c[1]*1.3, c[2]*1.3, 1); k.setPos(x, y, self.boden(x, y)); k.setLightOff(1) if r >= 3 else None
        self.flug.append([k, 0.0, (x, y, self.boden(x, y))])

    def flug_schritt(self, dt):
        for f in self.flug[:]:
            f[1] += dt; t = f[1]; k = f[0]
            if t < .8: k.setPos(f[2][0], f[2][1], f[2][2] + 1.6*math.sin(t/.8*math.pi/2)); k.setH(t*540)
            elif t < 1.5:
                u = (t - .8)/.7; ziel = self.pos + Vec3(0, 0, 1.3)
                k.setPos(f[2][0] + (ziel.x - f[2][0])*u, f[2][1] + (ziel.y - f[2][1])*u, f[2][2] + 1.6 + (ziel.z - f[2][2] - 1.6)*u); k.setScale(1 - .8*u)
            else: k.removeNode(); self.flug.remove(f)

    # ---------------------------------------------------------------- Haustiere in 3D
    def pet_modell(self, pid):
        f, st = (int(x) for x in pid.split(":")); T_ = self.teil; n = self.render.attachNewNode("pet")
        def kugel(r, tex, pos, sk=(1, 1, 1)):
            k = T_(formen.sphere(r, 14, 10), tex, n, pos); k.setScale(*sk); return k
        def augen(y, z, x=.08, r=.03):
            for s_ in (-x, x): kugel(r, "dunkel", (s_, y, z))
        if f == 0:
            kugel(.3, "krabbe", (0, 0, .22), (1, 1, .55))
            for x in (-.36, .36): kugel(.13, "krabbe", (x, .22, .25)); T_(formen.box(.3, .06, .06), "krabbe", n, (x*.9, 0, .12), (0, 0, 35 if x > 0 else -35))
            augen(.22, .4, .09, .05)
        elif f == 1:
            kugel(.2, "hemd", (0, 0, .3), (.8, 1.3, .8)); kugel(.12, "hemd", (0, .22, .45)); T_(formen.box(.04, .12, .04), "gold", n, (0, .34, .44))
            for x in (-1, 1): T_(formen.box(.24, .3, .02), "hemd", n, (x*.2, -.02, .34), (0, 0, x*-18))
            T_(formen.box(.12, .22, .02), "hemd", n, (0, -.3, .3)); augen(.3, .49, .05, .02)
        elif f == 2:
            kugel(.22, "leder", (0, 0, .35), (.8, 1.5, .85)); kugel(.15, "leder", (0, .34, .5)); kugel(.07, "hemd", (0, .46, .46), (1, 1.3, .8))
            for x in (-1, 1):
                T_(formen.box(.05, .1, .14), "dunkel", n, (x*.11, .31, .6)); T_(formen.cylinder(.04, .04, .24), "leder", n, (x*.1, .24, .12)); T_(formen.cylinder(.04, .04, .24), "leder", n, (x*.1, -.24, .12))
            T_(formen.box(.05, .26, .05), "leder", n, (0, -.4, .5), (0, 35, 0)); augen(.45, .54, .06, .025)
        elif f == 3:
            kugel(.17, "hemd", (0, 0, .28), (.75, 1.5, .85)); kugel(.12, "hemd", (0, .26, .42))
            for x in (-1, 1):
                T_(formen.cylinder(.05, .0, .1, 3), "hemd", n, (x*.07, .26, .56)); T_(formen.cylinder(.03, .03, .22), "hemd", n, (x*.08, .17, .1)); T_(formen.cylinder(.03, .03, .22), "hemd", n, (x*.08, -.17, .1))
            T_(formen.box(.04, .38, .04), "hemd", n, (0, -.36, .42), (0, 50, 0)); augen(.36, .45, .05, .02)
        elif f == 4:
            kugel(.26, "gruen", (0, 0, .2), (1, 1.2, .6)); kugel(.09, "gruen", (0, .34, .22))
            for x in (-1, 1):
                for y in (-1, 1): kugel(.07, "gruen", (x*.2, y*.17, .07), (1, 1, .7))
            augen(.41, .27, .05, .02)
        elif f == 5:
            kugel(.16, "affe", (0, 0, .3), (.9, .9, 1.1)); kugel(.13, "affe", (0, .03, .56)); kugel(.075, "haut", (0, .13, .53))
            for x in (-1, 1): kugel(.05, "haut", (x*.13, .02, .58)); T_(formen.cylinder(.035, .035, .26), "affe", n, (x*.1, .0, .08))
            T_(formen.box(.04, .4, .04), "affe", n, (0, -.3, .3), (0, -35, 0)); augen(.16, .6, .05, .02)
        elif f == 6:
            kugel(.2, "rot", (0, 0, .3), (.9, 1.5, .9)); kugel(.13, "rot", (0, .34, .5), (1, 1.2, 1)); T_(formen.box(.1, .12, .06), "rot", n, (0, .45, .47))
            for x in (-1, 1):
                T_(formen.cylinder(.025, .0, .12), "gold", n, (x*.07, .34, .63)); T_(formen.box(.3, .26, .02), "rot", n, (x*.28, -.05, .42), (0, 0, x*-25))
                T_(formen.cylinder(.04, .04, .2), "rot", n, (x*.1, .1, .1))
            T_(formen.box(.07, .4, .06), "rot", n, (0, -.38, .3), (0, 25, 0)); augen(.42, .55, .06, .02)
        else:
            T_(formen.cylinder(.2, .12, .5, 14), "geist", n, (0, 0, .25)); kugel(.17, "geist", (0, 0, .62)); augen(.13, .66, .07, .035)
            n.setLightOff(1); n.setTransparency(True)
        n.setScale(.75 + .1*st); n.flattenStrong()
        col = regeln.PET_FARBEN[st]
        if st: n.setColorScale(col[0]*(1 + .1*st), col[1]*(1 + .1*st), col[2]*(1 + .1*st), .72 if f == 7 else 1)
        elif f == 7: n.setColorScale(.8, 1.1, 1.0, .68)
        if st >= 2 or f == 7: n.setLightOff(1)
        return n

    def pets_schritt(self, dt, zeit):
        s = self.s
        for pid in list(self.pet3d):
            if pid not in s.ausgeruestet: self.pet3d.pop(pid).removeNode()
        a = math.radians(self.yaw)
        pl = ((-1.3, -1.2), (1.3, -1.2), (-2.2, -2.3), (2.2, -2.3), (0, -3.0), (-3.0, -.6), (3.0, -.6))
        for k, pid in enumerate(s.ausgeruestet):
            if pid not in self.pet3d:
                n = self.pet_modell(pid); n.setPos(self.pos + Vec3(0, -1, 0)); self.pet3d[pid] = n
            n = self.pet3d[pid]; r, b = pl[k % len(pl)]
            tx = self.pos.x + r*math.cos(a) - b*math.sin(a)*-1 * -1 if False else self.pos.x + r*math.cos(a) + b*math.sin(a)
            ty = self.pos.y + r*math.sin(a) - b*math.cos(a)
            x, y = n.getX() + (tx - n.getX())*min(1, dt*3.2), n.getY() + (ty - n.getY())*min(1, dt*3.2)
            dx, dy = tx - x, ty - y
            if dx*dx + dy*dy > .01:
                zielh = math.degrees(math.atan2(-dx, dy)); n.setH(n.getH() + ((zielh - n.getH() + 180) % 360 - 180)*min(1, dt*8))
            f = int(pid.split(":")[0]); luft = f in (1, 6, 7)
            hoch = (.9 + math.sin(zeit*2.2 + k)*.18) if luft else abs(math.sin(zeit*7 + k*2))*.07*(1 if dx*dx + dy*dy > .02 else 0)
            n.setPos(x, y, self.boden(x, y) + hoch)

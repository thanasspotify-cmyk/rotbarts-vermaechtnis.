"""Spielregeln ohne Grafik. Hier Texte, Upgrades und Preise ändern."""
import json, math, random
from pathlib import Path

MUENZE = "Gold"
FUNDE = [("Kupfermünze","Muschel"), ("Silbermünze","Seeglas"), ("Entermesser-Griff","Messingknopf"),
         ("Taschenuhr","Kompass"), ("Silberkelch","Kapitänspfeife"), ("Goldzahn","Schwarze Perle")]
NOTIZEN = ["Ein Zettel: Rum ist alle.", "Wer das liest, schrubbt das Deck.", "Nur Sand. Sehr alter Sand.",
           "Eine Liebeserklärung an eine Möwe.", "Die Rechnung für ein Holzbein.", "Die Karte liegt woanders. Aha."]
INSELN = ["Möweninsel","Krabbenbucht","Nebelriff","Kokosfels","Schmugglerstrand","Haifischzahn","Mondlagune",
          "Totenkopfbank","Korallengrab","Sturmkap","Geisterhafen","Vulkansand","Perlenatoll","Krakenschlund",
          "Silberdünen","Verfluchte Riffe","Sirenenfels","Schwarze Küste","Sternenbucht",
          "Rumhafen","Tintenmeer","Walknochenküste","Goldene Lagune","Eisgrab","Nebelspitze","Leuchtfeuerinsel",
          "Kapitänsgrab","Piratenhimmel","Sturmauge","Insel des Kapitäns"]
# Preis der Überfahrt zur nächsten Insel (mit balance.py berechnet)
UEBERFAHRT = [12000, 650000, 6400000, 48000000, 330000000, 850000000, 4100000000, 13000000000, 61000000000, 170000000000, 620000000000, 1500000000000, 5300000000000, 14000000000000, 42000000000000, 110000000000000, 500000000000000, 1100000000000000, 3400000000000000, 8600000000000000, 25000000000000000, 58000000000000000, 180000000000000000, 370000000000000000, 2000000000000000000, 4500000000000000000, 13000000000000000000, 29000000000000000000, 83000000000000000000]

# ---- Schaufeln: (Name, Kraftfaktor, ab Insel, Blatt-Textur, Farbton, leuchtet) ----
SCHAUFELN = [("Holzspaten",1,0,"holz",(1,1,1),False), ("Eisenschaufel",2,2,"metall",(.8,.82,.86),False),
 ("Stahlschaufel",3,4,"metall",(1.05,1.1,1.2),False), ("Silberschaufel",4,6,"metall",(1.5,1.55,1.65),False),
 ("Goldschaufel",5,8,"gold",(1,1,1),False), ("Rubinschaufel",6,10,"metall",(2.2,.35,.4),False),
 ("Smaragdschaufel",7,12,"metall",(.45,1.7,.6),False), ("Saphirschaufel",8,14,"metall",(.45,.7,2.3),False),
 ("Obsidianschaufel",9,16,"metall",(.3,.22,.4),False), ("Diamantschaufel",10,18,"metall",(1.7,2.0,2.2),True),
 ("Mondsilberschaufel",11,20,"metall",(1.5,1.7,2.4),True), ("Sternenschaufel",12,22,"gold",(1.4,1.2,.8),True),
 ("Drachenschaufel",13,24,"metall",(2.4,.8,.25),True), ("Kraken-Spaten",14,26,"metall",(.35,1.6,1.3),True),
 ("Götterschaufel",15,28,"gold",(2.2,2.0,1.2),True)]
SCHAUFEL_FAKTOR = 2.35   # Kraft der Stufe t = SCHAUFEL_FAKTOR hoch t

# ---- Kisten: (Name, Preis in Einheiten, Gold in Einheiten, Haustierchance, Schaufelchance) ----
KISTEN = [("Holzkiste",40,25,.15,0.0), ("Eisenkiste",150,90,.3,.01), ("Goldkiste",600,350,.5,.03),
          ("Kristallkiste",2500,1500,.75,.07), ("Mythenkiste",10000,7000,1.0,.15)]
KISTEN_FARBEN = [(.72,.5,.28), (.7,.76,.82), (1,.82,.3), (.55,.85,1), (.85,.45,1)]
# Haustierstufe je Kiste (Gewöhnlich, Selten, Episch, Legendär)
KISTEN_TIERE = [(85,13,2,0), (60,32,7,1), (25,50,22,3), (5,30,50,15), (0,10,45,45)]

# ---- Haustiere ----
PET_FORMEN = [("Krabbe","kraft"), ("Möwe","gold"), ("Hund","kisten"), ("Katze","flaschen"),
              ("Schildkröte","platz"), ("Affe","krit"), ("Drache","alles"), ("Geist","selten")]
PET_STUFEN = [("Gewöhnlich","",.06), ("Selten","Gold-",.14), ("Episch","Kristall-",.32), ("Legendär","Mythen-",.7)]
PET_FARBEN = [(.85,.88,.92), (1,.82,.3), (.55,.85,1), (.9,.5,1)]
PET_TEXT = {"kraft":"Grabkraft", "gold":"Gold", "kisten":"Kistenchance (x3)", "flaschen":"Flaschenchance (x2)",
            "platz":"Seesack-Platz", "krit":"Volltreffer", "alles":"Kraft und Gold", "selten":"Schatzfund-Chance"}
PET_MAXLV = 20

def pet_name(pid):
    f, st = (int(x) for x in pid.split(":"))
    n = PET_FORMEN[f][0]
    return PET_STUFEN[st][1] + n
def pet_alle():
    return [f"{f}:{s}" for s in range(3, -1, -1) for f in range(len(PET_FORMEN))]

KATEGORIEN = ["Graben", "Beute", "Mannschaft", "Pirat"]
# (Kennung, Kategorie, Name, Wirkung, Grundpreis, ab Insel, Maximum)
# Jede neue Insel schaltet weitere Stufen frei.
UPGRADES = [
 ("schaufel",0,"Schaufel-Schliff","+25% Grabkraft",30,0,100),
 ("klinge",0,"Verfluchte Klinge","Grabkraft x1,6",200,0,20),
 ("tempo",0,"Flinke Arme","schneller graben",150,0,20),
 ("krit",0,"Glückstreffer","+3% Volltreffer",250,0,20),
 ("wucht",0,"Wucht","stärkere Volltreffer",400,0,30),
 ("kanone",0,"Kanone","sprengt alle Felder",1500,1,12),
 ("wert",1,"Feilschen","+12% Verkaufswert",60,0,80),
 ("haendler",1,"Hehler-Netzwerk","Verkaufswert x1,35",500,1,15),
 ("doppel",1,"Doppelfund","+4% doppelte Beute",200,0,25),
 ("selten",1,"Schatznase","+1% Zehnfach-Fund",600,0,20),
 ("sack",1,"Seesack","+8 Plätze",25,0,50),
 ("moewe",1,"Möwe","verkauft selbst",400,0,1),
 ("krabbe",2,"Krabbe","gräbt selbst",80,0,12),
 ("scheren",2,"Krabbenscheren","+30% Krabbenkraft",120,0,80),
 ("affe",2,"Affe","starker Helfer",600,1,8),
 ("bananen",2,"Bananen","+35% Affenkraft",300,1,60),
 ("geist",2,"Geisterpirat","sehr starker Helfer",2000,3,5),
 ("seele",2,"Seelenlaterne","+40% Geisterkraft",1000,3,60),
 ("detektor",3,"Detektor","mehr Flaschen",90,0,20),
 ("lupe",3,"Fernrohr","schneller lesen",70,0,12),
 ("papagei",3,"Papagei","liest Flaschen selbst",900,0,1),
 ("stiefel",3,"Stiefel","schneller laufen",100,0,10),
 ("sterne",3,"Sternenkunde","+8% alles Gold",1000,0,50),
 ("kompass",3,"Zauberkompass","weniger Flaschen nötig",700,0,15),
]
NR = {u[0]: u for u in UPGRADES}
FELDER, MAXTIEFE = 36, 6
PREISWUCHS = 2.6
import pfade
DATEI = pfade.datei("spielstand_pirat.json")

def haerte(d, insel=0):
    return round(2 * d ** 1.5) * 1.7 ** insel

def fundwert(d, insel=0):
    return (2 * d ** 1.7 + d / 2) * 1.75 ** insel

def zahl(n):
    n = float(n)
    for grenze, name in ((1e33," Dez"), (1e30," Non"), (1e27," Okt"), (1e24," Sep"), (1e21," Sxt"), (1e18," Trl"), (1e15," Brd"), (1e12," Bio"), (1e9," Mrd"), (1e6," Mio"), (1e4," Tsd")):
        if n >= grenze:
            return f"{n / (1000 if name == ' Tsd' else grenze):.1f}{name}".replace(".", ",")
    return str(int(n))

# Erfolge: (Kennung, Name, Beschreibung, Wert, Ziel). Jeder bringt dauerhaft +1% Gold.
ERFOLGE = []
def _reihe(wert, beschreibung, stufen):
    for ziel, name in stufen:
        text = beschreibung.format(zahl(ziel))
        for viele, eins in (("1 Funde", "1 Fund"), ("1 seltene Schätze", "1 seltenen Schatz"), ("1 Flaschen", "1 Flasche"), ("1 Stunden", "1 Stunde")):
            if ziel == 1 and text.startswith(viele): text = text.replace(viele, eins, 1)
        ERFOLGE.append((f"{wert}{ziel}", name, text, wert, ziel))

_reihe("funde", "{} Funde machen", [(1,"Erste Beute"),(100,"Sammler"),(1000,"Plünderer"),(10000,"Beutekönig"),(100000,"Strandräumer")])
_reihe("schlaege", "{} mal selbst graben", [(100,"Blasen an der Hand"),(2000,"Maulwurf"),(25000,"Eiserner Arm"),(200000,"Der Unermüdliche")])
_reihe("gold", "{} Gold verdienen", [(100,"Taschengeld"),(10000,"Prall gefüllt"),(10**6,"Millionär"),(10**9,"Goldrausch"),(10**12,"Herr der Meere")])
_reihe("gelesen", "{} Flaschen lesen", [(1,"Post für dich"),(50,"Leseratte"),(250,"Bücherwurm"),(1000,"Flaschengeist")])
_reihe("insel", "Insel {} erreichen", [(2,"Leinen los"),(5,"Seebär"),(10,"Halbe Strecke"),(15,"Sturmerprobt"),(20,"Weit gesegelt"),(25,"Fast am Ziel"),(30,"Das letzte Ufer")])
_reihe("kisten_auf", "{} Kisten öffnen", [(1,"Schlossknacker"),(25,"Kistenjäger"),(250,"Schatzmeister"),(2500,"Kistenkönig")])
_reihe("tiere", "{} verschiedene Haustiere besitzen", [(1,"Tierfreund"),(8,"Zoodirektor"),(20,"Tiermeister"),(32,"Alle gefangen")])
_reihe("schaufelstufe", "Schaufel der Stufe {} besitzen", [(4,"Goldgräber"),(8,"Edelsteinsucher"),(12,"Sternenstaub"),(15,"Götterwerk")])
_reihe("mythisch", "{} Mythenkiste öffnen", [(1,"Mythisches Glück")])
_reihe("tiefe6", "Ganz unten etwas finden ({} mal)", [(100,"Tiefseetaucher")])
_reihe("stufen", "{} Upgrade-Stufen kaufen", [(10,"Gut gerüstet"),(50,"Tüftler"),(150,"Waffenkammer"),(300,"Legende")])
_reihe("selten", "{} seltene Schätze finden", [(1,"Glückspilz"),(100,"Schatznase")])
_reihe("moewe", "Die Möwe anheuern", [(1,"Federvieh")])
_reihe("papagei", "Den Papagei anheuern", [(1,"Polly liest vor")])
_reihe("krabbe", "{} Krabben besitzen", [(12,"Krabbenarmee")])
_reihe("geist", "Einen Geisterpiraten rufen", [(1,"Nicht allein")])
_reihe("schuesse", "{} Kanonenschüsse", [(10,"Feuer frei")])
_reihe("meter", "{} Meter laufen", [(10000,"Landratte")])
_reihe("spruenge", "{} mal springen", [(100,"Känguru")])
_reihe("sterne", "{} Sekunden in die Sterne schauen", [(20,"Sternengucker")])
_reihe("stunden", "{} Stunden spielen", [(1,"Eingelebt"),(10,"Stammgast"),(50,"Alter Hase")])
_reihe("schatz", "Den Schatz des Kapitäns finden", [(1,"DER SCHATZ")])

class Spiel:
    def __init__(self, laden=True):
        self.neu()
        if laden:
            try:
                s = json.loads(DATEI.read_text(encoding="utf-8"))
                if len(s["felder"]) == FELDER:
                    self.__dict__.update({k: v for k, v in s.items() if not k.startswith("_")})
            except (OSError, ValueError, KeyError, TypeError):
                pass

    def neu(self):
        self.geld = self.funde = self.wert = self.geprueft = 0
        self.flaschen, self.stufen = 0, {}
        self.insel = self.auf_insel = 0      # aktuelle Insel, geprüfte Flaschen dort
        self.karte = False                   # Kartenstück dieser Insel gefunden
        self.zeit = 0.0
        self.gewonnen = False
        self.stat, self.erfolge = {}, []
        self.schaufel = 0                     # Stufe der Schaufel
        self.kisten = [0] * len(KISTEN)       # Kisten im Besitz
        self.haustiere = {}                   # Haustier-Kennung -> Stufe
        self.ausgeruestet = []                # getragene Haustiere
        self._ereignisse = []                 # kurzlebige Meldungen für Ton und Effekte, werden nicht gespeichert
        self.neue_felder()
        self.log = "Ahoi! Grabe, verkaufe, kaufe Upgrades und finde das Kartenstück in einer Flasche."

    def neue_felder(self):
        self.felder = [[1, haerte(1, self.insel)] for _ in range(FELDER)]

    def speichern(self):
        try:
            tmp = DATEI.with_suffix(".tmp")
            tmp.write_text(json.dumps({k: v for k, v in self.__dict__.items() if not k.startswith("_")}), encoding="utf-8")
            tmp.replace(DATEI)
        except OSError:
            self.log = "Spielstand konnte nicht gespeichert werden."

    def zaehle(self, k, n=1): self.stat[k] = self.stat.get(k, 0) + n

    def fortschritt(self, wert):
        if wert == "insel": return self.insel + 1
        if wert == "stufen": return sum(self.stufen.values())
        if wert in NR: return self.lv(wert)
        if wert == "stunden": return self.zeit / 3600
        if wert == "tiere": return len(self.haustiere)
        if wert == "schaufelstufe": return self.schaufel + 1
        if wert == "schatz": return int(self.gewonnen)
        return self.stat.get(wert, 0)

    def neue_erfolge(self):
        neu = [e for e in ERFOLGE if e[0] not in self.erfolge and self.fortschritt(e[3]) >= e[4]]
        self.erfolge += [e[0] for e in neu]
        return neu

    # ---- Werte, die von Upgrades abhängen ----
    def lv(self, k): return self.stufen.get(k, 0)
    def ereignis(self, *e):
        if len(self._ereignisse) < 60: self._ereignisse.append(e)
    def pet_wert(self, pid):
        f, st = (int(x) for x in pid.split(":"))
        return PET_STUFEN[st][2] * (1 + .25 * (min(PET_MAXLV, self.haustiere.get(pid, 1)) - 1))
    def pet_bonus(self, typ):
        return sum(self.pet_wert(p) for p in self.ausgeruestet if p in self.haustiere and PET_FORMEN[int(p.split(":")[0])][1] == typ)
    def plaetze(self): return min(7, 2 + self.insel // 6)
    def schaufelfaktor(self): return SCHAUFEL_FAKTOR ** self.schaufel
    def kraft(self):
        return self.schaufelfaktor() * (1 + .25*self.lv("schaufel")) * 1.6**self.lv("klinge") * (1 + self.pet_bonus("kraft") + .6*self.pet_bonus("alles"))
    def pause(self): return .34 * .955**self.lv("tempo")
    def krit_chance(self): return min(.95, .03*self.lv("krit") + self.pet_bonus("krit"))
    def krit_faktor(self): return 2 + .5*self.lv("wucht")
    def verkaufsfaktor(self): return (1 + .12*self.lv("wert")) * 1.35**self.lv("haendler") * (1 + .08*self.lv("sterne")) * (1 + .01*len(self.erfolge)) * (1 + self.pet_bonus("gold") + .6*self.pet_bonus("alles"))
    def beutefaktor(self): return (1 + .04*self.lv("doppel")) * (1 + .09*self.lv("selten"))
    def platz(self): return int((10 + 8*self.lv("sack")) * (1 + self.pet_bonus("platz")))
    def lauftempo(self): return 5.0 * (1 + .08*self.lv("stiefel"))
    def lesezeit(self): return 2.0 * .86**self.lv("lupe")
    def flaschen_chance(self, d): return (.02 + .004*d + .004*self.lv("detektor")) * (1 + 2*self.pet_bonus("flaschen"))
    def selten_chance(self): return .01*self.lv("selten") + .2*self.pet_bonus("selten")
    def kisten_chance(self, d): return (.006 + .004*d) * (1 + 3*self.pet_bonus("kisten"))
    def einheit(self): return fundwert(5, self.insel) * self.verkaufsfaktor()
    def kisten_preis(self, r): return round(self.einheit() * KISTEN[r][1])
    def schaufel_preis(self, t): return round(150 * PREISWUCHS ** (SCHAUFELN[t][2] - .5))
    def noetig(self): return max(5, round((12 + 5*self.insel) * (1 - .03*self.lv("kompass"))))
    def kanonenzeit(self): return 62 - 3.5*self.lv("kanone")
    def helfer(self):
        """(Art, Anzahl, Kraft, Sekunden pro Schlag)"""
        k = self.kraft()
        return [("krabbe", self.lv("krabbe"), .35*k*(1 + .3*self.lv("scheren")), 1.0),
                ("affe", self.lv("affe"), .8*k*(1 + .35*self.lv("bananen")), .7),
                ("geist", self.lv("geist"), 2.0*k*(1 + .4*self.lv("seele")), .45)]
    def grenze(self, k):
        """So viele Stufen sind auf der aktuellen Insel freigeschaltet."""
        u = NR[k]; ab, hoechst = u[5], u[6]
        if self.insel < ab: return 0
        return min(hoechst, math.ceil(hoechst * (self.insel - ab + 1) / (len(INSELN) - ab)))
    def preis(self, k):
        u = NR[k]; ab, hoechst, L = u[5], u[6], self.lv(k)
        t = ab + L * (len(INSELN) - ab) / hoechst          # Insel, zu der diese Stufe gehört
        innerhalb = 1.18 ** (L % max(1, math.ceil(hoechst / (len(INSELN) - ab))))
        return round(u[4] * PREISWUCHS ** t * innerhalb)
    def ueberfahrt(self):
        return UEBERFAHRT[self.insel] if self.insel < len(UEBERFAHRT) else 0

    # ---- Aktionen ----
    def verkaufen(self, leise=False):
        if self.funde:
            if not leise: self.log = f"{zahl(self.funde)} Funde für {zahl(self.wert)} {MUENZE} verkauft."
            self.geld += self.wert; self.zaehle("gold", self.wert)
            self.funde = self.wert = 0

    def graben(self, i, kraft=None, leise=False):
        if self.gewonnen: return False
        if self.funde >= self.platz():
            if self.lv("moewe"): self.verkaufen(True)
            else:
                if not leise: self.log = "Der Seesack ist voll. Verkaufe deine Beute beim Händler."
                return False
        if kraft is None:
            self.zaehle("schlaege")
            kraft = self.kraft()
            if random.random() < self.krit_chance(): kraft *= self.krit_faktor()
        feld = self.felder[i]
        feld[1] -= kraft
        if feld[1] <= 0:
            d = feld[0]
            menge = 2 if random.random() < .04*self.lv("doppel") else 1
            v = fundwert(d, self.insel) * self.verkaufsfaktor() * menge
            selten = random.random() < self.selten_chance()
            if selten: v *= 10
            self.funde += 1; self.wert += v; self.zaehle("funde", menge)
            if selten: self.zaehle("selten")
            text = f"{'Seltener Schatz' if selten else 'Gefunden'}: {random.choice(FUNDE[d-1])} (Wert {zahl(v)})."
            flasche = random.random() < self.flaschen_chance(d)
            if flasche:
                self.flaschen = min(999, self.flaschen + 1); text += " Dazu eine Flasche!"
            if d == MAXTIEFE: self.zaehle("tiefe6")
            if random.random() < self.kisten_chance(d) * (.2 if leise else 1):
                w = [100, 6*d, (d-1)**2*1.8, max(0, d-3)**2*.9, max(0, d-4)**2*.35 + (.5 if d == 6 else 0)]
                k = random.choices(range(len(KISTEN)), w)[0]
                self.kisten[k] = min(9999, self.kisten[k] + 1); text += f" Und eine {KISTEN[k][0]}!"
                self.ereignis("kiste", k, i)
                if not leise: self.log = text
            elif selten and not leise: self.ereignis("selten", i)
            if not leise: self.log = text
            neu = d + 1 if d < MAXTIEFE else 1
            feld[:] = [neu, haerte(neu, self.insel)]
            if self.funde >= self.platz() and self.lv("moewe"): self.verkaufen(True)
        return True

    def pruefen(self, leise=False):
        if not self.flaschen or self.gewonnen: return
        self.flaschen -= 1; self.geprueft += 1; self.auf_insel += 1; self.zaehle("gelesen")
        if not self.karte and self.auf_insel >= self.noetig():
            self.karte = True
            if self.insel == len(INSELN) - 1:
                self.gewonnen = True
                self.log = "DER SCHATZ DES KAPITÄNS! Du hast ihn gefunden!"
            else:
                self.log = f"Kartenstück {self.insel+1} gefunden! Segle mit deinem Schiff weiter."
        elif random.random() < .15:
            bonus = fundwert(3, self.insel) * 4 * self.verkaufsfaktor()
            self.geld += bonus; self.zaehle("gold", bonus)
            if not leise: self.log = f"{random.choice(NOTIZEN)} Außerdem {zahl(bonus)} {MUENZE}."
        elif not leise:
            self.log = random.choice(NOTIZEN)

    def segeln(self):
        if self.gewonnen: return False
        if not self.karte:
            self.log = "Dir fehlt noch das Kartenstück dieser Insel (Flaschen am Leuchtturm lesen)."
        elif self.geld < self.ueberfahrt():
            self.log = f"Die Überfahrt kostet {zahl(self.ueberfahrt())} {MUENZE}."
        else:
            self.geld -= self.ueberfahrt(); self.verkaufen()
            self.ereignis("segeln")
            self.insel += 1; self.auf_insel = 0; self.karte = False; self.flaschen = 0
            self.neue_felder()
            self.log = f"Land in Sicht: {INSELN[self.insel]}!"
            return True
        return False

    # ---- Schaufeln, Kisten, Haustiere ----
    def schaufel_kaufen(self):
        t = self.schaufel + 1
        if t >= len(SCHAUFELN): self.log = "Du hast schon die beste Schaufel."; return False
        if self.insel < SCHAUFELN[t][2]: self.log = f"{SCHAUFELN[t][0]}: erst ab Insel {SCHAUFELN[t][2] + 1}."; return False
        if self.geld < self.schaufel_preis(t): self.log = f"{SCHAUFELN[t][0]}: nicht genug {MUENZE}."; return False
        self.geld -= self.schaufel_preis(t); self.schaufel = t
        self.log = f"{SCHAUFELN[t][0]} gekauft!"; self.ereignis("kauf"); return True

    def kiste_kaufen(self, r):
        c = self.kisten_preis(r)
        if self.geld < c: self.log = f"{KISTEN[r][0]}: nicht genug {MUENZE}."; return False
        self.geld -= c; self.kisten[r] += 1; self.ereignis("kauf"); self.log = f"{KISTEN[r][0]} gekauft."; return True

    def haustier_geben(self, pid):
        """Gibt zurück (neu, Stufe)."""
        neu = pid not in self.haustiere
        self.haustiere[pid] = min(PET_MAXLV, self.haustiere.get(pid, 0) + 1)
        return neu, self.haustiere[pid]

    def kiste_oeffnen(self, r):
        """Öffnet eine Kiste. Gibt eine Beschreibung der Beute zurück oder None."""
        if self.kisten[r] <= 0: return None
        self.kisten[r] -= 1; self.zaehle("kisten_auf")
        if r == len(KISTEN) - 1: self.zaehle("mythisch")
        name, _, goldf, petc, schc = KISTEN[r]
        gold = self.einheit() * goldf * random.uniform(.7, 1.5)
        self.geld += gold; self.zaehle("gold", gold)
        zeilen = [f"+{zahl(gold)} {MUENZE}"]
        pet = None
        if random.random() < petc:
            st = random.choices(range(4), KISTEN_TIERE[r])[0]
            pet = f"{random.randrange(len(PET_FORMEN))}:{st}"
            neu, lv = self.haustier_geben(pet)
            zeilen.append(f"{pet_name(pet)} ({PET_STUFEN[st][0]})" + (" – NEU!" if neu else f" – Stufe {lv}"))
            if len(self.ausgeruestet) < self.plaetze() and pet not in self.ausgeruestet: self.ausgeruestet.append(pet)
        t = self.schaufel + 1
        if t < len(SCHAUFELN) and SCHAUFELN[t][2] <= self.insel + 3 and random.random() < schc:
            self.schaufel = t; zeilen.append(f"{SCHAUFELN[t][0]}!")
        self.ereignis("kiste_auf", r, pet)
        self.log = f"{name}: " + ", ".join(zeilen)
        return {"kiste": r, "zeilen": zeilen, "pet": pet}

    def tier_tragen(self, pid):
        if pid not in self.haustiere: return
        if pid in self.ausgeruestet: self.ausgeruestet.remove(pid)
        elif len(self.ausgeruestet) < self.plaetze(): self.ausgeruestet.append(pid)
        else: self.log = f"Alle {self.plaetze()} Plätze belegt. Lege zuerst ein Haustier ab."

    def kaufen(self, k):
        u = NR[k]; c = self.preis(k)
        if self.lv(k) >= u[6]: self.log = f"{u[2]}: schon auf Maximum."
        elif self.lv(k) >= self.grenze(k): self.log = f"{u[2]}: mehr gibt es erst auf einer späteren Insel."
        elif self.geld < c: self.log = f"{u[2]}: nicht genug {MUENZE}."
        else:
            self.geld -= c; self.stufen[k] = self.lv(k) + 1; self.log = f"{u[2]} gekauft."; self.ereignis("kauf")

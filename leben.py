"""Leben in der Welt: wiegende Palmen, Möwen, Strandkrabben, Atmung, Gold-Popups."""
import math, random
from direct.gui.OnscreenText import OnscreenText
from panda3d.core import Vec3
import formen, regeln

def _insel(x, y):
    import spiel
    return spiel.insel(x, y)

class Leben:
    def baue_leben(self):
        T_ = self.teil; z = random.Random(11)
        self.moewen = []
        for i in range(6):
            n = self.render.attachNewNode("moewe"); K = self.render.attachNewNode("tmp")
            rumpf = n.attachNewNode("rumpf")
            k = T_(formen.sphere(.2, 12, 8), "hemd", rumpf, (0, 0, 0)); k.setScale(.8, 1.7, .75)
            T_(formen.sphere(.11, 10, 8), "hemd", rumpf, (0, .34, .06)); T_(formen.box(.04, .13, .035), "gold", rumpf, (0, .46, .05))
            T_(formen.box(.1, .3, .02), "hemd", rumpf, (0, -.4, .03))
            for e in (-.04, .04): T_(formen.sphere(.018, 6, 5), "dunkel", rumpf, (e*1.6, .39, .1))
            rumpf.flattenStrong(); fl = []
            for s_ in (-1, 1):
                p = n.attachNewNode("fluegel"); p.setPos(s_*.1, .02, .05)
                T_(formen.blade(.95, .3, .15), "hemd", p, hpr=(-s_*90, 0, 0)); fl.append(p)
            K.removeNode(); n.hide()
            self.moewen.append([n, fl, z.uniform(0, 6.28), z.uniform(17, 28), z.uniform(7, 14), z.choice((-1, 1))*z.uniform(.06, .12), z.uniform(0, 6)])
        self.krabben = []
        for i in range(7):
            n = self.render.attachNewNode("strandkrabbe")
            leib = T_(formen.sphere(.3, 12, 8), "krabbe", n, (0, 0, .2)); leib.setScale(1, .8, .5)
            for x in (-1, 1):
                T_(formen.sphere(.12, 8, 6), "krabbe", n, (x*.38, .2, .24))
                for j in range(3): T_(formen.box(.22, .035, .035), "krabbe", n, (x*.34, -.12 + j*.1, .1), (0, 0, x*(25 - j*20)))
            for x in (-.09, .09): T_(formen.sphere(.045, 6, 5), "dunkel", n, (x, .22, .38))
            n.setScale(.55 + .25*z.random()); a = z.uniform(0, 6.28); r = z.uniform(12, 14.3)
            x, y = math.cos(a)*r, math.sin(a)*r/1.12
            n.setPos(x, y, _insel(x, y)); n.flattenStrong()
            self.krabben.append([n, x, y, x, y, z.uniform(0, 3)])
        self.popups = []; self.gold_anz = float(self.s.geld); self.gold_punch = 0.0

    def popup(self, text, farbe=(1, .85, .4, 1), x=0.0, z=.15):
        t = OnscreenText(text=text, pos=(x, z), scale=.07, fg=farbe, shadow=(0, 0, 0, .8), mayChange=True)
        t.setBin("gui-popup", 15); self.popups.append([t, 0.0, z])

    def leben_schritt(self, dt, zeit):
        if self.einst['grafik'] == 0:
            for m in self.moewen: m[0].hide()
            for k in self.krabben: k[0].hide()
        else:
            for k in self.krabben: k[0].show()
        # Palmen: Wedel wiegen sich gegeneinander, die ganze Krone schwankt leicht
        for i, (kr, g0, g1) in enumerate(self.kronen):
            w = zeit*1.3 + i*1.7
            kr.setHpr(math.sin(w*.5)*4, math.sin(w)*1.6, math.cos(w*.8)*1.6)
            g0.setR(math.sin(w*1.9)*5); g1.setR(-math.sin(w*1.9 + 1)*5); g0.setP(math.sin(w*1.5)*3); g1.setP(math.cos(w*1.4)*3)
        # Möwen kreisen
        tag = self.einst["tag"]
        for m in self.moewen:
            n, fl, a, r, h, v, ph = m; m[2] = a = a + v*dt
            if tag == 2: n.hide(); continue
            if self.einst['grafik'] == 0: n.hide(); continue
            n.show(); x, y = math.cos(a)*r, math.sin(a)*r/1.12
            n.setPos(x, y, h + math.sin(zeit*.5 + ph)*1.4); n.setH(math.degrees(a)*(1 if v > 0 else -1) + (0 if v > 0 else 180)); n.setR(-14*(1 if v > 0 else -1))
            f = math.sin(zeit*(5 + ph*.3) + ph)*(28 if math.sin(zeit*.4 + ph) > -.3 else 4)
            fl[0].setR(f); fl[1].setR(-f)
        # Krabben huschen seitwärts, fliehen vor dem Piraten
        for k in self.krabben:
            n, x, y, tx, ty, ph = k
            d = math.hypot(x - self.pos.x, y - self.pos.y); tempo = .7
            if d < 3.5:
                tx, ty = x + (x - self.pos.x)/max(d, .1)*3, y + (y - self.pos.y)/max(d, .1)*3; tempo = 3.2
            elif math.hypot(tx - x, ty - y) < .3 or random.random() < .004:
                a = math.atan2(y, x*1.12) + random.uniform(-.25, .25); r = random.uniform(12, 14.3); tx, ty = math.cos(a)*r, math.sin(a)*r/1.12
            dx, dy = tx - x, ty - y; l = math.hypot(dx, dy)
            if l > .05:
                x += dx/l*tempo*dt; y += dy/l*tempo*dt
                rr = math.hypot(x, y*1.12)
                if rr > 14.6: x *= 14.6/rr; y *= 14.6/rr
                n.setH(math.degrees(math.atan2(-dy, -dx)) + 90*0 + 0)
                n.setH(math.degrees(math.atan2(dy, dx)) + 0)
                n.setZ(_insel(x, y) + abs(math.sin(zeit*14 + ph))*.03)
            k[1], k[2], k[3], k[4] = x, y, tx, ty; n.setPos(x, y, _insel(x, y) + abs(math.sin(zeit*14 + ph))*.03)
        # Gold-Anzeige zählt hoch, Pop-ups schweben nach oben
        self.gold_anz += (self.s.geld - self.gold_anz)*min(1, dt*6)
        if abs(self.s.geld - self.gold_anz) < .5: self.gold_anz = float(self.s.geld)
        for p in self.popups[:]:
            p[1] += dt; t = p[0]; t.setPos(0, p[2] + p[1]*.18); t.setScale(1 + .0*p[1]); t.setFg((1, .85, .4, max(0, 1 - p[1]/1.6)))
            if p[1] > 1.6: t.destroy(); self.popups.remove(p)
        # Atmung und Leerlauf
        atem = math.sin(zeit*1.9)
        if not self.lauf and not self.schwung:
            self.arm_l.setP(atem*3.5); self.arm_r.setP(atem*-3 + 4)
            self.held.setZ(self.held.getZ() + atem*.012)

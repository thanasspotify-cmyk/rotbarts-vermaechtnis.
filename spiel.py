"""Rotbarts Vermächtnis - 3D-Spiel für den PC.  Start: python spiel.py"""
import math, os, random, sys
from direct.showbase.ShowBase import ShowBase
from direct.gui.DirectGui import DirectButton, DirectFrame
from direct.gui.OnscreenText import OnscreenText
from panda3d.core import (AmbientLight, AntialiasAttrib, BitMask32, DirectionalLight, Filename, Fog, PointLight, Shader,
                          TextNode, TextureStage, Vec3, Vec4, WindowProperties, loadPrcFileData)
import formen, regeln, texturen
from oberflaeche import Oberflaeche, TAGE
from leben import Leben

loadPrcFileData("", "window-title Rotbarts Vermächtnis\nwin-size 1280 720\n"
                    "framebuffer-multisample 1\nmultisamples 4\nsync-video 0\nclock-mode limited\nclock-frame-rate 120\ntextures-power-2 none\n"
                    "gl-check-errors 0\nnotify-level-display error")

T, HALF, WASSER = 2.0, 6.0, -1.45
SICHT, SCHATTEN = BitMask32.bit(0), BitMask32.bit(1)   # Hauptkamera, Schattenkamera
LADEN_POS, TURM_POS = (-10.0, 0.0), (10.0, 1.0)

def insel(x, y):
    """Geländehöhe: flach in der Mitte, Dünen und Abhang zum Meer."""
    r = math.hypot(x, y * 1.12) + 0.8*math.sin(math.atan2(y, x)*5)
    h = 0.0
    if r > 15: h = -((r - 15) / 6.0) ** 1.4 * 2.2
    if 8.5 < r < 16: h += max(0, math.sin(x*0.7)*math.cos(y*0.6)) * 0.35 * min((r-8.5)/2, (16-r)/2, 1)
    return max(h, -5)

def feld_mitte(i):
    return -HALF + T/2 + (i % 6)*T, -HALF + T/2 + (i // 6)*T

def feld_unter(x, y):
    c, r = math.floor((x+HALF)/T), math.floor((y+HALF)/T)
    return r*6 + c if 0 <= c < 6 and 0 <= r < 6 else -1

WASSER_VS = """#version 130
uniform mat4 p3d_ModelViewProjectionMatrix, p3d_ModelMatrix;
uniform float osg_FrameTime;
in vec4 p3d_Vertex; out vec3 welt;
void main(){ vec4 v=p3d_Vertex; vec3 w=(p3d_ModelMatrix*v).xyz;
 v.z+=0.07*sin(w.x*0.8+osg_FrameTime*1.4)+0.05*sin(w.y*1.1+osg_FrameTime);
 welt=(p3d_ModelMatrix*v).xyz; gl_Position=p3d_ModelViewProjectionMatrix*v; }"""
WASSER_FS = """#version 130
uniform sampler2D wellen; uniform float osg_FrameTime; uniform vec3 auge, c_flach, c_tief, c_fern, c_schaum, c_spec, h_dir;
in vec3 welt; out vec4 farbe;
float h(vec2 p){ float t=osg_FrameTime;
 return texture(wellen,p*0.07+vec2(t*0.012,t*0.007)).r+texture(wellen,p*0.16-vec2(t*0.016,-t*0.011)).r*0.6; }
void main(){ vec2 p=welt.xy; float e=0.12;
 vec3 n=normalize(vec3((h(p)-h(p+vec2(e,0)))*1.8,(h(p)-h(p+vec2(0,e)))*1.8,1.0));
 vec3 v=normalize(auge-welt), l=normalize(h_dir);
 float r=length(vec2(p.x,p.y*1.12));
 float tief=smoothstep(15.0,30.0,r);
 vec3 c=mix(c_flach,c_tief,tief);
 c=mix(c,c_fern*0.8,pow(1.0-max(dot(n,v),0.0),3.0));
 c+=c_spec*pow(max(dot(reflect(-l,n),v),0.0),60.0)*1.1;
 float schaum=smoothstep(1.5,0.0,abs(r-19.3-0.5*sin(osg_FrameTime*1.3)))*smoothstep(0.75,1.25,h(p*2.5));
 c=mix(c,c_schaum,schaum);
 c=mix(c,c_fern,smoothstep(45.0,140.0,distance(auge,welt)));
 farbe=vec4(c,mix(0.72,0.97,tief)); }"""
HIMMEL_VS = """#version 130
uniform mat4 p3d_ModelViewProjectionMatrix; in vec4 p3d_Vertex; out vec3 d;
void main(){ d=p3d_Vertex.xyz; gl_Position=p3d_ModelViewProjectionMatrix*p3d_Vertex; }"""
HIMMEL_FS = """#version 130
uniform sampler2D wellen; uniform float osg_FrameTime; uniform vec3 h_zen,h_hor,h_scheibe,h_glow,h_dir,h_par; in vec3 d; out vec4 farbe;
float zufall(vec3 p){ p=fract(p*0.3183099+vec3(0.11,0.17,0.13)); p*=17.0; return fract(p.x*p.y*p.z*(p.x+p.y+p.z)); }
vec3 sterne(vec3 n,float dichte,float schwelle,float groesse){
 vec3 p=n*dichte; vec3 z=floor(p); float h=zufall(z); if(h<schwelle) return vec3(0.0);
 vec3 mitte=vec3(zufall(z+1.3),zufall(z+2.7),zufall(z+4.1))*0.5+0.25;
 float a=length(fract(p)-mitte);
 float funkeln=0.7+0.3*sin(osg_FrameTime*(1.0+3.0*zufall(z+7.0))+h*90.0);
 float hell=smoothstep(groesse,0.0,a)+0.25*smoothstep(groesse*2.6,0.0,a);
 return mix(vec3(0.65,0.78,1.0),vec3(1.0,0.88,0.68),zufall(z+9.0))*hell*funkeln; }
void main(){ vec3 n=normalize(d); float z=max(n.z,0.0);
 vec3 c=mix(h_hor,h_zen,pow(z,0.45)); float st=h_par.x;
 float band=exp(-pow(dot(n,normalize(vec3(0.75,-0.2,-0.6)))*4.5,2.0));
 float w=texture(wellen,n.xy*0.9+n.z*0.4).r*0.6+texture(wellen,n.yz*2.3).r*0.4;
 c+=mix(vec3(0.16,0.10,0.30),vec3(0.14,0.24,0.38),w)*band*smoothstep(0.25,0.85,w)*st;
 float sicht=smoothstep(-0.01,0.09,n.z);
 c+=(sterne(n,170.0,0.975,0.22)*0.75+sterne(n,75.0,0.975,0.17)+sterne(n,28.0,0.982,0.12)*1.4+sterne(n,260.0,0.96,0.28)*band*0.7)*sicht*st;
 vec3 m=normalize(h_dir); float md=distance(n,m);
 float krater=texture(wellen,(n.xz-m.xz)*7.0).r;
 c=mix(c,h_scheibe*mix(1.0,0.78+0.3*krater,st),smoothstep(h_par.y+0.002,h_par.y-0.002,md));
 c+=h_glow*exp(-md*(st>0.5?14.0:7.0))*0.55;
 float wk=texture(wellen,n.xy/(n.z+0.4)*0.45+vec2(osg_FrameTime*0.004,0.0)).r;
 c=mix(c,vec3(1.0,0.99,0.97)*(0.8+0.2*z),smoothstep(0.52,0.78,wk)*h_par.z*smoothstep(0.03,0.3,n.z));
 float t=mod(osg_FrameTime,6.0), nr=floor(osg_FrameTime/6.0);
 if(t<0.9 && st>0.5){ vec3 s=normalize(vec3(sin(nr*2.4)*0.7,1.0,0.22+0.1*fract(nr*0.37)));
  vec3 r=normalize(vec3(0.9,0.0,-0.28)); vec3 kopf=s+r*t*0.45;
  float la=clamp(dot(n-kopf,-r),0.0,0.13); float ab=length(n-kopf+r*la);
  c+=vec3(0.85,0.92,1.0)*smoothstep(0.0035,0.0,ab)*(1.0-la/0.13)*sin(t/0.9*3.14159); }
 farbe=vec4(c,1.0); }"""

class App(Leben, Oberflaeche, ShowBase):
    def __init__(self):
        super().__init__()
        self.disableMouse()
        self.s = regeln.Spiel()
        self.lade_einstellungen(); self.baue_klang(); self.flug = []; self.pet3d = {}; self.fackel_faktor = 1.0
        self.tex = texturen.alle()
        self.welt = self.render.attachNewNode("welt")
        self.statik = self.welt.attachNewNode("statik"); self.ziel = self.statik   # feste Teile, werden zusammengefasst
        self._txt = {}; self._tex = [0]*36; self._fz = [None]*36; self._an = None; self._bl = False
        self.licht(); self.baue_welt(); self.baue_schiff()
        self.ziel = self.welt; self.statik.clearModelNodes(); self.statik.flattenStrong()
        self.schiff.flattenStrong(); self.kanone.flattenStrong()
        self.baue_figur(); self.baue_helfer(); self.baue_gui(); self.baue_leben(); self.baue_erfolge(); self.inselfarbe(); self.setze_tageszeit(self.einst['tag']); self.setze_grafik(self.einst['grafik'])
        self.render.setAntialias(AntialiasAttrib.MMultisample)
        self.camLens.setFov(68); self.camLens.setNearFar(0.2, 600)
        self.yaw, self.pitch, self.abstand = 0.0, 13.0, 11.0
        self.pos = Vec3(0, -8.5, 0); self.vz = 0.0
        self.tasten = set(); self.warte = 0.0; self.schwung = 0.0; self.lauf = 0.0
        self.pruefzeit = 0.0; self.helferzeit = [0.0, 0.0, 0.0]; self.kanonenuhr = 0.0; self.blitz = 0.0; self.tab = 0; self.speicherzeit = 0.0; self.reset_bis = 0.0
        self.maus = None; self.teilchen = []
        self.cam.node().setCameraMask(SICHT)
        self.blickhoehe = -15.0; self.baue_ego(); self.setze_ansicht(True)
        self.camLens.setNearFar(0.05, 600)
        self.steuerung()
        self.taskMgr.add(self.schritt, "schritt")

    def teil(self, np, tex, eltern=None, pos=(0,0,0), hpr=(0,0,0)):
        np.reparentTo(eltern or self.ziel); np.setTexture(self.tex[tex], 1)
        np.setPos(*pos); np.setHpr(*hpr)
        return np

    def licht(self):
        a = AmbientLight("a"); a.setColor(Vec4(0.23, 0.28, 0.46, 1))
        self.amb = a; self.render.setLight(self.render.attachNewNode(a))
        mond = DirectionalLight("mond"); mond.setColor(Vec4(0.38, 0.47, 0.72, 1))
        mond.setShadowCaster(True, 2048, 2048); mond.setCameraMask(SCHATTEN)
        mond.getLens().setFilmSize(42, 42); mond.getLens().setNearFar(1, 90)
        n = self.render.attachNewNode(mond); n.setPos(-18, -6, 28); n.lookAt(0, 0, 0); self.sonne_licht = mond; self.sonne_n = n
        self.render.setLight(n)
        self.schatten_maske = SCHATTEN; self.fackeln = []; self.fackel_n = []; self.fackel_an = [True]*4
        for pos, stark in (((LADEN_POS[0]+1.8, LADEN_POS[1], 2.6), 1.0), ((TURM_POS[0]-2.3, TURM_POS[1], 2.4), 1.0),
                           ((0, 13.8, 2.8), 1.0), ((0, -3.0, 3.4), 1.3)):
            p = PointLight("fackel"); p.setAttenuation(Vec3(1, 0.05, 0.045))
            n = self.render.attachNewNode(p); n.setPos(*pos); self.render.setLight(n); self.fackel_n.append(n)
            self.fackeln.append((p, stark))
        nebel = Fog("nebel"); nebel.setColor(0.06, 0.11, 0.21); nebel.setExpDensity(0.007)
        self.nebel = nebel; self.render.setFog(nebel)

    def flamme(self, x, y, z, eltern=None):
        f = self.teil(formen.sphere(.16, 10, 8), "licht", eltern, (x, y, z))
        f.setLightOff(1); f.setColorScale(1.3, .85, .45, 1); f.setSz(1.5)
        return f

    def baue_schiff(self):
        for k in range(10):   # Steg
            self.teil(formen.box(2.1, .42, .12), "holz", pos=(0, 13.1 + k*.47, .02))
        for x in (-1.05, 1.05):
            for y in (13.2, 15.3, 17.4):
                self.teil(formen.cylinder(.12, .12, 2.4), "stamm", pos=(x, y, -1.8))
        self.flamme(1.05, 13.2, .85); self.flamme(-1.05, 13.2, .85)
        s = self.welt.attachNewNode("schiff"); s.setPos(0, 19.6, WASSER); self.schiff = s
        self.teil(formen.box(9, 3.0, 1.7), "holz", s, (0, 0, .55))
        self.teil(formen.box(8.6, 2.5, .6), "stamm", s, (0, 0, -.3))
        bug = self.teil(formen.cylinder(1.73, 1.73, 1.7, 3), "holz", s, (5.35, 0, -.3))
        self.teil(formen.box(2.6, 3.1, 1.2), "holz", s, (-3.3, 0, 1.9))
        for y in (-1.55, 1.55):
            self.teil(formen.box(9.1, .14, .18), "gold", s, (0, y, 1.5))
            for x in (-3.8, -2.8):
                self.flamme(x, y*1.02, 2.0, s)
            for x in (-1, .6, 2.2, 3.6):
                self.teil(formen.sphere(.22, 10, 8), "schwarz", s, (x, y*.98, .8))
        for x, h in ((-1.2, 7.2), (2.4, 6.0)):
            self.teil(formen.cylinder(.17, .1, h, 12, 4), "stamm", s, (x, 0, 1.3))
            for z, br, hh in ((h*.42, 3.2, 1.9), (h*.78, 2.3, 1.4)):
                self.teil(formen.box(br, .09, hh), "segel", s, (x, .22, 1.3 + z))
                self.teil(formen.box(br+.4, .12, .12), "stamm", s, (x, .2, 1.3 + z + hh/2))
        self.teil(formen.box(1.3, .05, .8), "schwarz", s, (-.5, 0, 8.2))
        self.teil(formen.sphere(.16, 10, 8), "hemd", s, (-.5, -.05, 8.3))
        for r in (35, -35):
            self.teil(formen.box(.6, .06, .08), "hemd", s, (-.5, -.06, 8.05), (0, 0, r))
        for x in (-6.6, 6.6):   # Fackeln am Grabfeld
            self.teil(formen.cylinder(.09, .08, 1.6), "stamm", pos=(x, -6.6, 0))
            self.flamme(x, -6.6, 1.75)
        self.flamme(LADEN_POS[0]+1.45, LADEN_POS[1]-1.6, 2.5); self.flamme(TURM_POS[0]-1.9, TURM_POS[1]-.8, 2.2)
        self.kanone = self.welt.attachNewNode("kanone"); self.kanone.setPos(-8.2, -3.5, 0); self.kanone.setH(-65)
        rohr = self.teil(formen.cylinder(.34, .24, 1.7), "schwarz", self.kanone, (0, -.6, .75), (0, -72, 0))
        for x in (-.42, .42):
            self.teil(formen.cylinder(.42, .42, .16), "holz", self.kanone, (x-.08, 0, .42), (0, 0, 90))
        self.kanone.hide()

    def baue_welt(self):
        self.welt.setShaderAuto(); self.kronen = []
        self.gelaende = self.teil(formen.heightfield(28, 0.5, insel, hole=HALF), "strand", self.welt)
        self.teil(formen.box(2*HALF, 2*HALF, 1), "tiefe6", pos=(0, 0, -1.75))
        for k in (-1, 1):   # Wände rund um das Grabfeld
            self.teil(formen.box(.12, 2*HALF+.24, 1.5), "tiefe3", pos=(k*(HALF+.05), 0, -.76))
            self.teil(formen.box(2*HALF+.24, .12, 1.5), "tiefe3", pos=(0, k*(HALF+.05), -.76))
        self.bloecke = []
        for i in range(36):
            x, y = feld_mitte(i)
            self.bloecke.append(self.teil(formen.box(T-0.05, T-0.05, 2, 0.45), "tiefe1", self.welt, (x, y, -1)))
        self.marke = self.welt.attachNewNode("marke")
        for dx, dy, w, h in ((0,.9,1.9,.09), (0,-.9,1.9,.09), (.9,0,.09,1.9), (-.9,0,.09,1.9)):
            self.teil(formen.box(w, h, .05), "hut", self.marke, (dx, dy, 0))
        # Verkaufsstand
        lx, ly = LADEN_POS
        stand = self.ziel.attachNewNode("stand"); stand.setPos(lx, ly, 0)
        self.teil(formen.box(2.0, 3.2, 1.1), "holz", stand, (0, 0, .55))
        self.teil(formen.box(2.3, 3.5, .14), "holz", stand, (0, 0, 1.17))
        for x in (-1.0, 1.0):
            for y in (-1.6, 1.6):
                self.teil(formen.cylinder(.1, .09, 3.0, vrep=2), "stamm", stand, (x, y, 0))
        for i in range(8):
            f = "weiss" if i % 2 else "rot"
            self.teil(formen.box(2.9, .5, .09), f, stand, (0, -1.75 + i*.5, 3.05), (0, 0, 8))
        for k in range(14):
            self.teil(formen.sphere(.12), random.choice(["metall", "licht", "krabbe", "hemd"]), stand,
                      (random.uniform(-.8, .8), random.uniform(-1.4, 1.4), 1.33))
        # Leuchtturm
        tx, ty = TURM_POS
        self.teil(formen.cylinder(2.0, 1.8, .6, vrep=.5, urep=5), "stein", pos=(tx, ty, 0))
        for i in range(6):
            self.teil(formen.cylinder(1.45 - i*.12, 1.45 - (i+1)*.12, 1.25, 32, .8, 4),
                      "weiss" if i % 2 == 0 else "rot", pos=(tx, ty, .6 + i*1.25))
        self.teil(formen.cylinder(1.05, 1.05, .2), "dunkel", pos=(tx, ty, 8.1))
        self.lampe = self.teil(formen.sphere(.55), "licht", self.welt, (tx, ty, 8.85)); self.lampe.setLightOff(1)
        for k in range(8):
            a = k*math.pi/4
            self.teil(formen.cylinder(.05, .05, 1.1), "dunkel", pos=(tx+math.cos(a)*.8, ty+math.sin(a)*.8, 8.3))
        self.teil(formen.cylinder(1.05, .02, .9), "rot", pos=(tx, ty, 9.4))
        self.teil(formen.box(.2, .9, 1.5), "holz", pos=(tx-1.52, ty, 1.35))
        # Palmen, Steine, Gras, Treibholz
        zufall = random.Random(3)
        self.hindernisse = [(lx, ly, 2.0), (tx, ty, 2.35)]
        for px, py in ((-12,8), (-8,11), (-13,-6), (11,-9), (13,7), (4,12), (-5,-12)):
            x, y, z = px, py, insel(px, py) - .1
            nx, ny = zufall.uniform(-.1, .1), zufall.uniform(-.1, .1)
            for i in range(9):
                r = .34 - i*.022
                self.teil(formen.cylinder(r, r*.84, .55, 14, .6), "stamm", pos=(x, y, z))
                x += nx*i/4; y += ny*i/4; z += .5
            krone = self.welt.attachNewNode("krone"); krone.setPos(x, y, z+.1)
            g0, g1 = krone.attachNewNode("g0"), krone.attachNewNode("g1")
            for k in range(9):
                self.teil(formen.blade(zufall.uniform(2.4, 3.2), .55, zufall.uniform(1.2, 2.0)), "blatt",
                          (g0, g1)[k % 2], hpr=(k*40 + zufall.uniform(-12, 12), 0, 0))
            for k in range(3):
                self.teil(formen.sphere(.2), "leder", krone, (math.cos(k*2.1)*.3, math.sin(k*2.1)*.3, -.2))
            g0.flattenStrong(); g1.flattenStrong(); self.kronen.append((krone, g0, g1))
            self.hindernisse.append((px, py, .55))
        for _ in range(45):
            a, r = zufall.uniform(0, 6.28), zufall.uniform(11.5, 19)
            x, y, g = math.cos(a)*r, math.sin(a)*r/1.12, zufall.uniform(.12, .65)
            if min(math.hypot(x-lx, y-ly), math.hypot(x-tx, y-ty)) < 3.5 or (abs(x) < 4 and y > 9): continue
            s = self.teil(formen.sphere(g, 16, 10, .22), "stein", pos=(x, y, insel(x, y)+g*.25), hpr=(zufall.uniform(0,360),0,0))
            s.setSz(.65)
            if g > .4: self.hindernisse.append((x, y, g))
        for _ in range(70):
            a, r = zufall.uniform(0, 6.28), zufall.uniform(9.5, 15)
            x, y = math.cos(a)*r, math.sin(a)*r/1.12
            if min(math.hypot(x-lx, y-ly), math.hypot(x-tx, y-ty)) < 3: continue
            for k in range(5):
                self.teil(formen.blade(zufall.uniform(.3, .6), .05, .5, 4), "blatt",
                          pos=(x, y, insel(x, y)), hpr=(k*72, 0, -35))
        for x, y, h in ((7,-8,30), (-4,9.5,100), (8,8,160)):
            self.teil(formen.cylinder(.22, .18, 2.6, vrep=3), "stamm", pos=(x, y, insel(x,y)+.18), hpr=(h, 0, 90))
        # Wasser und Himmel mit eigenen Shadern
        meer = formen.heightfield(150, 2.5, lambda x, y: 0.0)
        meer.reparentTo(self.render); meer.setZ(WASSER)
        meer.setShader(Shader.make(Shader.SL_GLSL, WASSER_VS, WASSER_FS))
        meer.setShaderInput("wellen", self.tex["wellen"]); meer.setShaderInput("auge", Vec3(0,0,0))
        meer.setTransparency(True); self.meer = meer
        himmel = formen.sphere(400, 48, 32)
        himmel.reparentTo(self.render); himmel.setTwoSided(True); himmel.setBin("background", 0)
        himmel.setDepthWrite(False); himmel.setLightOff(1); himmel.setFogOff(1)
        himmel.setShader(Shader.make(Shader.SL_GLSL, HIMMEL_VS, HIMMEL_FS))
        himmel.setShaderInput("wellen", self.tex["wellen"]); self.himmel = himmel

    def baue_figur(self):
        held = self.welt.attachNewNode("pirat"); self.held = held
        def glied(x, z):
            g = held.attachNewNode("glied"); g.setPos(x, 0, z); return g
        T_ = self.teil
        # Beine: links Stiefel, rechts Holzbein
        self.bein_l, self.bein_r = glied(-.18, .72), glied(.18, .72)
        T_(formen.cylinder(.12, .14, .62, 16), "schwarz", self.bein_l, (0, 0, -.62))
        T_(formen.cylinder(.17, .15, .3, 16), "leder", self.bein_l, (0, 0, -.68))
        T_(formen.box(.28, .42, .16), "leder", self.bein_l, (0, .07, -.65))
        T_(formen.cylinder(.13, .14, .3, 16), "schwarz", self.bein_r, (0, 0, -.3))
        T_(formen.cylinder(.05, .095, .43, 12), "holz", self.bein_r, (0, 0, -.72))
        # Mantel, Hemd, Gürtel
        T_(formen.cylinder(.45, .3, .85, 24), "mantel", held, (0, 0, .56))
        T_(formen.box(.2, .08, .5), "hemd", held, (0, .31, 1.12), (0, 8, 0))
        T_(formen.cylinder(.385, .372, .12, 24), "schwarz", held, (0, 0, .85))
        T_(formen.box(.18, .06, .15), "gold", held, (0, .385, .91))
        for z, y in ((1.04, .36), (1.19, .335), (.7, .42)):
            for x in (-.15, .15):
                T_(formen.sphere(.035, 8, 6), "gold", held, (x, y, z))
        T_(formen.cylinder(.34, .27, .12, 24), "gold", held, (0, 0, 1.35))
        # Arme: links Haken, rechts Hand mit Schaufel
        self.arm_l, self.arm_r = glied(-.43, 1.33), glied(.43, 1.33)
        for arm in (self.arm_l, self.arm_r):
            T_(formen.sphere(.13, 12, 8), "mantel", arm)
            T_(formen.cylinder(.11, .12, .55, 16), "mantel", arm, (0, 0, -.55))
            T_(formen.cylinder(.14, .13, .12, 16), "gold", arm, (0, 0, -.56))
            T_(formen.cylinder(.17, .12, .08, 20), "hemd", arm, (0, 0, -.66))
        self.haken(self.arm_l, .95); self.arm_l.getChild(self.arm_l.getNumChildren()-1).setPos(0, 0, -.7)
        self.arm_l.getChild(self.arm_l.getNumChildren()-2).setPos(0, 0, -.7)
        self.arm_l.setR(10); self.arm_r.setR(-10)
        # Kopf mit Bart und Augenklappe
        T_(formen.sphere(.31), "haut", held, (0, 0, 1.69))
        bart = T_(formen.sphere(.23, 18, 12, .08), "bart", held, (0, .13, 1.52)); bart.setScale(1.1, .85, .85)
        for x, r in ((-.09, -18), (.09, 18)):
            T_(formen.box(.19, .07, .065), "bart", held, (x, .315, 1.6), (0, 0, r))
        T_(formen.sphere(.065, 10, 8), "haut", held, (0, .32, 1.66))
        T_(formen.sphere(.062, 10, 8), "hemd", held, (.12, .265, 1.74))
        T_(formen.sphere(.032, 8, 6), "dunkel", held, (.12, .32, 1.74))
        klappe = T_(formen.sphere(.085, 12, 8), "schwarz", held, (-.12, .275, 1.74)); klappe.setSy(.4)
        T_(formen.cylinder(.312, .305, .035, 28), "schwarz", held, (0, 0, 1.76), (0, 0, 12))
        T_(formen.sphere(.05, 8, 6), "gold", held, (.31, .02, 1.61))
        # Dreispitz mit Totenkopf
        T_(formen.cylinder(.64, .64, .035, 3), "gold", held, (0, -.02, 1.88), (90, 0, 0))
        T_(formen.cylinder(.6, .6, .07, 3), "schwarz", held, (0, -.02, 1.9), (90, 0, 0))
        krone = T_(formen.sphere(.29, 20, 12), "schwarz", held, (0, -.02, 1.99)); krone.setSz(.8)
        T_(formen.sphere(.075, 10, 8), "hemd", held, (0, .265, 2.06))
        for r in (35, -35):
            T_(formen.box(.24, .03, .035), "hemd", held, (0, .275, 1.99), (0, 0, r))
        feder = T_(formen.blade(.65, .12, .45), "mantel", held, (-.18, -.1, 2.12), (140, 0, 0))
        # Säbel auf dem Rücken
        saebel = held.attachNewNode("saebel"); saebel.setPos(0, -.45, 1.05); saebel.setR(38)
        T_(formen.box(.11, .04, .9), "metall", saebel)
        T_(formen.box(.32, .09, .07), "gold", saebel, (0, 0, .48))
        T_(formen.cylinder(.05, .05, .24), "leder", saebel, (0, 0, .5))
        # Papagei auf der Schulter
        p = held.attachNewNode("papagei"); p.setPos(-.48, -.03, 1.5); self.papagei = p
        leib = T_(formen.sphere(.12, 12, 10), "gruen", p, (0, 0, .13)); leib.setSz(1.35)
        T_(formen.sphere(.09, 12, 10), "krabbe", p, (0, .04, .32))
        T_(formen.cylinder(.04, .003, .11, 8), "gold", p, (0, .11, .31), (0, -100, 0))
        for x in (-.04, .04):
            T_(formen.sphere(.017, 6, 5), "dunkel", p, (x, .115, .35))
        T_(formen.box(.07, .06, .32), "hose", p, (0, -.1, -.02), (0, -30, 0))
        # Schaufel
        s = self.arm_r.attachNewNode("schaufel"); s.setPos(0, .05, -.64); s.setP(-25)
        T_(formen.box(.07, .85, .07), "holz", s, (0, .32, 0))
        self.faust(s, .035, .0125)
        # Teile zusammenfassen: der Rumpf wird ein Körper, jedes bewegliche Glied ein eigener
        rumpf = held.attachNewNode("rumpf")
        for c in list(held.getChildren()):
            if c.getName() not in ("glied", "papagei", "saebel", "rumpf"): c.wrtReparentTo(rumpf)
        rumpf.flattenStrong()
        sb3 = self.arm_r.attachNewNode('blatt3'); sb3.setPos(0, .05, -.64); sb3.setP(-25)
        self.held_blatt = T_(formen.box(.3, .34, .045), 'metall', sb3, (0, .9, 0)); self.held_blatt.setShaderOff(0) if False else None
        for c in held.getChildren():
            if c.getName() != "rumpf": c.flattenStrong()

    def baue_helfer(self):
        T_ = self.teil
        def krabbe(k):
            leib = T_(formen.sphere(.3), "krabbe", k, (0, 0, .22)); leib.setSz(.55)
            for x in (-.36, .36):
                T_(formen.sphere(.13, 10, 8), "krabbe", k, (x, .22, .25))
                T_(formen.box(.3, .06, .06), "krabbe", k, (x*.9, 0, .12), (0, 0, 35 if x > 0 else -35))
            for x in (-.09, .09):
                T_(formen.sphere(.05, 8, 6), "dunkel", k, (x, .22, .4))
        def affe(k):
            T_(formen.sphere(.24, 14, 10), "affe", k, (0, 0, .35))
            T_(formen.sphere(.19, 14, 10), "affe", k, (0, .05, .68))
            T_(formen.sphere(.11, 10, 8), "haut", k, (0, .18, .65))
            for x in (-.2, .2):
                T_(formen.sphere(.075, 8, 6), "haut", k, (x, .03, .72))
                T_(formen.cylinder(.05, .05, .32), "affe", k, (x, .08, .1))
            for x in (-.07, .07):
                T_(formen.sphere(.028, 6, 5), "dunkel", k, (x, .22, .74))
            T_(formen.box(.06, .5, .06), "affe", k, (0, -.35, .3), (0, -35, 0))
        def geist(k):
            T_(formen.cylinder(.34, .2, .8, 16), "geist", k, (0, 0, .35))
            T_(formen.sphere(.25, 14, 10), "geist", k, (0, 0, 1.28))
            T_(formen.cylinder(.4, .4, .06, 3), "geist", k, (0, 0, 1.46), (90, 0, 0))
            for x in (-.09, .09):
                T_(formen.sphere(.05, 8, 6), "dunkel", k, (x, .22, 1.32))
            k.setLightOff(1); k.setTransparency(True); k.setColorScale(.8, 1.1, 1.0, .68)
        self.figuren = []
        for bau, anzahl in ((krabbe, 12), (affe, 8), (geist, 5)):
            gruppe = []
            for i in range(anzahl):
                n = self.welt.attachNewNode("helfer"); bau(n); n.flattenStrong(); n.hide(); gruppe.append([n, random.randrange(36)])
            self.figuren.append(gruppe)

    def inselfarbe(self):
        farben = [(1,1,1), (1.08,.92,.86), (.84,.96,1.06), (1.05,1.03,.82), (.9,1.05,.92), (1.1,.86,.96), (.82,.84,.98)]
        r, g, b = farben[self.s.insel % len(farben)]
        self.gelaende.setColorScale(r, g, b, 1)


    def txt(self, obj, text):
        """Text nur dann neu setzen, wenn er sich geändert hat (spart pro Bild viel Rechenzeit)."""
        if self._txt.get(id(obj)) != text:
            self._txt[id(obj)] = text
            if isinstance(obj, DirectButton): obj["text"] = text
            else: obj.setText(text)

    def fps_anzeige(self):
        self.fps_an = not getattr(self, "fps_an", False); self.setFrameRateMeter(self.fps_an)

    def seite(self, i): self.tab = i % 4

    def schaufel_aussehen(self):
        t = self.s.schaufel
        if t == self.blatt_stufe: return
        self.blatt_stufe = t; name, f, ab, tex, farbe, glanz = regeln.SCHAUFELN[t]
        for b, sk in ((self.ego_blatt, 1.0), (self.held_blatt, 1.0)):
            b.setTexture(self.tex[tex], 1); b.setColorScale(*farbe, 1); b.setScale(1 + .035*t, 1 + .05*t, 1)
            if glanz: b.setLightOff(1)
            else: b.clearLight()

    # ---- Hände, Haken und Ärmel ----
    def faust(self, eltern, rh, fr):
        """Rechte Hand, die einen Stiel (Radius rh, Richtung +y) umfasst. fr = Fingerradius."""
        T_ = self.teil; k = rh / .035
        palm = T_(formen.sphere(1, 20, 14, .04), "haut", eltern, (0, -.005*k, rh + .028*k)); palm.setScale(.052*k, .062*k, .032*k)
        R = rh + fr * .85
        for n, yi in enumerate((-.047, -.016, .015, .046)):
            y = yi * k; l = (1.0, 1.08, 1.0, .86)[n]
            pts = []
            for w in range(80, -171, -25):
                a = math.radians(w); pts.append((R*math.cos(a)*1.0, y, R*math.sin(a)))
            pts[0] = (pts[0][0] + .004*k, pts[0][1], pts[0][2] + .012*k)
            m = max(4, int(len(pts)*l))
            T_(formen.tube(pts[:m], [fr*(1.05 - .3*i/(m - 1)) for i in range(m)], 10), "haut", eltern)
            T_(formen.sphere(fr*1.12, 10, 8), "haut", eltern, (0.0, y, rh + .052*k))           # Knöchel
        T_(formen.tube([(-.03*k, -.035*k, rh + .036*k), (-.026*k, -.002*k, rh + .02*k), (-.008*k, .034*k, rh + fr*.4), (.0, .06*k, rh + fr*.2)],
                       [fr*1.25, fr*1.15, fr*1.0, fr*.85], 10), "haut", eltern)                   # Daumen
        T_(formen.sphere(fr*.62, 8, 6), "hemd", eltern, (.0, .066*k, rh + fr*.3)).setScale(1, 1.2, .5)  # Daumennagel
        return palm

    def haken(self, eltern, k=1.0):
        """Eiserner Haken, zeigt nach vorn (+y) und krümmt sich nach oben."""
        T_ = self.teil
        pts = [(0, -.05*k, 0), (0, .04*k, 0), (0, .11*k, 0)]
        for w in range(-90, 165, 22):
            a = math.radians(w); pts.append((0, (.115 + .075*math.cos(a))*k, (.075 + .075*math.sin(a))*k))
        rad = [.021*k, .019*k, .017*k] + [max(.0045, .0165 - .0125*i/12)*k for i in range(len(pts) - 3)]
        T_(formen.tube(pts, rad, 12, 6.0), "metall", eltern)
        T_(formen.cylinder(.03*k, .03*k, .02*k, 16), "gold", eltern, (0, -.05*k, 0), (0, -90, 0))

    def aermel(self, eltern, pts, radii, links=False):
        """Ärmel als Schlauch vom Handgelenk zum Ellbogen mit Goldmanschette und Spitze."""
        T_ = self.teil
        T_(formen.tube(pts, radii, 16, 3.0), "mantel", eltern)
        p0, p1 = Vec3(*pts[0]), Vec3(*pts[1]); d = (p1 - p0).normalized()
        for lage, r1, r2, h, tex in ((.0, radii[0]*1.18, radii[0]*1.18, .035, "gold"), (-.012, radii[0]*1.6, radii[0]*1.15, .06, "hemd")):
            halter = eltern.attachNewNode("manschette"); halter.setPos(p0 - d*lage*-1 + d*.012); halter.lookAt(halter.getPos() + d)
            T_(formen.cylinder(r1, r2, h, 20, 1, 3), tex, halter, (0, 0, 0), (0, -90, 0))
            halter.setPos(p0 + d*(.02 if tex == "gold" else .0))

    # ---- Ego-Perspektive ----
    def baue_ego(self):
        h = self.camera.attachNewNode("ego"); self.ego_arme = h
        h.setShaderAuto(); h.hide(SCHATTEN)
        T_ = self.teil
        self.ego_r = h.attachNewNode("rechts"); self.ego_r.setPos(.27, .56, -.04)
        self.aermel(self.ego_r, [(.004, -.075, .055), (.07, -.3, .0), (.2, -.62, -.16), (.36, -.95, -.4)], [.041, .047, .06, .075])
        s = self.ego_r.attachNewNode("schaufel"); s.setHpr(16, 4, 0)
        T_(formen.box(.06, .8, .06), "holz", s, (0, .25, 0))
        T_(formen.box(.17, .05, .04), "holz", s, (0, -.14, 0))
        self.faust(s, .03, .0105); s.setScale(1.22)
        self.ego_l = h.attachNewNode("links"); self.ego_l.setPos(-.33, .6, -.1)
        self.aermel(self.ego_l, [(-.004, -.06, .0), (-.07, -.28, -.045), (-.2, -.6, -.2), (-.36, -.93, -.42)], [.041, .047, .06, .075])
        self.haken(self.ego_l, 1.45)
        self.ego_r.flattenStrong(); self.ego_l.flattenStrong()
        sb = self.ego_r.attachNewNode("blattw"); sb.setHpr(16, 4, 0); sb.setScale(1.22)
        self.ego_blatt = T_(formen.box(.2, .27, .03), "metall", sb, (0, .77, 0)); self.blatt_stufe = -1

    def setze_ansicht(self, ego):
        self.ego = ego
        self.camLens.setFov(self.einst['fov'] if ego else 68)
        if ego: self.held.hide(SICHT); self.ego_arme.show(SICHT); self.kreuz.show()
        else: self.held.show(SICHT); self.ego_arme.hide(SICHT); self.kreuz.hide()
        self.fange_maus(ego)

    def wechsle_ansicht(self): self.setze_ansicht(not self.ego)

    def fange_maus(self, an):
        self.gefangen = an; self.maus_neu = True
        w = WindowProperties(); w.setCursorHidden(an)
        self.win.requestProperties(w)

    def maustaste_m(self):
        if self.ego: self.fange_maus(not self.gefangen)

    def escape(self):
        if self.menue_offen: self.menue_zu()
        else: self.menue_auf(6)

    def umsehen(self):
        if not self.gefangen: return
        if not self.win.getProperties().getForeground() and not self.maus_neu:
            self.fange_maus(False); return
        cx, cy = self.win.getXSize()//2, self.win.getYSize()//2
        p = self.win.getPointer(0)
        if not self.maus_neu:
            self.yaw -= (p.getX() - cx) * .12 * self.einst['maus']
            self.blickhoehe = min(85, max(-85, self.blickhoehe - (p.getY() - cy) * .12 * self.einst['maus']))
        if self.win.movePointer(0, cx, cy): self.maus_neu = False

    def zielfeld(self):
        """In der Ego-Sicht das angeschaute Feld in Reichweite, sonst das Feld unter dem Piraten."""
        if self.ego and self.blickhoehe < -8:
            a, b = math.radians(self.yaw), math.radians(-self.blickhoehe)
            weit = min(3.8, 1.7 / math.tan(b))
            i = feld_unter(self.pos.x - math.sin(a)*weit, self.pos.y + math.cos(a)*weit)
            if i >= 0: return i
        return feld_unter(self.pos.x, self.pos.y)

    # ---- Erfolge ----




    def steuerung(self):
        for t, name in (("w","vor"), ("s","zurueck"), ("a","links"), ("d","rechts"), ("arrow_up","vor"),
                        ("arrow_down","zurueck"), ("arrow_left","links"), ("arrow_right","rechts"),
                        ("shift","rennen"), ("lshift","rennen"), ("e","graben")):
            self.accept(t, self.tasten.add, [name]); self.accept(t + "-up", self.tasten.discard, [name])
        for t in ("w", "a", "s", "d", "e", "space"):   # auch mit gedrückter Umschalttaste
            if t != "space":
                name = {"w":"vor","a":"links","s":"zurueck","d":"rechts","e":"graben"}[t]
                self.accept("shift-" + t, self.tasten.add, [name])
        self.accept("space", self.sprung); self.accept("shift-space", self.sprung)
        self.accept("mouse1", self.klick); self.accept("mouse1-up", self.tasten.discard, ["graben"])
        self.accept("mouse3", self.tasten.add, ["kamera"]); self.accept("mouse3-up", self.tasten.discard, ["kamera"])
        self.accept("wheel_up", self.zoom, [-1]); self.accept("wheel_down", self.zoom, [1])
        for i in range(6): self.accept(str(i+1), self.kauf, [i])
        self.accept("tab", self.menue_umschalten); self.accept("b", self.menue_umschalten)
        self.accept("f11", self.vollbild); self.accept("f5", self.neustart); self.accept("escape", self.escape)
        self.accept("f3", self.fps_anzeige); self.accept("v", self.wechsle_ansicht); self.accept("f", self.zeige_erfolge); self.accept("m", self.maustaste_m)
        self.exitFunc = self.s.speichern

    def klick(self):
        if self.menue_offen: return
        if self.ego and not self.gefangen:
            if not self.mouseWatcherNode.getOverRegion(): self.fange_maus(True)
        elif self.gefangen or not self.mouseWatcherNode.getOverRegion(): self.tasten.add("graben")
    def zoom(self, r): self.abstand = min(18, max(5, self.abstand + r))
    def ende(self): self.s.speichern(); sys.exit()
    def vollbild(self):
        w = WindowProperties()
        voll = not self.win.getProperties().getFullscreen()
        w.setFullscreen(voll)
        w.setSize(*((self.pipe.getDisplayWidth(), self.pipe.getDisplayHeight()) if voll else (1280, 720)))
        self.win.requestProperties(w)
    def neustart(self):
        jetzt = self.clock.getFrameTime()
        if jetzt < self.reset_bis:
            self.s.neu(); self.s.speichern(); self.pos = Vec3(0, -8.5, 0); self.reset_bis = 0; self.pruefzeit = 0; self.inselfarbe(); self.warteschlange.clear()
        else:
            self.reset_bis = jetzt + 3; self.s.log = "Spielstand löschen? Drücke noch einmal F5."
    def kauf(self, i):
        if self.menue_offen is False and self.ort() != 'laden': return
        if self.ort() == "laden": self.s.kaufen(regeln.UPGRADES[self.up_kat*6 + i][0]); self.s.speichern()
        else: self.s.log = "Kaufen geht nur am Händlerstand."; self.ton('fehler')

    def ort(self):
        x, y = self.pos.x, self.pos.y
        if math.hypot(x-LADEN_POS[0], y-LADEN_POS[1]) < 3.2: return "laden"
        if math.hypot(x-TURM_POS[0], y-TURM_POS[1]) < 3.4: return "turm"
        if math.hypot(x, y-13.2) < 2.6: return "schiff"
        return "sand" if self.zielfeld() >= 0 else ""

    def boden(self, x, y):
        i = feld_unter(x, y)
        if i >= 0: return -(self.s.felder[i][0]-1) * .22
        if abs(x) < 1.1 and 12.8 < y < 17.5: return max(insel(x, y), .08)
        return insel(x, y)

    def sprung(self):
        if self.pos.z - self.boden(self.pos.x, self.pos.y) < .05: self.vz = 6.0; self.s.zaehle("spruenge")

    def aktion(self):
        o = self.ort()
        if o == "sand":
            i = self.zielfeld()
            tiefe = self.s.felder[i][0]
            if self.s.graben(i):
                self.schwung = 1.0; self.ton('graben', .7)
                ort = (*feld_mitte(i), self.boden(*feld_mitte(i))) if self.ego else tuple(self.pos)
                self.splitter(*ort, f"tiefe{tiefe}", 14)
        elif o == "laden":
            g = self.s.geld; self.s.verkaufen()
            if self.s.geld > g: self.ton("verkauf"); self.popup(f"+{regeln.zahl(self.s.geld - g)} Gold"); self.gold_punch = 1.0
        elif o == "turm" and self.pruefzeit <= 0 and self.s.flaschen and not self.s.gewonnen:
            self.pruefzeit = self.s.lesezeit(); self.s.log = "Der Leuchtturmwärter liest ..."; self.ton('flasche')
        elif o == "schiff":
            self.tasten.discard("graben")
            if self.s.segeln():
                self.pos = Vec3(0, 11.5, 0); self.blitz = 1.0; self.pruefzeit = 0; self.inselfarbe(); self.s.speichern()

    def splitter(self, x, y, z, tex, anzahl):
        for _ in range(anzahl):
            if len(self.teilchen) > (50 if self.einst['grafik'] == 0 else 150): return
            t = self.teil(formen.box(.09, .09, .09), tex, pos=(x, y, z+.2)); t.setScale(random.uniform(.5, 1.5)); t.setHpr(random.uniform(0, 360), random.uniform(0, 360), 0)
            self.teilchen.append([t, Vec3(random.uniform(-2.4,2.4), random.uniform(-2.4,2.4), random.uniform(2,5.5)), .8])

    def schritt(self, task):
        try: return self._schritt(task)
        except Exception:
            self.fehler_log()
            return task.cont

    def _schritt(self, task):
        dt = min(self.clock.getDt(), .05); zeit = self.clock.getFrameTime(); s = self.s
        # Kamera: Ego mit Maus, sonst mit gedrückter rechter Maustaste
        if self.ego: self.umsehen()
        if not self.ego and "kamera" in self.tasten and self.mouseWatcherNode.hasMouse():
            m = self.mouseWatcherNode.getMouse(); jetzt = (m.x, m.y)
            if self.maus:
                self.yaw -= (jetzt[0]-self.maus[0]) * 130
                self.pitch = min(60, max(-28, self.pitch - (jetzt[1]-self.maus[1]) * 60))
            self.maus = jetzt
        else: self.maus = None
        # Laufen
        vx = (("rechts" in self.tasten) - ("links" in self.tasten)) * (not self.menue_offen)
        vy = (("vor" in self.tasten) - ("zurueck" in self.tasten)) * (not self.menue_offen)
        a = math.radians(self.yaw)
        if vx or vy:
            laenge = math.hypot(vx, vy); tempo = s.lauftempo() * (1.7 if "rennen" in self.tasten else 1)
            dx = (vx*math.cos(a) - vy*math.sin(a)) / laenge
            dy = (vx*math.sin(a) + vy*math.cos(a)) / laenge
            x, y = self.pos.x + dx*tempo*dt, self.pos.y + dy*tempo*dt
            for hx, hy, r in self.hindernisse:
                d = math.hypot(x-hx, y-hy)
                if 0 < d < r: x, y = hx + (x-hx)/d*r, hy + (y-hy)/d*r
            if insel(x, y) > WASSER + .25:
                s.zaehle("meter", math.hypot(x-self.pos.x, y-self.pos.y)); self.pos.x, self.pos.y = x, y
            ziel = math.degrees(math.atan2(-dx, dy))
            diff = (ziel - self.held.getH() + 180) % 360 - 180
            self.held.setH(self.held.getH() + diff*min(1, dt*14))
            self.lauf += dt*tempo*2.2
        else: self.lauf = 0
        grund = self.boden(self.pos.x, self.pos.y)
        self.vz -= 18*dt; self.pos.z += self.vz*dt
        if self.pos.z <= grund or (self.vz <= 0 and self.pos.z - grund < .3):
            self.pos.z += (grund - self.pos.z)*min(1, dt*14); self.vz = 0
        self.held.setPos(self.pos)
        if self.ego:
            self.held.setH(self.yaw)
            if self.blickhoehe > 30: s.zaehle("sterne", dt)
        self.warte -= dt
        s.zeit += dt
        if "graben" in self.tasten and self.warte <= 0 and not self.menue_offen: self.warte = s.pause(); self.aktion()
        # Animation
        w = math.sin(self.lauf)*38
        self.schwung = max(0, self.schwung - dt*max(4, 1.3/s.pause()))
        self.bein_l.setP(w); self.bein_r.setP(-w); self.arm_l.setP(-w)
        self.arm_r.setP(110*math.sin(self.schwung*math.pi) if self.schwung else w*.6)
        for t in self.teilchen[:]:
            t[1].z -= 14*dt; t[0].setPos(t[0].getPos() + t[1]*dt); t[0].setH(t[0].getH() + 400*dt); t[2] -= dt; t[0].setScale(t[0].getScale()*(1 - dt*.9))
            if t[2] <= 0: t[0].removeNode(); self.teilchen.remove(t)
        # Leuchtturm, Papagei, Helfer, Kanone
        if self.pruefzeit > 0:
            self.pruefzeit -= dt
            if self.pruefzeit <= 0: s.pruefen(leise=bool(s.lv("papagei")))
        elif s.lv("papagei") and s.flaschen and not s.gewonnen:
            self.pruefzeit = s.lesezeit()
        an = self.pruefzeit > 0 and math.sin(zeit*14) > 0
        if an != self._an: self._an = an; self.lampe.setColorScale((1.8, 1.5, .9, 1) if an else (1.25, 1.1, .75, 1))
        for k, (art, n, kraft, takt) in enumerate(s.helfer()):
            self.helferzeit[k] += dt
            schlag = self.helferzeit[k] >= takt
            if schlag: self.helferzeit[k] = 0
            for i, eintrag in enumerate(self.figuren[k]):
                np, j = eintrag
                if i >= n: np.hide(); continue
                np.show()
                if schlag:
                    s.graben(j, kraft, leise=True)
                    if random.random() < .35: eintrag[1] = j = random.randrange(36)
                fx, fy = feld_mitte(j)
                gx, gy = fx + math.sin(i*2.4 + k)*.65, fy + math.cos(i*2.4 + k)*.65
                x = np.getX() + (gx-np.getX())*min(1, dt*4); y = np.getY() + (gy-np.getY())*min(1, dt*4)
                hoch = .35 + math.sin(zeit*2+i)*.15 if art == "geist" else abs(math.sin(zeit*9+i))*(.22 if art == "affe" else .07)
                np.setPos(x, y, self.boden(x, y) + hoch)
        if s.lv("kanone"):
            self.kanone.show(); self.kanonenuhr += dt
            if self.kanonenuhr >= s.kanonenzeit() and not s.gewonnen:
                self.kanonenuhr = 0; self.blitz = .6; s.zaehle("schuesse")
                for j in range(36):
                    s.graben(j, regeln.haerte(6, s.insel)*2, leise=True)
                    self.splitter(*feld_mitte(j), 0, "tiefe3", 2)
        else: self.kanone.hide()
        self.blitz = max(0, self.blitz - dt*1.5)
        if self.blitz > 0 or self._bl:
            self._bl = self.blitz > 0
            self.render.setColorScale(1+self.blitz, 1+self.blitz*.8, 1+self.blitz*.5, 1)
        for i, (licht, stark) in enumerate(self.fackeln):
            f = stark * self.fackel_faktor * (1 + .09*math.sin(zeit*11 + i*2) + .06*math.sin(zeit*23 + i))
            licht.setColor(Vec4(1.5*f, .85*f, .38*f, 1))
        self.schiff.setPos(0, 19.6, WASSER + math.sin(zeit*1.1)*.08); self.schiff.setR(math.sin(zeit*.8)*1.4)
        self.papagei.setR(math.sin(zeit*2.3)*6)
        # Felder
        for i, (d, h) in enumerate(s.felder):
            b = self.bloecke[i]
            if self._tex[i] != d: self._tex[i] = d; b.setTexture(self.tex[f"tiefe{d}"], 1)
            z = round(-1 - (d-1)*.22 - .12*(1 - h/regeln.haerte(d, s.insel)), 3)
            if self._fz[i] != z: self._fz[i] = z; b.setZ(z)
        i = self.zielfeld()
        if i >= 0: self.marke.show(); self.marke.setPos(*feld_mitte(i), self.boden(*feld_mitte(i))+.04)
        else: self.marke.hide()
        # Kamera folgt
        blick = self.pos + Vec3(0, 0, 1.5); p = math.radians(max(6, self.pitch))
        auge = blick + Vec3(math.sin(a)*math.cos(p), -math.cos(a)*math.cos(p), math.sin(p))*self.abstand
        self.camera.setPos(auge); self.camera.lookAt(blick)
        self.camera.setP(self.camera.getP() + max(0, 6 - self.pitch))
        if self.ego:
            wippen = math.sin(self.lauf*1.0)*.045 if self.lauf else 0
            self.fovk = getattr(self, 'fovk', 0) + ((7 if ('rennen' in self.tasten and self.lauf) else 0) - getattr(self, 'fovk', 0))*min(1, dt*6); self.camLens.setFov(self.einst['fov'] + self.fovk)
            auge = self.pos + Vec3(0, 0, 1.72 + wippen + math.sin(zeit*1.9)*.008)
            hieb = math.sin(self.schwung*math.pi) if self.schwung else 0
            self.camera.setPos(auge); self.camera.setHpr(self.yaw + hieb*.5, self.blickhoehe - hieb*1.6, hieb*.8)
            self.ego_r.setPos(.27 - .07*hieb, .56 + .1*hieb, -.04 - .05*hieb + wippen*.4); self.ego_r.setP(-38*hieb)
            self.ego_l.setZ(-.1 - wippen*.4)
        self.erfolge_schritt(dt)
        self.himmel.setPos(auge); self.meer.setShaderInput("auge", auge)
        # Anzeigen, Ton, Effekte
        o = self.ort()
        self.anzeigen(i, o); self.leben_schritt(dt, zeit); self.ereignisse(); self.flug_schritt(dt); self.pets_schritt(dt, zeit); self.musik_schritt(); self.schaufel_aussehen()
        self.speicherzeit += dt
        if self.speicherzeit > 10: self.speicherzeit = 0; s.speichern()
        return task.cont

if __name__ == "__main__":
    if "--vsync" in sys.argv:        # an die Bildwiederholrate des Monitors koppeln statt auf 120 zu begrenzen
        loadPrcFileData("", "sync-video 1\nclock-mode normal")
    if "--leicht" in sys.argv:       # für schwächere Rechner: keine Kantenglättung
        loadPrcFileData("", "framebuffer-multisample 0\nmultisamples 0")
    print("Starte ... beim allerersten Start werden die Texturen berechnet (ca. 15 Sekunden).")
    App().run()

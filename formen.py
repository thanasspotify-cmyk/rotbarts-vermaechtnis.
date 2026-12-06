"""Einfache 3D-Körper mit Normalen und Texturkoordinaten."""
import math
from panda3d.core import (Geom, GeomNode, GeomTriangles, GeomVertexData, GeomVertexFormat,
                          GeomVertexWriter, NodePath, Vec3)

def mesh(verts, tris, name="mesh"):
    data = GeomVertexData(name, GeomVertexFormat.getV3n3t2(), Geom.UHStatic)
    v, n, t = (GeomVertexWriter(data, c) for c in ("vertex", "normal", "texcoord"))
    for p, nr, uv in verts:
        v.addData3(*p); n.addData3(*nr); t.addData2(*uv)
    prim = GeomTriangles(Geom.UHStatic)
    prim.setIndexType(Geom.NT_uint32)
    for tri in tris:
        prim.addVertices(*tri)
    geom = Geom(data); geom.addPrimitive(prim)
    node = GeomNode(name); node.addGeom(geom)
    return NodePath(node)

def quad(verts, tris, pts, normal, uvs):
    s = len(verts)
    verts.extend((p, normal, uv) for p, uv in zip(pts, uvs))
    tris.extend([(s, s + 1, s + 2), (s, s + 2, s + 3)])

def box(sx, sy, sz, uv=0.5):
    x, y, z = sx / 2, sy / 2, sz / 2
    verts, tris = [], []
    faces = [((0,0,1), [(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)], sx, sy),
             ((0,0,-1), [(-x,y,-z),(x,y,-z),(x,-y,-z),(-x,-y,-z)], sx, sy),
             ((0,-1,0), [(-x,-y,-z),(x,-y,-z),(x,-y,z),(-x,-y,z)], sx, sz),
             ((0,1,0), [(x,y,-z),(-x,y,-z),(-x,y,z),(x,y,z)], sx, sz),
             ((1,0,0), [(x,-y,-z),(x,y,-z),(x,y,z),(x,-y,z)], sy, sz),
             ((-1,0,0), [(-x,y,-z),(-x,-y,-z),(-x,-y,z),(-x,y,z)], sy, sz)]
    for nr, pts, w, h in faces:
        quad(verts, tris, pts, nr, [(0,0),(w*uv,0),(w*uv,h*uv),(0,h*uv)])
    return mesh(verts, tris, "box")

def cylinder(r1, r2, h, seg=24, vrep=1.0, urep=2.0):
    """Kegelstumpf von z=0 bis z=h mit Deckel."""
    verts, tris = [], []
    for i in range(seg + 1):
        a = 2 * math.pi * i / seg
        c, s = math.cos(a), math.sin(a)
        nr = Vec3(c * h, s * h, r1 - r2).normalized()
        verts.append(((c*r1, s*r1, 0), nr, (urep*i/seg, 0)))
        verts.append(((c*r2, s*r2, h), nr, (urep*i/seg, vrep)))
    for i in range(seg):
        k = 2 * i
        tris += [(k, k+2, k+3), (k, k+3, k+1)]
    mid = len(verts)
    verts.append(((0, 0, h), (0, 0, 1), (0.5, 0.5)))
    for i in range(seg + 1):
        a = 2 * math.pi * i / seg
        verts.append(((math.cos(a)*r2, math.sin(a)*r2, h), (0,0,1), (0.5+math.cos(a)/2, 0.5+math.sin(a)/2)))
    tris += [(mid, mid+1+i, mid+2+i) for i in range(seg)]
    return mesh(verts, tris, "zylinder")

def sphere(r, seg=24, rings=16, rough=0.0):
    verts, tris = [], []
    for j in range(rings + 1):
        b = math.pi * j / rings - math.pi / 2
        for i in range(seg + 1):
            a = 2 * math.pi * (i % seg) / seg
            n = (math.cos(b)*math.cos(a), math.cos(b)*math.sin(a), math.sin(b))
            k = r * (1 + rough * math.sin(3*a + 5*b) * math.cos(2*a - 4*b) * math.cos(b))
            verts.append(((n[0]*k, n[1]*k, n[2]*k), n, (2*i/seg, j/rings)))
    w = seg + 1
    for j in range(rings):
        for i in range(seg):
            p = j*w + i
            tris += [(p, p+1, p+w+1), (p, p+w+1, p+w)]
    return mesh(verts, tris, "kugel")

def heightfield(half, step, height, hole=0.0, uv=0.22):
    """Gelände als Raster; im Quadrat |x|,|y| < hole bleibt ein Loch."""
    verts, tris = [], []
    count = int(round(2 * half / step))
    for j in range(count + 1):
        for i in range(count + 1):
            x, y = -half + i*step, -half + j*step
            dx = (height(x+.1, y) - height(x-.1, y)) / .2
            dy = (height(x, y+.1) - height(x, y-.1)) / .2
            verts.append(((x, y, height(x, y)), Vec3(-dx, -dy, 1).normalized(), (x*uv, y*uv)))
    w = count + 1
    for j in range(count):
        for i in range(count):
            cx, cy = -half + (i+.5)*step, -half + (j+.5)*step
            if abs(cx) < hole and abs(cy) < hole:
                continue
            p = j*w + i
            tris += [(p, p+1, p+w+1), (p, p+w+1, p+w)]
    return mesh(verts, tris, "gelaende")

def blade(length, width, droop, seg=10):
    """Gebogenes Palmblatt, beidseitig."""
    verts, tris = [], []
    for side in (1, -1):
        s = len(verts)
        for i in range(seg + 1):
            t = i / seg
            w = width * math.sin(math.pi * min(t*0.92 + 0.08, 1)) * (1 - 0.25*(i % 2))
            z = 0.7*t - droop*t*t
            for k, v in ((-1, 0), (0, .5), (1, 1)):
                verts.append(((t*length, k*w, z - abs(k)*w*0.35 - (0 if side > 0 else .015)), (0, 0, side), (t, v)))
        for i in range(seg):
            for k in range(2):
                p = s + i*3 + k
                a, b, c, d = p, p+3, p+4, p+1
                tris += [(a,b,c), (a,c,d)] if side > 0 else [(a,c,b), (a,d,c)]
    return mesh(verts, tris, "blatt")

def tube(pts, radii, seg=14, vscale=4.0, urep=1.0):
    """Gebogener Schlauch entlang eines Linienzugs mit eigenem Radius je Punkt, mit runden Enden."""
    from panda3d.core import Vec3 as V
    pts = [V(*p) for p in pts]
    # Rundung am Anfang und Ende: zwei Zusatzringe mit kleinem Radius
    a = (pts[0] - pts[1]).normalized() * radii[0] * .55
    b = (pts[-1] - pts[-2]).normalized() * radii[-1] * .55
    pts = [pts[0] + a] + pts + [pts[-1] + b]
    radii = [radii[0] * .55] + list(radii) + [radii[-1] * .55]
    tang = []
    for i in range(len(pts)):
        t = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        tang.append(t.normalized())
    n = tang[0].cross(V(0, 0, 1))
    if n.length() < .1: n = tang[0].cross(V(1, 0, 0))
    n.normalize()
    verts, tris = [], []
    laenge = 0.0
    for i, (p, t, r) in enumerate(zip(pts, tang, radii)):
        n = n - t * n.dot(t); n.normalize()
        bn = t.cross(n)
        if i: laenge += (p - pts[i - 1]).length()
        for j in range(seg + 1):
            ang = 2 * math.pi * j / seg
            d = n * math.cos(ang) + bn * math.sin(ang)
            verts.append(((p.x + d.x * r, p.y + d.y * r, p.z + d.z * r), d, (urep * j / seg, laenge * vscale)))
    w = seg + 1
    for i in range(len(pts) - 1):
        for j in range(seg):
            p0 = i * w + j
            tris.append((p0, p0 + 1, p0 + w + 1)); tris.append((p0, p0 + w + 1, p0 + w))
    # Windung prüfen: Dreiecksnormale muss mit der Vertexnormale übereinstimmen
    v0, v1, v2 = (V(*verts[k][0]) for k in tris[0])
    if (v1 - v0).cross(v2 - v0).dot(V(*verts[tris[0][0]][1])) < 0:
        tris = [(a_, c_, b_) for a_, b_, c_ in tris]
    return mesh(verts, tris, "schlauch")

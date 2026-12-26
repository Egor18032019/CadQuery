import cadquery as cq
import math

# ================= ФОРМА ПЛАСТИНЫ =================
SHAPE = "oval"          # "rect" | "oval" | "tri"
TRI_DOWN = True         # для "tri": True = вершиной вниз (широкий верх под люверс)
R = 9.0                 # скругление вертикальных рёбер (rect / tri)

# ================= ОБЩИЕ ПАРАМЕТРЫ (мм) =================
L, W, T = 60.0, 92.0, 4.0
HOLE_D = 8.0
FONT, FONT_PATH = "Arial", None
BACK, LT, TB = 1.0, 2.6, 1.2
ARC = True
ARC_RISE, CHAR_GAP, ARC_SIZE = 4.0, 0.6, 9.5
LABEL = "ТехноХаб"
CITY = "г.Екатеринбург"
CITY_LT = 2.2
LOGO_RO, LOGO_RI, LOGO_H = 11.0, 8.6, 3.0
LOGO_GAP = (10.0, 50.0)
LOGO_STROKE = 2.4
HB, HF = 1.5, 0.8
GAP = 0.2
EXPLODED = True

# ================= РАСКЛАДКА ПОД ФОРМУ =================
LAYOUT = {
    "rect": dict(HOLE_Y=38, TEXT_Y=12, LOGO_Y=-10, CITY_Y=-34, CITY_SIZE=6, ARC_HALF=26),
    "oval": dict(HOLE_Y=34, TEXT_Y=14, LOGO_Y=-6,  CITY_Y=-26, CITY_SIZE=6, ARC_HALF=26),
    "tri":  dict(HOLE_Y=34, TEXT_Y=26, LOGO_Y=6,   CITY_Y=None, CITY_SIZE=0, ARC_HALF=16),
}
P = LAYOUT[SHAPE]
HOLE_Y  = P["HOLE_Y"]
TEXT_Y  = P["TEXT_Y"]
LOGO_Y  = P["LOGO_Y"]
CITY_Y  = P["CITY_Y"]          # None -> город отключён (треугольник)
CITY_SIZE = P["CITY_SIZE"]
ARC_HALF  = P["ARC_HALF"]
# -------------------------------------------------

def _arc():
    yc = -ARC_HALF ** 2 / (2 * ARC_RISE)
    return yc, ARC_RISE / 2 - yc

def text_faces(dist=0.0):
    if not ARC:
        return (cq.Workplane("XY").center(0, 0)
                .text(LABEL, ARC_SIZE, dist, font=FONT, fontPath=FONT_PATH,
                      kind="bold", halign="center", valign="bottom"))
    yc, Rr = _arc()
    pieces, widths = [], []
    for c in LABEL:
        wp = (cq.Workplane("XY")
              .text(c, ARC_SIZE, dist, font=FONT, fontPath=FONT_PATH,
                    kind="bold", halign="center", valign="bottom"))
        objs = wp.vals()
        w = objs[0].BoundingBox().xlen if objs else 0.0
        widths.append(w if w > 0 else ARC_SIZE * 0.3)
        pieces.append(wp)
    total = sum(widths) + CHAR_GAP * (len(LABEL) - 1)
    cursor, out = -total / 2, None
    for w, wp in zip(widths, pieces):
        phi = (cursor + w / 2) / Rr
        piece = (wp.rotate((0, 0, 0), (0, 0, 1), -math.degrees(phi))
                   .translate((Rr * math.sin(phi), yc + Rr * math.cos(phi), 0)))
        out = piece if out is None else out.add(piece)
        cursor += w + CHAR_GAP
    return out

def city_faces(dist=0.0):
    return (cq.Workplane("XY")
            .text(CITY, CITY_SIZE, dist, font=FONT, fontPath=FONT_PATH,
                  kind="bold", halign="center", valign="bottom"))

def faces_of(wp):
    out = []
    for o in wp.vals():
        if isinstance(o, cq.Face): out.append(o)
        elif isinstance(o, cq.Wire): out.append(cq.Face.makeFromWires(o))
        elif isinstance(o, cq.Edge): out.append(cq.Face.makeFromWires(cq.Wire.assembleEdges([o])))
        elif isinstance(o, cq.Compound): out.extend(o.Faces())
    return out

def offset_solid(faces, d, h):
    off_faces = []
    for f in faces:
        ws = None
        for kind in ("arc", "intersection", "tangent"):
            try:
                ws = f.outerWire().offset2D(d, kind); break
            except Exception:
                pass
        if not ws:
            ws = [f.outerWire()]
        for w in ws:
            off_faces.append(cq.Face.makeFromWires(w))
    if not off_faces:
        raise ValueError("Пустой список контуров - проверьте шрифт")
    return cq.Workplane("XY").newObject(off_faces).extrude(h).combine().clean()

def stroke(p0, p1, w, h):
    dx, dy = p1[0]-p0[0], p1[1]-p0[1]
    ln = math.hypot(dx, dy); ang = math.degrees(math.atan2(dy, dx))
    return (cq.Workplane("XY").rect(ln+w, w).extrude(h)
            .rotate((0,0,0),(0,0,1),ang)
            .translate(((p0[0]+p1[0])/2,(p0[1]+p1[1])/2,0)))

def wedge(a0, a1, r, h):
    pts = [(0,0)]
    for i in range(13):
        a = math.radians(a0+(a1-a0)*i/12)
        pts.append((r*math.cos(a), r*math.sin(a)))
    return cq.Workplane("XY").polyline(pts).close().extrude(h)

def plate_outline():
    """Контур пластины под SHAPE + верхняя фаска + отверстие под люверс."""
    if SHAPE == "oval":
        wp = cq.Workplane("XY").ellipse(L/2, W/2).extrude(T)
    elif SHAPE == "tri":
        pts = ([(-L/2,W/2),(L/2,W/2),(0,-W/2)] if TRI_DOWN
               else [(0,W/2),(-L/2,-W/2),(L/2,-W/2)])
        wp = (cq.Workplane("XY").polyline(pts).close().extrude(T)
              .edges("|Z").fillet(R))
    else:
        wp = (cq.Workplane("XY").box(L,W,T,centered=(True,True,False))
              .edges("|Z").fillet(R))
    return (wp.edges(">Z").fillet(0.6)
              .faces(">Z").workplane().center(0,HOLE_Y).hole(HOLE_D))

# ---- 1. пластина с гнёздами ----
base = plate_outline()
tf = faces_of(text_faces())
text_pocket = offset_solid(tf, BACK+GAP, TB).translate((0, TEXT_Y, T-TB))
base = base.cut(text_pocket)
if CITY_Y is not None:
    cf = faces_of(city_faces())
    city_pocket = offset_solid(cf, BACK+GAP, TB).translate((0, CITY_Y, T-TB))
    base = base.cut(city_pocket)

# ---- 2. знак: кольцо с разрывом + галочка ----
ring_logo = cq.Workplane("XY").circle(LOGO_RO).circle(LOGO_RI).extrude(LOGO_H)
gap_w = wedge(LOGO_GAP[0], LOGO_GAP[1], LOGO_RO+3, LOGO_H+2).translate((0,0,-1))
check = (stroke((-4.5,0.5),(-1.5,-3.0),LOGO_STROKE,LOGO_H)
         .union(stroke((-1.5,-3.0),(10.2,6.2),LOGO_STROKE,LOGO_H)))
logo_part = ring_logo.cut(gap_w).union(check)
logo_pocket = offset_solid(logo_part.faces("<Z").vals(), GAP, HB).translate((0, LOGO_Y, T-HB))
base = base.cut(logo_pocket)

# ---- 3. вставки ----
text_part = offset_solid(tf, BACK, TB).union(text_faces(LT).combine().clean())
city_part = None
if CITY_Y is not None:
    city_part = offset_solid(cf, BACK, TB).union(city_faces(CITY_LT).combine().clean())

# ---- 4. люверс ----
ring_bottom = (cq.Workplane("XY").circle(5.5).extrude(0.8)
               .union(cq.Workplane("XY", origin=(0,0,0.8)).circle(HOLE_D/2-0.15).extrude(T))
               .faces(">Z").workplane().hole(5.0))
ring_cap = (cq.Workplane("XY").circle(5.5).extrude(0.8)
            .union(cq.Workplane("XY", origin=(0,0,-1.5)).circle(3).extrude(1.5))
            .faces(">Z").workplane().hole(3.0))

# ---- 5. сборка ----
dz = ({"text":16,"city":16,"logo":16,"rb":-12,"rc":12} if EXPLODED
      else {"text":0,"city":0,"logo":0,"rb":0,"rc":0})
assy = (cq.Assembly(name="technohab_badge")
        .add(base, name="base", color=cq.Color("white"))
        .add(text_part.translate((0,TEXT_Y,T-TB+dz["text"])), name="text", color=cq.Color("black"))
        .add(logo_part.translate((0,LOGO_Y,T-HB+dz["logo"])), name="logo", color=cq.Color("green"))
        .add(ring_bottom.translate((0,HOLE_Y,-0.8+dz["rb"])), name="ring_bottom", color=cq.Color("gray"))
        .add(ring_cap.translate((0,HOLE_Y,T+dz["rc"])), name="ring_cap", color=cq.Color("gray")))
if city_part is not None:
    assy = assy.add(city_part.translate((0,CITY_Y,T-TB+dz["city"])), name="city", color=cq.Color("black"))

try:
    show_object(assy)
except NameError:
    pass

if __name__ == "__main__":
    parts = [("base",base),("text",text_part),("logo",logo_part),
             ("ring_bottom",ring_bottom),("ring_cap",ring_cap)]
    if city_part is not None:
        parts.append(("city",city_part))
    for name, part in parts:
        cq.exporters.export(part, name+".stl")
    assy.export("badge.step")
    print("SHAPE =", SHAPE, "| город:", "да" if city_part is not None else "отключён")
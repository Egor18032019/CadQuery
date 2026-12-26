import cadquery as cq
import math

# ---------------- параметры (мм), альбомная компоновка, семья TechnoHab ----------------
L, W, T = 76.0, 44.0, 3.0
R = 7.0
HOLE_D = 7.0
HOLE_X, HOLE_Y = -31.0, 9.0      # люверс слева-сверху, как в финальном ТехноХабе

FONT, FONT_PATH = "Arial", None
# FONT_PATH = r"C:\Windows\Fonts\arialbd.ttf"

LABEL = "99школа"
BIG, SMALL, BIG_COUNT = 12.0, 8.0, 2   # первые BIG_COUNT символов крупнее
TEXT_X, TEXT_Y = 2.0, 7.0
BACK, LT, TB = 0.8, 2.2, 1.0
ARC = True
ARC_RISE, ARC_HALF, CHAR_GAP = 3.0, 30.0, 0.5

HEART_X, HEART_Y, HEART_S = 0.0, -9.0, 0.9
HB, HH, HF = 1.2, 2.4, 0.6       # гнездо / высота сердца / фаска верха

GAP = 0.2
EXPLODED = True
PREFIX = "s99_"                  # чтобы не перезаписать файлы ТехноХаба
# -------------------------------------------------

def _arc():
    yc = -ARC_HALF ** 2 / (2 * ARC_RISE)
    return yc, ARC_RISE / 2 - yc

def _sizes():
    return [BIG if i < BIG_COUNT else SMALL for i in range(len(LABEL))]

def text_faces(dist=0.0):
    if not ARC:
        big = (cq.Workplane("XY").center(-23, 0)
               .text(LABEL[:BIG_COUNT], BIG, dist, font=FONT, fontPath=FONT_PATH,
                     kind="bold", halign="left", valign="bottom"))
        small = (cq.Workplane("XY").center(-5, 0)
                 .text(LABEL[BIG_COUNT:], SMALL, dist, font=FONT, fontPath=FONT_PATH,
                       kind="bold", halign="left", valign="bottom"))
        return big.add(small)
    yc, R = _arc()
    pieces, widths = [], []
    for c, size in zip(LABEL, _sizes()):
        wp = (cq.Workplane("XY")
              .text(c, size, dist, font=FONT, fontPath=FONT_PATH,
                    kind="bold", halign="center", valign="bottom"))
        objs = wp.vals()
        w = objs[0].BoundingBox().xlen if objs else 0.0
        widths.append(w if w > 0 else size * 0.3)
        pieces.append(wp)
    total = sum(widths) + CHAR_GAP * (len(LABEL) - 1)
    cursor, out = -total / 2, None
    for w, wp in zip(widths, pieces):
        phi = (cursor + w / 2) / R
        piece = (wp.rotate((0, 0, 0), (0, 0, 1), -math.degrees(phi))
                   .translate((R * math.sin(phi), yc + R * math.cos(phi), 0)))
        out = piece if out is None else out.add(piece)
        cursor += w + CHAR_GAP
    return out

def heart_2d():
    k = 0.6875 * HEART_S
    pts = []
    for i in range(48):
        t = 2 * math.pi * i / 48
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2*t) - 2 * math.cos(3*t) - math.cos(4*t)
        pts.append((x * k, (y + 2.6) * k))
    return cq.Workplane("XY").spline(pts, periodic=True).close()

def faces_of(wp):
    out = []
    for o in wp.vals():
        if isinstance(o, cq.Face):
            out.append(o)
        elif isinstance(o, cq.Wire):
            out.append(cq.Face.makeFromWires(o))
        elif isinstance(o, cq.Edge):
            out.append(cq.Face.makeFromWires(cq.Wire.assembleEdges([o])))
        elif isinstance(o, cq.Compound):
            out.extend(o.Faces())
    print("faces_of:", [type(o).__name__ for o in wp.vals()], "->", len(out))
    return out

def offset_solid(faces, d, h):
    off_faces = []
    for f in faces:
        ws = None
        for kind in ("arc", "intersection", "tangent"):
            try:
                ws = f.outerWire().offset2D(d, kind)
                break
            except Exception as e:
                print("offset2D", kind, "FAILED:", type(e).__name__, e)
        if not ws:
            print("WARN: offset недоступен, беру исходный контур (зазор 0)")
            ws = [f.outerWire()]
        for w in ws:
            off_faces.append(cq.Face.makeFromWires(w))
    print("offset faces:", len(off_faces))
    if not off_faces:
        raise ValueError("Пустой список контуров - проверьте шрифт (FONT_PATH)")
    return cq.Workplane("XY").newObject(off_faces).extrude(h).combine().clean()

# ---- 1. пластина с гнёздами ----
base = (cq.Workplane("XY")
        .box(L, W, T, centered=(True, True, False))
        .edges("|Z").fillet(R)
        .edges(">Z").fillet(0.5)
        .faces(">Z").workplane().center(HOLE_X, HOLE_Y).hole(HOLE_D))

tf = faces_of(text_faces())
hf = faces_of(heart_2d())
text_pocket = offset_solid(tf, BACK + GAP, TB).translate((TEXT_X, TEXT_Y, T - TB))
heart_pocket = offset_solid(hf, GAP, HB).translate((HEART_X, HEART_Y, T - HB))
base = base.cut(text_pocket).cut(heart_pocket)

# ---- 2. вставка-надпись ----
text_part = offset_solid(tf, BACK, TB).union(text_faces(LT).combine().clean())

# ---- 3. сердце ----
heart_part = heart_2d().extrude(HH)
for r in (HF, HF / 2, HF / 4):
    try:
        heart_part = heart_part.edges(">Z").fillet(r)
        break
    except Exception:
        pass

# ---- 4. люверс: стакан + крышка (шип Ø4.8 в раструб Ø5, шнур Ø3) ----
ring_bottom = (cq.Workplane("XY").circle(5.0).extrude(0.7)
               .union(cq.Workplane("XY", origin=(0, 0, 0.7))
                      .circle(HOLE_D / 2 - 0.15).extrude(T))
               .faces(">Z").workplane().hole(5.0))
ring_cap = (cq.Workplane("XY").circle(5.0).extrude(0.7)
            .union(cq.Workplane("XY", origin=(0, 0, -1.2)).circle(2.4).extrude(1.2))
            .faces(">Z").workplane().hole(3.0))

# ---- сборка: 5 деталей ----
dz = ({"text": 10, "heart": 10, "rb": -8, "rc": 8} if EXPLODED
      else {"text": 0, "heart": 0, "rb": 0, "rc": 0})
assy = (cq.Assembly(name="badge99_h")
        .add(base, name="base", color=cq.Color("white"))
        .add(text_part.translate((TEXT_X, TEXT_Y, T - TB + dz["text"])),
             name="text", color=cq.Color("black"))
        .add(heart_part.translate((HEART_X, HEART_Y, T - HB + dz["heart"])),
             name="heart", color=cq.Color("red"))
        .add(ring_bottom.translate((HOLE_X, HOLE_Y, -0.7 + dz["rb"])),
             name="ring_bottom", color=cq.Color("gray"))
        .add(ring_cap.translate((HOLE_X, HOLE_Y, T + dz["rc"])),
             name="ring_cap", color=cq.Color("gray")))

try:
    show_object(assy)     # noqa: F821
except NameError:
    pass

if __name__ == "__main__":
    for name, part in [("base", base), ("text", text_part), ("heart", heart_part),
                       ("ring_bottom", ring_bottom), ("ring_cap", ring_cap)]:
        cq.exporters.export(part, PREFIX + name + ".stl")
    assy.export(PREFIX + "badge_h.step")
import cadquery as cq
import math
import os

# ---------------- параметры (мм) ----------------
# L, W, T убраны, так как размеры теперь берем из 3D-модели
R = 9.0  # (не используется для 3D-модели, но оставлено для совместимости)
HOLE_D, HOLE_Y = 8.0, 28.0 # Отверстие для подвеса (Y-позицию возможно придется подстроить под форму)
HOLE_X = -10
FONT, FONT_PATH = "Arial", None
TEXT_X = 2
TEXT_ROT  = 36
TEXT_Y = -5.0             # смещение надписи по Y
BACK, LT = 1.0, 2.6       # толщина подложки букв и толщина самих букв
TB = 1.2                  # глубина «кармана» под надпись
HEART_X = -9.0  
HEART_ROT = 36.0
HEART_Y, HEART_S = -30.0, 1.0 # позиция и масштаб сердца
HB, HH, HF = 1.5, 3.3, 0.8    # глубина кармана, высота и радиус фаски сердца

GAP = 0.2
EXPLODED = True

ARC = True
ARC_RISE = 4.0
ARC_HALF = 25.0
CHAR_GAP = 0.6
ARC_SIZE = 10.0

# ================= НАСТРОЙКИ 3D-МОДЕЛИ =================
MODEL_PATH = r"D:\Git\CadQuery\tag\UralMash.stp" 
 
TARGET_WIDTH = 60.0  # Ширина, под которую масштабируем модель
# =======================================================

def _arc():
    yc = -ARC_HALF ** 2 / (2 * ARC_RISE)
    return yc, ARC_RISE / 2 - yc

def text_faces(dist=0.0):
    s = "68школа"
    yc, R_arc = _arc()
    pieces, widths = [], []
    for c in s:
        wp = (cq.Workplane("XY")
              .text(c, ARC_SIZE, dist, font=FONT, fontPath=FONT_PATH,
                    kind="bold", halign="center", valign="bottom"))
        objs = wp.vals()
        w = objs[0].BoundingBox().xlen if objs else 0.0
        widths.append(w if w > 0 else ARC_SIZE * 0.3)
        pieces.append(wp)
    total = sum(widths) + CHAR_GAP * (len(s) - 1)
    cursor, out = -total / 2, None
    for w, wp in zip(widths, pieces):
        phi = (cursor + w / 2) / R_arc
        piece = (wp.rotate((0, 0, 0), (0, 0, 1), -math.degrees(phi))
                   .translate((R_arc * math.sin(phi), yc + R_arc * math.cos(phi), 0)))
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

def spin(wp, deg):
    if abs(deg) < 1e-9:
        return wp
    # Берем габариты напрямую у объекта (это надежнее для одиночных контуров)
    b = wp.val().BoundingBox()
    cx, cy = (b.xmin + b.xmax) / 2, (b.ymin + b.ymax) / 2
    return wp.rotate((cx, cy, 0), (cx, cy, 1), deg)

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
                ws = f.outerWire().offset2D(d, kind)
                break
            except Exception: pass
        if not ws: ws = [f.outerWire()]
        for w in ws: off_faces.append(cq.Face.makeFromWires(w))
    return cq.Workplane("XY").newObject(off_faces).extrude(h).combine().clean()

# ---- 1. ЗАГРУЗКА 3D-МОДЕЛИ И АВТОПОВОРОТ ----
if os.path.exists(MODEL_PATH):
    print(f"Загрузка {MODEL_PATH}...")
    base = cq.importers.importStep(MODEL_PATH)
    
    bb = base.val().BoundingBox()
    
    # Проверяем, какая сторона самая тонкая
    if bb.zlen > bb.xlen or bb.zlen > bb.ylen:
        if bb.ylen <= bb.xlen:
            # Если Y — это толщина, поворачиваем вокруг X на 90 градусов
            print("Поворот вокруг оси X (модель лежала на боку)...")
            base = base.rotate((0, 0, 0), (1, 0, 0), 90)
        else:
            # Если X — это толщина, поворачиваем вокруг Y на 90 градусов
            print("Поворот вокруг оси Y (модель стояла)...")
            base = base.rotate((0, 0, 0), (0, 1, 0), 90)
    
    # Обновляем габариты после поворота
    bb = base.val().BoundingBox()
    
    # Масштабируем до нужной ширины
    scale_factor = TARGET_WIDTH / bb.xlen
    scaled_shape = base.val().scale(scale_factor)
    base = cq.Workplane("XY").newObject([scaled_shape])
    
    # Обновляем габариты после масштабирования
    bb = base.val().BoundingBox()
    
    # Центрируем по X и Y, и опускаем на плоскость Z=0
    cx, cy = (bb.xmin + bb.xmax) / 2, (bb.ymin + bb.ymax) / 2
    base = base.translate((-cx, -cy, -bb.zmin))
    bb = base.val().BoundingBox()
    print(f"Пластина: {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f}")
    print("Тип верхней грани:", base.faces(">Z").val().geomType())  # ждём PLANE
    for nm, wp, dy in [("text", text_faces(), TEXT_Y), ("heart", heart_2d(), HEART_Y)]:
        b = cq.Compound.makeCompound(wp.vals()).BoundingBox()
        print(f"{nm}: y[{b.ymin+dy:.1f} .. {b.ymax+dy:.1f}]")
    print(f"Отверстие: y={HOLE_Y}, край пластины y={bb.ymax:.1f}")
    
    # Теперь толщина T — это именно высота нашей модели по Z
    T = bb.zlen
    T_top = T
    print(f"Модель загружена. Толщина: {T:.2f} мм")
else:
    print("Файл STP не найден! Рисуем тестовый прямоугольник.")
    T = 4.0
    T_top = T
    base = (cq.Workplane("XY")
            .box(60, 92, T, centered=(True, True, False))
            .edges("|Z").fillet(R)
            .edges(">Z").fillet(0.6))
T_TARGET = 4.0
bb = base.val().BoundingBox()
if bb.zlen > T_TARGET:
    base = base.intersect(
        cq.Workplane("XY").box(bb.xlen + 20, bb.ylen + 20, T_TARGET,
                               centered=(True, True, False)))
    bb = base.val().BoundingBox()
T = T_top = bb.zlen
print(f"Толщина после срезки: {T:.2f} мм")
# ---- 2. СВЕРЛИМ ОТВЕРСТИЕ ----
# Сверлим на верхней грани (используем T_top для привязки)
base = base.faces(">Z").workplane().center(HOLE_X, HOLE_Y).hole(HOLE_D)

# ---- 3. ГНЕЗДА ПОД НАДПИСИ И СЕРДЦЕ ----
tf = faces_of(spin(text_faces(), TEXT_ROT)) 
hf = faces_of(spin(heart_2d(), HEART_ROT)) 

# Опускаем пазы ровно на верхнюю грань модели (T_top)
text_pocket = offset_solid(tf, BACK + GAP, TB).translate((TEXT_X, TEXT_Y, T_top - TB))
heart_pocket = offset_solid(hf, GAP, HB).translate((HEART_X, HEART_Y, T_top - HB))

base = base.cut(text_pocket).cut(heart_pocket)

# ---- 4. ВСТАВКИ ----
backing = offset_solid(tf, BACK, TB)
letters = spin(text_faces(LT), TEXT_ROT).combine().clean()
text_part = backing.union(letters)

# Сначала делаем 3D-тело, а затем поворачиваем сам объем (Solid)
heart_part = heart_2d().extrude(HH)
heart_part = spin(heart_part, HEART_ROT)
for r in (HF, HF / 2, HF / 4):
    try:
        heart_part = heart_part.edges(">Z").fillet(r)
        break
    except Exception: pass

# ---- 5. ЛЮВЕРС ----
# Втулка делается под фактическую толщину модели (T)
ring_bottom = (cq.Workplane("XY").circle(5.5).extrude(0.8)
               .union(cq.Workplane("XY", origin=(0, 0, 0.8))
                      .circle(HOLE_D / 2 - 0.15).extrude(T))
               .faces(">Z").workplane().hole(5.0))
ring_cap = (cq.Workplane("XY").circle(5.5).extrude(0.8)
            .union(cq.Workplane("XY", origin=(0, 0, -1.5)).circle(2.85)
            .extrude(1.5)).faces(">Z").workplane().hole(2.0))

# ---- СБОРКА ----
dz = ({"text": 16, "heart": 16, "rb": -12, "rc": 12} if EXPLODED
      else {"text": 0, "heart": 0, "rb": 0, "rc": 0})

assy = (cq.Assembly(name="badge68_3d")
        .add(base, name="base", color=cq.Color("white"))
        .add(text_part.translate((TEXT_X, TEXT_Y, T_top - TB + dz["text"])),
             name="text", color=cq.Color("black"))
        .add(heart_part.translate((HEART_X, HEART_Y, T_top - HB + dz["heart"])),
             name="heart", color=cq.Color("red"))
        .add(ring_bottom.translate((HOLE_X, HOLE_Y, -0.8 + dz["rb"])),
             name="ring_bottom", color=cq.Color("gray"))
        .add(ring_cap.translate((HOLE_X, HOLE_Y, T_top + dz["rc"])),
             name="ring_cap", color=cq.Color("gray")))

try:
    show_object(assy)
except NameError:
    pass

if __name__ == "__main__":
    cq.exporters.export(base, "base.stl")
    cq.exporters.export(text_part, "text.stl")
    cq.exporters.export(heart_part, "heart.stl")
    cq.exporters.export(ring_bottom, "ring_bottom.stl")
    cq.exporters.export(ring_cap, "ring_cap.stl")
    assy.export("badge68_3d.step")
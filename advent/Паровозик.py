import cadquery as cq
import math

# ================= ПАРАМЕТРЫ ПАНЕЛИ =================
L, W, T = 170.1, 96.1, 1.4        # ширина X, высота Y, толщина Z
FRAME_W, FRAME_TOP = 6.0, 14.0    # рамка: боковины+низ = FRAME_W, верх = FRAME_TOP
GAP = 0.2                         # паз основания = T + 2*GAP = 1.8

# ================= ЛИНИЯ РЕЛЬСА =================
RAIL_Y     = -10.0                # низ рельсы; под ней (до нижней рамки) - пустота
RAIL_THICK = 2                 # толщина рельсы-балки
WHEEL_R    = 3.5

WHEEL_CY  = 1.7 + WHEEL_R           # единый локальный Y центра колеса
B_CHASSIS = WHEEL_CY + 1          # единый локальный Y низа кузова
TRAIN_L   = -74.0

# ================= НАДПИСЬ =================
FONT, FONT_PATH = "Arial", None
LABEL, TEXT_SIZE = "Всё будет хорошо !!!", 11.0
TEXT_IN_FRAME = True
TEXT_Y = W/2 - FRAME_TOP/2
# -------------------------------------------------

def poly_solid(pts, h=T+2):
    clean = []
    for p in pts:
        if not clean or (abs(p[0]-clean[-1][0])>1e-6 or abs(p[1]-clean[-1][1])>1e-6):
            clean.append(p)
    return cq.Workplane("XY").workplane(offset=-1.0).polyline(clean).close().extrude(h).combine().clean()

def wheel(cx, h=T+2):
    return cq.Workplane("XY").workplane(offset=-1.0).circle(WHEEL_R).extrude(h).translate((cx, WHEEL_CY, 0)).combine().clean()

def coupling(x_from, x_to, h=T+2):
    return poly_solid([(x_from, B_CHASSIS-1), (x_to, B_CHASSIS-1),
                       (x_to, B_CHASSIS+1), (x_from, B_CHASSIS+1)], h)

def car_solid(x0, x1, top, wave, n_win=4):
    w = x1-x0
    pts = [(x0,B_CHASSIS),(x0,top)]
    n = 16
    for i in range(n+1):
        pts.append((x0+w*i/n, top+(wave-top)*(0.5-0.5*math.cos(2*math.pi*3*i/n))))
    pts += [(x1,top),(x1,B_CHASSIS)]
    body = poly_solid(pts)
    ww, wh = (w-4)/n_win-1.2, 5.0
    for i in range(n_win):
        wx = x0+2+i*((w-4)/n_win)+(((w-4)/n_win)-ww)/2
        body = body.cut(poly_solid([(wx,top-2-wh),(wx+ww,top-2-wh),(wx+ww,top-2),(wx,top-2)]))
    return body.union(wheel(x0+w*0.25)).union(wheel(x0+w*0.75))

def loco_solid(x0):
    s = poly_solid([(x0,B_CHASSIS),(x0+16,B_CHASSIS),(x0+16,18),(x0,18)]) \
        .union(poly_solid([(x0+10,B_CHASSIS),(x0+25,B_CHASSIS),(x0+25,24),(x0+10,24)])) \
        .union(poly_solid([(x0+3,18),(x0+7,18),(x0+8,27),(x0+2,27)])) \
        .union(poly_solid([(x0+11,18),(x0+15,18),(x0+15,22),(x0+11,22)])) \
        .cut(poly_solid([(x0+13,14),(x0+22,14),(x0+22,21),(x0+13,21)]))
    return s.union(wheel(x0+4)).union(wheel(x0+13)).union(wheel(x0+21))

def tree_plat_solid(x0):
    raw = [(-1.2,0),(-1.2,3),(-6,3),(-3.5,7),(-5,7),(-2.8,11),(-4,11),(0,16),
           (4,11),(2.8,11),(5,7),(3.5,7),(6,3),(1.2,3),(1.2,0)]
    base_h = 4.0
    plat = poly_solid([(x0, B_CHASSIS), (x0+12, B_CHASSIS), 
                       (x0+12, B_CHASSIS+base_h), (x0, B_CHASSIS+base_h)])
    cx, cy = x0 + 6, B_CHASSIS + base_h
    tree = poly_solid([(cx + px*0.7, cy + py*0.7) for px,py in raw])
    return plat.union(tree).union(wheel(x0 + 3)).union(wheel(x0 + 9))

def tender_solid(x0):
    """Мешок подарков; бант = сквозной НЕГАТИВ (дырка-бант: петли+узел+хвосты) на теле мешка."""
    B = B_CHASSIS
    cx = x0 + 7.0
    # 1. Тело мешка: пузо (полуширина 7) + шея + волнистый раструб.
    #    Средняя часть достаточно широкая, чтобы бант-дырка поместился с стенкой >=1.5 мм.
    sack_pts = [
        (x0+0.5, B),       # низ лево
        (x0+13.5, B),      # низ право
        (x0+14, B+4),      # правое пузо
        (x0+14, B+14),     # правый бок (прямой, широкий)
        (x0+11, B+16),     # шея право
        (x0+13, B+20),     # раструб право-низ
        (x0+12, B+22),     # раструб право-верх
        (x0+8,  B+21),     # волна
        (x0+7,  B+22),     # пик
        (x0+6,  B+21),     # волна
        (x0+2,  B+22),     # раструб лево-верх
        (x0+1,  B+20),     # раструб лево-низ
        (x0+3,  B+16),     # шея лево
        (x0,    B+14),     # левый бок
        (x0,    B+4),      # левое пузо
    ]
    s = poly_solid(sack_pts)

    # 2. БАНТ-НЕГАТИВ: узел + 2 петли + 2 хвоста, всё внутри тела, связано в один контур.
    knot  = poly_solid([(cx-1.2, B+10), (cx+1.2, B+10), (cx+1.2, B+13), (cx-1.2, B+13)])
    loopL = poly_solid([(cx-0.8, B+12.5), (cx-5.5, B+13.5), (cx-5.5, B+10), (cx-0.8, B+10.5)])
    loopR = poly_solid([(cx+0.8, B+12.5), (cx+5.5, B+13.5), (cx+5.5, B+10), (cx+0.8, B+10.5)])
    tailL = poly_solid([(cx-0.8, B+11), (cx-3.5, B+3), (cx-1.8, B+2.5), (cx-0.2, B+10)])
    tailR = poly_solid([(cx+0.8, B+11), (cx+3.5, B+3), (cx+1.8, B+2.5), (cx+0.2, B+10)])
    bow_neg = knot.union(loopL).union(loopR).union(tailL).union(tailR)
    s = s.cut(bow_neg)          # <-- бант как дырка

    # 3. Подарки, выглядывающие из горловины (позитив, сверху раструба)
    g1 = poly_solid([(cx-4, B+21), (cx-1, B+21), (cx-1, B+25), (cx-4, B+25)])
    g2 = poly_solid([(cx+1, B+21), (cx+4, B+21), (cx+4, B+24), (cx+1, B+24)])
    g2bow = poly_solid([(cx+2.5, B+24), (cx+1.7, B+25.5), (cx+3.3, B+25.5)])
    s = s.union(g1).union(g2).union(g2bow)

    # 4. Колёса (единая база, входят в рельсу)
    return s.union(wheel(x0+4)).union(wheel(x0+10))

def faces_of(wp):
    out=[]
    for o in wp.vals():
        if isinstance(o,cq.Face): out.append(o)
        elif isinstance(o,cq.Wire): out.append(cq.Face.makeFromWires(o))
        elif isinstance(o,cq.Compound): out.extend(o.Faces())
    return out

# ================= СБОРКА ПАНЕЛИ =================
base = cq.Workplane("XY").rect(L,W).extrude(T).combine().clean()

# --- 1. ВЫРЕЗАЕМ ПУСТОТУ ПОД РЕЛЬСОЙ (Вместо арок) ---
# Вырезаем прямоугольник от внутренней части нижней рамки до рельсы
inner_bottom = -W/2 + FRAME_W     # внутренний край нижней полосы рамки
bot_h = RAIL_Y - inner_bottom     # высота пустоты под рельсой
bottom_cut = (cq.Workplane("XY").workplane(offset=-1.0)
              .rect(L-2*FRAME_W, bot_h).extrude(T+2).combine().clean()
              .translate((0, inner_bottom + bot_h/2, 0)))
base = base.cut(bottom_cut)

# --- 2. РЕЛЬСА (Мост) ---
rail_top = RAIL_Y + RAIL_THICK
rail = (cq.Workplane("XY").workplane(offset=-1.0)
        .rect(L-2*FRAME_W, RAIL_THICK).extrude(T+2).combine().clean()
        .translate((0, RAIL_Y + RAIL_THICK/2, 0)))
base = base.union(rail)

# --- 3. ПОЕЗД И СЦЕПКИ ---
loco_x0 = TRAIN_L                 # -74.0
tree_x0 = TRAIN_L + 27            # -47.0
tender_x0 = TRAIN_L + 41          # -33.0

c1a,c1b = TRAIN_L+57, TRAIN_L+85  # -17.0 ... 11.0
c2a,c2b = TRAIN_L+88, TRAIN_L+116 # 14.0 ... 42.0
c3a,c3b = TRAIN_L+119, TRAIN_L+145# 45.0 ... 71.0

train = (loco_solid(loco_x0)
         .union(tree_plat_solid(tree_x0))
         .union(tender_solid(tender_x0))
         .union(car_solid(c1a,c1b,20,24))
         .union(car_solid(c2a,c2b,20,24))
         .union(car_solid(c3a,c3b,20,24)))

# Сцепки
train = (train.union(coupling(loco_x0+25-1, tree_x0+1))
              .union(coupling(tree_x0+12-1, tender_x0+1))
              .union(coupling(tender_x0+14-1, c1a+1))
              .union(coupling(c1b-1, c2a+1))
              .union(coupling(c2b-1, c3a+1)))

train = train.translate((0, RAIL_Y, 0))

# --- 4. ВЫРЕЗАЕМ НЕБО (Оставляя поезд целым) ---
sky_h = (W/2 - FRAME_TOP) - rail_top
sky = (cq.Workplane("XY").workplane(offset=-1.0)
       .rect(L-2*FRAME_W, sky_h).extrude(T+2).combine().clean()
       .translate((0, rail_top + sky_h/2, 0)))

base = base.cut(sky.cut(train))

# --- 5. ВЫРЕЗАЕМ НАДПИСЬ ---
if TEXT_IN_FRAME:
    tf = faces_of(cq.Workplane("XY").center(0,TEXT_Y)
                  .text(LABEL, TEXT_SIZE, 0.0, font=FONT, fontPath=FONT_PATH,
                        kind="bold", halign="center", valign="center"))
    letters = cq.Workplane("XY").workplane(offset=-1.0).newObject(tf).extrude(T+2).combine().clean()
    base = base.cut(letters)

# ================= ПОКАЗ / ЭКСПОРТ =================
try:
    show_object(base)
except NameError:
    pass

bb = base.val().BoundingBox()
print(f"Габариты: X {bb.xmin:.2f}..{bb.xmax:.2f} | Y {bb.ymin:.2f}..{bb.ymax:.2f} | Z {bb.zmin:.2f}..{bb.zmax:.2f}")

if __name__ == "__main__":
    cq.exporters.export(base, "advent_shadowbox.stl")     
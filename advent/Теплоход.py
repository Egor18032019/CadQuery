import cadquery as cq
import math

# ================= ПАРАМЕТРЫ ПАНЕЛИ (рамка №4) =================
L, W, T = 170.1, 96.1, 1.4
FRAME_W, FRAME_BOT = 6.0, 6.0
GAP = 0.2

WATER_H, WAVE_AMP, RIPPLES = 8.0, 1.5, 2
BOAT_X0, BOAT_X1 = -65.0, -5.0    # теплоход слева
SAIL_X0, SAIL_X1 =  25.0, 60.0    # парусник справа

FONT, FONT_PATH = "Arial", None
TEXT_IN_FRAME = False
LABEL, TEXT_SIZE = "Москва-река", 11.0
# -------------------------------------------------

def poly_solid(pts, h=T+2):
    clean=[]
    for p in pts:
        if not clean or (abs(p[0]-clean[-1][0])>1e-6 or abs(p[1]-clean[-1][1])>1e-6):
            clean.append(p)
    return cq.Workplane("XY").workplane(offset=-1.0).polyline(clean).close().extrude(h).combine().clean()

def wave_top(x0,x1,y,amp,cycles,n=48):
    return [(x0+(x1-x0)*i/n, y+amp*math.sin(2*math.pi*cycles*i/n)) for i in range(n+1)]

def water_solid(x0,x1,LB,h=T+2):
    top = wave_top(x0,x1,LB+WATER_H,WAVE_AMP,6)
    s = poly_solid([(x0,LB-1)] + top + [(x1,LB-1)],h)
    for k in range(RIPPLES):
        ry = LB+2.0 + k*2.6
        rip = wave_top(x0+6,x1-6,ry,0.6,5)
        s = s.cut(poly_solid([(x0+6,ry-0.4)] + [(px,py+0.4) for px,py in rip] +
                             [(x1-6,ry-0.4)] + [(px,py-0.4) for px,py in reversed(rip)],h))
    return s

def boat_solid(x0,x1,WT,h=T+2):
    """Теплоход: корпус + 2 палубы с окнами + рубка + труба + мачта с флагом."""
    hb, ht = WT-2, WT+4
    hull = poly_solid([(x0,hb),(x1-8,hb),(x1,ht),(x0,ht)],h)
    d1t = ht+6
    deck1 = poly_solid([(x0+2,ht),(x1-6,ht),(x1-6,d1t),(x0+2,d1t)],h)
    d2t = d1t+5
    deck2 = poly_solid([(x0+6,d1t),(x1-14,d1t),(x1-14,d2t),(x0+6,d2t)],h)
    wht = d2t+4
    wheel = poly_solid([(x1-26,d2t),(x1-14,d2t),(x1-14,wht),(x1-26,wht)],h)
    s = hull.union(deck1).union(deck2).union(wheel)
    for i in range(8):
        wx = x0+4 + i*((x1-10-(x0+4))/8)
        s = s.cut(poly_solid([(wx,ht+1.5),(wx+4,ht+1.5),(wx+4,ht+4.5),(wx,ht+4.5)],h))
    for i in range(5):
        wx = x0+8 + i*((x1-16-(x0+8))/5)
        s = s.cut(poly_solid([(wx,d1t+1.2),(wx+4,d1t+1.2),(wx+4,d1t+3.8),(wx,d1t+3.8)],h))
    s = s.cut(poly_solid([(x1-24,d2t+1),(x1-20,d2t+1),(x1-20,d2t+3),(x1-24,d2t+3)],h))
    s = s.cut(poly_solid([(x1-19,d2t+1),(x1-15,d2t+1),(x1-15,d2t+3),(x1-19,d2t+3)],h))
    fx = x0+16
    s = s.union(poly_solid([(fx,d2t),(fx+4,d2t),(fx+5,d2t+5),(fx+1,d2t+5)],h))
    mx = x0+8
    s = s.union(poly_solid([(mx-0.4,d2t),(mx+0.4,d2t),(mx+0.4,d2t+6),(mx-0.4,d2t+6)],h))
    s = s.union(poly_solid([(mx+0.4,d2t+6),(mx+6,d2t+5.2),(mx+5,d2t+3.6),(mx+6,d2t+2),(mx+0.4,d2t+2.8)],h))
    return s

def sailboat_solid(x0,x1,WT,h=T+2):
    """Парусник: лодка-трапеция + мачта + грот (большой треугольник) + стаксель (малый) + флаг."""
    ht = WT+2                                   # верх борта
    hull = poly_solid([(x0,ht),(x1,ht),(x1-4,WT-1.5),(x0+4,WT-1.5)],h)   # низ входит в воду
    mx = x0 + (x1-x0)*0.45                      # мачта
    mast_top = WT+16
    s = hull.union(poly_solid([(mx-0.5,ht),(mx+0.5,ht),(mx+0.5,mast_top),(mx-0.5,mast_top)],h))
    # грот (слева от мачты, большой) + гик
    s = s.union(poly_solid([(mx-0.5,WT+4),(mx-0.5,WT+15),(x0+2,WT+4)],h))
    s = s.union(poly_solid([(x0+2,WT+3.6),(mx,WT+3.6),(mx,WT+4.4),(x0+2,WT+4.4)],h))
    # стаксель (справа, малый)
    s = s.union(poly_solid([(mx+0.5,WT+4),(mx+0.5,WT+12),(x1-2,WT+4)],h))
    # флаг на топе мачты
    s = s.union(poly_solid([(mx+0.5,mast_top),(mx+4,mast_top-0.8),(mx+0.5,mast_top-1.6)],h))
    return s

def faces_of(wp):
    out=[]
    for o in wp.vals():
        if isinstance(o,cq.Face): out.append(o)
        elif isinstance(o,cq.Wire): out.append(cq.Face.makeFromWires(o))
        elif isinstance(o,cq.Compound): out.extend(o.Faces())
    return out

# ================= СБОРКА =================
base = cq.Workplane("XY").rect(L,W).extrude(T).combine().clean()
LB = -W/2 + FRAME_BOT
x0,x1 = -L/2+FRAME_W, L/2-FRAME_W
WT = LB + WATER_H

scene = water_solid(x0,x1,LB)
scene = scene.union(boat_solid(BOAT_X0,BOAT_X1,WT))
scene = scene.union(sailboat_solid(SAIL_X0,SAIL_X1,WT))

sky_h = (W/2-FRAME_W) - LB
sky = (cq.Workplane("XY").workplane(offset=-1.0).rect(L-2*FRAME_W,sky_h).extrude(T+2)
       .combine().clean().translate((0,LB+sky_h/2,0)))
base = base.cut(sky.cut(scene))

if TEXT_IN_FRAME:
    tf = faces_of(cq.Workplane("XY").center(0,-W/2+FRAME_BOT/2)
                  .text(LABEL,TEXT_SIZE,0.0,font=FONT,fontPath=FONT_PATH,
                        kind="bold",halign="center",valign="center"))
    letters = cq.Workplane("XY").workplane(offset=-1.0).newObject(tf).extrude(T+2).combine().clean()
    base = base.cut(letters)

try: show_object(base)
except NameError: pass

bb = base.val().BoundingBox()
print(f"X {bb.xmin:.2f}..{bb.xmax:.2f} | Y {bb.ymin:.2f}..{bb.ymax:.2f} | Z {bb.zmin:.2f}..{bb.zmax:.2f}")

if __name__ == "__main__":
    cq.exporters.export(base, "advent_river.stl")
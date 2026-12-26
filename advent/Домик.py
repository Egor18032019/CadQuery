import cadquery as cq
import math

# ================= ПАРАМЕТРЫ ПАНЕЛИ (рамка №2) =================
L, W, T = 170.1, 96.1, 1.4
FRAME_W, FRAME_BOT = 6.0, 14.0
GAP = 0.2

DRIFT_AMP, DRIFT_HILLS = 5.0, 4

FONT, FONT_PATH = "Arial", None
LABEL, TEXT_SIZE = "Всё будет хорошо !", 11.0
TEXT_Y = -W/2 + FRAME_BOT/2

# Раскладка пейзажа: (тип, x, масштаб). Меняй порядок/позиции freely.
LAYOUT = [("tree",-70,1.0), ("tree",-54,0.8), ("house",-36,1.0), ("tree",-14,1.2),
          ("snowman",4,1.0), ("tree",24,0.9), ("tree",44,1.2), ("tree",64,0.8)]
# -------------------------------------------------

def poly_solid(pts, h=T+2):
    clean=[]
    for p in pts:
        if not clean or (abs(p[0]-clean[-1][0])>1e-6 or abs(p[1]-clean[-1][1])>1e-6):
            clean.append(p)
    return cq.Workplane("XY").workplane(offset=-1.0).polyline(clean).close().extrude(h).combine().clean()

def circle_solid(cx, cy, r, h=T+2):
    return cq.Workplane("XY").workplane(offset=-1.0).circle(r).extrude(h).translate((cx,cy,0)).combine().clean()

def drift_solid(x0,x1,y0,amp,hills,h=T+2):
    n=hills*8
    pts=[(x0,y0)]
    for i in range(n+1):
        pts.append((x0+(x1-x0)*i/n, y0+2+amp*(0.5-0.5*math.cos(2*math.pi*hills*i/n))))
    pts.append((x1,y0))
    return poly_solid(pts,h)

def tree_solid(x,y,s,h=T+2):
    raw=[(-1.2,0),(-1.2,3),(-6,3),(-3.5,7),(-5,7),(-2.8,11),(-4,11),(0,16),
         (4,11),(2.8,11),(5,7),(3.5,7),(6,3),(1.2,3),(1.2,0)]
    return poly_solid([(x+px*s,y+py*s) for px,py in raw],h)

def house_solid(x,y,s=1.0,h=T+2):
    """Избушка: стена + крыша с карнизом + труба + окно + чердачное окошко."""
    w, hw, hr = 20*s, 10*s, 7*s
    body = poly_solid([(x-w/2,y),(x+w/2,y),(x+w/2,y+hw),(x-w/2,y+hw)],h)
    roof = poly_solid([(x-w/2-2*s,y+hw),(x+w/2+2*s,y+hw),(x,y+hw+hr)],h)
    chx = x+w*0.25
    chimney = poly_solid([(chx-1.2*s,y+hw+hr*0.4),(chx+1.2*s,y+hw+hr*0.4),
                          (chx+1.2*s,y+hw+hr*0.4+3*s),(chx-1.2*s,y+hw+hr*0.4+3*s)],h)
    sld = body.union(roof).union(chimney)
    sld = sld.cut(poly_solid([(x-3*s,y+hw-6*s),(x+3*s,y+hw-6*s),(x+3*s,y+hw-2*s),(x-3*s,y+hw-2*s)],h))  # окно
    sld = sld.cut(circle_solid(x, y+hw+hr*0.35, 1.5*s, h))   # чердачное окошко
    return sld

def snowman_solid(x,y,s=1.0,h=T+2):
    """Снеговик: 3 кома + ведро + руки-ветки + нос-морковка + пуговицы-дырки."""
    r1,r2,r3 = 5*s,3.75*s,2.75*s
    c1y = y+r1
    c2y = c1y+r1+r2-1*s
    c3y = c2y+r2+r3-1*s
    sld = circle_solid(x,c1y,r1,h).union(circle_solid(x,c2y,r2,h)).union(circle_solid(x,c3y,r3,h))
    # ведро-шляпа
    sld = sld.union(poly_solid([(x-3*s,c3y+r3-1*s),(x+3*s,c3y+r3-1*s),(x+3*s,c3y+r3+0.5*s),(x-3*s,c3y+r3+0.5*s)],h))
    sld = sld.union(poly_solid([(x-2*s,c3y+r3+0.5*s),(x+2*s,c3y+r3+0.5*s),(x+2*s,c3y+r3+4*s),(x-2*s,c3y+r3+4*s)],h))
    # руки-ветки
    sld = sld.union(poly_solid([(x-r2+0.5*s,c2y),(x-8*s,c2y+2*s),(x-8*s,c2y+3.2*s),(x-r2+0.5*s,c2y+1.2*s)],h))
    sld = sld.union(poly_solid([(x+r2-0.5*s,c2y),(x+8*s,c2y+2*s),(x+8*s,c2y+3.2*s),(x+r2-0.5*s,c2y+1.2*s)],h))
    # нос-морковка
    sld = sld.union(poly_solid([(x+r3-0.5*s,c3y+0.8*s),(x+6*s,c3y-0.2*s),(x+r3-0.5*s,c3y-0.8*s)],h))
    # пуговицы-дырки
    sld = sld.cut(circle_solid(x,c2y,0.8*s,h)).cut(circle_solid(x,c1y,0.8*s,h))
    return sld

def faces_of(wp):
    out=[]
    for o in wp.vals():
        if isinstance(o,cq.Face): out.append(o)
        elif isinstance(o,cq.Wire): out.append(cq.Face.makeFromWires(o))
        elif isinstance(o,cq.Compound): out.extend(o.Faces())
    return out

# ================= СБОРКА =================
base = cq.Workplane("XY").rect(L,W).extrude(T).combine().clean()
land_base = -W/2 + FRAME_BOT
x0,x1 = -L/2+FRAME_W, L/2-FRAME_W

landscape = drift_solid(x0,x1,land_base-1,DRIFT_AMP,DRIFT_HILLS)
for kind,tx,ts in LAYOUT:
    if kind=="tree":    landscape = landscape.union(tree_solid(tx,land_base+0.5,ts))
    elif kind=="house": landscape = landscape.union(house_solid(tx,land_base+0.5,ts))
    elif kind=="snowman": landscape = landscape.union(snowman_solid(tx,land_base+0.5,ts))

sky_h = (W/2-FRAME_W) - land_base
sky = (cq.Workplane("XY").workplane(offset=-1.0).rect(L-2*FRAME_W,sky_h).extrude(T+2)
       .combine().clean().translate((0,land_base+sky_h/2,0)))
base = base.cut(sky.cut(landscape))

tf = faces_of(cq.Workplane("XY").center(0,TEXT_Y)
              .text(LABEL,TEXT_SIZE,0.0,font=FONT,fontPath=FONT_PATH,
                    kind="bold",halign="center",valign="center"))
letters = cq.Workplane("XY").workplane(offset=-1.0).newObject(tf).extrude(T+2).combine().clean()
base = base.cut(letters)

try: show_object(base)
except NameError: pass

bb = base.val().BoundingBox()
print(f"X {bb.xmin:.2f}..{bb.xmax:.2f} | Y {bb.ymin:.2f}..{bb.ymax:.2f} | Z {bb.zmin:.2f}..{bb.zmax:.2f}")

if __name__ == "__main__":
    cq.exporters.export(base, "advent_winter.stl")
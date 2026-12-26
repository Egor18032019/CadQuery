import cadquery as cq
import math

# ================= ПАРАМЕТРЫ ПАНЕЛИ =================
L, W, T = 170.1, 96.1, 1.4
FRAME_W = 6.0                      
GAP = 0.2

WALL_H   = 10.0                    
MERLON_W, MERLON_H, MERLON_GAP = 4.0, 3.0, 3.0   

FONT, FONT_PATH = "Arial", None
TEXT_IN_FRAME = False              
LABEL, TEXT_SIZE = "Москва", 11.0
FRAME_BOT = 6.0                    # Толщина нижней рамки
TEXT_Y = -W/2 + FRAME_BOT/2

STAR_OVERLAP = 0.6 
CROSS_OVERLAP   = 0.5 
CROSS_SLANT_DEG = -30    

GAP_BELOW_WALL = 25.0              # <--- РАССТОЯНИЕ ОТ НИЖНЕЙ РАМКИ ДО СТЕНЫ
# -------------------------------------------------

def flag_solid(x, ybase, h=T+2):
    pole = poly_solid([(x-0.4,ybase),(x+0.4,ybase),(x+0.4,ybase+7),(x-0.4,ybase+7)],h)
    banner = poly_solid([(x+0.4,ybase+7),(x+6,ybase+6.2),(x+5,ybase+4.6),
                         (x+6,ybase+3),(x+0.4,ybase+3.8)],h)
    return pole.union(banner)

def poly_solid(pts, h=T+2):
    clean=[]
    for p in pts:
        if not clean or (abs(p[0]-clean[-1][0])>1e-6 or abs(p[1]-clean[-1][1])>1e-6):
            clean.append(p)
    return cq.Workplane("XY").workplane(offset=-1.0).polyline(clean).close().extrude(h).combine().clean()

def circle_solid(cx,cy,r,h=T+2):
    return cq.Workplane("XY").workplane(offset=-1.0).circle(r).extrude(h).translate((cx,cy,0)).combine().clean()

def onion(cx,y,r,h=T+2):
    pts=[(cx-r*0.6,y),(cx-r*1.1,y+r*0.7),(cx-r*0.9,y+r*1.3),(cx-r*0.25,y+r*1.9),(cx,y+r*2.3),
         (cx+r*0.25,y+r*1.9),(cx+r*0.9,y+r*1.3),(cx+r*1.1,y+r*0.7),(cx+r*0.6,y)]
    return poly_solid(pts,h)

def cross(cx, ybase, s=1.0, h=T+2):
    H = 8*s
    sld = poly_solid([(cx-0.4*s,ybase),(cx+0.4*s,ybase),(cx+0.4*s,ybase+H),(cx-0.4*s,ybase+H)],h)
    yt = ybase+6.9*s
    sld = sld.union(poly_solid([(cx-1.2*s,yt-0.35*s),(cx+1.2*s,yt-0.35*s),(cx+1.2*s,yt+0.35*s),(cx-1.2*s,yt+0.35*s)],h))
    ym = ybase+5.4*s
    sld = sld.union(poly_solid([(cx-2.5*s,ym-0.4*s),(cx+2.5*s,ym-0.4*s),(cx+2.5*s,ym+0.4*s),(cx-2.5*s,ym+0.4*s)],h))
    ys = ybase+2.2*s
    a = math.radians(CROSS_SLANT_DEG)
    dx,dy = math.cos(a),math.sin(a)
    nx,ny = -math.sin(a),math.cos(a)
    hl,th = 1.6*s,0.7*s
    pts=[]
    for sd,sn in [(1,1),(-1,1),(-1,-1),(1,-1)]:
        pts.append((cx+dx*hl*sd+nx*th/2*sn, ys+dy*hl*sd+ny*th/2*sn))
    sld = sld.union(poly_solid(pts,h))
    return sld
 
def star5(cx,cy,ro,ri,h=T+2):
    pts=[]
    for i in range(10):
        r = ro if i%2==0 else ri
        a = math.radians(90 + i*36)
        pts.append((cx+r*math.cos(a), cy+r*math.sin(a)))
    return poly_solid(pts,h)

def merlon(x,y,w,hh,h=T+2):
    m = poly_solid([(x,y),(x+w,y),(x+w,y+hh),(x+w*0.62,y+hh),(x+w*0.5,y+hh*0.45),
                    (x+w*0.38,y+hh),(x,y+hh)],h)
    cx, cy = x+w/2, y+hh*0.25
    hole = poly_solid([(cx, cy-0.5), (cx+0.5, cy), (cx, cy+0.5), (cx-0.5, cy)], h)
    return m.cut(hole)

def wall_and_merlons(x0,x1,LB,h=T+2):
    s = poly_solid([(x0,LB-1),(x1,LB-1),(x1,LB+WALL_H),(x0,LB+WALL_H)],h)
    period = MERLON_W+MERLON_GAP
    x = x0
    while x+MERLON_W <= x1:
        s = s.union(merlon(x, LB+WALL_H, MERLON_W, MERLON_H, h))
        x += period
    return s

def spasskaya(x,LB,h=T+2):
    s = poly_solid([(x-8,LB),(x+8,LB),(x+8,LB+20),(x-8,LB+20)],h)
    s = s.union(poly_solid([(x-6,LB+20),(x+6,LB+20),(x+6,LB+28),(x-6,LB+28)],h))
    s = s.union(poly_solid([(x-4,LB+28),(x+4,LB+28),(x+4,LB+34),(x-4,LB+34)],h))
    tent_top = LB+52
    s = s.union(poly_solid([(x-5,LB+34),(x+5,LB+34),(x,tent_top)],h))
    ri = 1.2
    s = s.union(star5(x, tent_top + ri - STAR_OVERLAP, 3.0, ri, h))
    s = s.cut(circle_solid(x,LB+24,2.5,h))
    gate = poly_solid([(x-3,LB),(x+3,LB),(x+3,LB+5),(x-3,LB+5)],h).union(circle_solid(x,LB+5,3,h))
    return s.cut(gate)

def bell_tower(x,LB,h=T+2):
    dome_top = LB+44 + 3.0*2.
    s = poly_solid([(x-6,LB),(x+6,LB),(x+6,LB+20),(x-6,LB+20)],h)
    s = s.union(poly_solid([(x-4.5,LB+20),(x+4.5,LB+20),(x+4.5,LB+32),(x-4.5,LB+32)],h))
    s = s.union(poly_solid([(x-3,LB+32),(x+3,LB+32),(x+3,LB+42),(x-3,LB+42)],h))
    s = s.union(poly_solid([(x-2,LB+42),(x+2,LB+42),(x+2,LB+44),(x-2,LB+44)],h))
    s = s.union(onion(x,LB+44,3.0,h))
    s = s.union(cross(x, dome_top - CROSS_OVERLAP, 0.8, h))
    return s

def cathedral(x,LB,h=T+2):
    s = poly_solid([(x-13,LB),(x+13,LB),(x+13,LB+12),(x-13,LB+12)],h)
    for dx,dr,dh in [(-8,3.0,4),(0,3.5,6),(8,3.0,4)]:
        dome_top = LB + 12 + dh + dr*2.3 
        s = s.union(poly_solid([(x+dx-2,LB+12),(x+dx+2,LB+12),(x+dx+2,LB+12+dh),(x+dx-2,LB+12+dh)],h))
        s = s.union(onion(x+dx,LB+12+dh,dr,h))
        s = s.union(cross(x+dx, dome_top - CROSS_OVERLAP, 0.7, h))
    return s

def round_tower(x,LB,topper="star",h=T+2):
    s = poly_solid([(x-6,LB),(x+6,LB),(x+6,LB+16),(x-6,LB+16)],h)
    s = s.union(poly_solid([(x-7,LB+16),(x+7,LB+16),(x,LB+30)],h))
    spire_top = LB+33
    s = s.union(poly_solid([(x-0.6,LB+30),(x+0.6,LB+30),(x+0.6,spire_top),(x-0.6,spire_top)],h))
    if topper=="star":
        ri = 0.9
        s = s.union(star5(x, spire_top + ri - STAR_OVERLAP, 2.2, ri, h))
    elif topper=="flag":
        s = s.union(flag_solid(x, spire_top - STAR_OVERLAP, h))
    else:
        s = s.union(circle_solid(x, spire_top + 1.5 - STAR_OVERLAP, 1.5, h))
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

# База стены = нижняя рамка + отступ (GAP_BELOW_WALL)
inner_bottom = -W/2 + FRAME_BOT
LB = inner_bottom + GAP_BELOW_WALL
x0,x1 = -L/2+FRAME_W, L/2-FRAME_W

# Силуэт Кремля
kremlin = wall_and_merlons(x0,x1,LB)
kremlin = (kremlin
           .union(round_tower(-62,LB,topper="ball"))    
           .union(spasskaya(-25,LB))                     
           .union(bell_tower(8,LB))                      
           .union(cathedral(38,LB))                      
           .union(round_tower(66,LB,topper="flag")))   

# Небо выше базы силуэта, минус сам силуэт
sky_h = (W/2-FRAME_W) - LB
sky = (cq.Workplane("XY").workplane(offset=-1.0).rect(L-2*FRAME_W,sky_h).extrude(T+2)
       .combine().clean().translate((0,LB+sky_h/2,0)))
base = base.cut(sky.cut(kremlin))

# === ИЗМЕНЕНИЕ: ВЫРЕЗАЕМ ПУСТОТУ ПОД КРЕМЛЁМ ===
# Прямоугольник от внутренней части нижней рамки до базы стены (LB)
empty_h = LB - inner_bottom
if empty_h > 0:
    bottom_void = (cq.Workplane("XY").workplane(offset=-1.0)
                   .rect(L-2*FRAME_W, empty_h).extrude(T+2)
                   .translate((0, inner_bottom + empty_h/2, 0)))
    base = base.cut(bottom_void)

if TEXT_IN_FRAME:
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
    cq.exporters.export(base, "advent_kremlin.stl")
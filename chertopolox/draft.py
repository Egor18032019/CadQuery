"""
Схемы абриса «Чертополоха» для CadQuery — РАБОЧАЯ ВЕРСИЯ
"""

import cadquery as cq
import math

# ================= ПАРАМЕТРЫ =================
MODE = "VIATOR"
# VIATOR / ALL / SERGIUS
THICKNESS = 0.6

CHEST_X = 0.0
CHEST_Y = 20.0
RING_R = 14.0
NIMBUS_R = 20.0
NODE_R = 1.2
SCAR_R = 0.8
CORE_R = 3.0
CORE_NONE_R = 4.0
CORE_NONE_W = 1.2

MERIDIAN_W = 1.2
INLET_W = 1.2
SPOKE_W = 1.0
MARKER_R = 1.8
BODY_LINE = 0.8


# ================= ХЕЛПЕРЫ =================

def P(deg, r):
    """Точка на окружности. 0° = восток, против часовой."""
    a = math.radians(deg)
    return (CHEST_X + r * math.cos(a), CHEST_Y + r * math.sin(a))


def safe_union(base, part):
    """Union с проверкой на None."""
    if part is None:
        return base
    if base is None:
        return part
    try:
        return base.union(part)
    except Exception as e:
        print(f"  union failed: {e}")
        return base


def make_ring(radius, thickness=THICKNESS, cx=CHEST_X, cy=CHEST_Y):
    return (cq.Workplane("XY")
            .center(cx, cy)
            .circle(radius)
            .circle(radius - thickness)
            .extrude(THICKNESS))


def make_disc(radius, cx=CHEST_X, cy=CHEST_Y):
    return (cq.Workplane("XY")
            .center(cx, cy)
            .circle(radius)
            .extrude(THICKNESS))


def make_line(x1, y1, x2, y2, width=1.0):
    """Отрезок. transformed() — правильный поворот вокруг центра."""
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy)
    if length < 1e-6:
        return None
    angle = math.degrees(math.atan2(dy, dx))
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    return (cq.Workplane("XY")
            .transformed(offset=(cx, cy), rotate=(0, 0, angle))
            .rect(length, width)
            .extrude(THICKNESS))


def make_node(x, y, r=NODE_R):
    return (cq.Workplane("XY")
            .center(x, y)
            .circle(r)
            .extrude(THICKNESS))


def make_arc(cx, cy, radius, a1, a2, width, segments=48):
    """Дуга из хорд. 48 сегментов — зазоры < 0.05 мм, незаметны при печати."""
    # Защита от перехода через 0° (например, 315° -> 0°)
    if a2 <= a1:
        a2 += 360.0
    solid = None
    for i in range(segments):
        t1 = a1 + (a2 - a1) * i / segments
        t2 = a1 + (a2 - a1) * (i + 1) / segments
        x1 = cx + radius * math.cos(math.radians(t1))
        y1 = cy + radius * math.sin(math.radians(t1))
        x2 = cx + radius * math.cos(math.radians(t2))
        y2 = cy + radius * math.sin(math.radians(t2))
        seg = make_line(x1, y1, x2, y2, width)
        solid = safe_union(solid, seg)
    return solid


def make_route(points, width=MERIDIAN_W, joint_r=None):
    """Ломаная меридиан + круглые суставы в точках излома."""
    if len(points) < 2:
        return None
    if joint_r is None:
        joint_r = width * 0.75
    
    solid = None
    for i in range(len(points) - 1):
        seg = make_line(points[i][0], points[i][1],
                       points[i + 1][0], points[i + 1][1], width)
        solid = safe_union(solid, seg)
    for i in range(1, len(points) - 1):
        joint = make_node(points[i][0], points[i][1], joint_r)
        solid = safe_union(solid, joint)
    return solid


def make_marker(x, y, r=MARKER_R):
    return make_node(x, y, r)


def make_hand(x, y):
    """Кисть: окружность + 5 пальцев."""
    solid = make_node(x, y, 3.0)
    finger_angles = [90, 162, 234, 306, 18]
    finger_length = 4.0
    finger_width = 0.8
    for angle in finger_angles:
        a = math.radians(angle)
        fx = x + 3.0 * math.cos(a)
        fy = y + 3.0 * math.sin(a)
        fx2 = x + (3.0 + finger_length) * math.cos(a)
        fy2 = y + (3.0 + finger_length) * math.sin(a)
        finger = make_line(fx, fy, fx2, fy2, finger_width)
        solid = safe_union(solid, finger)
    return solid


def make_seal_retribution(x, y):
    """Печать воздаяния: 5-конечная звезда в круге (на правой руке)."""
    # Внешнее кольцо печати
    ring = make_ring(6.5, 0.9, cx=x, cy=y)
    # Пятиконечная звезда внутри
    ro, ri = 4.6, 1.9
    pts = []
    for i in range(10):
        r = ro if i % 2 == 0 else ri
        a = math.radians(90 + 36 * i)
        pts.append((x + r * math.cos(a), y + r * math.sin(a)))
    star = cq.Workplane("XY").polyline(pts).close().extrude(THICKNESS)
    return safe_union(ring, star)


# ================= КОНТУР ТЕЛА =================

_BODY_RIGHT_HALF = [
    (0, 100), (10, 98), (20, 95), (25, 90), (28, 82), (26, 75),
    (22, 68), (17, 65), (12, 62), (16, 60), (20, 58), (27, 56),
    (35, 55), (39, 52), (42, 48), (44, 42), (45, 35), (46, 25),
    (47, 15), (47, 5), (47, -5), (46, -10), (45, -15), (42, -17),
    (38, -18), (35, -14), (33, -10), (34, -3), (36, 5), (36, 12),
    (35, 20), (33, 28), (30, 35), (28, 33), (26, 32), (24, 24),
    (22, 15), (21, 8), (20, 0), (22, -8), (24, -15), (25, -22),
    (26, -30), (25, -36), (24, -42), (23, -51), (22, -60), (21, -69),
    (20, -78), (19, -85), (18, -92), (19, -95), (20, -98), (17, -100),
    (14, -102), (11, -101), (8, -100), (8, -96), (8, -92), (7, -86),
    (6, -80), (5, -70), (5, -60), (5, -51), (6, -42), (6, -36),
    (6, -30), (5, -27), (4, -25), (2, -25), (0, -25),
]

ANCHOR = {
    "neck": (0, 62), "clav_r": (12, 62), "clav_l": (-12, 62),
    "shld_r": (35, 55), "shld_l": (-35, 55),
    "elb_r": (47, 15), "elb_l": (-47, 15),
    "hand_r": (38, -18), "hand_l": (-38, -18),
    "pelv_r": (24, -15), "pelv_l": (-24, -15),
    "knee_r": (20, -78), "knee_l": (-20, -78),
    "foot_r": (14, -102), "foot_l": (-14, -102),
    "head": (0, 92),
}


def get_body_points():
    right = _BODY_RIGHT_HALF
    left = [(-x, y) for x, y in reversed(right)]
    return right + left[1:-1]


def build_body_outline(thickness=BODY_LINE):
    pts = get_body_points()
    wp = cq.Workplane("XY").polyline(pts).close()
    outer = wp.extrude(thickness)
    factor = 1.0 - (thickness / 50.0)
    inner_pts = [(x * factor, y * factor) for x, y in pts]
    inner = cq.Workplane("XY").polyline(inner_pts).close().extrude(thickness)
    return outer.cut(inner)


# ================= СХЕМА: СЕРЫЙ =================

def build_sergius():
    solid = None

    def add(part):
        nonlocal solid
        solid = safe_union(solid, part)

    # Ядро
    add(make_disc(CORE_R))

    # Оправа: 3 узла
    angles = [90, 210, 330]
    nodes = []
    for a in angles:
        x, y = P(a, RING_R)
        add(make_node(x, y, NODE_R * 1.5))
        nodes.append((a, x, y))

    # Дуги оправы
    for i in range(len(nodes)):
        a1 = nodes[i][0]
        a2 = nodes[(i + 1) % len(nodes)][0]
        add(make_arc(CHEST_X, CHEST_Y, RING_R, a1, a2, 1.0, segments=48))

    # Нимб
    add(make_arc(CHEST_X, CHEST_Y, NIMBUS_R, 55, 125, 1.5, segments=48))

    # Изливы
    for a, x, y in nodes:
        sx, sy = P(a, CORE_R * 0.9)
        add(make_line(sx, sy, x, y, MERIDIAN_W))

    # Входящие меридианы
    for a in (15, 165, 250):
        x1, y1 = P(a, 22.0)
        x2, y2 = P(a, CORE_R + 0.8)
        add(make_line(x1, y1, x2, y2, INLET_W))

    # Меридианы по телу
    add(make_route([P(330, RING_R), ANCHOR["clav_r"], ANCHOR["shld_r"],
                    ANCHOR["elb_r"], ANCHOR["hand_r"]], width=MERIDIAN_W))
    add(make_hand(*ANCHOR["hand_r"]))
    add(make_route([P(210, RING_R), ANCHOR["clav_l"], ANCHOR["shld_l"],
                    ANCHOR["elb_l"], ANCHOR["hand_l"]], width=MERIDIAN_W))
    add(make_hand(*ANCHOR["hand_l"]))
    add(make_route([P(330, RING_R), ANCHOR["pelv_r"], ANCHOR["knee_r"],
                    ANCHOR["foot_r"]], width=MERIDIAN_W))
    add(make_node(*ANCHOR["foot_r"], 2.0))
    add(make_route([P(210, RING_R), ANCHOR["pelv_l"], ANCHOR["knee_l"],
                    ANCHOR["foot_l"]], width=MERIDIAN_W))
    add(make_node(*ANCHOR["foot_l"], 2.0))
    add(make_route([(CHEST_X, CHEST_Y + NIMBUS_R), ANCHOR["neck"],
                    ANCHOR["head"]], width=MERIDIAN_W))
    add(make_node(*ANCHOR["head"], 4.0))

    # Проклятье в правой ноге
    kx, ky = ANCHOR["knee_r"]
    add(make_ring(7.0, 3.0, cx=kx, cy=ky))
    add(make_node(kx, ky, 1.8))

    return solid


# ================= СХЕМА: ВИАТОР =================

def build_viator():
    solid = None

    def add(part):
        nonlocal solid
        solid = safe_union(solid, part)

    # «Ядра нет»
    add(make_ring(CORE_NONE_R, CORE_NONE_W))

    # Оправа: 8 узлов; 3 разомкнуты в верхнем полукружии (45°, 90°, 135°)
    angles = [0, 45, 90, 135, 180, 225, 270, 315]
    scar = {45, 90, 135}
    broken_pairs = {(0, 45), (45, 90), (90, 135), (135, 180)}
    nodes = []
    for a in angles:
        x, y = P(a, RING_R)
        r = SCAR_R if a in scar else NODE_R
        add(make_node(x, y, r))
        nodes.append((a, x, y))

    # Дуги оправы (только целые)
    for i in range(len(nodes)):
        a1 = nodes[i][0]
        a2 = nodes[(i + 1) % len(nodes)][0]
        pair = (a1, a2)
        if pair in broken_pairs or (a2, a1) in broken_pairs:
            continue
        add(make_arc(CHEST_X, CHEST_Y, RING_R, a1, a2, 1.0, segments=48))

    # Ложные оправы (обручи): 12 + 14 узлов = 26
    for count, radius in [(12, RING_R * 1.35), (14, RING_R * 1.7)]:
        add(make_ring(radius, 0.5, cx=CHEST_X, cy=CHEST_Y))
        for i in range(count):
            a = 360.0 * i / count
            x, y = P(a, radius)
            add(make_node(x, y, 0.75))

    # Зигзаг (ложный нимб): 2 узла
    for r_z in (RING_R * 2.0, RING_R * 2.3):
        x, y = P(90, r_z)
        add(make_node(x, y, 0.9))

    # (Итого 8 + 12 + 14 + 2 = 36 узлов)

    # Нимб (оборван)
    add(make_arc(CHEST_X, CHEST_Y, NIMBUS_R, 55, 82, 1.5, segments=24))
    add(make_arc(CHEST_X, CHEST_Y, NIMBUS_R, 98, 125, 1.5, segments=24))

    # Зачатки изливов
    for a, x, y in nodes:
        length = 0.30 * RING_R if a in scar else 0.45 * RING_R
        x2, y2 = P(a, length)
        add(make_line(CHEST_X, CHEST_Y, x2, y2, SPOKE_W))
        add(make_node(x2, y2, 0.7))

    # Входящие меридианы (не приросли)
    for a in (15, 165, 250):
        x1, y1 = P(a, 22.0)
        x2, y2 = P(a, CORE_NONE_R + 6.0)
        add(make_line(x1, y1, x2, y2, INLET_W))
        add(make_marker(x2, y2, 1.2))

    # Меридианы по телу
    add(make_route([P(0, RING_R), (14, 45), ANCHOR["clav_r"],
                    ANCHOR["shld_r"], ANCHOR["elb_r"], ANCHOR["hand_r"]],
                   width=MERIDIAN_W))
    add(make_hand(*ANCHOR["hand_r"]))
    # ПЕЧАТЬ ВОЗДАЯНИЯ на правой руке (5-конечная звезда в круге)
    add(make_seal_retribution(*ANCHOR["hand_r"]))

    add(make_route([P(180, RING_R), (-14, 45), ANCHOR["clav_l"],
                    ANCHOR["shld_l"], ANCHOR["elb_l"]], width=MERIDIAN_W))
    add(make_marker(*ANCHOR["elb_l"]))
    add(make_route([P(225, RING_R), ANCHOR["pelv_l"], ANCHOR["knee_l"],
                    ANCHOR["foot_l"]], width=MERIDIAN_W))
    add(make_route([P(315, RING_R), ANCHOR["pelv_r"], ANCHOR["knee_r"]],
                   width=MERIDIAN_W))
    add(make_route([(CHEST_X, CHEST_Y + NIMBUS_R - 1.5), (0, 52)],
                   width=MERIDIAN_W))
    add(make_marker(0, 52))

    return solid


# ================= СБОРКА =================

SAVE_TO_STL = True

def assemble(schema_solid):
    body = build_body_outline()
    return body.union(schema_solid)

def process_mode(mode):
    if mode == "VIATOR":
        schema = build_viator()
        print("VIATOR: 36 узлов (8 на оправе, 3 разомкнуты в верхнем полукружии), "
              "ёмкость 1/150, Печать воздаяния на правой руке.")
    elif mode == "SERGIUS":
        schema = build_sergius()
    else:
        raise ValueError(f"Неизвестный MODE: {mode}")

    final_model = assemble(schema)

    try:
        color = (0.2, 0.4, 0.8) if mode == "VIATOR" else (0.8, 0.2, 0.2)
        show_object(final_model, name=f"schema_{mode.lower()}", options={"color": color})
    except NameError:
        pass

    if SAVE_TO_STL:
        filename = f"body_schema_{mode.lower()}.stl"
        cq.exporters.export(final_model, filename)
        print(f"Сохранено: {filename}")
    else:
        print(f"Модель {mode} построена (экспорт отключен).")

# ================= ЗАПУСК =================

modes = ["VIATOR", "SERGIUS"] if MODE == "ALL" else [MODE]
for m in modes:
    print(f"Генерация: {m}...")
    process_mode(m)
print("Готово!")
import os
"""A friendly round-headed robot trying to bake bread in a warm kitchen.

Pure standard library: the scene is rasterised by hand into an RGB buffer
and written out as a PNG with zlib + struct. No text anywhere.
"""
import math
import struct
import zlib

SIZE = 1024
assert SIZE <= 1024

W = H = SIZE
buf = bytearray(W * H * 3)


def span(y, x1, x2, color):
    if y < 0 or y >= H:
        return
    x1 = max(0, int(x1)); x2 = min(W - 1, int(x2))
    if x2 < x1:
        return
    i = (y * W + x1) * 3
    n = x2 - x1 + 1
    buf[i:i + n * 3] = bytes(color) * n


def rect(x1, y1, x2, y2, color):
    for y in range(int(y1), int(y2) + 1):
        span(y, x1, x2, color)


def ellipse(cx, cy, rx, ry, color):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(y, cx - dx, cx + dx, color)


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def rrect(x1, y1, x2, y2, r, color):
    rect(x1 + r, y1, x2 - r, y2, color)
    rect(x1, y1 + r, x2, y2 - r, color)
    for cx, cy in ((x1 + r, y1 + r), (x2 - r, y1 + r),
                   (x1 + r, y2 - r), (x2 - r, y2 - r)):
        circle(cx, cy, r, color)


def polygon(points, color):
    ys = [p[1] for p in points]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for i in range(len(points)):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % len(points)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, xs[i], xs[i + 1], color)


def thick_line(p1, p2, width, color):
    dist = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
    steps = max(1, int(dist / max(2, width / 3)))
    for i in range(steps + 1):
        t = i / steps
        circle(p1[0] + (p2[0] - p1[0]) * t,
               p1[1] + (p2[1] - p1[1]) * t, width / 2, color)


def polyline(points, width, color):
    for a, b in zip(points, points[1:]):
        thick_line(a, b, width, color)


def bezier(p0, p1, p2, n=28):
    pts = []
    for i in range(n + 1):
        t = i / n
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        pts.append((x, y))
    return pts


def arc(cx, cy, rx, ry, a1, a2, width, color, n=36):
    pts = [(cx + rx * math.cos(a1 + (a2 - a1) * i / n),
            cy + ry * math.sin(a1 + (a2 - a1) * i / n)) for i in range(n + 1)]
    polyline(pts, width, color)


# ---- palette ---------------------------------------------------------------
INK = (58, 44, 52)
CREAM = (255, 244, 222)
WHITE = (255, 255, 255)
CORAL = (242, 126, 92)
CORAL_DARK = (205, 88, 66)
RED = (232, 84, 80)
MINT = (140, 215, 210)
MINT_LIGHT = (190, 236, 230)
MINT_DARK = (70, 150, 155)
SCREEN = (38, 70, 84)
WOOD = (176, 110, 64)
WOOD_DARK = (140, 84, 46)
WOOD_LIGHT = (222, 170, 105)
GOLD = (250, 190, 92)


def heart(cx, cy, s, color):
    circle(cx - s * 0.42, cy - s * 0.28, s * 0.46, color)
    circle(cx + s * 0.42, cy - s * 0.28, s * 0.46, color)
    polygon([(cx - s * 0.82, cy - s * 0.05), (cx + s * 0.82, cy - s * 0.05),
             (cx, cy + s * 0.95)], color)


def sparkle(cx, cy, s, color):
    polygon([(cx, cy - s), (cx + s * 0.28, cy - s * 0.28), (cx + s, cy),
             (cx + s * 0.28, cy + s * 0.28), (cx, cy + s),
             (cx - s * 0.28, cy + s * 0.28), (cx - s, cy),
             (cx - s * 0.28, cy - s * 0.28)], color)


def steam(cx, y_bot, y_top, phase, width=13, color=(255, 250, 240)):
    pts = [(cx + 17 * math.sin((y_bot - y) / 26 + phase), y)
           for y in range(int(y_bot), int(y_top), -6)]
    polyline(pts, width, color)
    polyline(pts, max(4, width - 7), WHITE)


def flour_blob(cx, cy, r):
    for dx, dy, rr in ((0, 0, r), (-r * 0.8, r * 0.25, r * 0.62),
                       (r * 0.8, r * 0.2, r * 0.58), (r * 0.15, -r * 0.55, r * 0.55)):
        circle(cx + dx + 3, cy + dy + 4, rr, (214, 226, 232))
    for dx, dy, rr in ((0, 0, r), (-r * 0.8, r * 0.25, r * 0.62),
                       (r * 0.8, r * 0.2, r * 0.58), (r * 0.15, -r * 0.55, r * 0.55)):
        circle(cx + dx, cy + dy, rr, WHITE)


# ---- background: warm kitchen wall -----------------------------------------
for y in range(H):
    t = y / H
    span(y, 0, W - 1, (int(255 - 8 * t), int(230 - 52 * t), int(192 - 58 * t)))
for x in range(0, W, 128):                       # tile grout
    rect(x, 0, x + 3, 700, (246, 208, 166))
for y in range(0, 701, 128):
    rect(0, y, W - 1, y + 3, (246, 208, 166))
ellipse(670, 440, 380, 350, (255, 240, 205))     # warm glow behind robot
ellipse(240, 640, 250, 280, (255, 226, 188))     # glow behind oven

# bunting across the top
for x0 in (0, 512):
    pts = [(x0 + i * 16, 14 + 58 * math.sin(math.pi * i / 32)) for i in range(33)]
    polyline(pts, 5, (196, 130, 96))
    for i, cx in enumerate(range(x0 + 48, x0 + 512, 86)):
        ty = 14 + 58 * math.sin(math.pi * (cx - x0) / 512)
        polygon([(cx - 30, ty), (cx + 30, ty), (cx, ty + 62)],
                (RED, (96, 190, 180), GOLD)[i % 3])

# shelf with jars and a plant (top-left)
for cx, top, w, fill, lid in ((110, 152, 62, (250, 205, 120), RED),
                              (192, 134, 68, (244, 150, 120), WOOD_DARK),
                              (274, 160, 60, (170, 215, 160), (96, 160, 150))):
    rrect(cx - w // 2, top, cx + w // 2, 238, 14, (255, 248, 232))
    rrect(cx - w // 2 + 7, top + 34, cx + w // 2 - 7, 231, 10, fill)
    rrect(cx - w // 2 - 4, top - 16, cx + w // 2 + 4, top + 4, 8, lid)
    ellipse(cx - w // 4, top + 52, 9, 26, WHITE)
polygon([(326, 196), (388, 196), (378, 240), (336, 240)], CORAL)
rect(322, 186, 392, 202, CORAL_DARK)
for dx, dy, r in ((-24, -34, 24), (0, -52, 30), (26, -36, 24), (-8, -22, 22), (16, -18, 20)):
    circle(357 + dx, 186 + dy, r, (104, 190, 110))
circle(357, 128, 12, (140, 220, 140))
rrect(42, 238, 408, 264, 9, WOOD)
rect(42, 238, 408, 248, WOOD_LIGHT)
polygon([(70, 264), (104, 264), (70, 300)], WOOD_DARK)
polygon([(346, 264), (380, 264), (380, 300)], WOOD_DARK)

# wall clock (no numbers, just dots)
circle(912, 208, 60, CORAL_DARK)
circle(912, 208, 52, CREAM)
for dx, dy in ((0, -40), (40, 0), (0, 40), (-40, 0)):
    circle(912 + dx, 208 + dy, 6, CORAL)
thick_line((912, 208), (912, 176), 9, INK)
thick_line((912, 208), (938, 222), 9, INK)
circle(912, 208, 8, RED)

# ---- oven (left): coral retro stove, bread rising inside -------------------
ellipse(240, 902, 218, 26, (222, 162, 112))
rrect(50, 446, 430, 898, 30, CORAL_DARK)
rrect(56, 452, 424, 892, 26, CORAL)
rrect(56, 452, 424, 500, 20, (250, 150, 110))    # hob top
for cx in (150, 330):
    ellipse(cx, 480, 64, 15, (84, 60, 58))
    ellipse(cx, 480, 42, 10, (58, 42, 44))
# kettle on the left burner
arc(150, 428, 54, 46, math.pi, 2 * math.pi, 11, INK)
polygon([(102, 480), (198, 480), (184, 418), (116, 418)], (176, 198, 208))
polygon([(112, 452), (72, 420), (62, 438), (104, 472)], (150, 178, 190))
ellipse(150, 418, 36, 13, (205, 224, 232))
circle(150, 404, 11, INK)
ellipse(132, 452, 12, 22, (225, 240, 246))
# little saucepan on the right burner
thick_line((366, 452), (412, 440), 13, INK)
rrect(290, 428, 372, 482, 14, (84, 172, 176))
rrect(290, 428, 372, 446, 12, (120, 204, 206))
ellipse(331, 428, 34, 11, (170, 228, 228))
circle(331, 414, 10, INK)
# control panel with knobs
rrect(76, 508, 404, 562, 14, CREAM)
for cx in (132, 212, 292):
    circle(cx, 535, 19, CORAL_DARK)
    circle(cx, 535, 14, CORAL)
    thick_line((cx, 535), (cx + 8, 524), 6, CREAM)
circle(362, 535, 13, (255, 196, 120))
circle(362, 535, 8, RED)
# door and glowing window
rrect(80, 574, 400, 862, 24, (216, 98, 72))
rrect(92, 586, 388, 850, 20, CORAL)
rrect(112, 612, 368, 808, 18, (70, 40, 32))
ellipse(240, 714, 122, 94, (255, 150, 70))
ellipse(240, 722, 94, 70, (255, 188, 98))
thick_line((128, 792), (352, 792), 8, (120, 72, 48))   # rack
# the bread, puffed up big
ellipse(240, 794, 114, 14, (160, 86, 42))
rrect(134, 698, 346, 794, 30, (224, 152, 74))
ellipse(240, 706, 106, 68, (240, 180, 94))
ellipse(202, 672, 54, 27, (252, 210, 134))
for sx in (176, 240, 304):                        # scored slashes
    polyline(bezier((sx - 26, 702), (sx, 676), (sx + 26, 694)), 11, CREAM)
for cx in (152, 330):                             # two little buns
    ellipse(cx, 776, 36, 26, (238, 172, 88))
    polyline(bezier((cx - 16, 770), (cx, 756), (cx + 16, 768)), 8, CREAM)
for x, y in ((140, 646), (344, 640), (158, 700), (330, 706)):
    circle(x, y, 7, (255, 214, 130))              # heat sparkles
polygon([(130, 612), (200, 612), (152, 702), (112, 702), (112, 644)],
        (255, 222, 182))                          # glass shine
steam(196, 652, 620, 0.4, 9)                      # steam inside the window
steam(288, 652, 620, 2.2, 9)
# door handle (the robot is holding its right end)
rect(102, 582, 126, 608, CORAL_DARK)
rect(354, 582, 378, 608, CORAL_DARK)
thick_line((112, 592), (370, 592), 17, CREAM)
thick_line((112, 587), (370, 587), 6, WHITE)

# ---- robot arms (behind the body) -------------------------------------------
# left arm reaching over to grip the oven handle, peeking at the bread
polyline(bezier((545, 655), (458, 702), (398, 612)), 58, MINT_DARK)
polyline(bezier((545, 655), (458, 702), (398, 612)), 45, MINT)
circle(472, 674, 31, MINT_DARK)
circle(472, 674, 18, CREAM)
circle(390, 602, 39, MINT_DARK)
circle(390, 602, 33, (240, 248, 246))
for fx in (362, 379, 396):                        # fingers wrapped on handle
    thick_line((fx, 576), (fx, 600), 14, MINT_DARK)
    thick_line((fx, 578), (fx, 598), 9, (240, 248, 246))
# right arm up high, waving a wooden spoon
polyline(bezier((812, 642), (902, 596), (910, 486)), 58, MINT_DARK)
polyline(bezier((812, 642), (902, 596), (910, 486)), 45, MINT)
circle(874, 578, 31, MINT_DARK)
circle(874, 578, 18, CREAM)
thick_line((918, 472), (954, 344), 16, WOOD_DARK)  # spoon handle
thick_line((918, 472), (954, 344), 9, WOOD_LIGHT)
ellipse(962, 318, 31, 42, WOOD_DARK)               # spoon head
ellipse(962, 318, 24, 35, WOOD_LIGHT)
ellipse(962, 322, 15, 24, (196, 140, 82))
circle(912, 480, 39, MINT_DARK)                    # hand over the handle
circle(912, 480, 33, (240, 248, 246))
for fx, fy in ((892, 458), (908, 450), (924, 456)):
    circle(fx, fy, 11, (240, 248, 246))
arc(912, 480, 66, 66, -0.9, 0.15, 8, CORAL)        # happy wave motion
arc(912, 480, 88, 88, -0.75, 0.0, 8, GOLD)

# ---- robot body and apron ----------------------------------------------------
ellipse(672, 904, 224, 26, (222, 162, 112))
rrect(498, 538, 842, 912, 96, MINT_DARK)
rrect(508, 548, 832, 902, 90, MINT)
ellipse(560, 700, 34, 130, MINT_LIGHT)              # body sheen
circle(548, 592, 15, CORAL)                        # shoulder bolts
circle(796, 592, 15, CORAL)
circle(548, 592, 7, CREAM)
circle(796, 592, 7, CREAM)
# apron straps
thick_line((602, 556), (628, 646), 34, (226, 206, 182))
thick_line((742, 556), (716, 646), 34, (226, 206, 182))
thick_line((602, 556), (628, 646), 25, (255, 250, 240))
thick_line((742, 556), (716, 646), 25, (255, 250, 240))
# apron body
polygon([(604, 604), (736, 604), (790, 700), (798, 902), (544, 902), (552, 700)],
        (226, 206, 182))
polygon([(612, 612), (728, 612), (782, 700), (790, 902), (552, 902), (560, 700)],
        (255, 250, 240))
polygon([(556, 850), (786, 850), (790, 902), (552, 902)], (238, 110, 105))
for gx in range(586, 780, 38):                     # gingham dots on the hem
    for gy in (866, 888):
        circle(gx, gy, 6, (255, 214, 205))
thick_line((562, 714), (780, 714), 13, (238, 220, 196))   # waist strap
polygon([(556, 714), (508, 686), (514, 738)], RED)        # bow at the side
polygon([(556, 714), (512, 744), (544, 762)], (205, 64, 62))
circle(556, 714, 14, (205, 64, 62))
# pocket with a heart
rrect(614, 740, 726, 838, 18, (232, 214, 190))
rrect(622, 748, 718, 832, 15, (255, 244, 228))
rect(622, 748, 718, 766, (238, 110, 105))
heart(670, 800, 27, RED)
# flour handprint and smudges on the apron
ellipse(748, 672, 24, 28, WHITE)
for fx, fy in ((722, 640), (742, 630), (762, 634), (778, 650)):
    ellipse(fx, fy, 9, 16, WHITE)
flour_blob(606, 796, 17)
flour_blob(742, 812, 13)

# ---- robot head ---------------------------------------------------------------
for cx in (478, 862):                              # ear caps
    circle(cx, 392, 44, MINT_DARK)
    circle(cx, 392, 35, CORAL)
    circle(cx, 392, 17, CREAM)
circle(670, 375, 200, MINT_DARK)
circle(670, 375, 190, (165, 226, 220))
ellipse(548, 336, 40, 84, MINT_LIGHT)               # shell sheen
ellipse(670, 394, 157, 143, (52, 92, 104))         # face screen rim
ellipse(670, 390, 149, 135, SCREEN)
ellipse(618, 326, 92, 54, (58, 102, 116))          # screen glow
# happy closed eyes, bent like rainbows
arc(600, 412, 35, 31, math.pi, 2 * math.pi, 14, (255, 224, 130))
arc(740, 412, 35, 31, math.pi, 2 * math.pi, 14, (255, 224, 130))
arc(600, 366, 30, 19, math.pi * 1.12, math.pi * 1.88, 8, (255, 240, 200))
arc(740, 366, 30, 19, math.pi * 1.12, math.pi * 1.88, 8, (255, 240, 200))
circle(670, 440, 8, (255, 205, 150))               # nose
ellipse(562, 466, 37, 23, (244, 140, 150))         # blush
ellipse(778, 466, 37, 23, (244, 140, 150))
for bx in (546, 562, 578, 762, 778, 794):
    thick_line((bx - 6, 472), (bx + 6, 460), 5, (250, 170, 175))
# big open smile
ellipse(670, 492, 50, 43, (122, 44, 48))
rect(614, 446, 726, 492, SCREEN)
rrect(642, 487, 698, 510, 9, WHITE)                # teeth
ellipse(670, 521, 28, 14, (244, 130, 140))         # tongue
arc(616, 480, 17, 15, 0.3, 1.9, 8, (255, 205, 150))
arc(724, 480, 17, 15, math.pi - 1.9, math.pi - 0.3, 8, (255, 205, 150))
# flour all over the face: forehead, cheek, nose, chin
flour_blob(588, 302, 24)
flour_blob(772, 428, 18)
circle(679, 433, 11, WHITE)
flour_blob(638, 520, 13)
for x, y, r in ((540, 380, 6), (806, 500, 7), (700, 300, 6), (612, 508, 5)):
    circle(x, y, r, WHITE)
# red neckerchief under the chin
polygon([(610, 552), (730, 552), (670, 636)], RED)
polygon([(610, 552), (670, 636), (640, 560)], (205, 64, 62))
circle(670, 562, 19, (205, 64, 62))
circle(664, 556, 6, (244, 130, 125))
# puffy chef hat
for cx, cy, r in ((585, 170, 80), (755, 170, 80), (628, 94, 66),
                  (716, 94, 66), (670, 132, 98)):
    circle(cx, cy + 5, r + 6, (203, 218, 232))
for cx, cy, r in ((585, 170, 80), (755, 170, 80), (628, 94, 66),
                  (716, 94, 66), (670, 132, 98)):
    circle(cx, cy, r, WHITE)
for cx, cy, r in ((600, 196, 58), (742, 196, 58), (670, 176, 72)):
    arc(cx, cy, r, r * 0.62, 0.35, math.pi - 0.35, 9, (232, 238, 246))
rrect(532, 196, 808, 270, 28, (190, 205, 222))
rrect(540, 202, 800, 264, 24, WHITE)
thick_line((560, 246), (780, 246), 10, (232, 238, 246))
flour_blob(756, 226, 12)

# ---- counter with baking things ----------------------------------------------
rect(0, 872, W - 1, H - 1, WOOD)
rect(0, 872, W - 1, 898, (205, 140, 84))
rect(0, 898, W - 1, 906, WOOD_DARK)
for x in range(60, W, 170):
    rect(x, 912, x + 6, H - 1, WOOD_DARK)
rect(0, 968, W - 1, 975, WOOD_DARK)
# flour sack (front-left)
ellipse(128, 1004, 108, 18, (150, 94, 52))
polygon([(44, 904), (212, 904), (226, 1010), (30, 1010)], (205, 180, 140))
polygon([(52, 912), (204, 912), (216, 1004), (40, 1004)], (238, 220, 190))
rrect(46, 892, 210, 928, 15, (226, 204, 168))
ellipse(128, 896, 62, 21, WHITE)                   # flour mound
circle(128, 880, 23, WHITE)
circle(104, 888, 15, WHITE)
circle(154, 888, 14, WHITE)
rect(50, 928, 206, 942, RED)                       # sack tie band
thick_line((128, 992), (128, 950), 6, (196, 150, 70))   # wheat emblem
for gy in (958, 972, 986):
    ellipse(112, gy, 13, 9, (222, 178, 92))
    ellipse(144, gy, 13, 9, (222, 178, 92))
ellipse(128, 950, 10, 15, (232, 190, 104))
# dough ball and rolling pin (centre)
ellipse(640, 976, 196, 24, (250, 240, 222))        # flour dusting
ellipse(468, 954, 68, 42, (232, 205, 165))
ellipse(468, 948, 62, 39, (255, 238, 205))
ellipse(444, 932, 26, 15, (255, 248, 230))
flour_blob(492, 936, 11)
thick_line((544, 940), (600, 940), 17, WOOD_DARK)  # pin handles
thick_line((712, 940), (768, 940), 17, WOOD_DARK)
circle(542, 940, 13, WOOD_DARK)
circle(770, 940, 13, WOOD_DARK)
rrect(592, 915, 720, 965, 24, WOOD_LIGHT)          # pin body
rrect(602, 920, 710, 940, 10, (242, 200, 140))
circle(592, 940, 25, (205, 150, 90))
circle(720, 940, 25, (205, 150, 90))
flour_blob(656, 928, 10)
# cracked egg
ellipse(810, 982, 42, 20, WHITE)
circle(784, 972, 18, WHITE)
circle(838, 976, 15, WHITE)
circle(810, 978, 17, (250, 176, 56))
circle(804, 972, 6, (255, 214, 130))
# bowl of eggs (right)
ellipse(892, 1000, 76, 16, (150, 94, 52))
for cx, cy in ((862, 924), (930, 926), (897, 914)):
    ellipse(cx, cy, 25, 31, (232, 214, 190))
    ellipse(cx, cy - 2, 22, 28, (255, 248, 232))
    ellipse(cx - 7, cy - 12, 7, 11, WHITE)
polygon([(824, 940), (960, 940), (930, 998), (854, 998)], (70, 160, 165))
ellipse(892, 940, 68, 18, (110, 200, 205))
ellipse(892, 938, 56, 13, (140, 218, 220))
heart(892, 972, 13, CREAM)
# milk bottle (far right)
rrect(952, 850, 1018, 976, 17, (205, 220, 225))
rrect(958, 856, 1012, 972, 15, (250, 252, 252))
rrect(968, 820, 1002, 862, 11, (250, 252, 252))
rrect(964, 802, 1006, 828, 9, RED)
ellipse(972, 912, 9, 34, WHITE)
circle(986, 918, 21, (244, 150, 150))
heart(986, 920, 11, WHITE)
# scattered flour on the counter
for x, y, r in ((300, 952, 7), (348, 986, 9), (410, 1000, 6), (560, 1002, 8),
                (700, 1006, 6), (262, 1008, 6), (880, 884, 5), (452, 892, 6)):
    circle(x, y, r, (255, 248, 236))

# ---- steam, hearts and sparkles ----------------------------------------------
steam(84, 404, 312, 0.8)                           # kettle
steam(331, 402, 332, 2.6, 11)                      # saucepan
steam(118, 578, 522, 1.4, 9)                       # escaping the oven door
heart(458, 462, 26, (244, 120, 135))               # it smells wonderful
heart(474, 540, 17, (250, 160, 170))
heart(442, 384, 15, (250, 180, 185))
sparkle(856, 292, 24, GOLD)
sparkle(452, 300, 19, GOLD)
sparkle(916, 640, 20, GOLD)
sparkle(486, 806, 17, (255, 214, 130))
flour_blob(458, 758, 15)                           # flour puffs in the air
flour_blob(852, 762, 13)


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += buf[y * W * 3:(y + 1) * W * 3]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    assert len(png) < 1024 * 1024, len(png)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    print(path, len(png))


if __name__ == "__main__":
    write_png("/output/entry.png")

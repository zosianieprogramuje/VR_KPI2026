# -*- coding: utf-8 -*-
# Copyright (c) 2026 zosianieprogramuje
# SPDX-License-Identifier: GPL-3.0-only
# Project: DeadArt Simulator
#
# Based on template/main.py from XR-LivingLab-OpenVR (XR Living Lab, IP PAN),
# GPL-3.0. Modified 2026-12-18: still-life scene in the manner of Paul Cezanne,
# free carrying of objects in the hand, duplicating, side table with props
# outside the frame, symmetry axis, drying paint stages with markers 20-22, 29
# and 40-43. Startup, controller and BIOPAC footer
# from the template kept; session control extended with scene hooks.
# Na podstawie template/main.py (XR-LivingLab-OpenVR, GPL-3.0); zmieniono 2026-12-18.
# QUEST VERSION: copy of main.py that starts straight in VR (OpenXR, Quest via
# Link / Air Link on a Windows PC) and runs every function from the controllers.
# WERSJA QUEST: kopia main.py, ktora startuje od razu w VR (OpenXR, Quest przez
# Link / Air Link na komputerze z Windows) i obsluguje wszystko kontrolerami.
"""DeadArt Simulator - Vizard 8.3.1. No external assets or BIOPAC required.
Bez zewnetrznych zasobow i BIOPAC.
"""
# Shared startup pattern / Wspolny schemat uruchomienia (WorldViz Vizard 8.3.1).
import viz
import vizact
import vizinput

def start_display():
    choice = 1   # Quest version: VR straight away / Wersja Quest: od razu VR
    viz.setMultiSample(4)
    viz.setOption('viz.default_key.quit', 0)
    viz.go()
    hmd = None
    if choice == 1:
        try:
            import openxr
            openxr.config.AssignDefaultInputActions = True
            client = openxr.getClient()
            if client is None:
                raise RuntimeError('No OpenXR runtime / Brak runtime OpenXR')
            for space in (openxr.REFERENCE_SPACE_STAGE, openxr.REFERENCE_SPACE_LOCAL_FLOOR):
                if client.isReferenceSpaceSupported(space):
                    client.setReferenceSpace(space)
                    break
            else:
                raise RuntimeError('Floor tracking unavailable / Brak sledzenia podlogi')
            hmd = openxr.HMD(window=viz.MainWindow)
            head = hmd.getSensor()
            if head is None:
                raise RuntimeError('No head sensor / Brak sensora glowy')
            hmd.setMonoMirror(True)
            viz.mouse.setOverride(viz.ON)
            link = viz.link(head, viz.MainView)
            print('VR / Gogle: OpenXR')
            return ('VR', openxr, client, hmd, link)
        except Exception as exc:
            if hmd is not None:
                try:
                    hmd.remove()
                except Exception:
                    pass
            print('VR failed; desktop fallback / Blad VR; tryb desktop:', exc)
    viz.mouse.setOverride(viz.ON)
    viz.MainView.setPosition([0,1.55,0])
    print('Desktop / Monitor')
    return ('DESKTOP', None, None, None, None)

class ControllerButtons:
    # Rising edges only; ignore held buttons on focus regain.
    # Tylko nowe nacisniecia; ignoruj przytrzymanie po odzyskaniu fokusu.
    def __init__(self, display, bindings):
        self.mode, self.xr, self.client, self.hmd, self.link = display
        self.bindings = bindings
        self.previous = None
        self.warned = False

    def update(self):
        if self.mode != 'VR':
            return
        try:
            if self.client.getSessionState() != self.xr.SESSION_STATE_FOCUSED:
                self.previous = None
                return
            right = self.xr.getRightHand()
            if right is None:
                self.previous = None
                return
            current = [bool(right.getInputState(getattr(self.xr, name)))
                       for name, callback in self.bindings]
        except Exception as exc:
            self.previous = None
            if not self.warned:
                print('Controller unavailable; use keyboard / Kontroler niedostepny; uzyj klawiatury:', exc)
                self.warned = True
            return
        previous = self.previous
        self.previous = current
        if previous is not None:
            for i, pressed in enumerate(current):
                if pressed and not previous[i]:
                    self.bindings[i][1]()

import vizshape
import time

# Configuration / Konfiguracja
MARKER_MODE = 'OFF'     # 'OFF', 'TTL', 'NDT'
TTL_PORT = None         # Verified LPT I/O address / Sprawdzony adres LPT
TTL_PULSE_SECONDS = 0.2 # Pulse width / Szerokosc impulsu
TTL_GAP_SECONDS = 0.05  # Zero interval / Przerwa w stanie 0
SESSION_SECONDS = 300

display = start_display()
mode = display[0]
# Desktop: arrows rotate view. VR: physical head tracking, no artificial motion.
# Desktop: strzalki obracaja widok. VR: sledzenie glowy, bez sztucznego ruchu.
yaw = pitch = 0.0

def look():
    global yaw, pitch
    if mode != 'DESKTOP':
        return
    dt = min(viz.getFrameElapsed(), .1)
    yaw += 55 * dt * (int(viz.key.isDown(viz.KEY_RIGHT)) - int(viz.key.isDown(viz.KEY_LEFT)))
    pitch += 40 * dt * (int(viz.key.isDown(viz.KEY_DOWN)) - int(viz.key.isDown(viz.KEY_UP)))
    pitch = max(-80, min(80, pitch))
    viz.MainView.setEuler([yaw, pitch, 0])

def home():
    global yaw, pitch
    if mode == 'DESKTOP':
        yaw = pitch = 0.0
        viz.MainView.setPosition([0, 1.55, 0])
        viz.MainView.setEuler([0, 0, 0])

# ----- SCENE / SCENA: DeadArt Simulator -----
# Still life "in the manner of Cezanne": everything is procedural (vizshape and
# custom geometry), no external files.
# Martwa natura w duchu Cezanne'a: wszystko proceduralne, bez plikow zewnetrznych.
import math
import random

FRAME_Z = 2.0            # wall with the painting / sciana z obrazem
OPEN_W, OPEN_H = 1.8, 1.25
OPEN_CY = 1.45           # centre of the frame opening / srodek otworu ramy
TABLE_Y = 0.95           # table top inside the painting / blat stolu w obrazie
TABLE_Z = 2.45
ITEM_Y = TABLE_Y + 0.02  # where objects stand / poziom stawiania przedmiotow
# Free placement areas ((x min, x max), (z min, z max)) / Obszary swobodnego odkladania
FRAME_AREA = ((-0.82, 0.82), (FRAME_Z + 0.08, TABLE_Z + 0.37))   # table in the painting / stol w obrazie
SIDE_X, SIDE_Z = 1.45, 1.72      # side table with props, outside the painting / stolik z rekwizytami
SIDE_W, SIDE_D = 0.80, 0.42
SIDE_Y = 0.90                    # side table top / blat stolika
SIDE_AREA = ((SIDE_X - SIDE_W / 2, SIDE_X + SIDE_W / 2),
             (SIDE_Z - SIDE_D / 2, SIDE_Z + SIDE_D / 2))
AIM_MARGIN = 0.15        # pointer may miss the table edge a bit / wskaznik moze lekko chybic
TOUCH = 0.75             # neighbours may touch and overlap a little / sasiedzi moga sie lekko stykac
MOVE_MIN = 0.02          # MOVE marker only above 2 cm / marker MOVE dopiero od 2 cm
SETTING_REACH = 0.15     # "setting" paint: max shift in metres / zastyganie: maks. przesuniecie
TACKY_HOLD = 0.5         # "tacky" paint: hold before it comes off / lepka: przytrzymanie
GRAB_SECONDS = 0.25      # flight into the hand / lot do dloni
HAND_SIZE = 0.16         # object size in the hand (m) / wielkosc przedmiotu w dloni
HAND_OFFSET_DESKTOP = [0.16, -0.17, 0.50]   # lower right of the view / prawy dol widoku
HAND_OFFSET_VR = [0.0, -0.02, 0.07]         # just above the controller / tuz nad kontrolerem
MAX_COPIES = 3
MAX_ITEMS = 24           # crowd limit with props and copies / limit tloku z rekwizytami i kopiami
SHELF_SCALE = 0.6        # objects shrink on the side table / na stoliku przedmioty sa mniejsze
AXIS_SECONDS = 3.0

# Drying paint: (start second, marker code, marker name, label, gloss, move time)
# Schnaca farba: (sekunda startu, kod, nazwa markera, etykieta, polysk, czas ruchu)
PAINT_STAGES = [
    (0,   40, 'PAINT_WET',     u'mokra',   1.00, 0.5),
    (120, 41, 'PAINT_TACKY',   u'lepka',   0.55, 1.2),
    (210, 42, 'PAINT_SETTING', u'zastyga', 0.25, 2.0),
    (255, 43, 'PAINT_DRY',     u'sucha',   0.00, None),
]
PAINT_TEXT = [
    u'Farba jest mokra. Wszystko jeszcze mo\u017cna zmieni\u0107.',
    u'Farba g\u0119stnieje. Przedmioty poruszaj\u0105 si\u0119 wolniej.',
    u'Farba zastyga. Mo\u017cna przesun\u0105\u0107 ju\u017c tylko odrobin\u0119.',
    u'Farba wysch\u0142a. Obraz zostaje taki, jaki jest.',
]
INTRO_TEXT = (u'DeadArt Simulator\n'
              u'Obraz jest \u015bwie\u017co namalowany. Farba schnie.\n'
              u'Kiedy wyschnie, obraz zostanie taki, jaki b\u0119dzie.\n'
              u'A \u2013 start   Y (2 s) \u2013 od nowa   Menu (2 s) \u2013 wyj\u015bcie')
END_TEXT = (u'Koniec. Farba wysch\u0142a, obraz jest gotowy.\n'
            u'Y (2 s) \u2013 od nowa   Menu (2 s) \u2013 wyj\u015bcie')
HELP_TEXT = (u'Prawy: spust \u2013 podnie\u015b i nie\u015b, pu\u015b\u0107 \u2013 od\u0142\u00f3\u017c   ga\u0142ka \u2013 obr\u00f3\u0107   '
             u'\u015bcisk \u2013 odwo\u0142aj   A \u2013 start / kopia   B \u2013 na stolik (2 s: koniec)\n'
             u'Lewy: X \u2013 o\u015b symetrii   Y (2 s) \u2013 od nowa   Menu (2 s) \u2013 wyj\u015bcie')


def no_pick(node):
    # Exclude helper geometry from picking / Wylacz z wybierania.
    for flag in ('INTERSECTION', 'PICKING'):
        try:
            node.disable(getattr(viz, flag))
        except Exception:
            pass


def box(size, pos, color, pickable=False):
    node = vizshape.addBox(size=size)
    node.setPosition(pos)
    node.color(color)
    if not pickable:
        no_pick(node)
    return node


GRAPHITE = [0.13, 0.13, 0.14]
PAPER = [0.97, 0.96, 0.93]


def outline(segments, width=2.0):
    """Graphite pencil lines / Grafitowe linie olowka."""
    viz.startLayer(viz.LINES)
    try:
        viz.linewidth(width)
    except Exception:
        pass
    viz.vertexColor(*GRAPHITE)
    for a, b in segments:
        viz.vertex(*a)
        viz.vertex(*b)
    node = viz.endLayer()
    try:
        node.disable(viz.LIGHTING)
    except Exception:
        pass
    no_pick(node)
    return node


def sketch_box(size, pos):
    """Sketch-style box: flat white fill + graphite edges (everything outside the
    painting). Szkicowa bryla: biale wypelnienie + grafitowe krawedzie."""
    node = box(size, pos, PAPER)
    try:
        node.disable(viz.LIGHTING)
    except Exception:
        pass
    hx, hy, hz = size[0] / 2.0, size[1] / 2.0, size[2] / 2.0
    cx, cy, cz = pos
    c = [[cx + sx * hx, cy + sy * hy, cz + sz * hz]
         for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    edges = [(0, 1), (2, 3), (4, 5), (6, 7), (0, 2), (1, 3), (4, 6), (5, 7),
             (0, 4), (1, 5), (2, 6), (3, 7)]
    outline([(c[a], c[b]) for a, b in edges])
    return node


def lathe(profile, segments=28):
    """Surface of revolution from (radius, height) points, like a potter's wheel.
    Bryla obrotowa z profilu (promien, wysokosc), jak na kole garncarskim."""
    n = len(profile)
    rings = []
    for i, (r, y) in enumerate(profile):
        r0, y0 = profile[max(i - 1, 0)]
        r1, y1 = profile[min(i + 1, n - 1)]
        dr, dy = r1 - r0, y1 - y0
        length = math.hypot(dr, dy) or 1.0
        rings.append((r, y, dy / length, -dr / length))
    viz.startLayer(viz.TRIANGLES)
    for i in range(n - 1):
        for j in range(segments):
            a0 = 2 * math.pi * j / segments
            a1 = 2 * math.pi * (j + 1) / segments
            quad = [(i, a0), (i + 1, a0), (i + 1, a1), (i, a1)]
            for k in (0, 1, 2, 0, 2, 3):
                ring, angle = quad[k]
                r, y, nr, ny = rings[ring]
                c, s = math.cos(angle), math.sin(angle)
                viz.normal(nr * c, ny, nr * s)
                viz.vertex(r * c, y, r * s)
    node = viz.endLayer()
    node.disable(viz.CULL_FACE)
    return node


def make_cloth(width, depth, nx=30, nz=14):
    """Crumpled white tablecloth (Cezanne's favourite) / Pomiety bialy obrus."""
    def h(x, z):
        return (0.009 * math.sin(x * 9 + z * 3) + 0.006 * math.sin(z * 17 - x * 5)
                + 0.004 * math.sin((x + z) * 23))

    def colour(x, z):
        v = 0.06 * math.sin(x * 13 + z * 7) + 0.04 * math.sin(z * 29)
        return [0.86 + v, 0.87 + v, 0.92 + v * 0.5]

    viz.startLayer(viz.TRIANGLES)
    for i in range(nx):
        for j in range(nz):
            cell = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            for k in (0, 1, 2, 0, 2, 3):
                ci, cj = cell[k]
                x = -width / 2 + width * ci / nx
                z = -depth / 2 + depth * cj / nz
                e = 0.01
                dx = (h(x + e, z) - h(x - e, z)) / (2 * e)
                dz = (h(x, z + e) - h(x, z - e)) / (2 * e)
                ln = math.sqrt(dx * dx + 1 + dz * dz)
                viz.vertexColor(*colour(x, z))
                viz.normal(-dx / ln, 1 / ln, -dz / ln)
                viz.vertex(x, h(x, z), z)
    node = viz.endLayer()
    node.disable(viz.CULL_FACE)
    return node


# --- Room, wall with opening, frame / Sala, sciana z otworem, rama ---
viz.clearcolor(*PAPER)
try:
    viz.MainView.getHeadLight().disable()
except Exception:
    pass
key_light = viz.addLight()
key_light.position(-1.0, 1.5, -0.6, 0)   # directional, from the left / z lewej
key_light.color([1.0, 0.93, 0.82])
key_light.intensity(1.0)
fill_light = viz.addLight()
fill_light.position(1.0, 0.6, -1.0, 0)
fill_light.color([0.45, 0.48, 0.58])
fill_light.intensity(0.55)

# Only the painting (and later Emil) are in colour; the room is a pencil sketch.
# Tylko obraz (i pozniej Emil) sa kolorowe; sala jest szkicem olowkiem.
sketch_box([8, 0.1, 8], [0, -0.05, 1])                                     # floor
outline([([x, 0.001, -3], [x, 0.001, FRAME_Z]) for x in range(-4, 5)]
        + [([-4, 0.001, z], [4, 0.001, z]) for z in (-3, -2, -1, 0, 1)], 1.0)
left_w = 4 - OPEN_W / 2
sketch_box([left_w, 3.5, 0.06], [-(OPEN_W / 2 + left_w / 2), 1.75, FRAME_Z])
sketch_box([left_w, 3.5, 0.06], [OPEN_W / 2 + left_w / 2, 1.75, FRAME_Z])
top_h = 3.5 - (OPEN_CY + OPEN_H / 2)
sketch_box([OPEN_W, top_h, 0.06], [0, OPEN_CY + OPEN_H / 2 + top_h / 2, FRAME_Z])
bottom_h = OPEN_CY - OPEN_H / 2
sketch_box([OPEN_W, bottom_h, 0.06], [0, bottom_h / 2, FRAME_Z])

# Inside the painting: dark studio corner / Wnetrze obrazu: ciemny kat pracowni
UMBER = [0.22, 0.17, 0.12]
box([2.0, 1.6, 0.05], [0, OPEN_CY, FRAME_Z + 0.95], UMBER)
box([0.05, 1.6, 1.0], [-1.0, OPEN_CY, FRAME_Z + 0.47], [0.19, 0.15, 0.11])
box([0.05, 1.6, 1.0], [1.0, OPEN_CY, FRAME_Z + 0.47], [0.19, 0.15, 0.11])
box([1.75, 0.05, 0.78], [0, TABLE_Y - 0.025, TABLE_Z], [0.45, 0.28, 0.15])  # table top
box([1.75, 0.35, 0.05], [0, TABLE_Y - 0.2, FRAME_Z + 0.07], [0.36, 0.22, 0.12])
cloth = make_cloth(1.55, 0.7)
cloth.setPosition([0.05, TABLE_Y + 0.002, TABLE_Z])
no_pick(cloth)

GOLD = [0.78, 0.60, 0.25]
fw = 0.11
for size, pos in [
        ([OPEN_W + 2 * fw, fw, 0.06], [0, OPEN_CY + OPEN_H / 2 + fw / 2, FRAME_Z - 0.04]),
        ([OPEN_W + 2 * fw, fw, 0.06], [0, OPEN_CY - OPEN_H / 2 - fw / 2, FRAME_Z - 0.04]),
        ([fw, OPEN_H, 0.06], [-(OPEN_W / 2 + fw / 2), OPEN_CY, FRAME_Z - 0.04]),
        ([fw, OPEN_H, 0.06], [OPEN_W / 2 + fw / 2, OPEN_CY, FRAME_Z - 0.04])]:
    part = box(size, pos, GOLD)
    part.specular([0.6, 0.5, 0.3])
    part.shininess(40)

# Paint blob in the frame corner: dries together with the painting.
# Kleks farby w rogu ramy: schnie razem z obrazem.
blob = vizshape.addSphere(radius=0.035, slices=16, stacks=12)
blob.setScale([1.3, 1.0, 0.35])
blob.setPosition([OPEN_W / 2 + fw / 2, OPEN_CY - OPEN_H / 2 - fw / 2, FRAME_Z - 0.085])
blob.color([0.80, 0.25, 0.12])
no_pick(blob)

# Side table with props "outside the frame" (pencil sketch like the room).
# Stolik z rekwizytami "poza rama" (szkic olowkiem jak sala).
sketch_box([SIDE_W, 0.03, SIDE_D], [SIDE_X, SIDE_Y - 0.015, SIDE_Z])
for lx in (-1, 1):
    for lz in (-1, 1):
        sketch_box([0.03, SIDE_Y - 0.03, 0.03],
                   [SIDE_X + lx * (SIDE_W / 2 - 0.04), (SIDE_Y - 0.03) / 2,
                    SIDE_Z + lz * (SIDE_D / 2 - 0.04)])

# Symmetry axis / Os symetrii
axis_line = box([0.006, 0.9, 0.006], [0, TABLE_Y + 0.45, TABLE_Z], [1.0, 0.95, 0.7])
axis_line.emissive([1.0, 0.95, 0.7])
axis_line.visible(False)

info_text = viz.addText(INTRO_TEXT, parent=viz.WORLD)
info_text.alignment(viz.ALIGN_CENTER_BOTTOM)
info_text.setPosition([0, OPEN_CY + OPEN_H / 2 + fw + 0.08, FRAME_Z - 0.06])
info_text.setScale([0.055, 0.055, 0.055])
info_text.color(GRAPHITE)
no_pick(info_text)
paint_text = viz.addText('', parent=viz.WORLD)
paint_text.alignment(viz.ALIGN_CENTER_TOP)
paint_text.setPosition([0, OPEN_CY - OPEN_H / 2 - fw - 0.05, FRAME_Z - 0.06])
paint_text.setScale([0.045, 0.045, 0.045])
paint_text.color(GRAPHITE)
no_pick(paint_text)
help_text = viz.addText(HELP_TEXT, parent=viz.SCREEN)
help_text.alignment(viz.ALIGN_CENTER_BOTTOM)
help_text.setPosition([0.5, 0.02, 0])
help_text.fontSize(18)
help_text.color(GRAPHITE)


# --- Objects / Przedmioty ---
pick_map = {}   # node id -> Item / id wezla -> przedmiot


def node_key(node):
    try:
        return node.id
    except Exception:
        return id(node)


def register(node, target):
    pick_map[node_key(node)] = target


def lookup(node):
    """Find the Item for a picked node, also via its parents.
    Znajdz przedmiot dla wskazanego wezla, takze przez rodzicow."""
    todo, seen = [node], set()
    while todo:
        current = todo.pop()
        key = node_key(current)
        if key in seen:
            continue
        seen.add(key)
        if key in pick_map:
            return pick_map[key]
        try:
            todo.extend(current.getParents())
        except Exception:
            pass
    return None


def build_apple(color):
    body = vizshape.addSphere(radius=0.045, slices=20, stacks=14)
    body.setScale([1.0, 0.88, 1.0])
    body.setPosition([0, 0.04, 0])
    body.color(color)
    stem = vizshape.addCylinder(height=0.022, radius=0.004)
    stem.setPosition([0.004, 0.085, 0])
    stem.setEuler([0, 0, 12])
    stem.color([0.30, 0.20, 0.10])
    return [(body, color), (stem, [0.30, 0.20, 0.10])]


def build_peach(color):
    body = vizshape.addSphere(radius=0.046, slices=20, stacks=14)
    body.setScale([1.0, 0.95, 0.97])
    body.setPosition([0, 0.044, 0])
    body.color(color)
    return [(body, color)]


def build_lemon(color):
    body = vizshape.addSphere(radius=0.034, slices=20, stacks=14)
    body.setScale([1.4, 0.92, 0.92])
    body.setPosition([0, 0.031, 0])
    body.color(color)
    return [(body, color)]


def build_jug(color):
    body = lathe([(0, 0), (0.05, 0), (0.066, 0.04), (0.071, 0.09), (0.057, 0.15),
                  (0.036, 0.19), (0.04, 0.22), (0.047, 0.232)])
    body.color(color)
    band = lathe([(0.0712, 0.075), (0.0715, 0.09), (0.069, 0.105)])
    band.color([0.25, 0.35, 0.60])
    handle = vizshape.addBox(size=[0.012, 0.12, 0.022])
    handle.setPosition([-0.085, 0.135, 0])
    handle.setEuler([0, 0, -12])
    handle.color(color)
    return [(body, color), (band, [0.25, 0.35, 0.60]), (handle, color)]


def build_jar(color):
    body = lathe([(0, 0), (0.06, 0), (0.066, 0.02), (0.066, 0.16), (0.05, 0.18),
                  (0.05, 0.2)])
    body.color(color)
    return [(body, color)]


def build_cup(color):
    saucer = vizshape.addCylinder(height=0.008, radius=0.065, slices=28)
    saucer.setPosition([0, 0.004, 0])
    saucer.color(color)
    cup = lathe([(0, 0), (0.03, 0), (0.04, 0.02), (0.046, 0.065)])
    cup.setPosition([0, 0.008, 0])
    cup.color(color)
    return [(saucer, color), (cup, color)]


def build_pear(color):
    body = lathe([(0, 0), (0.03, 0.004), (0.045, 0.03), (0.043, 0.06), (0.028, 0.095),
                  (0.022, 0.12), (0.012, 0.14), (0, 0.145)], segments=20)
    body.color(color)
    stem = vizshape.addCylinder(height=0.025, radius=0.0035)
    stem.setPosition([0.003, 0.155, 0])
    stem.setEuler([0, 0, -15])
    stem.color([0.30, 0.20, 0.10])
    return [(body, color), (stem, [0.30, 0.20, 0.10])]


def build_bottle(color):
    body = lathe([(0, 0), (0.045, 0), (0.047, 0.17), (0.03, 0.21), (0.014, 0.24),
                  (0.014, 0.30), (0.017, 0.31), (0, 0.31)], segments=24)
    body.color(color)
    label = lathe([(0.0475, 0.07), (0.0478, 0.12)], segments=24)
    label.color([0.88, 0.82, 0.66])
    return [(body, color), (label, [0.88, 0.82, 0.66])]


def build_compotier(color):
    """Fruit bowl on a foot with three fruits (they stay in it).
    Kompotiera na nozce z trzema owocami (owoce zostaja w niej)."""
    dish = lathe([(0, 0), (0.05, 0), (0.05, 0.01), (0.016, 0.02), (0.014, 0.07),
                  (0.03, 0.08), (0.11, 0.095), (0.12, 0.11)])
    dish.color(color)
    parts = [(dish, color)]
    for x, y, z, c in [(-0.045, 0.125, 0.01, [0.74, 0.18, 0.10]),
                       (0.045, 0.125, -0.01, [0.86, 0.46, 0.15]),
                       (0.0, 0.165, 0.03, [0.70, 0.70, 0.26])]:
        fruit = vizshape.addSphere(radius=0.042, slices=18, stacks=12)
        fruit.setScale([1.0, 0.88, 1.0])
        fruit.setPosition([x, y, z])
        fruit.color(c)
        parts.append((fruit, c))
    return parts


# kind, builder, base colour, round?, scale, base radius (m, before scale), size jitter
# rodzaj, funkcja, kolor, okragly?, skala, promien podstawy (m, przed skala), rozrzut wielkosci
# Objects are 2-2.6x larger than life, so the painting feels crowded and lavish
# (like Cezanne's still lifes). Przedmioty sa 2-2,6x wieksze niz w rzeczywistosci,
# zeby obraz byl ciasny i pelny przepychu (jak martwe natury Cezanne'a).
ITEM_TYPES = [
    ('jug',          build_jug,       [0.86, 0.84, 0.76], False, 2.6, 0.090, 0.0),
    ('jar',          build_jar,       [0.45, 0.31, 0.18], False, 2.1, 0.066, 0.0),
    ('bottle',       build_bottle,    [0.22, 0.30, 0.20], False, 2.0, 0.047, 0.0),
    ('compotier',    build_compotier, [0.90, 0.88, 0.80], False, 2.4, 0.120, 0.0),
    ('apple_green',  build_apple,     [0.70, 0.70, 0.26], True,  2.2, 0.045, 0.1),
    ('apple_red',    build_apple,     [0.74, 0.18, 0.10], True,  2.2, 0.045, 0.1),
    ('apple_red',    build_apple,     [0.66, 0.14, 0.09], True,  2.2, 0.045, 0.1),
    ('apple_yellow', build_apple,     [0.88, 0.72, 0.28], True,  2.2, 0.045, 0.1),
    ('apple_orange', build_apple,     [0.86, 0.46, 0.15], True,  2.2, 0.045, 0.1),
    ('peach',        build_peach,     [0.93, 0.60, 0.42], True,  2.2, 0.046, 0.1),
    ('lemon',        build_lemon,     [0.95, 0.82, 0.25], True,  2.2, 0.048, 0.1),
    ('pear',         build_pear,      [0.78, 0.70, 0.30], False, 2.1, 0.045, 0.1),
    ('cup',          build_cup,       [0.90, 0.90, 0.86], False, 2.0, 0.065, 0.0),
]
# Start composition (x, z, yaw), one per ITEM_TYPES row: tall vessels at the back,
# the fruit bowl in the middle as the highest point, fruit crowded at the front.
# Kompozycja startowa (x, z, obrot): wysokie naczynia z tylu, kompotiera w srodku
# jako najwyzszy punkt, owoce ciasno z przodu, nachodza na siebie.
START_LAYOUT = [
    (-0.55, TABLE_Z + 0.27, 15),    # jug / dzban
    (0.32,  TABLE_Z + 0.28, 0),     # jar / sloj
    (0.56,  TABLE_Z + 0.21, 0),     # bottle / butelka
    (0.00,  TABLE_Z - 0.02, 20),    # compotier / kompotiera
    (-0.74, TABLE_Z - 0.26, 30),    # apples / jablka
    (-0.51, TABLE_Z - 0.26, 0),
    (-0.40, TABLE_Z + 0.02, 75),
    (-0.66, TABLE_Z - 0.03, 140),
    (-0.28, TABLE_Z - 0.26, 200),
    (0.00,  TABLE_Z - 0.27, 0),     # peach / brzoskwinia
    (0.24,  TABLE_Z - 0.24, 70),    # lemon / cytryna
    (0.48,  TABLE_Z - 0.24, 0),     # pear / gruszka
    (0.71,  TABLE_Z - 0.06, 0),     # cup / filizanka
]


def build_goblet(color):
    body = lathe([(0, 0), (0.045, 0), (0.045, 0.006), (0.008, 0.016), (0.007, 0.08),
                  (0.02, 0.095), (0.045, 0.13), (0.05, 0.17)], segments=24)
    body.color(color)
    return [(body, color)]


def build_onion(color):
    body = lathe([(0, 0), (0.02, 0.003), (0.042, 0.025), (0.045, 0.045), (0.033, 0.07),
                  (0.012, 0.09), (0.004, 0.11), (0, 0.112)], segments=20)
    body.color(color)
    return [(body, color)]


def build_plate(color):
    body = lathe([(0, 0), (0.06, 0), (0.07, 0.006), (0.11, 0.012), (0.115, 0.018)])
    body.color(color)
    return [(body, color)]


# Props waiting on the side table outside the painting (white sketches until
# they are put into the painting). Same columns as ITEM_TYPES.
# Rekwizyty na stoliku poza obrazem (bialy szkic, dopoki nie trafia do obrazu).
PROP_TYPES = [
    ('pear',   build_pear,   [0.62, 0.66, 0.28], False, 2.1, 0.045, 0.1),
    ('bottle', build_bottle, [0.42, 0.12, 0.14], False, 2.0, 0.047, 0.0),
    ('goblet', build_goblet, [0.80, 0.78, 0.55], False, 2.0, 0.050, 0.0),
    ('onion',  build_onion,  [0.72, 0.38, 0.22], True,  2.1, 0.045, 0.1),
    ('plate',  build_plate,  [0.92, 0.91, 0.86], False, 2.0, 0.115, 0.0),
]


PROP_LAYOUT = [
    (1.17, 1.62, 20),    # pear / gruszka
    (1.32, 1.84, 0),     # bottle / butelka
    (1.13, 1.83, 0),     # goblet / kielich
    (1.42, 1.60, 40),    # onion / cebula
    (1.66, 1.72, 0),     # plate / talerz
]


class Item(object):
    def __init__(self, kind, builder, color, is_round, scale=1.0, base_r=0.05,
                 origin=None):
        self.kind = kind
        self.builder = builder
        self.color = color
        self.is_round = is_round
        self.scale = scale
        self.base_r = base_r
        self.origin = origin            # original item for copies / oryginal kopii
        self.copies = 0
        self.group = viz.addGroup()
        self.parts = builder(color)
        for node, _ in self.parts:
            node.setParent(self.group)
            register(node, self)
        register(self.group, self)
        self.group.setScale([scale] * 3)
        self.in_frame = True
        self.rest = None                # where it stands / gdzie stoi [x, y, z]
        self.rest_yaw = 0.0
        self.start = None               # start layout (x, z, yaw, in_frame) / uklad startowy
        # Largest dimension at scale 1, used to fit it in the hand.
        # Najwiekszy wymiar przy skali 1, zeby zmiescil sie w dloni.
        self.unit_size = 2.5 * base_r
        try:
            bb = self.group.getBoundingBox()
            self.unit_size = max(bb.width, bb.height, bb.depth) / float(scale) or self.unit_size
        except Exception:
            pass

    def radius(self, in_frame=None):
        """Base radius in metres in the frame or on the side table.
        Promien podstawy w metrach w obrazie lub na stoliku."""
        if in_frame is None:
            in_frame = self.in_frame
        return self.base_r * self.scale * (1.0 if in_frame else SHELF_SCALE)

    @property
    def footprint(self):
        return self.radius()

    def place_at(self, pos, yaw=0, in_frame=True):
        """Put the item down at once (start layout, reset).
        Postaw przedmiot od razu (uklad startowy, reset)."""
        self.group.endAction()
        self.group.setParent(viz.WORLD)
        self.group.setPosition(pos)
        self.group.setEuler([yaw, 0, 0])
        self.rest = list(pos)
        self.rest_yaw = yaw
        self.set_in_frame(in_frame)

    def set_in_frame(self, in_frame):
        self.in_frame = in_frame
        k = 1.0 if in_frame else SHELF_SCALE
        self.group.setScale([self.scale * k] * 3)
        for node, color in self.parts:
            if in_frame:
                node.color(color)
            else:
                node.color([0.93, 0.93, 0.92])   # white sketch / bialy szkic
        apply_gloss_to(self)

    def remove(self):
        for node, _ in self.parts:
            pick_map.pop(node_key(node), None)
        pick_map.pop(node_key(self.group), None)
        self.group.remove()


items = []
paint_index = 0
axis_until = 0.0
session_state = 'INTRO'   # INTRO, RUN, DONE


def current_gloss():
    return PAINT_STAGES[paint_index][4]


def apply_gloss_to(item):
    g = current_gloss() if item.in_frame else 0.0
    for node, _ in item.parts:
        node.specular([g, g, g])
        node.shininess(90 if g > 0 else 1)


def apply_paint_stage():
    g = current_gloss()
    for item in items:
        apply_gloss_to(item)
    cloth.specular([g * 0.6] * 3)
    cloth.shininess(60 if g > 0 else 1)
    blob.specular([g, g, g])
    blob.shininess(120 if g > 0 else 1)
    dry = [0.80, 0.25, 0.12]
    blob.color([c * (0.6 + 0.4 * g) for c in dry])
    paint_text.message(u'Farba: ' + PAINT_STAGES[paint_index][3] + u'\n'
                       + PAINT_TEXT[paint_index])


def build_items():
    rows = ([(t, p, True) for t, p in zip(ITEM_TYPES, START_LAYOUT)]
            + [(t, p, False) for t, p in zip(PROP_TYPES, PROP_LAYOUT)])
    for (kind, builder, color, is_round, scale, base_r, jitter), (x, z, yaw), in_frame in rows:
        # Every apple is a little different / Kazde jablko jest troche inne
        size = scale * random.uniform(1.0 - jitter, 1.0 + jitter)
        item = Item(kind, builder, color, is_round, size, base_r)
        item.start = (x, z, yaw, in_frame)
        item.place_at([x, zone_y(in_frame), z], yaw, in_frame)
        items.append(item)


def interactive():
    return session_state == 'RUN' and PAINT_STAGES[paint_index][5] is not None


def stage_name():
    return PAINT_STAGES[paint_index][2]


def not_ready_message():
    if session_state == 'INTRO':
        info_text.message(u'Najpierw naci\u015bnij A na prawym kontrolerze, aby rozpocz\u0105\u0107.')
    elif session_state == 'DONE':
        info_text.message(END_TEXT)


# --- Free carrying: pick up, hold in the hand, put down anywhere ---
# --- Swobodne przenoszenie: podnies, trzymaj w dloni, odloz gdziekolwiek ---
# The landing point is computed from the pointer ray and the table plane, so the
# object in the hand never hides the target. Scripted animations, no physics.
# Miejsce odlozenia liczone z promienia wskaznika i plaszczyzny stolu, wiec
# przedmiot w dloni nie zaslania celu. Animacje skryptowe, bez fizyki.

def zone_y(in_frame):
    return ITEM_Y if in_frame else SIDE_Y


def zone_bounds(in_frame):
    return FRAME_AREA if in_frame else SIDE_AREA


def clamp_to_zone(x, z, r, in_frame):
    (x0, x1), (z0, z1) = zone_bounds(in_frame)
    m = 0.6 * r                       # may overhang a little / moze lekko wystawac
    x = min(max(x, x0 + m), x1 - m)
    z = min(max(z, z0 + m), z1 - m)
    return x, z


def free_spot(item, x, z, in_frame, r=None):
    """Nearest spot where the item does not sink into neighbours; None if no room.
    Searches rings around the pointed spot (2.5 cm steps, up to 50 cm).
    Najblizsze miejsce, w ktorym przedmiot nie wchodzi w sasiadow; None gdy brak.
    Szuka po okregach wokol wskazanego punktu (co 2,5 cm, do 50 cm)."""
    if r is None:
        r = item.radius(in_frame)
    others = [(o.rest[0], o.rest[2], TOUCH * (r + o.radius())) for o in items
              if o is not item and o.rest is not None and o.in_frame == in_frame]

    def fits(px, pz):
        return all(math.hypot(px - ox, pz - oz) >= need for ox, oz, need in others)

    x, z = clamp_to_zone(x, z, r, in_frame)
    if fits(x, z):
        return x, z
    for ring in range(1, 21):
        d = 0.025 * ring
        best = None
        for k in range(24):
            a = 2 * math.pi * k / 24
            px, pz = clamp_to_zone(x + d * math.cos(a), z + d * math.sin(a), r, in_frame)
            if fits(px, pz):
                dist = math.hypot(px - x, pz - z)
                if best is None or dist < best[0]:
                    best = (dist, px, pz)
        if best is not None:
            return best[1], best[2]
    return None


def pointer_ray():
    """(start, direction) of the mouse ray (desktop) or controller ray (VR).
    (poczatek, kierunek) promienia myszy (desktop) lub kontrolera (VR)."""
    if mode == 'DESKTOP':
        line = viz.MainWindow.screenToWorld(viz.mouse.getPosition())
        return list(line.begin), list(line.dir)
    try:
        hand = display[1].getRightHand()
        if hand is not None:
            m = hand.getMatrix()
            return list(m.getPosition()), list(m.getForward())
    except Exception:
        pass
    m = viz.MainView.getMatrix()       # fallback: head gaze / zapas: wzrok glowy
    return list(m.getPosition()), list(m.getForward())


def hit_plane(start, d, y):
    if abs(d[1]) < 1e-6:
        return None
    t = (y - start[1]) / d[1]
    if t <= 0:
        return None
    return [start[0] + d[0] * t, y, start[2] + d[2] * t], t


def through_opening(start, d, t_hit):
    """True if the ray reaches the painting through the frame, not the wall.
    Prawda, gdy promien wchodzi w obraz przez rame, a nie przez sciane."""
    if start[2] >= FRAME_Z or abs(d[2]) < 1e-6:
        return True
    t = (FRAME_Z - start[2]) / d[2]
    if t <= 0 or t > t_hit:
        return False
    x, y = start[0] + d[0] * t, start[1] + d[1] * t
    return abs(x) < OPEN_W / 2 and abs(y - OPEN_CY) < OPEN_H / 2


def ray_target():
    """Where the pointer meets a table: (x, z, in_frame) or None.
    Gdzie wskaznik trafia w stol: (x, z, w_ramie) albo None."""
    start, d = pointer_ray()
    for in_frame in (True, False):
        hit = hit_plane(start, d, zone_y(in_frame))
        if hit is None:
            continue
        p, t = hit
        (x0, x1), (z0, z1) = zone_bounds(in_frame)
        if not (x0 - AIM_MARGIN < p[0] < x1 + AIM_MARGIN
                and z0 - AIM_MARGIN < p[2] < z1 + AIM_MARGIN):
            continue
        if in_frame and not through_opening(start, d, t):
            continue
        return p[0], p[2], in_frame
    return None


def item_under_pointer():
    start, d = pointer_ray()
    if mode == 'DESKTOP':
        info = viz.pick(info=True)
    else:
        info = viz.intersect(start, [start[i] + d[i] * 6 for i in range(3)])
    if not info.valid:
        return None
    target = lookup(info.object)
    return target if isinstance(target, Item) else None


def flat_disc(radius, color, alpha):
    node = vizshape.addCylinder(height=0.002, radius=radius, slices=32)
    node.color(color)
    node.alpha(alpha)
    try:
        node.disable(viz.LIGHTING)
    except Exception:
        pass
    node.visible(False)
    no_pick(node)
    return node


shadow = flat_disc(1.0, [0.08, 0.06, 0.05], 0.35)        # landing spot / miejsce odlozenia
reach = flat_disc(1.0, [1.0, 0.92, 0.6], 0.18)           # "setting" range / zasieg przy zastyganiu

# The hand: follows the view (desktop) or the controller (VR).
# Dlon: podaza za widokiem (desktop) lub kontrolerem (VR).
hand_root = viz.addGroup()
hand_anchor = viz.addGroup()
hand_anchor.setParent(hand_root)
hand_anchor.setPosition(HAND_OFFSET_DESKTOP if mode == 'DESKTOP' else HAND_OFFSET_VR)
palm = vizshape.addSphere(radius=1.0, slices=18, stacks=10)
palm.setParent(hand_anchor)
palm.setScale([0.055, 0.014, 0.065])
palm.setPosition([0, -0.016, 0])
palm.color(PAPER)                     # pencil-sketch hand / dlon jak szkic
thumb = vizshape.addSphere(radius=1.0, slices=12, stacks=8)
thumb.setParent(hand_anchor)
thumb.setScale([0.014, 0.012, 0.035])
thumb.setPosition([-0.055, -0.006, 0.01])
thumb.setEuler([-30, 0, 0])
thumb.color(PAPER)
for node in (palm, thumb):
    no_pick(node)
hand_anchor.visible(mode == 'VR')

if mode == 'VR':
    # Pointer ray from the controller / Promien wskaznika z kontrolera
    viz.startLayer(viz.LINES)
    viz.vertexColor(1.0, 0.9, 0.5)
    viz.vertex(0, 0, 0)
    viz.vertex(0, 0, 3)
    laser = viz.endLayer()
    laser.setParent(hand_root)
    no_pick(laser)

held = None          # item in the hand / przedmiot w dloni
hold_yaw = 0.0       # rotation in the hand / obrot w dloni
held_is_new_copy = False
pending = None       # tacky paint or dry nudge: [item, t0, grab?] / lepka farba lub drgniecie
last_target = None   # (x, z, in_frame) of the shadow / cien


def update_hand():
    if mode == 'DESKTOP':
        hand_root.setMatrix(viz.MainView.getMatrix())
        return
    try:
        hand = display[1].getRightHand()
        if hand is not None:
            hand_root.setMatrix(hand.getMatrix())
    except Exception:
        pass


def world_to_hand(pos):
    try:
        return hand_anchor.getMatrix(viz.ABS_GLOBAL).inverse().preMultVec(pos)
    except Exception:
        return [0, 0, 0]


def hand_scale(item):
    return HAND_SIZE / max(item.unit_size, 0.01)


def take_in_hand(item, new_copy=False):
    """Item flies (0.25 s) from the table into the hand.
    Przedmiot plynie (0,25 s) ze stolu do dloni."""
    global held, hold_yaw, held_is_new_copy
    update_hand()
    world = item.group.getPosition(viz.ABS_GLOBAL)
    item.group.endAction()
    item.group.setParent(hand_anchor)
    item.group.setPosition(world_to_hand(world))
    hold_yaw = 20.0                   # 3/4 view / ujecie 3/4
    item.group.setEuler([hold_yaw, 0, 0])
    item.group.runAction(vizact.parallel(
        vizact.moveTo([0, 0, 0], time=GRAB_SECONDS, interpolate=vizact.easeOut),
        vizact.sizeTo([hand_scale(item)] * 3, time=GRAB_SECONDS, interpolate=vizact.easeOut)))
    held = item
    held_is_new_copy = new_copy
    palm.visible(True)
    hand_anchor.visible(True)


def leave_hand(item, pos, yaw, in_frame, seconds):
    """Item flies from the hand (or its spot) to pos. Przedmiot plynie do pos."""
    world = item.group.getPosition(viz.ABS_GLOBAL)
    current = item.group.getScale(viz.ABS_GLOBAL)[0]
    item.group.endAction()
    item.group.setParent(viz.WORLD)
    item.group.setPosition(world)
    item.group.setEuler([yaw, 0, 0])
    item.set_in_frame(in_frame)               # colour, gloss, final size / kolor, polysk, rozmiar
    final = item.group.getScale()[0]
    item.group.setScale([current] * 3)
    item.group.runAction(vizact.parallel(
        vizact.moveTo(pos, time=seconds, interpolate=vizact.easeInOut),
        vizact.sizeTo([final] * 3, time=seconds, interpolate=vizact.easeInOut)))
    item.rest = list(pos)
    item.rest_yaw = yaw


def empty_hand():
    global held, held_is_new_copy, last_target
    held = None
    held_is_new_copy = False
    last_target = None
    shadow.visible(False)
    reach.visible(False)
    hand_anchor.visible(mode == 'VR')


def return_held(seconds=0.35):
    """Put the held item back where it was (or dissolve a fresh copy).
    Odloz trzymany przedmiot tam, skad go wzieto (albo rozpusc nowa kopie)."""
    if held is None:
        return
    item = held
    if held_is_new_copy:
        item.remove()
        items.remove(item)
        if item.origin is not None:
            item.origin.copies -= 1
    else:
        leave_hand(item, item.rest, item.rest_yaw, item.in_frame, seconds)
    empty_hand()


def held_world_yaw():
    try:
        return held.group.getEuler(viz.ABS_GLOBAL)[0]
    except Exception:
        return held.rest_yaw


def put_down(item, x, z, in_frame, yaw, was_new_copy):
    """Final placement + markers / Odlozenie + markery."""
    old_in_frame = item.in_frame
    old = item.rest
    pos = [x, zone_y(in_frame), z]
    leave_hand(item, pos, yaw, in_frame, PAINT_STAGES[paint_index][5] or 0.5)
    if was_new_copy:
        marker(22, 'DUPLICATE')
    elif old_in_frame and not in_frame:
        marker(21, 'OUT_OF_FRAME')
    elif old is None or in_frame != old_in_frame or math.hypot(x - old[0], z - old[2]) > MOVE_MIN:
        marker(20, 'MOVE')


def drop_held():
    """Release: land on the shadow, or go back if there is no valid spot.
    Puszczenie: laduje na cieniu albo wraca, gdy miejsce jest niewlasciwe."""
    if held is None:
        return
    if last_target is None:
        info_text.message(u'Tu nie da si\u0119 go od\u0142o\u017cy\u0107, wraca na miejsce.')
        return_held()
        return
    x, z, in_frame = last_target
    item, new_copy = held, held_is_new_copy
    yaw = held_world_yaw()
    empty_hand()
    put_down(item, x, z, in_frame, yaw, new_copy)


def update_shadow():
    """Shadow on the table under the pointer = where the item will land.
    Cien na stole pod wskaznikiem = tu wyladuje przedmiot."""
    global last_target
    last_target = None
    hit = ray_target()
    setting = stage_name() == 'PAINT_SETTING' and held.rest is not None
    if setting:
        rx, rz = held.rest[0], held.rest[2]
        reach.setPosition([rx, zone_y(held.in_frame) + 0.002, rz])
        reach.setScale([SETTING_REACH + held.radius(), 1, SETTING_REACH + held.radius()])
        reach.visible(True)
    if hit is None:
        shadow.visible(False)
        return
    x, z, in_frame = hit
    if setting:
        if in_frame != held.in_frame:
            shadow.visible(False)
            return
        dx, dz = x - rx, z - rz
        d = math.hypot(dx, dz)
        if d > SETTING_REACH:
            x, z = rx + dx / d * SETTING_REACH, rz + dz / d * SETTING_REACH
    spot = free_spot(held, x, z, in_frame)
    if setting and (spot is None or math.hypot(spot[0] - rx, spot[1] - rz) > SETTING_REACH + 0.02):
        spot = (rx, rz)               # no room nearby: stays put / brak miejsca: zostaje
    if spot is None:
        shadow.visible(False)
        return
    r = held.radius(in_frame)
    shadow.setPosition([spot[0], zone_y(in_frame) + 0.004, spot[1]])
    shadow.setScale([r, 1, r])
    shadow.visible(True)
    last_target = (spot[0], spot[1], in_frame)


def press():
    """Button down (mouse / trigger) on an item. Nacisniecie na przedmiocie."""
    global pending
    if held is not None or pending is not None:
        return
    item = item_under_pointer()
    print('PRESS / NACISNIECIE ->', item.kind if item else None)
    if not interactive():
        if item is not None and session_state == 'RUN':
            pending = [item, time.monotonic(), False]     # dry: only a nudge / sucha: drgniecie
            info_text.message(u'Farba wysch\u0142a. Przedmiot ju\u017c si\u0119 nie oderwie.')
        else:
            not_ready_message()
        return
    if item is None:
        return
    if stage_name() == 'PAINT_TACKY':
        pending = [item, time.monotonic(), True]          # stuck for a moment / przyklejony
        info_text.message(u'Farba lepka. Przytrzymaj chwil\u0119, a\u017c przedmiot si\u0119 oderwie.')
        return
    grab(item)


def grab(item):
    take_in_hand(item)
    marker(29, 'GRAB')


def release():
    """Button up. Puszczenie przycisku."""
    global pending
    if pending is not None:
        item, _, will_grab = pending
        pending = None
        if item.rest is not None:
            item.group.setPosition(item.rest)
        if will_grab:
            info_text.message(u'Za kr\u00f3tko. Lepka farba trzyma przedmiot.')
        return
    drop_held()


def cancel():
    """Right mouse button: put it back. Prawy przycisk: odloz na miejsce."""
    if held is not None:
        return_held()


def rotate_held(step):
    global hold_yaw
    if held is None:
        return
    hold_yaw += step
    held.group.setEuler([hold_yaw, 0, 0])


def update_pending():
    """Trembling of a stuck (tacky) or dry item. Drzenie przyklejonego lub suchego."""
    global pending
    if pending is None:
        return
    item, t0, will_grab = pending
    t = time.monotonic() - t0
    if item.rest is not None:
        a = 0.004 * math.sin(t * 70)
        item.group.setPosition([item.rest[0] + a, item.rest[1], item.rest[2]])
    limit = TACKY_HOLD if will_grab else 0.3
    if t >= limit:
        pending = None
        if item.rest is not None:
            item.group.setPosition(item.rest)
        if will_grab and interactive():
            grab(item)


trigger_down = False


def update_vr_trigger():
    """VR: hold the trigger to carry, release to put down.
    VR: przytrzymaj spust, aby niesc, pusc, aby odlozyc."""
    global trigger_down
    if mode != 'VR':
        return
    xr = display[1]
    try:
        hand = xr.getRightHand()
        focused = display[2].getSessionState() == xr.SESSION_STATE_FOCUSED
        down = bool(focused and hand is not None
                    and hand.getInputState(xr.CONTROLLER_TRIGGER_BUTTON))
    except Exception:
        down = False
    if down and not trigger_down:
        press()
    elif trigger_down and not down:
        release()
    trigger_down = down


def duplicate():
    """Q: a copy appears in the hand; the original stays on its spot.
    Q: kopia pojawia sie w dloni, oryginal zostaje na miejscu."""
    print('KEY Q / DUPLIKUJ, held:', held is not None)
    if not interactive():
        not_ready_message()
        return
    source = held or item_under_pointer()
    if source is None:
        info_text.message(u'Wska\u017c przedmiot (albo trzymaj go w d\u0142oni) i naci\u015bnij A.')
        return
    origin = source.origin or source
    if origin.copies >= MAX_COPIES:
        info_text.message(u'Tego przedmiotu jest ju\u017c wystarczaj\u0105co du\u017co.')
        return
    if len(items) >= MAX_ITEMS:
        info_text.message(u'Na stole nie zmie\u015bci si\u0119 ju\u017c nic wi\u0119cej.')
        return
    if held is not None and held_is_new_copy:
        info_text.message(u'Najpierw od\u0142\u00f3\u017c kopi\u0119, kt\u00f3r\u0105 trzymasz.')
        return
    if held is not None:
        return_held()
    # A copy is never identical / Kopia nigdy nie jest identyczna
    tint = [min(1.0, max(0.0, c * random.uniform(0.88, 1.1))) for c in origin.color]
    copy = Item(origin.kind, origin.builder, tint, origin.is_round,
                origin.scale * random.uniform(0.92, 1.08), origin.base_r, origin)
    copy.group.setPosition(source.group.getPosition(viz.ABS_GLOBAL))
    copy.set_in_frame(source.in_frame)
    origin.copies += 1
    items.append(copy)
    take_in_hand(copy, new_copy=True)


def out_of_frame():
    """X: shortcut - item from the painting goes to the side table.
    X: skrot - przedmiot z obrazu idzie na stolik obok."""
    print('KEY X / POZA RAME, held:', held is not None)
    if not interactive():
        not_ready_message()
        return
    item = held or item_under_pointer()
    if item is None or not item.in_frame or item.rest is None:
        info_text.message(u'Wska\u017c przedmiot w obrazie (albo trzymaj go) i naci\u015bnij B.')
        return
    if stage_name() == 'PAINT_SETTING':
        info_text.message(u'Farba zastyga. Przedmiot nie wyjdzie ju\u017c z obrazu.')
        return
    (x0, x1), (z0, z1) = SIDE_AREA
    spot = free_spot(item, (x0 + x1) / 2, (z0 + z1) / 2, False)
    if spot is None:
        info_text.message(u'Na stoliku nie ma ju\u017c miejsca.')
        return
    yaw = held_world_yaw() if held is item else item.rest_yaw
    new_copy = held is item and held_is_new_copy
    if held is item:
        empty_hand()
    put_down(item, spot[0], spot[1], False, yaw, new_copy)


def show_axis():
    global axis_until
    print('KEY S / OS SYMETRII, state:', session_state)
    if session_state == 'DONE' or PAINT_STAGES[paint_index][5] is None:
        return
    axis_until = time.monotonic() + AXIS_SECONDS
    axis_line.visible(True)


def scene_start():
    global session_state, paint_index
    session_state = 'RUN'
    paint_index = 0
    apply_paint_stage()
    info_text.message(u'Uk\u0142adaj kompozycj\u0119 tak, jak lubisz. Farba schnie.')
    marker(40, 'PAINT_WET')


def scene_end():
    global session_state, pending
    session_state = 'DONE'
    pending = None
    return_held()
    info_text.message(END_TEXT)


def scene_reset():
    global session_state, paint_index, axis_until, pending
    pending = None
    return_held(0.01)
    for item in list(items):
        item.group.endAction()
        if item.origin is not None:
            item.remove()
            items.remove(item)
        else:
            item.copies = 0
    for item in items:
        x, z, yaw, in_frame = item.start
        item.place_at([x, zone_y(in_frame), z], yaw, in_frame)
    session_state = 'INTRO'
    paint_index = 0
    axis_until = 0.0
    axis_line.visible(False)
    apply_paint_stage()
    info_text.message(INTRO_TEXT)


def scene_update(elapsed):
    global paint_index, pending
    update_hand()
    update_quest_controls()
    update_pending()
    if held is not None:
        update_shadow()
    if axis_until and time.monotonic() > axis_until:
        axis_line.visible(False)
    if session_state != 'RUN' or elapsed is None:
        return
    while (paint_index + 1 < len(PAINT_STAGES)
           and elapsed >= PAINT_STAGES[paint_index + 1][0]):
        paint_index += 1
        stage = PAINT_STAGES[paint_index]
        marker(stage[1], stage[2])
        apply_paint_stage()
        info_text.message(PAINT_TEXT[paint_index])
        if stage[5] is None:
            pending = None
            drop_held()       # paint dried: put it down where it points / farba wyschla: odloz


# --- Quest controllers: every function without the keyboard ---
# --- Kontrolery Quest: wszystkie funkcje bez klawiatury ---
# Right: trigger = carry, stick left/right = rotate, grip = cancel,
#        A = start / copy, B short = side table, B 2 s = end.
# Left:  X = symmetry axis, Y 2 s = restart, Menu or stick click 2 s = exit.
# Prawy: spust = nies, galka w lewo/prawo = obrot, scisk = odwolaj,
#        A = start / kopia, B krotko = stolik, B 2 s = koniec.
# Lewy:  X = os symetrii, Y 2 s = od nowa, Menu lub wcisniecie galki 2 s = wyjscie.
LONG_PRESS = 2.0         # seconds for end / restart / exit / sekundy dla koniec / od nowa / wyjscie
SHORT_PRESS = 0.8        # B released before this = side table / B puszczone wczesniej = stolik
STICK_ON, STICK_OFF = 0.6, 0.3

quest_down = {}          # control -> time pressed / czas nacisniecia
quest_fired = set()      # long presses already done / wykonane dlugie nacisniecia
quest_stick_armed = True
quest_warned = False


def quest_state(hand, name):
    xr = display[1]
    control = getattr(xr, name, None)
    if hand is None or control is None:
        return None
    try:
        return hand.getInputState(control)
    except Exception:
        return None


def quest_hint(text):
    info_text.message(text)


def update_quest_controls():
    global quest_stick_armed, quest_warned
    update_vr_trigger()                   # right trigger: carry / spust: niesienie
    if mode != 'VR':
        return
    xr = display[1]
    try:
        focused = display[2].getSessionState() == xr.SESSION_STATE_FOCUSED
        right = xr.getRightHand() if focused else None
        left = xr.getLeftHand() if focused else None
    except Exception as exc:
        right = left = None
        if not quest_warned:
            print('Quest controls unavailable / Kontrolery niedostepne:', exc)
            quest_warned = True
    now = time.monotonic()
    buttons = {
        'A': quest_state(right, 'CONTROLLER_A_BUTTON'),
        'B': quest_state(right, 'CONTROLLER_B_BUTTON'),
        'GRIP': quest_state(right, 'CONTROLLER_SQUEEZE_BUTTON'),
        'X': quest_state(left, 'CONTROLLER_X_BUTTON'),
        'Y': quest_state(left, 'CONTROLLER_Y_BUTTON'),
        'MENU': quest_state(left, 'CONTROLLER_MENU_BUTTON'),
        'LSTICK': quest_state(left, 'CONTROLLER_THUMBSTICK_BUTTON'),
    }
    for name, value in buttons.items():
        down = bool(value)
        if down and name not in quest_down:
            quest_down[name] = now
            quest_pressed(name)
        elif down:
            if now - quest_down[name] >= LONG_PRESS and name not in quest_fired:
                quest_fired.add(name)
                quest_long(name)
        elif name in quest_down:
            held_for = now - quest_down.pop(name)
            fired = name in quest_fired
            quest_fired.discard(name)
            if focused_release_ok(right, left) and not fired:
                quest_released(name, held_for)
    stick = quest_state(right, 'CONTROLLER_THUMBSTICK_VALUE')
    try:
        sx = float(stick[0]) if stick is not None else 0.0
    except Exception:
        sx = 0.0
    if quest_stick_armed and abs(sx) > STICK_ON:
        rotate_held(15 if sx > 0 else -15)
        quest_stick_armed = False
    elif abs(sx) < STICK_OFF:
        quest_stick_armed = True


def focused_release_ok(right, left):
    # Lost focus = buttons "released" without action / Utrata fokusu = bez akcji
    return right is not None or left is not None


def quest_pressed(name):
    if name == 'A':
        if session_state == 'INTRO':
            start()
        else:
            duplicate()
    elif name == 'GRIP':
        cancel()
    elif name == 'X':
        show_axis()
    elif name == 'B' and session_state == 'RUN':
        quest_hint(u'B kr\u00f3tko: na stolik. Przytrzymaj 2 s, aby zako\u0144czy\u0107.')
    elif name == 'Y':
        quest_hint(u'Przytrzymaj Y 2 s, aby zacz\u0105\u0107 od nowa.')
    elif name in ('MENU', 'LSTICK'):
        quest_hint(u'Przytrzymaj 2 s, aby wyj\u015b\u0107.')


def quest_released(name, held_for):
    if name == 'B' and held_for < SHORT_PRESS:
        out_of_frame()


def quest_long(name):
    if name == 'B':
        end()
    elif name == 'Y':
        reset()
    elif name in ('MENU', 'LSTICK'):
        request_exit()


build_items()
apply_paint_stage()

vizact.onmousedown(viz.MOUSEBUTTON_LEFT, lambda: mode == 'DESKTOP' and press())
vizact.onmouseup(viz.MOUSEBUTTON_LEFT, lambda: mode == 'DESKTOP' and release())
vizact.onmousedown(viz.MOUSEBUTTON_RIGHT, cancel)
vizact.onwheelup(rotate_held, 15)
vizact.onwheeldown(rotate_held, -15)
for key, action in (('q', duplicate), ('x', out_of_frame), ('s', show_axis)):
    vizact.onkeydown(key, action)
    vizact.onkeydown(key.upper(), action)   # Caps Lock / Shift
# ----------------------------------

# ----- BIOPAC FOOTER / STOPKA BIOPAC -----
# NDT: WorldViz biopacndt. TTL: physical parallel port via vizparallel.
# NDT: zdarzenia sieciowe. TTL: fizyczny port LPT przez vizparallel.
from collections import deque

server = None
ttl = None
marker_failed = False
ttl_queue = deque()
ttl_state = 'IDLE'
ttl_deadline = 0.0

def marker_error(exc):
    global marker_failed, ttl_state
    marker_failed = True
    ttl_queue.clear()
    ttl_state = 'IDLE'
    print('MARKER ERROR / BLAD MARKERA:', MARKER_MODE, exc)
    if ttl is not None:
        try:
            ttl.write(0, TTL_PORT)
        except Exception as reset_error:
            print('TTL ZERO FAILED / BLAD ZEROWANIA:', reset_error)

if MARKER_MODE not in ('OFF', 'TTL', 'NDT'):
    raise ValueError('MARKER_MODE must be OFF, TTL or NDT')

try:
    if MARKER_MODE == 'NDT':
        import biopacndt
        server = biopacndt.AcqNdtQuickConnect()
        if server is None:
            raise RuntimeError('No AcqKnowledge server / Brak serwera')
    elif MARKER_MODE == 'TTL':
        if type(TTL_PORT) is not int or TTL_PORT <= 0:
            raise ValueError('Set verified TTL_PORT / Ustaw sprawdzony TTL_PORT')
        if TTL_PULSE_SECONDS <= 0 or TTL_GAP_SECONDS <= 0:
            raise ValueError('TTL times must be positive / Czasy TTL musza byc dodatnie')
        import vizparallel
        ttl = vizparallel
        ttl.write(0, TTL_PORT)
    print('MARKER MODE / TRYB:', MARKER_MODE, '(verify recording / sprawdz zapis)')
except Exception as exc:
    marker_error(exc)

def ttl_tick():
    # Serialize pulses and leave a zero gap / Kolejkuj impulsy i rozdzielaj zerem.
    global ttl_state, ttl_deadline
    if MARKER_MODE != 'TTL' or marker_failed:
        return
    now = time.monotonic()
    try:
        if ttl_state == 'HIGH' and now >= ttl_deadline:
            ttl.write(0, TTL_PORT)
            ttl_state = 'GAP'
            ttl_deadline = time.monotonic() + TTL_GAP_SECONDS
        elif ttl_state == 'GAP' and now >= ttl_deadline:
            ttl_state = 'IDLE'
        if ttl_state == 'IDLE' and ttl_queue:
            code, name = ttl_queue.popleft()
            ttl.write(code, TTL_PORT)
            sent = time.monotonic()
            ttl_state = 'HIGH'
            ttl_deadline = sent + TTL_PULSE_SECONDS
            print('TTL WRITE / ZAPIS', sent, code, name)
    except Exception as exc:
        marker_error(exc)

def marker(code, name):
    if type(code) is not int or not 1 <= code <= 255:
        raise ValueError('Marker code must be 1..255 / Kod musi byc 1..255')
    print('MARKER REQUEST / ZADANIE', time.monotonic(), MARKER_MODE, code, name)
    if MARKER_MODE == 'OFF':
        return
    if marker_failed:
        print('NOT SENT / NIE WYSLANO:', code, name)
        return
    if MARKER_MODE == 'NDT':
        try:
            server.insertGlobalEvent('stimulus', str(code), name)
        except Exception as exc:
            marker_error(exc)
    else:
        ttl_queue.append((code, name))
        if ttl_state == 'IDLE':
            ttl_tick()
        else:
            print('TTL QUEUED / W KOLEJCE:', code, name)

def marker_shutdown():
    if MARKER_MODE == 'TTL' and ttl is not None:
        if ttl_state == 'HIGH' or ttl_queue:
            print('TTL interrupted / Przerwany impuls lub kolejka:', len(ttl_queue))
        ttl_queue.clear()
        try:
            ttl.write(0, TTL_PORT)
        except Exception as exc:
            marker_error(exc)

started = None

def start():
    global started
    if not closing and started is None and session_state == 'INTRO':
        started = time.monotonic()
        marker(1,'START')
        scene_start()  # DeadArt Simulator

def end():
    global started
    if started is not None:
        started = None
        marker(2,'END')
        scene_end()  # DeadArt Simulator

def abort():
    global started
    if started is not None:
        started = None
        marker(4,'ABORT')

def reset():
    if closing:
        return
    abort()
    home()
    scene_reset()  # DeadArt Simulator: initial layout / uklad poczatkowy
    marker(5,'RESET')

def test_marker():
    if not closing:
        marker(3,'TEST')

def update():
    ttl_tick()
    if closing:
        if marker_failed or (ttl_state == 'IDLE' and not ttl_queue):
            viz.quit()
        return
    look()
    buttons.update()
    scene_update(None if started is None else time.monotonic() - started)
    if started is not None and time.monotonic() - started >= SESSION_SECONDS:
        end()

# Quest version: all controller buttons are read in update_quest_controls().
# Wersja Quest: wszystkie przyciski kontrolerow czyta update_quest_controls().
buttons = ControllerButtons(display, [
    # Trigger (hold = carry) is read in scene_update / Spust (przytrzymanie = niesienie) w scene_update
])
vizact.onkeydown(viz.KEY_RETURN,start)
vizact.onkeydown(' ',test_marker)
vizact.onkeydown('e',end)
vizact.onkeydown('r',reset)
vizact.onkeydown(viz.KEY_HOME,home)
closing = False

def request_exit():
    global closing
    if closing:
        return
    closing = True
    abort()
    # update() drains queued TTL pulses before quit / zakoncz impulsy przed wyjsciem.

def on_exit():
    # Forced close can truncate TTL; always try to reset to zero.
    # Wymuszone zamkniecie moze skrocic impuls; sprobuj wyzerowac.
    if not closing:
        abort()
    marker_shutdown()

vizact.onkeydown(viz.KEY_ESCAPE, request_exit)
viz.callback(viz.EXIT_EVENT,on_exit)
vizact.onupdate(0,update)
print('QUEST | A: START/copy | trigger: carry | stick: rotate | grip: cancel | B: side table (2 s: END) | X: axis | Y 2 s: RESET | Menu/left stick 2 s: exit | keyboard still works for the operator')

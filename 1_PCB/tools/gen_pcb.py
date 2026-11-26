"""Create PeanutGPS_RTK.kicad_pcb from design.py with KiCad's pcbnew module (placed and routed).

Run with KiCad's Python:  "C:/Program Files/KiCad/10.0/bin/python.exe" tools/gen_pcb.py [--pads]
Coordinates are in the PeanutPCBTemplate frame (controller outline X 90..110, Y 50..90, top view).
The B.Cu connectors copy the controller's own bottom connectors J1/J4 (same part, position and
rotation), so they mate the controller's top connectors J2/J3 exactly as a second controller would.
main() checks this pad by pad against the controller board.

Floor plan (top view, Y grows toward the bottom edge / controller J3 side):
  Y 50.0 - 70.0   AE1 Taoglas GVLB208.A patch (20 x 20 mm, the full board width) centred at (100, 60).
                  Ground on every layer under it; feed pin at (100, 61.2) with dia 3.0 (F.Cu, inner) /
                  3.5 (B.Cu) copper clearance. The feed runs on B.Cu (grounded coplanar over In2) to a
                  via at the patch edge, then on F.Cu into the pi match. J1 (GND only) is under it.
  Y 70.0 - 75.6   RF strip: pi match, FL1 low pass, LNA, 0R path select, U.FL, ESD.
  Y 76.6 - 88.8   U1 NEO-F9P (rotated so RF_IN faces the RF strip). LEDs in the 1.2 mm side strips.
Stack-up: 4 layers, 0.8 mm (JLC04081H-3313 class: F.Cu-In1 and In2-B.Cu prepreg 0.1 mm, er 4.1).
  F.Cu  parts, RF (grounded coplanar, 0.16 mm / 0.25 mm gap), 3V3 trace    In1  GND
  In2   GND + signal runs under the module                                 B.Cu B2B connectors, GND, test pads,
                                                                                antenna feed line
"""
import math
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design  # noqa: E402
from schgen import uid  # noqa: E402

PROJ = os.path.normpath(os.path.join(HERE, '..'))
PCB = os.path.join(PROJ, 'PeanutGPS_RTK.kicad_pcb')
SHARE = r'C:/Program Files/KiCad/10.0/share/kicad/footprints'
CTRL_PCB = os.path.normpath(os.path.join(PROJ, '..', '..', 'PeanutController', '1_PCB', 'PeanutController.kicad_pcb'))
MM = pcbnew.FromMM

X0, Y0, X1, Y1 = 90.0, 50.0, 110.0, 90.0
THICKNESS = 0.8
AE_PIN = (100.0, 61.2)            # GVLB208.A feed pin (body centre (100, 60) + 1.2 mm)
AE_CLR_TOP, AE_CLR_BOT = 1.5, 1.75  # copper clearance radius: F.Cu/In1/In2, B.Cu (datasheet 4.3)

W_SIG, W_PWR, W_RF = 0.15, 0.4, 0.16
RF_GAP = 0.25
VIA = (0.45, 0.2)
RF_NETS = ['ANT_FEED', 'ANT_MATCH', 'FLT_OUT', 'LNA_IN', 'LNA_AI', 'LNA_OUT', 'RF_IN', 'UFL_RF']
POWER_NETS = ['GND', '3V3_AUX_OUT']

# ref -> (x, y, rot, side)
PLACE = {
    'J1': (100.0, 53.5, 180, 'B'),    # = controller J1 (55650-0488 plug, B.Cu), GND only
    'J2': (100.0, 86.5, 180, 'B'),    # = controller J4 (54363-0489 receptacle, B.Cu)
    'U1': (100.0, 82.7, 270, 'F'),    # NEO-F9P: pins 1-12 along Y 76.7 (RF_IN at X 94.1), 13-24 along Y 88.7
    'AE1': (100.0, 60.0, 0, 'F'),     # patch body Y 50-70, feed pin at AE_PIN
    # pi match where the feed comes up (V_FEED)
    'L1': (107.18, 70.5, 0, 'F'),
    'R8': (106.7, 71.92, 270, 'F'),
    'L2': (107.18, 73.35, 0, 'F'),
    # filter + LNA along Y 72.23, flowing west
    'FL1': (104.8, 72.23, 180, 'F'),
    'C2': (102.47, 72.23, 180, 'F'),
    'L3': (100.61, 72.23, 180, 'F'),
    'U2': (99.05, 72.23, 180, 'F'),
    'C3': (99.15, 70.5, 0, 'F'),
    'R4': (97.2, 70.5, 0, 'F'),
    'R3': (100.4, 73.9, 180, 'F'),
    'R1': (97.3, 73.6, 180, 'F'),
    'D3': (96.8, 74.6, 0, 'F'),
    # U.FL option
    'J3': (91.6, 72.9, 180, 'F'),
    'R2': (95.25, 73.6, 0, 'F'),
    'L4': (94.75, 72.2, 270, 'F'),
    'R5': (95.25, 70.5, 180, 'F'),
    # module supply decoupling + PPS LED (east strip), power LED (west strip)
    'R7': (109.2, 79.0, 270, 'F'),
    'D2': (109.2, 80.9, 90, 'F'),
    'C4': (109.2, 83.0, 90, 'F'),
    'C5': (109.2, 84.9, 270, 'F'),
    'R6': (90.8, 82.5, 90, 'F'),
    'D1': (90.8, 80.6, 270, 'F'),
    # test pads under the board (reachable when unstacked)
    'TP1': (97.4, 80.2, 0, 'B'),
    'TP2': (107.0, 80.2, 0, 'B'),
}

REF_AT = {'U1': (100.0, 82.7, 0), 'J3': (93.0, 70.45, 0)}
HIDE_REF = {'U2', 'FL1', 'AE1'}       # AE1: the patch covers its own silkscreen
# 3D models that replace the library footprint's own (KiCad ships no ublox_NEO.step)
MODELS = {'U1': '${KIPRJMOD}/PeanutGPS_RTK.3dshapes/NEO-F9P.wrl'}

F, I2, B = 'F.Cu', 'In2.Cu', 'B.Cu'
V9, V8, V7, V3, V1 = (96.3, 78.05), (97.4, 78.05), (100.4, 78.05), (104.8, 78.05), (107.0, 78.05)
V14, V18, V19, V20 = (94.1, 87.25), (100.4, 87.25), (101.5, 87.25), (102.6, 87.25)
V_TXD, V_RXD, V_PPS_J, V_SDA_J = (104.75, 86.85), (104.25, 86.2), (103.75, 85.55), (103.75, 84.75)
V_PPS_E = (109.2, 77.65)
V_EN = (99.85, 73.05)
V_RF = (95.75, 71.15)
V33A, V33B = (95.75, 87.25), (96.85, 87.25)
FEED_BEND = (100.0, 62.9)
V_FEED = (106.7, 69.6)               # feed line B.Cu -> F.Cu, at the patch edge (tented)

# Tracks: (net, layer, width, [points]); a point is (x, y) or 'REF.PAD' (pad centre)
TRACKS = [
    # ---- RF chain ----
    ('ANT_FEED', B, W_RF, [AE_PIN, FEED_BEND, V_FEED]),
    ('ANT_FEED', F, W_RF, [V_FEED, 'L1.1', 'R8.1']),
    ('ANT_MATCH', F, W_RF, ['R8.2', 'FL1.8']),
    ('ANT_MATCH', F, W_RF, ['R8.2', 'L2.1']),
    ('FLT_OUT', F, W_RF, ['FL1.4', 'C2.1']),
    ('LNA_IN', F, W_RF, ['C2.2', 'L3.1']),
    ('LNA_IN', F, W_RF, [(101.54, 72.23), (101.54, 73.9), 'R3.1']),
    ('LNA_AI', F, W_RF, ['L3.2', 'U2.5']),
    ('LNA_OUT', F, W_RF, ['U2.3', (98.85, 73.1), (98.35, 73.6), 'R1.1']),
    ('LNA_OUT', F, W_RF, ['R3.2', (99.35, 73.9), (98.85, 73.4), (98.85, 73.1)]),
    ('RF_IN', F, W_RF, ['R2.2', 'R1.2']),
    ('RF_IN', F, W_RF, [(96.25, 73.6), (96.25, 74.6), (94.6, 75.5), (94.1, 76.0), 'U1.11']),
    ('RF_IN', F, W_RF, [(96.25, 74.6), 'D3.1']),
    ('UFL_RF', F, W_RF, ['J3.1', 'R2.1']),
    ('UFL_RF', F, W_SIG, ['L4.2', 'R2.1']),
    ('UFL_BIAS', F, W_SIG, ['R5.2', 'L4.1']),
    # ---- LNA supply / control ----
    ('LNA_VCC', F, 0.2, ['U2.2', (98.3, 72.23), (98.3, 70.5), 'C3.1']),
    ('LNA_VCC', F, 0.2, [(98.3, 70.5), 'R4.2']),
    ('VCC_RF', F, 0.2, ['R4.1', 'R5.1']),
    ('VCC_RF', F, 0.2, ['R5.1', V_RF]),
    ('VCC_RF', I2, 0.2, [V_RF, (95.75, 76.6), (96.3, 77.15), V9]),
    ('VCC_RF', F, 0.2, ['U1.9', V9]),
    ('LNA_EN', F, W_SIG, ['U2.4', V_EN]),
    ('LNA_EN', I2, W_SIG, [V_EN, (99.85, 74.6), (98.9, 75.55), (98.9, 80.0), (94.6, 80.0), (94.1, 80.5), V14]),
    ('LNA_EN', F, W_SIG, ['U1.14', V14]),
    ('GND', F, 0.2, ['U2.1', (98.85, 71.25)]),
    ('GND', F, 0.2, ['U2.6', (98.85, 71.25)]),
    # ---- module top-row pins: stubs inward to vias ----
    ('RESET_N', F, W_SIG, ['U1.8', V8]),
    ('RESET_N', B, W_SIG, [V8, 'TP1.1']),
    ('SAFEBOOT_N', F, W_SIG, ['U1.1', V1]),
    ('SAFEBOOT_N', B, W_SIG, [V1, 'TP2.1']),
    ('GND', F, 0.3, ['U1.7', V7]),
    ('GND', F, 0.3, ['U1.10', (95.2, 78.05)]),
    ('GND', F, 0.3, ['U1.12', (93.0, 78.05)]),
    ('GND', F, 0.3, ['U1.13', (93.0, 87.25)]),
    # ---- PPS: pin 3 -> In2 -> J2 pin 3 and LED ----
    ('DSHOT6', F, W_SIG, ['U1.3', V3]),
    ('DSHOT6', I2, W_SIG, [V3, (104.8, 85.0), V_PPS_J]),
    ('DSHOT6', I2, W_SIG, [(104.8, 78.9), (108.7, 78.9), (109.2, 78.4), V_PPS_E]),
    ('DSHOT6', B, W_SIG, [V_PPS_J, 'J2.3']),
    ('DSHOT6', F, W_SIG, [V_PPS_E, 'R7.1']),
    ('LED_PPS', F, W_SIG, ['R7.2', 'D2.2']),
    ('GND', F, 0.2, ['D2.1', 'C4.2']),
    # ---- UART ----
    ('DSHOT8UART6_RX', F, W_SIG, ['U1.20', V20]),
    ('DSHOT8UART6_RX', I2, W_SIG, [V20, V_TXD]),
    ('DSHOT8UART6_RX', B, W_SIG, [V_TXD, 'J2.1']),
    ('DSHOT7UART6_TX', F, W_SIG, ['U1.21', (103.7, 87.6), V_RXD]),
    ('DSHOT7UART6_TX', B, W_SIG, [V_RXD, 'J2.2']),
    # ---- I2C ----
    ('I2C1_SDA', F, W_SIG, ['U1.18', V18]),
    ('I2C1_SDA', I2, W_SIG, [V18, (100.4, 85.8), (101.45, 84.75), V_SDA_J]),
    ('I2C1_SDA', B, W_SIG, [V_SDA_J, 'J2.23']),
    ('I2C1_SCL', F, W_SIG, ['U1.19', V19]),
    ('I2C1_SCL', B, W_SIG, [V19, (101.5, 85.2), (103.25, 85.2), 'J2.24']),
    # ---- 3V3: J2 pins 15-20 (B.Cu zone) -> vias -> F.Cu under the module ----
    ('3V3_AUX_OUT', F, W_PWR, [V33A, V33B, (96.85, 83.9), (106.4, 83.9), (106.4, 87.3), (105.9, 87.5), (104.8, 87.5)]),
    ('3V3_AUX_OUT', F, W_PWR, ['U1.23', (105.9, 87.5)]),
    ('3V3_AUX_OUT', F, W_PWR, ['U1.22', (104.8, 87.5)]),
    ('3V3_AUX_OUT', F, W_PWR, [(106.4, 83.9), (109.2, 83.9)]),
    ('3V3_AUX_OUT', F, 0.3, [(109.2, 83.9), 'C4.1']),
    ('3V3_AUX_OUT', F, 0.3, [(109.2, 83.9), 'C5.1']),
    ('3V3_AUX_OUT', F, W_PWR, [(96.85, 83.9), (90.8, 83.9), 'R6.1']),
    ('LED_PWR', F, W_SIG, ['R6.2', 'D1.2']),
]

VIAS = [
    ('VCC_RF', *V_RF), ('VCC_RF', *V9), ('RESET_N', *V8), ('SAFEBOOT_N', *V1), ('GND', *V7),
    ('GND', 95.2, 78.05), ('GND', 93.0, 78.05), ('GND', 93.0, 87.25),
    ('DSHOT6', *V3), ('DSHOT6', *V_PPS_J), ('DSHOT6', *V_PPS_E),
    ('LNA_EN', *V_EN), ('LNA_EN', *V14),
    ('DSHOT8UART6_RX', *V20), ('DSHOT8UART6_RX', *V_TXD), ('DSHOT7UART6_TX', *V_RXD),
    ('I2C1_SDA', *V18), ('I2C1_SDA', *V_SDA_J), ('I2C1_SCL', *V19),
    ('3V3_AUX_OUT', *V33A), ('3V3_AUX_OUT', *V33B),
    ('ANT_FEED', *V_FEED),
    # GND: return path for the feed layer change (In2 ref under B.Cu -> In1 ref under F.Cu)
    ('GND', 107.45, 69.6), ('GND', 105.95, 69.95),
    # GND: part returns
    ('GND', 98.85, 71.25),                     # U2 GND / CTRL1
    ('GND', 108.4, 70.5), ('GND', 108.4, 73.35),   # L1, L2 returns
    ('GND', 100.6, 70.5),                      # C3
    ('GND', 97.65, 74.6),                      # D3
    ('GND', 90.8, 79.35),                      # D1
    ('GND', 109.2, 86.2),                      # C5
    # GND: RF fence and stitching
    ('GND', 104.8, 70.9), ('GND', 103.6, 70.9), ('GND', 104.8, 73.6), ('GND', 103.6, 73.6),
    ('GND', 102.3, 73.6), ('GND', 101.5, 70.6), ('GND', 102.8, 70.6), ('GND', 105.9, 73.6),
    ('GND', 97.0, 72.5), ('GND', 96.5, 75.35), ('GND', 93.2, 74.9), ('GND', 93.2, 71.4),
    ('GND', 92.6, 70.2), ('GND', 90.6, 70.2), ('GND', 109.5, 70.2), ('GND', 109.5, 74.8),
    ('GND', 108.3, 75.2), ('GND', 101.6, 75.2), ('GND', 103.8, 75.2),
    ('GND', 90.6, 76.5),
    ('GND', 99.0, 82.0), ('GND', 102.0, 82.0), ('GND', 95.5, 82.0), ('GND', 105.5, 81.0),
    ('GND', 90.8, 85.4), ('GND', 90.8, 88.6), ('GND', 109.3, 88.6),
]


def fp_path(libid):
    lib, name = libid.split(':', 1)
    if lib == 'PeanutGPS_RTK':
        return os.path.join(PROJ, 'PeanutGPS_RTK.pretty'), name
    return os.path.join(SHARE, lib + '.pretty'), name


def place(fp, x, y, rot, side):
    fp.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
    if side == 'B' and not fp.IsFlipped():
        fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    fp.SetOrientationDegrees(rot)


def setup_rules(board):
    ds = board.GetDesignSettings()
    ds.m_MinClearance = MM(0.15)
    ds.m_TrackMinWidth = MM(0.1)
    ds.m_ViasMinSize = MM(0.45)
    ds.m_MinThroughDrill = MM(0.2)
    ds.m_ViasMinAnnularWidth = MM(0.1)
    ds.m_CopperEdgeClearance = MM(0.2)
    ds.m_HoleToHoleMin = MM(0.25)
    ns = ds.m_NetSettings
    dflt = ns.GetDefaultNetclass()
    dflt.SetClearance(MM(0.15))
    dflt.SetTrackWidth(MM(W_SIG))
    dflt.SetViaDiameter(MM(VIA[0]))
    dflt.SetViaDrill(MM(VIA[1]))
    for name, clr, w, patterns in [('Power', 0.15, W_PWR, POWER_NETS), ('RF', RF_GAP, W_RF, RF_NETS)]:
        nc = pcbnew.NETCLASS(name)
        nc.SetClearance(MM(clr))
        nc.SetTrackWidth(MM(w))
        nc.SetViaDiameter(MM(VIA[0]))
        nc.SetViaDrill(MM(VIA[1]))
        ns.SetNetclass(name, nc)
        for pat in patterns:
            ns.SetNetclassPatternAssignment(pat, name)
    for attr in ('m_TentViasFront', 'm_TentViasBack'):
        if hasattr(ds, attr):
            setattr(ds, attr, True)


def seg(board, keep, layer, pts, width=0.1):
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pcbnew.VECTOR2I(MM(x1), MM(y1)))
        s.SetEnd(pcbnew.VECTOR2I(MM(x2), MM(y2)))
        s.SetLayer(layer)
        s.SetWidth(MM(width))
        board.Add(s)
        keep.append(s)


def text(board, keep, txt, x, y, layer, size=0.8, mirror=False, rot=0):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(txt)
    t.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size)))
    t.SetTextThickness(MM(size * 0.15))
    t.SetTextAngleDegrees(rot)
    if mirror:
        t.SetMirrored(True)
    board.Add(t)
    keep.append(t)


def zone(board, keep, net, layer, pts, priority=0, name=None, clearance=0.2):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(net)
    z.SetZoneName(name or ('%s_%s' % (net.GetNetname(), board.GetLayerName(layer))))
    z.SetLocalClearance(MM(clearance))
    z.SetMinThickness(MM(0.2))
    z.SetAssignedPriority(priority)
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in pts:
        ol.Append(MM(x), MM(y))
    board.Add(z)
    keep.append(z)
    return z


def keepout(board, keep, pts, name, layers):
    """No zone fill and no vias inside pts on the given copper layers (tracks and pads allowed)."""
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True)
    ls = pcbnew.LSET()
    for lid in layers:
        ls.AddLayer(lid)
    z.SetLayerSet(ls)
    z.SetDoNotAllowZoneFills(True)
    z.SetDoNotAllowVias(True)
    z.SetDoNotAllowTracks(False)          # the feed line leaves the pin on B.Cu
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    z.SetZoneName(name)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in pts:
        ol.Append(MM(x), MM(y))
    board.Add(z)
    keep.append(z)


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def circle(cx, cy, r, n=48):
    # polygon circumscribing the circle so the clearance is at least r everywhere
    rr = r / math.cos(math.pi / n)
    return [(cx + rr * math.cos(2 * math.pi * i / n), cy + rr * math.sin(2 * math.pi * i / n)) for i in range(n)]


def _seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def auto_gnd_vias(fps, tracks, fixed, candidates):
    """Keep the GND via candidates that clear every pad, non-GND track, fixed via, the antenna
    pin clearance and the board edge."""
    r = VIA[0] / 2
    pads = []
    for fp in fps.values():
        for pd in fp.Pads():
            bb = pd.GetBoundingBox()
            pads.append((pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()),
                         pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom())))
    segs = [(w, a, b) for net, _l, w, pts in tracks if net != 'GND' for a, b in zip(pts, pts[1:])]
    out = []
    for x, y in candidates:
        if not (X0 + 0.5 <= x <= X1 - 0.5 and Y0 + 0.5 <= y <= Y1 - 0.5):
            continue
        if math.hypot(x - AE_PIN[0], y - AE_PIN[1]) < AE_CLR_BOT + r + 0.05:
            continue
        m = r + 0.2
        if any(x0 - m < x < x1 + m and y0 - m < y < y1 + m for x0, y0, x1, y1 in pads):
            continue
        if any(_seg_dist(x, y, *a, *b) < w / 2 + RF_GAP + r for w, a, b in segs):
            continue
        if any(math.hypot(x - fx, y - fy) < VIA[0] + 0.25 for _n, fx, fy in fixed + [('', *p) for p in out]):
            continue
        out.append((x, y))
    return out


def feed_fence():
    """GND vias 0.7 mm either side of the B.Cu feed line (FEED_BEND -> V_FEED), every 1.3 mm."""
    (ax, ay), (bx, by) = FEED_BEND, V_FEED
    L = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / L, (by - ay) / L
    pts = []
    t = 0.0
    while t < L - 1.2:
        for s in (1, -1):
            pts.append((round(ax + ux * t - s * uy * 0.7, 3), round(ay + uy * t + s * ux * 0.7, 3)))
        t += 1.3
    for y in (61.9, 63.2):            # along the short vertical run from the pin
        pts += [(100.7, y), (99.3, y)]
    return pts


def draw_controller(board, keep):
    """Controller outline and its top-side J5 / antenna on Dwgs.User for reference."""
    if not os.path.exists(CTRL_PCB):
        return
    cb = pcbnew.LoadBoard(CTRL_PCB)
    hold = [cb]
    for dr in cb.GetDrawings():
        if dr.GetLayer() == pcbnew.Edge_Cuts and dr.GetClass() == 'PCB_SHAPE':
            s = dr.Duplicate()
            s.SetLayer(pcbnew.Dwgs_User)
            s.SetWidth(MM(0.1))
            board.Add(s)
            keep.append(s)
    hold.clear()
    seg(board, keep, pcbnew.Dwgs_User, [(105, 70), (109, 70), (109, 76), (105, 76), (105, 70)], 0.1)
    text(board, keep, 'ctrl J5 (CSI)', 107.0, 77.2, pcbnew.Dwgs_User, 0.6)
    text(board, keep, 'ctrl antenna', 113.7, 79.3, pcbnew.Dwgs_User, 0.6)


def check_mating(board_fps):
    """Each B2B pad must sit on the controller pad of the same number and net
    (J1 <-> controller J1 position, J2 <-> controller J4 position)."""
    if not os.path.exists(CTRL_PCB):
        return ['controller board not found, mating not checked']
    cb = pcbnew.LoadBoard(CTRL_PCB)
    hold = [cb]
    ctrl = {fp.GetReference(): fp for fp in cb.GetFootprints()}
    hold.append(ctrl)
    out = []
    for mine, theirs in (('J1', 'J1'), ('J2', 'J4')):
        cpads = {p.GetNumber(): p for p in ctrl[theirs].Pads() if p.GetNumber()}
        n_ok = 0
        for p in board_fps[mine].Pads():
            num = p.GetNumber()
            if not num:
                continue
            cp = cpads.get(num)
            if cp is None:
                out.append('%s pad %s: no controller pad' % (mine, num))
                continue
            d = (p.GetPosition() - cp.GetPosition())
            if abs(d.x) > MM(0.01) or abs(d.y) > MM(0.01):
                out.append('%s pad %s off by (%.3f, %.3f)' % (mine, num, pcbnew.ToMM(d.x), pcbnew.ToMM(d.y)))
            cnet = cp.GetNetname().replace('Earth', 'GND')
            mnet = p.GetNetname()
            if not num.isdigit() or int(num) > 40:
                pass                # hold-down pads
            elif mnet and not mnet.startswith('unconnected') and mnet != cnet:
                out.append('%s pad %s net %s but controller %s has %s' % (mine, num, mnet, theirs, cnet))
            n_ok += 1
        out.append('%s: %d pads compared with controller %s' % (mine, n_ok, theirs))
    hold.clear()
    return out


def resolve(pt, fps):
    if isinstance(pt, str):
        ref, num = pt.split('.')
        for pad in fps[ref].Pads():
            if pad.GetNumber() == num:
                p = pad.GetPosition()
                return pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)
        raise KeyError(pt)
    return pt


def main():
    d = design.build()
    board = pcbnew.NewBoard(PCB)
    board.SetCopperLayerCount(4)
    ds = board.GetDesignSettings()
    ds.SetBoardThickness(MM(THICKNESS))
    setup_rules(board)
    net_sheets = d.net_sheets()
    nets = {}
    for n in sorted(d.netmap()):
        glob = len(net_sheets[n]) > 1 or n in d.global_nets
        ni = pcbnew.NETINFO_ITEM(board, n if glob else '/%s/%s' % (next(iter(net_sheets[n])), n))
        board.Add(ni)
        nets[n] = ni
    keep, fps, problems = [], {}, []
    for p in d.parts():
        if not p.on_board or not p.footprint:
            continue
        libdir, name = fp_path(p.footprint)
        fp = pcbnew.FootprintLoad(libdir, name)
        if fp is None:
            problems.append('cannot load ' + p.footprint)
            continue
        fp.SetFPID(pcbnew.LIB_ID(p.footprint.split(':')[0], name))
        fp.SetReference(p.ref)
        fp.SetValue(p.value)
        fp.SetPath(pcbnew.KIID_PATH('/%s/%s' % (p.sheet.uuid, uid('sym', p.ref, 1))))
        fp.SetSheetname(p.sheet.name)
        fp.SetSheetfile(p.sheet.file)
        symprops = {str(x[1]): str(x[2]) for x in p.sym if isinstance(x, list) and x[0] == 'property'}
        fields = {'Datasheet': symprops.get('Datasheet', ''), 'Description': symprops.get('Description', '')}
        fields.update(p.fields)
        for k, v in fields.items():
            fp.SetField(k, v)
            fld = fp.GetField(k)
            if fld:
                fld.SetVisible(False)
        if p.ref in MODELS:
            m = pcbnew.FP_3DMODEL()
            m.m_Filename = MODELS[p.ref]
            fp.Models().clear()
            fp.Models().push_back(m)
        fp.SetDNP(bool(p.dnp))
        fp.SetExcludedFromBOM(not p.in_bom)
        fp.Value().SetVisible(False)
        ref = fp.Reference()
        if p.ref[0] in 'RCLD' or p.ref.startswith('TP') or p.ref in HIDE_REF:
            ref.SetVisible(False)      # passives: reference on F.Fab only (board is 20 x 40 mm)
        ref.SetTextSize(pcbnew.VECTOR2I(MM(0.8), MM(0.8)))
        ref.SetTextThickness(MM(0.12))
        pinname = {pp['number']: pp['name'] for pp in p.pins}
        pintype = {pp['number']: pp['etype'] for pp in p.pins}
        # stacked pins (same name and position) share the first pin's no-connect net, as in the schematic
        first = {}
        for pp in p.pins:
            first.setdefault((pp['name'], pp['x'], pp['y']), pp['number'])
        stack = {pp['number']: first[(pp['name'], pp['x'], pp['y'])] for pp in p.pins}
        for pad in fp.Pads():
            num = pad.GetNumber()
            if not num:
                continue
            if num not in p.conn:
                problems.append('%s pad %s has no symbol pin' % (p.ref, num))
                continue
            net = p.conn[num]
            if net is None:
                nm = pinname.get(num, '')
                show = nm and nm != num
                n0 = stack.get(num, num) if pintype.get(num) != 'no_connect' else num
                key = 'unconnected-(%s-%sPad%s)' % (p.ref, (nm.replace('/', '{slash}') + '-') if show else '', n0)
                if key not in nets:
                    ni = pcbnew.NETINFO_ITEM(board, key)
                    board.Add(ni)
                    nets[key] = ni
                pad.SetNet(nets[key])
            else:
                pad.SetNet(nets[net])
        if p.ref not in PLACE:
            problems.append('no placement for ' + p.ref)
            continue
        board.Add(fp)              # Flip() needs the footprint on a board
        keep.append(fp)
        place(fp, *PLACE[p.ref])
        if p.ref in REF_AT:
            ref.SetPosition(pcbnew.VECTOR2I(MM(REF_AT[p.ref][0]), MM(REF_AT[p.ref][1])))
            ref.SetTextAngleDegrees(REF_AT[p.ref][2])
        fps[p.ref] = fp
    if '--pads' in sys.argv:
        for r in sys.argv[2:] or sorted(fps):
            if r in fps:
                print(r, ' '.join('%s(%.3f,%.3f)' % (pd.GetNumber(), pcbnew.ToMM(pd.GetPosition().x),
                                                      pcbnew.ToMM(pd.GetPosition().y)) for pd in fps[r].Pads()))
        return
    seg(board, keep, pcbnew.Edge_Cuts, [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1), (X0, Y0)], 0.1)
    # copper
    rtracks = [(net, layer, w, [resolve(p, fps) for p in pts]) for net, layer, w, pts in TRACKS]
    # GND: fence along the B.Cu feed line, then a 2 mm stitching grid (mostly under the patch)
    grid = [(x + 0.0, y + 0.0) for y in range(51, 70, 2) for x in range(91, 110, 2)]
    grid += [(91.0, 75.0), (109.0, 76.3)]
    auto = auto_gnd_vias(fps, rtracks, VIAS, feed_fence() + grid)
    vias = VIAS + [('GND', x, y) for x, y in auto]
    for net, layer, w, pts in rtracks:
        lid = board.GetLayerID(layer)
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(pcbnew.VECTOR2I(MM(x1), MM(y1)))
            t.SetEnd(pcbnew.VECTOR2I(MM(x2), MM(y2)))
            t.SetWidth(MM(w))
            t.SetLayer(lid)
            t.SetNet(nets[net])
            board.Add(t)
            keep.append(t)
    for net, x, y in vias:
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        v.SetWidth(MM(VIA[0]))
        v.SetDrill(MM(VIA[1]))
        v.SetNet(nets[net])
        board.Add(v)
        keep.append(v)
    # ground on every layer over the whole board (patch ground plane), 3V3 pad zone on J2 pins 15-20
    gnd = rect(X0, Y0, X1, Y1)
    for lid, nm in ((pcbnew.F_Cu, 'GND_top'), (pcbnew.In1_Cu, 'GND_In1'), (pcbnew.In2_Cu, 'GND_In2'),
                    (pcbnew.B_Cu, 'GND_bottom')):
        zone(board, keep, nets['GND'], lid, gnd, 0, nm)
    zone(board, keep, nets['3V3_AUX_OUT'], pcbnew.B_Cu, rect(94.95, 86.75, 98.05, 89.95), 2, '3V3_J2')
    keepout(board, keep, circle(*AE_PIN, AE_CLR_TOP), 'patch_feed_top',
            (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu))
    keepout(board, keep, circle(*AE_PIN, AE_CLR_BOT), 'patch_feed_bottom', (pcbnew.B_Cu,))
    # silkscreen (the top of Y 50-70 is under the patch)
    text(board, keep, 'PWR', 90.8, 77.6, pcbnew.F_SilkS, 0.8, rot=90)
    text(board, keep, 'PPS', 109.2, 76.3, pcbnew.F_SilkS, 0.8, rot=90)
    text(board, keep, 'PeanutGPS RTK v0.1P', 100.0, 72.4, pcbnew.B_SilkS, 0.8, mirror=True)
    text(board, keep, 'NEO-F9P + GVLB208.A', 100.0, 73.8, pcbnew.B_SilkS, 0.8, mirror=True)
    text(board, keep, 'J1: ctrl J2 (GND)', 100.0, 58.0, pcbnew.B_SilkS, 0.8, mirror=True)
    text(board, keep, 'J2: ctrl J3', 100.0, 82.0, pcbnew.B_SilkS, 0.8, mirror=True)
    text(board, keep, 'RST', 97.4, 78.6, pcbnew.B_SilkS, 0.8, mirror=True)
    text(board, keep, 'SAFEBOOT', 103.3, 80.2, pcbnew.B_SilkS, 0.8, mirror=True)
    draw_controller(board, keep)
    msgs = check_mating(fps)
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())
    pcbnew.SaveBoard(PCB, board)
    # KiCad re-nets a via that lands on a track of another net instead of flagging it: compare.
    b2 = pcbnew.LoadBoard(PCB)
    b2.BuildConnectivity()
    want = {(round(x, 3), round(y, 3)): n for n, x, y in vias}
    for t in b2.GetTracks():
        if t.GetClass() == 'PCB_VIA':
            k = (round(pcbnew.ToMM(t.GetPosition().x), 3), round(pcbnew.ToMM(t.GetPosition().y), 3))
            if k in want and t.GetNetname().split('/')[-1] != want[k]:
                problems.append('via at %s is %s, wanted %s' % (k, t.GetNetname(), want[k]))
    print('footprints', len(fps), 'nets', len(nets), 'tracks', len(TRACKS), 'vias', len(vias),
          '(%d auto GND)' % len(auto))
    print('\n'.join(msgs))
    print('\n'.join(problems) or 'no problems')


if __name__ == '__main__':
    main()

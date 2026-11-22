"""Load symbols from KiCad .kicad_sym libraries (bundled + project) and
give pin geometry for schematic generation."""
import copy
import math
import os

from sexp import parse, find, findall, QStr

KICAD_SHARE = r"C:/Program Files/KiCad/10.0/share/kicad"
PROJECT_DIR = os.path.normpath(os.path.join(os.path.dirname(__file__), '..'))
PROJECT_SYMLIB = 'PeanutGPS_RTK'

_libs = {}


def lib_path(lib):
    if lib == PROJECT_SYMLIB:
        return os.path.join(PROJECT_DIR, PROJECT_SYMLIB + '.kicad_sym')
    return os.path.join(KICAD_SHARE, 'symbols', lib + '.kicad_sym')


def load_lib(lib):
    if lib not in _libs:
        with open(lib_path(lib), encoding='utf-8') as f:
            root = parse(f.read())
        _libs[lib] = {s[1]: s for s in findall(root, 'symbol')}
    return _libs[lib]


def _rename_units(sym, old, new):
    for sub in findall(sym, 'symbol'):
        if sub[1].startswith(old + '_'):
            sub[1] = QStr(new + sub[1][len(old):])


def flat_symbol(lib_id):
    """Return a flattened copy of the symbol (extends resolved), named lib_id."""
    lib, name = lib_id.split(':', 1)
    syms = load_lib(lib)
    if name not in syms:
        raise KeyError('symbol %s not found' % lib_id)
    sym = copy.deepcopy(syms[name])
    ext = find(sym, 'extends')
    if ext is not None:
        parent = flat_symbol(lib + ':' + ext[1])
        pname = parent[1].split(':', 1)[1]
        child_props = findall(sym, 'property')
        child_names = {p[1] for p in child_props}
        new = [parent[0], QStr(name)]
        for item in parent[2:]:
            if isinstance(item, list) and item[0] == 'property' and item[1] in child_names:
                continue
            new.append(item)
        # insert child properties after the attribute block
        idx = next((i for i, x in enumerate(new) if isinstance(x, list) and x[0] in ('property', 'symbol')), len(new))
        for p in reversed(child_props):
            new.insert(idx, p)
        _rename_units(new, pname, name)
        sym = new
    sym[1] = QStr(lib_id)
    return sym


def pins(sym):
    """List of pin dicts from a flattened symbol."""
    out = []
    for sub in findall(sym, 'symbol'):
        unit, style = [int(v) for v in sub[1].rsplit('_', 2)[1:]]
        if style not in (0, 1):
            continue
        for p in findall(sub, 'pin'):
            at = find(p, 'at')
            ln = find(p, 'length')
            nm = find(p, 'name')
            nb = find(p, 'number')
            hidden = find(p, 'hide') is not None and find(p, 'hide')[1] in ('yes',)
            out.append(dict(etype=p[1], style=p[2], x=float(at[1]), y=float(at[2]),
                            angle=float(at[3]) if len(at) > 3 else 0.0,
                            length=float(ln[1]) if ln else 2.54,
                            name=str(nm[1]), number=str(nb[1]), unit=unit, hidden=hidden))
    return out


def unit_count(sym):
    units = set()
    for p in pins(sym):
        units.add(p['unit'])
    units.discard(0)
    return max(units) if units else 1


def body_bbox(sym, unit=1):
    """Rough bbox (sym coords, y up) over graphics and pins of a unit."""
    xs, ys = [], []
    base = sym[1].split(':', 1)[-1]
    for sub in findall(sym, 'symbol'):
        u = int(sub[1].split('_')[-2])
        if u not in (0, unit):
            continue
        for g in sub[2:]:
            if not isinstance(g, list):
                continue
            if g[0] == 'rectangle':
                s, e = find(g, 'start'), find(g, 'end')
                xs += [float(s[1]), float(e[1])]
                ys += [float(s[2]), float(e[2])]
            elif g[0] in ('polyline', 'bezier'):
                pts = find(g, 'pts')
                for xy in findall(pts, 'xy'):
                    xs.append(float(xy[1])); ys.append(float(xy[2]))
            elif g[0] == 'circle':
                c, r = find(g, 'center'), find(g, 'radius')
                xs += [float(c[1]) - float(r[1]), float(c[1]) + float(r[1])]
                ys += [float(c[2]) - float(r[1]), float(c[2]) + float(r[1])]
            elif g[0] == 'pin':
                at = find(g, 'at')
                xs.append(float(at[1])); ys.append(float(at[2]))
    if not xs:
        return (-2.54, -2.54, 2.54, 2.54)
    return (min(xs), min(ys), max(xs), max(ys))


def xform(px, py, rot, mirror_x=False):
    """symbol coords (y up) -> schematic offset (y down) for rotation rot (deg CCW)."""
    x, y = px, -py
    if mirror_x:
        y = -y
    r = int(rot) % 360
    for _ in range(r // 90):
        x, y = y, -x
    return x, y


def pin_outward(angle, rot):
    """Unit vector (schematic coords) pointing away from the body at a pin."""
    a = math.radians(angle)
    dx, dy = -math.cos(a), math.sin(a)  # outward in schematic (y down)
    r = int(rot) % 360
    for _ in range(r // 90):
        dx, dy = dy, -dx
    return round(dx), round(dy)

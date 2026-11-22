"""Generate a hierarchical KiCad 10 schematic from a Python design description.

Every connected pin gets a short wire stub and a net label (global label when
the net is used on several sheets, local label otherwise). Unused pins get a
no-connect flag. Footprint links and UUIDs are deterministic so the PCB
generator can link footprints to these symbols.
"""
import os
import uuid

import kicadlib as kl
from sexp import Q, dumps

NS = uuid.UUID('6d1f2a7e-4b1c-4f8e-9a51-2c0d5e7f8a90')
GRID = 1.27


def uid(*parts):
    return str(uuid.uuid5(NS, '/'.join(str(p) for p in parts)))


def snap(v):
    return round(round(v / GRID) * GRID, 4)


NC = None


class Part:
    def __init__(self, sheet, ref, lib_id, value, footprint, conn, dnp=False,
                 fields=None, rot=0, in_bom=True, on_board=True):
        self.sheet, self.ref, self.lib_id, self.value = sheet, ref, lib_id, value
        self.footprint, self.dnp, self.rot = footprint, dnp, rot
        self.fields = fields or {}
        self.sym = kl.flat_symbol(lib_id)
        lib_bom = next((x[1] for x in self.sym if isinstance(x, list) and x[0] == 'in_bom'), 'yes')
        self.in_bom, self.on_board = in_bom and lib_bom != 'no', on_board
        self.pins = [p for p in kl.pins(self.sym)]
        self.units = kl.unit_count(self.sym)
        self.conn = {}  # pin number -> net (None = no connect)
        self._resolve(conn)
        self.pos = {}  # unit -> (x, y)
        self.uuid = {}

    def _resolve(self, conn):
        bynum = {p['number']: p for p in self.pins}
        byname = {}
        for p in self.pins:
            byname.setdefault(p['name'], []).append(p['number'])
        for k, net in conn.items():
            k = str(k)
            if k in bynum:
                nums = [k]
            elif k in byname:
                nums = byname[k]
            else:
                raise KeyError('%s (%s): no pin %r. pins: %s' % (
                    self.ref, self.lib_id, k,
                    sorted({(p['number'], p['name']) for p in self.pins})))
            for n in nums:
                self.conn[n] = net
        missing = sorted({p['number'] for p in self.pins} - set(self.conn), key=_natkey)
        if missing:
            names = {p['number']: p['name'] for p in self.pins}
            raise ValueError('%s (%s): unassigned pins %s' % (
                self.ref, self.lib_id, [(m, names[m]) for m in missing]))

    def nets(self):
        return {n for n in self.conn.values() if n}


def _natkey(s):
    import re
    return [int(t) if t.isdigit() else t for t in re.split(r'(\d+)', s)]


class Sheet:
    def __init__(self, design, name, filename, title=''):
        self.design, self.name, self.file, self.title = design, name, filename, title
        self.parts = []
        self.texts = []
        self.uuid = uid('sheet', name)

    def add(self, ref, lib_id, value, footprint, conn, **kw):
        p = Part(self, ref, lib_id, value, footprint, conn, **kw)
        self.parts.append(p)
        self.design.check_ref(ref)
        return p

    # --- convenience helpers for two-pin passives -------------------------
    def R(self, ref, value, a, b, size='0402', **kw):
        fp = {'0402': 'Resistor_SMD:R_0402_1005Metric', '0603': 'Resistor_SMD:R_0603_1608Metric'}[size]
        return self.add(ref, 'Device:R', value, fp, {'1': a, '2': b}, **kw)

    def C(self, ref, value, a, b, size='0402', **kw):
        fp = {'0201': 'Capacitor_SMD:C_0201_0603Metric', '0402': 'Capacitor_SMD:C_0402_1005Metric',
              '0603': 'Capacitor_SMD:C_0603_1608Metric', '0805': 'Capacitor_SMD:C_0805_2012Metric'}[size]
        return self.add(ref, 'Device:C', value, fp, {'1': a, '2': b}, **kw)

    def L(self, ref, value, a, b, fp, **kw):
        return self.add(ref, 'Device:L', value, fp, {'1': a, '2': b}, **kw)

    def LED(self, ref, value, k, a, **kw):
        return self.add(ref, 'Device:LED', value, 'LED_SMD:LED_0402_1005Metric', {'1': k, '2': a}, **kw)

    def text(self, s):
        self.texts.append(s)


class Design:
    def __init__(self, project, title, rev='0.1', date=''):
        self.project, self.title, self.rev, self.date = project, title, rev, date
        self.sheets = []
        self.refs = set()
        self.root_uuid = uid('root', project)
        self.global_nets = set()
        self.root_texts = []

    def sheet(self, name, filename, title=''):
        s = Sheet(self, name, filename, title)
        self.sheets.append(s)
        return s

    def check_ref(self, ref):
        if ref in self.refs:
            raise ValueError('duplicate reference ' + ref)
        self.refs.add(ref)

    def parts(self):
        for s in self.sheets:
            for p in s.parts:
                yield p

    def netmap(self):
        nets = {}
        for p in self.parts():
            for num, net in p.conn.items():
                if net:
                    nets.setdefault(net, []).append((p.ref, num))
        return nets

    def net_sheets(self):
        out = {}
        for s in self.sheets:
            for p in s.parts:
                for n in p.nets():
                    out.setdefault(n, set()).add(s.name)
        return out


# ---------------------------------------------------------------------------
# writer
# ---------------------------------------------------------------------------

def _font(size=1.27, justify=None, hide=False):
    eff = ['effects', ['font', ['size', size, size]]]
    if justify:
        eff.append(['justify'] + justify.split())
    out = [eff]
    if hide:
        out.insert(0, ['hide', 'yes'])
    return out


def _prop(name, value, x, y, ang=0, hide=False, justify=None):
    node = ['property', Q(name), Q(value), ['at', x, y, ang]]
    if hide:
        node.append(['hide', 'yes'])
    node += [['show_name', 'no'], ['do_not_autoplace', 'no']]
    node += _font(justify=justify)
    return node


def _label_len(net):
    return len(net) * 1.0 + 4.0


def _part_extent(p, unit):
    """Bounding box (schematic offsets) incl. stubs and labels."""
    bx0, by0, bx1, by1 = kl.body_bbox(p.sym, unit)
    xs, ys = [], []
    for (x, y) in [(bx0, by0), (bx1, by1), (bx0, by1), (bx1, by0)]:
        sx, sy = kl.xform(x, y, p.rot)
        xs.append(sx); ys.append(sy)
    for pin in p.pins:
        if pin['unit'] not in (0, unit):
            continue
        sx, sy = kl.xform(pin['x'], pin['y'], p.rot)
        dx, dy = kl.pin_outward(pin['angle'], p.rot)
        net = p.conn.get(pin['number'])
        ext = 2.54 + (_label_len(net) if net else 1.5)
        xs += [sx, sx + dx * ext]
        ys += [sy, sy + dy * ext]
    return min(xs) - 2.5, min(ys) - 4.0, max(xs) + 2.5, max(ys) + 4.0


def layout_sheet(sheet, width=560.0, x0=20.0, y0=30.0):
    """Shelf-pack parts (each unit) on the page. Returns page height used."""
    x, y, row_h = x0, y0, 0.0
    for p in sheet.parts:
        for unit in range(1, p.units + 1):
            ex = _part_extent(p, unit)
            w, h = ex[2] - ex[0], ex[3] - ex[1]
            if x + w > width and x > x0:
                x, y, row_h = x0, y + row_h + 5.0, 0.0
            p.pos[unit] = (snap(x - ex[0]), snap(y - ex[1]))
            x += w + 5.0
            row_h = max(row_h, h)
    return y + row_h + 20.0


def _symbol_instance(p, unit, design):
    x, y = p.pos[unit]
    u = uid('sym', p.ref, unit)
    p.uuid[unit] = u
    node = ['symbol', ['lib_id', Q(p.lib_id)], ['at', x, y, p.rot], ['unit', unit],
            ['body_style', 1], ['exclude_from_sim', 'no'],
            ['in_bom', 'yes' if p.in_bom else 'no'], ['on_board', 'yes' if p.on_board else 'no'],
            ['in_pos_files', 'yes' if p.on_board else 'no'],
            ['dnp', 'yes' if p.dnp else 'no'], ['uuid', Q(u)]]
    bx0, by0, bx1, by1 = kl.body_bbox(p.sym, unit)
    top = min(kl.xform(bx0, by1, p.rot)[1], kl.xform(bx1, by0, p.rot)[1])
    bot = max(kl.xform(bx0, by1, p.rot)[1], kl.xform(bx1, by0, p.rot)[1])
    hide_ref = p.ref.startswith('#')
    node.append(_prop('Reference', p.ref, x, snap(y + top - 1.27), 0, hide=hide_ref))
    node.append(_prop('Value', p.value, x, snap(y + bot + 1.27), 0, hide=hide_ref and p.value == 'PWR_FLAG' and False))
    node.append(_prop('Footprint', p.footprint or '', x, y, 0, hide=True))
    sp = {str(pr[1]): str(pr[2]) for pr in p.sym if isinstance(pr, list) and pr[0] == 'property'}
    node.append(_prop('Datasheet', p.fields.get('Datasheet', sp.get('Datasheet', '')), x, y, 0, hide=True))
    node.append(_prop('Description', p.fields.get('Description', sp.get('Description', '')), x, y, 0, hide=True))
    for k, v in p.fields.items():
        if k in ('Datasheet', 'Description'):
            continue
        node.append(_prop(k, v, x, y, 0, hide=True))
    for pin in p.pins:
        if pin['unit'] in (0, unit):
            node.append(['pin', Q(pin['number']), ['uuid', Q(uid('pin', p.ref, unit, pin['number']))]])
    node.append(['instances', ['project', Q(design.project),
                               ['path', Q('/%s/%s' % (design.root_uuid, p.sheet.uuid)),
                                ['reference', Q(p.ref)], ['unit', unit]]]])
    return node


def _wire(x1, y1, x2, y2, key):
    return ['wire', ['pts', ['xy', x1, y1], ['xy', x2, y2]],
            ['stroke', ['width', 0], ['type', 'default']], ['uuid', Q(uid('wire', key))]]


def _label(net, x, y, ang, glob, key):
    just = 'left' if ang in (0, 90) else 'right'
    if glob:
        return ['global_label', Q(net), ['shape', 'bidirectional'], ['at', x, y, ang],
                ['fields_autoplaced', 'yes'], *_font(justify=just), ['uuid', Q(uid('gl', key))],
                ['property', Q('Intersheetrefs'), Q('${INTERSHEET_REFS}'), ['at', x, y, 0],
                 ['hide', 'yes'], ['show_name', 'no'], ['do_not_autoplace', 'no'], *_font(justify=just)]]
    return ['label', Q(net), ['at', x, y, ang], *_font(justify=just + ' bottom'),
            ['uuid', Q(uid('lb', key))]]


_ANG = {(1, 0): 0, (-1, 0): 180, (0, -1): 90, (0, 1): 270}


def build_sheet(sheet, design):
    net_sheets = design.net_sheets()
    y0 = 20.0 + 3.0 * sum(t.count('\n') + 1 for t in sheet.texts)
    paper = None
    for name, pw, ph in (('A3', 420.0, 297.0), ('A2', 594.0, 420.0), ('A1', 841.0, 594.0)):
        height = layout_sheet(sheet, width=pw - 25, y0=y0)
        if height <= ph - 35:
            paper = (name, pw, ph)
            break
    if paper is None:
        paper = ('A0', 1189.0, 841.0)
        layout_sheet(sheet, width=paper[1] - 25, y0=y0)
    pw, ph = paper[1], paper[2]
    items = []
    libsyms = {}
    for p in sheet.parts:
        libsyms[p.lib_id] = p.sym
        for unit in range(1, p.units + 1):
            items.append(_symbol_instance(p, unit, design))
            x, y = p.pos[unit]
            seen = {}
            for pin in p.pins:
                if pin['unit'] not in (0, unit):
                    continue
                sx, sy = kl.xform(pin['x'], pin['y'], p.rot)
                px, py = snap(x + sx), snap(y + sy)
                net = p.conn[pin['number']]
                key = (px, py)
                if key in seen:
                    if seen[key] != net:
                        raise ValueError('%s: stacked pins at same point with nets %s / %s' % (p.ref, seen[key], net))
                    continue
                seen[key] = net
                k = (p.ref, unit, pin['number'])
                if net is None:
                    items.append(['no_connect', ['at', px, py], ['uuid', Q(uid('nc', *k))]])
                    continue
                dx, dy = kl.pin_outward(pin['angle'], p.rot)
                ex, ey = snap(px + dx * 2.54), snap(py + dy * 2.54)
                items.append(_wire(px, py, ex, ey, k))
                glob = len(net_sheets.get(net, ())) > 1 or net in design.global_nets
                items.append(_label(net, ex, ey, _ANG[(dx, dy)], glob, k))
    ty = 12.0
    for i, t in enumerate(sheet.texts):
        items.append(['text', Q(t), ['exclude_from_sim', 'no'], ['at', 20, ty, 0],
                      *_font(size=1.8, justify='left top'), ['uuid', Q(uid('txt', sheet.name, i))]])
        ty += 3.0 * (t.count('\n') + 1)
    root = ['kicad_sch', ['version', 20260306], ['generator', Q('eeschema')],
            ['generator_version', Q('10.0')], ['uuid', Q(sheet.uuid)],
            ['paper', Q(paper[0])],
            ['title_block', ['title', Q(sheet.title or sheet.name)], ['date', Q(design.date)],
             ['rev', Q(design.rev)], ['company', Q('Peanuts')]],
            ['lib_symbols'] + [libsyms[k] for k in sorted(libsyms)]]
    root += items
    root.append(['embedded_fonts', 'no'])
    return root


def build_root(design):
    items = []
    x, y = 30.0, 40.0
    for i, s in enumerate(design.sheets):
        w, h = 60.96, 20.32
        items.append(['sheet', ['at', x, y], ['size', w, h], ['exclude_from_sim', 'no'],
                      ['in_bom', 'yes'], ['on_board', 'yes'], ['dnp', 'no'],
                      ['fields_autoplaced', 'yes'], ['stroke', ['width', 0.1524], ['type', 'solid']],
                      ['fill', ['color', 0, 0, 0, 0]], ['uuid', Q(s.uuid)],
                      _prop('Sheetname', s.name, x, snap(y - 0.7), 0, justify='left bottom'),
                      _prop('Sheetfile', s.file, x, snap(y + h + 0.6), 0, justify='left top'),
                      ['instances', ['project', Q(design.project),
                                     ['path', Q('/' + design.root_uuid), ['page', Q(str(i + 2))]]]]])
        x += 75.0
        if x > 330:
            x, y = 30.0, y + 40.0
    ty = 12.0
    for i, t in enumerate(design.root_texts):
        items.append(['text', Q(t), ['exclude_from_sim', 'no'], ['at', 20, ty + 100, 0],
                      *_font(size=1.8, justify='left top'), ['uuid', Q(uid('roottxt', i))]])
        ty += 3.0 * (t.count('\n') + 1)
    root = ['kicad_sch', ['version', 20260306], ['generator', Q('eeschema')],
            ['generator_version', Q('10.0')], ['uuid', Q(design.root_uuid)],
            ['paper', Q('A3')],
            ['title_block', ['title', Q(design.title)], ['date', Q(design.date)],
             ['rev', Q(design.rev)], ['company', Q('Peanuts')]],
            ['lib_symbols']]
    root += items
    root.append(['sheet_instances', ['path', Q('/'), ['page', Q('1')]]])
    root.append(['embedded_fonts', 'no'])
    return root


def write_design(design, outdir):
    for s in design.sheets:
        with open(os.path.join(outdir, s.file), 'w', encoding='utf-8', newline='\n') as f:
            f.write(dumps(build_sheet(s, design)) + '\n')
    with open(os.path.join(outdir, design.project + '.kicad_sch'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(dumps(build_root(design)) + '\n')

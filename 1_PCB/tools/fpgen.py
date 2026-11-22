"""Write the project footprints that KiCad's library does not have (PeanutGPS_RTK.pretty).

  Taoglas_GVLB208.A       Taoglas GVLB208.A datasheet SPE-25-8-318-B sections 3, 4.2, 4.3
  Infineon_TSNP-6-10      BGA525N6 datasheet rev 1.2 figure 3/4 (top view, pin 1 lower right)
  MiniCircuits_GE0805C-2  LFCG-1700+ outline drawing (pads 1-3 bottom, 5-7 top, 8 in, 4 out)
"""
import os

from sexp import Q, dumps

OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'PeanutGPS_RTK.pretty'))


def _font(size=1.0, thick=0.15):
    return ['effects', ['font', ['size', size, size], ['thickness', thick]]]


def _prop(name, value, x, y, layer, hide=False, size=1.0):
    node = ['property', Q(name), Q(value), ['at', x, y, 0], ['layer', Q(layer)]]
    if hide:
        node.append(['hide', 'yes'])
    node.append(_font(size, size * 0.15))
    return node


def _line(x1, y1, x2, y2, layer, w):
    return ['fp_line', ['start', x1, y1], ['end', x2, y2], ['stroke', ['width', w], ['type', 'solid']],
            ['layer', Q(layer)]]


def _rect(x1, y1, x2, y2, layer, w):
    return ['fp_rect', ['start', x1, y1], ['end', x2, y2], ['stroke', ['width', w], ['type', 'solid']],
            ['fill', 'no'], ['layer', Q(layer)]]


def _pad(num, x, y, w, h, shape='rect', mask=None):
    p = ['pad', Q(num), 'smd', shape, ['at', x, y], ['size', w, h],
         ['layers', Q('F.Cu'), Q('F.Mask'), Q('F.Paste')]]
    if shape == 'roundrect':
        p.append(['roundrect_rratio', 0.25])
    if mask is not None:
        p.append(['solder_mask_margin', mask])
    return p


def footprint(name, descr, pads, body, court, ref_y, extra=()):
    bx, by = body
    cx, cy = court
    items = ['footprint', Q(name), ['version', 20260206], ['generator', Q('pcbnew')],
             ['generator_version', Q('10.0')], ['layer', Q('F.Cu')], ['descr', Q(descr)],
             ['tags', Q(name)],
             _prop('Reference', 'REF**', 0, ref_y, 'F.SilkS', size=0.8),
             _prop('Value', name, 0, -ref_y, 'F.Fab', size=0.6),
             _prop('Datasheet', '', 0, 0, 'F.Fab', hide=True),
             _prop('Description', descr, 0, 0, 'F.Fab', hide=True),
             ['attr', 'smd'],
             _rect(-bx / 2, -by / 2, bx / 2, by / 2, 'F.Fab', 0.1),
             _rect(-cx, -cy, cx, cy, 'F.CrtYd', 0.05)]
    items += list(extra)
    items += pads
    items.append(['embedded_fonts', 'no'])
    with open(os.path.join(OUT, name + '.kicad_mod'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(dumps(items) + '\n')


def gvlb208():
    """Taoglas GVLB208.A stacked patch, datasheet SPE-25-8-318-B sections 3 and 4.2/4.3.
    Origin = body centre, feed pin 1.2 mm off centre (top view: toward +Y, C2 chamfer at the top right).
    Pin: hole 1.0, top pad 1.2, bottom pad 2.2. Copper clearance: dia 3.0 on F.Cu and inner layers,
    dia 3.5 on B.Cu (drawn on Dwgs.User here; gen_pcb.py adds the keepouts)."""
    py = 1.2
    circ = lambda d, layer, w=0.05: ['fp_circle', ['center', 0, py], ['end', d / 2, py],
                                     ['stroke', ['width', w], ['type', 'solid']], ['fill', 'no'], ['layer', Q(layer)]]
    items = ['footprint', Q('Taoglas_GVLB208.A'), ['version', 20260206], ['generator', Q('pcbnew')],
             ['generator_version', Q('10.0')], ['layer', Q('F.Cu')],
             ['descr', Q('Taoglas GVLB208.A GNSS L1/L5 stacked patch 20x20x8.8 mm, single feed pin '
                         '(hole 1.0, top pad 1.2, bottom pad 2.2). Copper clearance dia 3.0 (F.Cu, inner), '
                         'dia 3.5 (B.Cu). Ground plane under the whole body.')],
             ['tags', Q('GNSS patch antenna L1 L5')],
             _prop('Reference', 'REF**', 0, -8.0, 'F.SilkS', size=0.8),
             _prop('Value', 'GVLB208.A', 0, 8.5, 'F.Fab', size=0.8),
             _prop('Datasheet', '', 0, 0, 'F.Fab', hide=True),
             _prop('Description', 'Taoglas GVLB208.A', 0, 0, 'F.Fab', hide=True),
             ['attr', 'through_hole'],
             # body 20 x 20 with the C2 chamfer at the top right; 18 x 18 ceramic top
             _line(-10, -10, 8, -10, 'F.Fab', 0.1), _line(8, -10, 10, -8, 'F.Fab', 0.1),
             _line(10, -8, 10, 10, 'F.Fab', 0.1), _line(10, 10, -10, 10, 'F.Fab', 0.1),
             _line(-10, 10, -10, -10, 'F.Fab', 0.1), _rect(-9, -9, 9, 9, 'F.Fab', 0.1),
             _rect(-10, -10, 10, 10, 'F.CrtYd', 0.05),
             circ(3.0, 'Dwgs.User'), circ(3.5, 'Dwgs.User'),
             ['fp_text', 'user', Q('feed clr 3.0 / 3.5 (B.Cu)'),
              ['at', 0, 3.6, 0], ['layer', Q('Dwgs.User')], _font(0.5, 0.08)],
             ['pad', Q('1'), 'thru_hole', 'circle', ['at', 0, py], ['size', 1.2, 1.2], ['drill', 1.0],
              ['layers', Q('*.Cu'), Q('*.Mask')]],
             ['pad', Q('1'), 'smd', 'circle', ['at', 0, py], ['size', 2.2, 2.2],
              ['layers', Q('B.Cu'), Q('B.Mask')]],
             ['embedded_fonts', 'no'],
             ['model', Q('${KIPRJMOD}/PeanutGPS_RTK.3dshapes/GVLB208.A.wrl'),
              ['offset', ['xyz', 0, 0, 0]], ['scale', ['xyz', 1, 1, 1]], ['rotate', ['xyz', 0, 0, 0]]]]
    with open(os.path.join(OUT, 'Taoglas_GVLB208.A.kicad_mod'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(dumps(items) + '\n')


def tsnp6():
    s = 0.25
    pads = [_pad('1', 0.2, 0.4, s, s, mask=0), _pad('2', 0.2, 0.0, s, s, mask=0), _pad('3', 0.2, -0.4, s, s, mask=0),
            _pad('4', -0.2, -0.4, s, s, mask=0), _pad('5', -0.2, 0.0, s, s, mask=0), _pad('6', -0.2, 0.4, s, s, mask=0)]
    silk = [_line(0.5, 0.7, 0.5, 0.75, 'F.SilkS', 0.1),
            ['fp_circle', ['center', 0.62, 0.78], ['end', 0.67, 0.78], ['stroke', ['width', 0.1], ['type', 'solid']],
             ['fill', 'yes'], ['layer', Q('F.SilkS')]]]
    footprint('Infineon_TSNP-6-10',
              'Infineon PG-TSNP-6-10 0.7x1.1x0.37 mm (BGA525N6), land 0.25 x 0.25 mm, pitch 0.4 mm. Pin 1 lower right (top view).',
              pads, (0.7, 1.1), (0.6, 0.8), -1.3, silk)


def ge0805():
    pads = [_pad('1', -0.65, 0.6, 0.35, 0.5), _pad('2', 0.0, 0.6, 0.35, 0.5), _pad('3', 0.65, 0.6, 0.35, 0.5),
            _pad('7', -0.65, -0.6, 0.35, 0.5), _pad('6', 0.0, -0.6, 0.35, 0.5), _pad('5', 0.65, -0.6, 0.35, 0.5),
            _pad('8', -0.975, 0.0, 0.5, 0.35), _pad('4', 0.975, 0.0, 0.5, 0.35)]
    silk = [['fp_text', 'user', Q('IN'), ['at', -1.0, -0.4, 0], ['layer', Q('F.Fab')], _font(0.3, 0.05)]]
    footprint('MiniCircuits_GE0805C-2',
              'Mini-Circuits case GE0805C-2 (LFCG-xxxx+ LTCC filters) 2.0x1.25 mm. 8 = RF in, 4 = RF out, 1-3 and 5-7 = ground.',
              pads, (2.0, 1.25), (1.4, 1.1), -1.6, silk)


if __name__ == '__main__':
    gvlb208()
    tsnp6()
    ge0805()
    print('footprints written to', OUT)

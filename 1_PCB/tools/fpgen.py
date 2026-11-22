"""Write the project footprints that KiCad's library does not have (PeanutGPS_RTK.pretty).

  Antenova_SR4G053        Antenova Raptor SR4G053 datasheet PS-3.01 section 9 (host footprint)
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


def sr4g053():
    # pads 2.0 x 1.0; row 6-5-4 at y -3.2, row 1-2-3 (ground side, 3 = feed) at y +3.2
    pads = [_pad('6', -6.7, -3.2, 2.0, 1.0), _pad('5', 0.0, -3.2, 2.0, 1.0), _pad('4', 6.7, -3.2, 2.0, 1.0),
            _pad('1', -6.7, 3.2, 2.0, 1.0), _pad('2', -1.7, 3.2, 2.0, 1.0), _pad('3', 6.7, 3.2, 2.0, 1.0)]
    silk = [_line(-8.1, -4.1, -8.1, 4.1, 'F.SilkS', 0.12), _line(8.1, -4.1, 8.1, -3.9, 'F.SilkS', 0.12),
            _line(-8.1, -4.1, -7.8, -4.1, 'F.SilkS', 0.12), _line(-8.1, 4.1, -7.8, 4.1, 'F.SilkS', 0.12),
            _line(8.1, 4.1, 7.8, 4.1, 'F.SilkS', 0.12), _line(8.1, -4.1, 7.8, -4.1, 'F.SilkS', 0.12),
            _line(8.1, 3.9, 8.1, 4.1, 'F.SilkS', 0.12),
            ['fp_text', 'user', Q('FEED'), ['at', 6.7, 1.9, 0], ['layer', Q('F.Fab')], _font(0.5, 0.08)],
            # Antenova minimum clearance 17.0 x 9.5 mm: antenna far edge to 1.8 mm past the pad row
            _rect(-8.5, -4.0, 8.5, 5.5, 'Dwgs.User', 0.05),
            ['fp_text', 'user', Q('antenna clearance (all layers)'), ['at', 0, 5.0, 0], ['layer', Q('Dwgs.User')],
             _font(0.5, 0.08)]]
    footprint('Antenova_SR4G053',
              'Antenova Raptor SR4G053 GNSS chip antenna 16x8 mm, host footprint per datasheet PS-3.01 section 9. '
              'Pin 3 = feed, others mechanical. Keep 17.0 x 9.5 mm clear on all layers (Dwgs.User).',
              pads, (16.0, 8.0), (8.25, 4.25), -5.0, silk)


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
    sr4g053()
    tsnp6()
    ge0805()
    print('footprints written to', OUT)

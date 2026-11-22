"""Build the project symbol library PeanutGPS_RTK.kicad_sym (B2B connectors, GNSS parts)."""
import os

from sexp import Q, dumps

LIB = os.path.join(os.path.dirname(__file__), '..', 'PeanutGPS_RTK.kicad_sym')
FPLIB = 'PeanutGPS_RTK'


def _eff(hide=False, justify=None):
    e = ['effects', ['font', ['size', 1.27, 1.27]]]
    if justify:
        e.append(['justify', justify])
    return ([['hide', 'yes']] if hide else []) + [e]


def _prop(k, v, x, y, hide=False, justify=None):
    return ['property', Q(k), Q(v), ['at', x, y, 0], *(_eff(hide, justify)[:-1]),
            ['show_name', 'no'], ['do_not_autoplace', 'no'], _eff(justify=justify)[-1]]


def _pin(num, name, etype, x, y, ang, hidden=False):
    p = ['pin', etype, 'line', ['at', x, y, ang], ['length', 2.54]]
    if hidden:
        p.append(['hide', 'yes'])
    p += [['name', Q(name), ['effects', ['font', ['size', 1.27, 1.27]]]],
          ['number', Q(num), ['effects', ['font', ['size', 1.27, 1.27]]]]]
    return p


def ic(name, ref, footprint, desc, left, right, top=(), bottom=(), datasheet='', width=None,
       keywords=''):
    """left/right/top/bottom: lists of (number, name, etype) or None for a gap.
    A tuple whose number is a list of numbers creates stacked pins (first visible)."""
    h = max(len(left), len(right), 1)
    maxname_l = max([len(p[1]) for p in left if p] + [0])
    maxname_r = max([len(p[1]) for p in right if p] + [0])
    w = width or max(10.16, round(((maxname_l + maxname_r) * 1.27 * 0.75 + 5.08) / 2.54 + 0.5) * 2.54)
    w = round(w / 2.54) * 2.54
    hw = w / 2
    top_y = round(((h - 1) * 2.54 / 2) / 1.27) * 1.27
    pins = []
    y0 = top_y + 1.27 + (2.54 if top else 0)
    y1 = top_y - (h - 1) * 2.54 - 1.27 - (2.54 if bottom else 0)

    def add(lst, side):
        for i, p in enumerate(lst):
            if p is None:
                continue
            nums, pname, et = p
            if not isinstance(nums, (list, tuple)):
                nums = [nums]
            if side in 'LR':
                y = top_y - i * 2.54
                x = -hw - 2.54 if side == 'L' else hw + 2.54
                ang = 0 if side == 'L' else 180
            else:
                n = len(lst)
                x = round(((i - (n - 1) / 2) * 2.54) / 1.27) * 1.27
                y = y0 + 2.54 if side == 'T' else y1 - 2.54
                ang = 270 if side == 'T' else 90
            for j, n in enumerate(nums):
                pins.append(_pin(str(n), pname, et if j == 0 else ('passive' if et != 'no_connect' else et),
                                 x, y, ang, hidden=j > 0))
    add(left, 'L'); add(right, 'R'); add(top, 'T'); add(bottom, 'B')
    return ['symbol', Q(name), ['pin_names', ['offset', 1.016]], ['exclude_from_sim', 'no'],
            ['in_bom', 'yes'], ['on_board', 'yes'], ['in_pos_files', 'yes'],
            ['duplicate_pin_numbers_are_jumpers', 'no'],
            _prop('Reference', ref, -hw, y0 + 1.27, justify='left'),
            _prop('Value', name, -hw, y1 - 1.27, justify='left'),
            _prop('Footprint', footprint, 0, y1 - 3.81, hide=True),
            _prop('Datasheet', datasheet, 0, y1 - 6.35, hide=True),
            _prop('Description', desc, 0, y1 - 8.89, hide=True),
            _prop('ki_keywords', keywords, 0, 0, hide=True),
            ['symbol', Q(name + '_0_1'),
             ['rectangle', ['start', -hw, y0], ['end', hw, y1],
              ['stroke', ['width', 0.254], ['type', 'default']], ['fill', ['type', 'background']]]],
            ['symbol', Q(name + '_1_1')] + pins,
            ['embedded_fonts', 'no']]


def write(symbols):
    root = ['kicad_symbol_lib', ['version', 20251024], ['generator', Q('kicad_symbol_editor')],
            ['generator_version', Q('10.0')]] + symbols
    with open(LIB, 'w', encoding='utf-8', newline='\n') as f:
        f.write(dumps(root) + '\n')


P, PI, PO, BI, IN, OUT, OC, NCP = ('passive', 'power_in', 'power_out', 'bidirectional',
                                   'input', 'output', 'open_collector', 'no_connect')


def b2b(name, mech, desc, fp, mech_type=P):
    left = [(str(i), str(i), P) for i in range(1, 21)]
    right = [(str(i), str(i), P) for i in range(21, 41)]
    bottom = [(mech, 'MP', mech_type)] if mech else []
    return ic(name, 'J', fp, desc, left, right, bottom=bottom, width=7.62,
              datasheet='https://www.molex.com/en-us/products/part-detail/' + name.replace('-', ''))


def build():
    return [
        # Mechanical hold-down pads: plug 41-44, receptacle P1-P4.
        b2b('55650-0488', ['41', '42', '43', '44'],
            'Molex SlimStack plug 0.5 mm, 40 pos, 2.0 mm stack height (mates PeanutController J2 from above)',
            FPLIB + ':CON_556500488_MOL', mech_type=NCP),     # hold-downs left floating near the antenna
        b2b('54363-0489', ['P1', 'P2', 'P3', 'P4'],
            'Molex SlimStack receptacle 0.5 mm, 40 pos, 2.0 mm stack height (mates PeanutController J3 from above)',
            FPLIB + ':CON_543630489'),
        ic('NEO-F9P-15B', 'U', 'RF_GPS:ublox_NEO',
           'u-blox NEO-F9P-15B L1/L5 high precision (RTK) GNSS module, 12.2 x 16.0 mm LCC',
           left=[('23', 'VCC', PI), ('22', 'V_BCKP', PI), ('7', 'V_USB', PI), None,
                 ('11', 'RF_IN', IN), ('9', 'VCC_RF', PO), ('14', 'LNA_EN', OUT), None,
                 ('8', 'RESET_N', IN), ('1', 'SAFEBOOT_N', IN), ('2', 'D_SEL', IN)],
           right=[('20', 'TXD', OUT), ('21', 'RXD', IN), ('16', 'TXD2', OUT), ('17', 'RXD2', IN),
                  ('18', 'SDA/~{CS}', BI), ('19', 'SCL/SCK', BI), ('5', 'USB_DM', BI), ('6', 'USB_DP', BI),
                  ('3', 'TIMEPULSE', OUT), ('4', 'EXTINT', IN), ('15', 'RTK_STAT', OUT)],
           bottom=[(['10', '12', '13', '24'], 'GND', PI)],
           datasheet='https://content.u-blox.com/sites/default/files/documents/NEO-F9P-15B_DataSheet_UBX-22021920.pdf',
           keywords='GNSS GPS RTK L1 L5 u-blox'),
        ic('SR4G053', 'AE', FPLIB + ':Antenova_SR4G053',
           'Antenova Raptor SR4G053 GNSS L1/L2/L5 passive FR4 chip antenna, 16 x 8 mm, pin 3 = feed',
           left=[('3', 'FEED', P)], right=[],
           bottom=[(['1', '2', '4', '5', '6'], 'NC', NCP)], width=10.16,
           datasheet='https://www.antenova.com/storage/media/documents/Raptor-SR4G053.pdf',
           keywords='antenna GNSS L1 L5'),
        ic('BGA525N6', 'U', FPLIB + ':Infineon_TSNP-6-10',
           'Infineon BGA525N6 broadband GNSS LNA 1164-1615 MHz (L1/L2/L5), PG-TSNP-6-10',
           left=[('5', 'AI', IN), ('6', 'CTRL1', IN), ('4', 'CTRL2', IN)],
           right=[('3', 'AO', OUT), ('2', 'VCC', PI), ('1', 'GND', PI)],
           datasheet='https://www.infineon.com/assets/row/public/documents/24/49/infineon-bga525n6-datasheet-en.pdf',
           keywords='LNA GNSS'),
        ic('LFCG-1700+', 'FL', FPLIB + ':MiniCircuits_GE0805C-2',
           'Mini-Circuits LFCG-1700+ LTCC low pass filter DC-1700 MHz, 0805 (GE0805C-2)',
           left=[('8', 'IN', P)], right=[('4', 'OUT', P)],
           bottom=[(['1', '2', '3', '5', '6', '7'], 'GND', P)], width=10.16,
           datasheet='https://www.minicircuits.com/pdfs/LFCG-1700+.pdf',
           keywords='filter lowpass LTCC'),
    ]


if __name__ == '__main__':
    write(build())
    print('wrote', LIB)

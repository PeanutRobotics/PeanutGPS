"""Run KiCad DRC (with schematic parity) and print a compact summary. Usage: python tools/drc.py"""
import json
import os
import subprocess
import sys
from collections import Counter

KCLI = r'C:/Program Files/KiCad/10.0/bin/kicad-cli.exe'
PROJ = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
PCB = os.path.join(PROJ, 'PeanutGPS_RTK.kicad_pcb')
OUT = os.path.join(PROJ, 'docs', 'drc.json')


def main():
    subprocess.run([KCLI, 'pcb', 'drc', '--format', 'json', '--severity-all', '--schematic-parity',
                    '--refill-zones', '-o', OUT, PCB], check=False, capture_output=True)
    with open(OUT, encoding='utf-8') as f:
        d = json.load(f)
    groups = [('violations', d.get('violations', [])), ('unconnected', d.get('unconnected_items', [])),
              ('parity', d.get('schematic_parity', []))]
    verbose = '-v' in sys.argv
    for name, items in groups:
        c = Counter((v['severity'], v['type']) for v in items)
        print('%s: %d' % (name, len(items)), dict(c))
        for v in items:
            if verbose or v['severity'] == 'error' or name != 'violations':
                desc = '; '.join('%s @(%.2f,%.2f)' % (i['description'], i['pos']['x'], i['pos']['y'])
                                 for i in v['items'])
                print('  [%s] %s: %s | %s' % (v['severity'], v['type'], v['description'], desc))


if __name__ == '__main__':
    main()

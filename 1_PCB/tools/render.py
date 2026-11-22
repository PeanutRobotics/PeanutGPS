"""Render cropped PNG views of the board for review (kicad-cli + pdftoppm). Usage: python tools/render.py [outdir]"""
import os
import subprocess
import sys

KCLI = r'C:/Program Files/KiCad/10.0/bin/kicad-cli.exe'
PROJ = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
PCB = os.path.join(PROJ, 'PeanutGPS_RTK.kicad_pcb')

VIEWS = [  # name, layers, mirrored (bottom seen from below)
    ('top', 'F.Cu,F.Silkscreen,F.Fab,Edge.Cuts,User.Drawings', False),
    ('bottom', 'B.Cu,B.Silkscreen,B.Fab,Edge.Cuts', True),
    ('in1_gnd', 'In1.Cu,Edge.Cuts', False),
    ('in2', 'In2.Cu,Edge.Cuts', False),
]


def render(outdir, x0=86.0, y0=46.5, x1=121.0, y1=93.5, dpi=500, page_w=297.0):
    os.makedirs(outdir, exist_ok=True)
    s = dpi / 25.4
    for name, layers, mirror in VIEWS:
        pdf = os.path.join(outdir, name + '.pdf')
        cmd = [KCLI, 'pcb', 'export', 'pdf', '--layers', layers, '--mode-single', '-o', pdf, PCB]
        if mirror:
            cmd.insert(-3, '--mirror')
        subprocess.run(cmd, check=True, capture_output=True)
        cx0 = page_w - x1 if mirror else x0
        subprocess.run(['pdftoppm', '-r', str(dpi), '-x', str(int(cx0 * s)), '-y', str(int(y0 * s)),
                        '-W', str(int((x1 - x0) * s)), '-H', str(int((y1 - y0) * s)), '-png', '-singlefile',
                        pdf, os.path.join(outdir, name)], check=True)
        os.remove(pdf)
        print(os.path.join(outdir, name + '.png'))


if __name__ == '__main__':
    render(sys.argv[1] if len(sys.argv) > 1 else os.path.join(PROJ, 'docs', 'render'))

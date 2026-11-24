"""Write the KiCad project files (symbols, footprints, schematic, library tables, project) from design.py.

Run:  python tools/gen_sch.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import symgen  # noqa: E402
import fpgen  # noqa: E402
import kicadlib  # noqa: E402
from schgen import write_design  # noqa: E402
import design  # noqa: E402

OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
PROJECT = 'PeanutGPS_RTK'


def lib_tables():
    with open(os.path.join(OUT, 'sym-lib-table'), 'w', newline='\n') as f:
        f.write('(sym_lib_table\n  (version 7)\n'
                '  (lib (name "%s")(type "KiCad")(uri "${KIPRJMOD}/%s.kicad_sym")'
                '(options "")(descr "PeanutGPS RTK project symbols"))\n)\n' % (PROJECT, PROJECT))
    with open(os.path.join(OUT, 'fp-lib-table'), 'w', newline='\n') as f:
        f.write('(fp_lib_table\n  (version 7)\n'
                '  (lib (name "%s")(type "KiCad")(uri "${KIPRJMOD}/%s.pretty")'
                '(options "")(descr "PeanutGPS RTK project footprints"))\n)\n' % (PROJECT, PROJECT))


def project_file(d):
    path = os.path.join(OUT, PROJECT + '.kicad_pro')
    pro = {}
    if os.path.exists(path):
        with open(path, encoding='utf-8') as f:
            pro = json.load(f)
    pro.setdefault('meta', {'filename': PROJECT + '.kicad_pro', 'version': 3})
    pro['sheets'] = [[d.root_uuid, 'Root']] + [[s.uuid, s.name] for s in d.sheets]
    pro.setdefault('text_variables', {})
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(pro, f, indent=2)


def main():
    symgen.write(symgen.build())
    fpgen.sr4g053()
    fpgen.neo_model()
    fpgen.tsnp6()
    fpgen.ge0805()
    kicadlib._libs.clear()
    d = design.build()
    write_design(d, OUT)
    lib_tables()
    project_file(d)
    print('schematic written:', len(d.sheets), 'sheets,', sum(1 for _ in d.parts()), 'parts')
    return d


if __name__ == '__main__':
    main()

"""Minimal KiCad S-expression reader/writer.

Lists are Python lists, bare atoms are str, quoted strings are QStr.
"""
import re


class QStr(str):
    """A string that is written back with quotes."""


_TOKEN = re.compile(r'\s*(\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+)', re.S)


def parse(text):
    stack = [[]]
    pos = 0
    n = len(text)
    while pos < n:
        m = _TOKEN.match(text, pos)
        if not m:
            if text[pos:].strip() == '':
                break
            raise ValueError('parse error at %d: %r' % (pos, text[pos:pos + 40]))
        tok = m.group(1)
        pos = m.end()
        if tok == '(':
            stack.append([])
        elif tok == ')':
            lst = stack.pop()
            stack[-1].append(lst)
        elif tok.startswith('"'):
            s = tok[1:-1].replace('\\"', '"').replace('\\\\', '\\').replace('\\n', '\n')
            stack[-1].append(QStr(s))
        else:
            stack[-1].append(tok)
    return stack[0][0] if len(stack[0]) == 1 else stack[0]


def _atom(a):
    if isinstance(a, QStr):
        return '"' + a.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'
    if isinstance(a, bool):
        return 'yes' if a else 'no'
    if isinstance(a, float):
        s = ('%.6f' % a).rstrip('0').rstrip('.')
        return '0' if s in ('-0', '') else s
    return str(a)


def dumps(node, indent=0):
    """Write in KiCad's style: one list per line when it contains lists."""
    if not isinstance(node, list):
        return _atom(node)
    has_sub = any(isinstance(x, list) for x in node)
    if not has_sub:
        return '(' + ' '.join(_atom(x) for x in node) + ')'
    tab = '\t' * indent
    parts = []
    head = []
    i = 0
    while i < len(node) and not isinstance(node[i], list):
        head.append(_atom(node[i]))
        i += 1
    out = '(' + ' '.join(head)
    for x in node[i:]:
        if isinstance(x, list):
            out += '\n' + tab + '\t' + dumps(x, indent + 1)
        else:
            out += '\n' + tab + '\t' + _atom(x)
    out += '\n' + tab + ')'
    return out


def find(node, head):
    for x in node:
        if isinstance(x, list) and x and x[0] == head:
            return x
    return None


def findall(node, head):
    return [x for x in node if isinstance(x, list) and x and x[0] == head]


def Q(s):
    return QStr(s)

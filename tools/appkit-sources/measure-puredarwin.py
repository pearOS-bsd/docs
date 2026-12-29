#!/usr/bin/env python3
"""How much of the AppKit used by TextEdit/Preview/Stickies/Finder each source provides.

usage: measure.py MACDIR SRCROOT REEF_APPKIT PEAROS OUTDIR
MACDIR: methods.tsv exports-*.txt apps.tsv (from the Mac, see collect.sh)
Grades of a method: real, trivial (empty / constant return), unimpl (says it is not implemented).
"""
import os
import re
import subprocess
import sys
from collections import defaultdict

MAC, SRC, REEF, PEAR, OUT = sys.argv[1:6]
APPS = ['Stickies', 'TextEdit', 'Preview', 'Finder']
RANK = {'unimpl': 0, 'trivial': 1, 'real': 2}


class Provider:
    def __init__(self, name):
        self.name = name
        self.classes = set()
        self.sup = {}
        self.methods = defaultdict(dict)   # class -> {(+/-, sel): grade}
        self.symbols = {}                  # C / data / swift name -> grade

    def add(self, cls, sign, sel, grade):
        old = self.methods[cls].get((sign, sel))
        if old is None or RANK[grade] > RANK[old]:
            self.methods[cls][(sign, sel)] = grade

    def find(self, cls, sign, sel, apple_sup):
        seen = set()
        c = cls
        while c and c not in seen:
            seen.add(c)
            g = self.methods.get(c, {}).get((sign, sel))
            if g:
                return g
            if c != cls and c == 'NSObject':
                break
            c = self.sup.get(c) or apple_sup.get(c)
        return None


# ---------------------------------------------------------------- source
COMMENT = re.compile(r'"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'|//[^\n]*|/\*.*?\*/', re.S)


def clean(text):
    text = COMMENT.sub(lambda m: m.group(0) if m.group(0)[0] in '"\'' else ' ', text)
    # drop "#if 0" blocks
    out, depth = [], 0
    for line in text.split('\n'):
        s = line.strip()
        if depth:
            if s.startswith('#if'):
                depth += 1
            elif s.startswith('#endif'):
                depth -= 1
            elif depth == 1 and (s.startswith('#else') or s.startswith('#elif')):
                depth = 0
            out.append('')
            continue
        if re.match(r'#\s*if\s+0\b', s):
            depth = 1
            out.append('')
            continue
        out.append(line)
    return '\n'.join(out)


def block_end(text, start):
    """index after the brace block that opens at text[start] == '{'"""
    depth, i, n = 0, start, len(text)
    while i < n:
        ch = text[i]
        if ch in '"\'':
            i += 1
            while i < n and text[i] != ch and text[i] != '\n':
                i += 2 if text[i] == '\\' else 1
        elif ch == '{':
            depth += 1
        elif ch == '}':
            depth -= 1
            if not depth:
                return i + 1
        i += 1
    return n


CONST = r'(?:nil|Nil|NULL|0|0\.0f?|NO|YES|FALSE|TRUE|self|@""|-1|NS\w*Zero\w*|CG\w*Zero\w*|NSMake(?:Rect|Size|Point|Range)\([0-9 ,.]*\)|\[NS(?:Array|Dictionary|Set) (?:array|dictionary|set)\]|@\[\]|@\{\})'
UNIMPL = re.compile(r'\b(NSUnimplemented\w*|NSInvalidAbstractInvocation|O2Unimplemented\w*)\b|not (?:yet )?implemented|\bunimplemented\b|\bSTUB\b', re.I)


def grade(body):
    inner = body.strip()[1:-1]
    stmts = [s.strip() for s in inner.split(';') if s.strip()]
    if UNIMPL.search(inner) and len(stmts) <= 3 and '{' not in inner:
        return 'unimpl'
    rest = [s for s in stmts if not re.match(r'(NSLog|printf|fprintf|puts|os_log\w*)\s*\(', s)
            and not re.match(r'\(void\)\s*\w+$', s)
            and not re.match(r'return(\s*\(?\s*' + CONST + r'\s*\)?)?$', s)]
    return 'trivial' if not rest else 'real'


def selector(sig):
    """selector from the signature that follows the leading +/-"""
    s = sig
    # remove (types), nested parentheses included
    out, depth = [], 0
    for ch in s:
        if ch == '(':
            depth += 1
            out.append(' ')
        elif ch == ')':
            depth -= 1
        elif not depth:
            out.append(ch)
    s = ''.join(out)
    s = re.split(r'\b(?:__attribute__|NS_\w+|API_\w+)\b', s)[0]
    parts = re.findall(r'(\w*)\s*:', s)
    if parts:
        return ''.join(p + ':' for p in parts)
    m = re.match(r'\s*(\w+)', s)
    return m.group(1) if m else None


PROP = re.compile(r'@property\s*(\(([^)]*)\))?\s*([^;]+);')


def props(text):
    res = []
    for m in PROP.finditer(text):
        attrs = m.group(2) or ''
        decl = re.sub(r'\b(?:NS|API|UI)_\w+(\([^()]*(\([^()]*\))*[^()]*\))?', '', m.group(3))
        b = re.search(r'\(\s*\^\s*(?:_Nullable|_Nonnull|__nullable|__nonnull)?\s*(\w+)\s*\)', decl)
        names = re.findall(r'(\w+)\s*(?=,|$)', decl.strip())
        name = b.group(1) if b else (names[-1] if names else None)
        if not name:
            continue
        g = re.search(r'getter\s*=\s*(\w+)', attrs)
        s = re.search(r'setter\s*=\s*([\w:]+)', attrs)
        res.append((name, g.group(1) if g else name,
                    None if 'readonly' in attrs else (s.group(1) if s else 'set' + name[0].upper() + name[1:] + ':'),
                    'class' in [a.strip() for a in attrs.split(',')]))
    return res


def is_gpl(f):
    h = ' '.join(open(f, errors='replace').read(2500).replace('*', ' ').replace('//', ' ').split())
    return 'GNU General Public' in h or 'Lesser General Public' in h


def read_source(prov, dirs, extra=(), skip_gpl=False, only=None):
    files = list(extra)
    for d in dirs:
        for dp, dn, fn in os.walk(d):
            if re.search(r'/(test|tests|Tests|Documentation|evidence|reference|build)(/|$)', dp[len(d):] + '/'):
                continue
            files += [os.path.join(dp, f) for f in fn if f.endswith(('.m', '.h', '.c', '.mm'))]
    if only:
        files = [f for f in files if only(f)]
    if skip_gpl:
        files = [f for f in files if not is_gpl(f)]
    declared = defaultdict(list)    # class -> properties of the primary interface and extensions
    dynamic = defaultdict(set)
    texts = {f: clean(open(f, errors='replace').read()) for f in files}
    for f, t in texts.items():
        for m in re.finditer(r'^\s*@interface\s+(\w+)\s*(?:<[^>{]*>)?\s*(:\s*(\w+)|\(\s*\))?(.*?)^\s*@end', t, re.M | re.S):
            cls = m.group(1)
            if m.group(3):
                prov.sup.setdefault(cls, m.group(3))
            if m.group(2) is None and m.group(4).lstrip().startswith('('):
                continue                                   # named category: not synthesized
            declared[cls] += props(m.group(4))
    for f, t in texts.items():
        if f.endswith('.h'):
            continue
        for m in re.finditer(r'^\s*@implementation\s+(\w+)[ \t]*(\(\s*\w*\s*\))?(.*?)^\s*@end', t, re.M | re.S):
            cls, cat, body = m.group(1), m.group(2), m.group(3)
            if not cat:
                prov.classes.add(cls)
            for d in re.findall(r'@dynamic\s+([^;]+);', body):
                dynamic[cls].update(x.strip() for x in d.split(','))
            pos = 0
            head = re.compile(r'^[ \t]*([-+])(?=\s*[\(\w])', re.M)
            while True:
                h = head.search(body, pos)
                if not h:
                    break
                br = body.find('{', h.end())
                if br < 0:
                    break
                sel = selector(body[h.end():br].rstrip().rstrip(';'))
                end = block_end(body, br)
                if sel:
                    prov.add(cls, h.group(1), sel, grade(body[br:end]))
                pos = end
        # C functions and data defined at top level
        for m in re.finditer(r'^(?!static|typedef|extern\s+[^"{]*;|\s|#|@|[-+])[A-Za-z_][^;={}()]*?\b(\w+)\s*\([^;{}]*\)\s*(?:asm\("([^"]+)"\)\s*)?\{', t, re.M):
            end = block_end(t, m.end() - 1)
            prov.symbols['_' + m.group(1)] = grade(t[m.end() - 1:end])
            if m.group(2):
                prov.symbols[m.group(2)] = prov.symbols['_' + m.group(1)]
        for m in re.finditer(r'^(?!static|typedef|extern(?!\s+"C")|\s|#|@|[-+}])[A-Za-z_][^;={}()\n]*?\b(\w+)\s*(?:\[[^\]]*\])?\s*(?:asm\("([^"]+)"\)\s*)?(?:=|;)', t, re.M):
            prov.symbols.setdefault('_' + m.group(1), 'real')
            if m.group(2):
                prov.symbols.setdefault(m.group(2), 'real')
        # constants made with macros, e.g. S(NSSomething, "value") and asm labels
        for m in re.finditer(r'asm\("([^"]+)"\)|__asm__\("([^"]+)"\)', t):
            prov.symbols.setdefault(m.group(1) or m.group(2), 'trivial')
        for m in re.finditer(r'^[A-Z][A-Z0-9_]{0,12}\(\s*(_?(?:NS|UI|_NS)\w+)\s*[,)]', t, re.M):
            prov.symbols.setdefault('_' + m.group(1), 'real')
    for cls in prov.classes:
        for name, getter, setter, isclass in declared.get(cls, []):
            if name in dynamic[cls]:
                continue
            for sel in (getter, setter):
                if sel and (('+' if isclass else '-'), sel) not in prov.methods[cls]:
                    prov.add(cls, '+' if isclass else '-', sel, 'real')


# ---------------------------------------------------------------- Reef (binary)
def read_reef(prov, binary):
    nm = subprocess.run(['llvm-nm', '--defined-only', binary], capture_output=True, text=True, errors='replace').stdout
    exported = set()
    for line in subprocess.run(['llvm-nm', '--defined-only', '--extern-only', binary], capture_output=True, text=True, errors='replace').stdout.splitlines():
        exported.add(line.split(' ', 2)[-1])
    dis = subprocess.run(['llvm-objdump', '--macho', '-d', '--no-show-raw-insn', binary], capture_output=True, text=True, errors='replace').stdout
    bodies, cur = {}, None
    for line in dis.splitlines():
        if line.endswith(':') and not line.startswith((' ', '\t')) and not re.match(r'^[0-9a-f]+:', line):
            cur = line[:-1]
            bodies[cur] = []
        elif cur is not None:
            m = re.match(r'^\s*[0-9a-f]+:\s+(.*)$', line)
            if m:
                bodies[cur].append(m.group(1).strip())
    simple = re.compile(r'^(pushq\s+%rbp|movq\s+%rsp, %rbp|popq\s+%rbp|retq|nop.*|xorl\s+%e?(ax|dx|cx), %e?(ax|dx|cx)|xorps?\s+.*|xorpd\s+.*|pxor\s+.*|movl\s+\$-?\w+, %eax|movb\s+\$\w+, %al|movq\s+\$-?\w+, %rax|movq\s+%rdi, %rax|'
                        r'vxorps\s+.*|movaps\s+%xmm\d, \(.*|movups\s+%xmm\d, .*\(%rdi\)|movq\s+\$0x0, .*\(%rdi\)|jmp\s+_objc_(retain|autorelease)\w*.*|int3|ud2)$')

    def g(name):
        ins = bodies.get(name)
        if ins is None:
            return 'real'
        return 'trivial' if all(simple.match(' '.join(i.split('##')[0].split())) or simple.match(i.split('##')[0].strip()) for i in ins) else 'real'
    for line in nm.splitlines():
        parts = line.split(' ', 2)
        if len(parts) < 3:
            continue
        kind, name = parts[1], parts[2]
        m = re.match(r'^([-+])\[(\w+)(?:\([^)]*\))? ([^\]]+)\]$', name)
        if m:
            prov.add(m.group(2), m.group(1), m.group(3), g(name))
            continue
        m = re.match(r'^_OBJC_CLASS_\$_(\w+)$', name)
        if m:
            prov.classes.add(m.group(1))
        if name in exported:
            prov.symbols[name] = g(name) if kind in 'Tt' else 'real'


# ---------------------------------------------------------------- Apple
apple_cls, apple_sup, apple_methods = {}, {}, defaultdict(set)
for line in open(os.path.join(MAC, 'methods.tsv'), errors='replace'):
    k, cls, sup, sign, sel, image = line.rstrip('\n').split('\t')
    if sup != '-':
        apple_sup[cls] = sup
    if k == 'C':
        apple_cls[cls] = image
    elif k == 'M' and not sel.startswith(('.cxx', 'dealloc')):
        apple_methods[cls].add((sign, sel))
apple_exports = {}
for n in ('AppKit', 'UIFoundation'):
    for line in open(os.path.join(MAC, 'exports-%s.txt' % n), errors='replace'):
        m = re.match(r'\s*(?:0x[0-9A-Fa-f]+|\[re-export\])\s+(\S+)', line)
        if m:
            apple_exports[m.group(1)] = n
imports, sels, nibs = defaultdict(set), defaultdict(set), defaultdict(set)
for line in open(os.path.join(MAC, 'apps.tsv'), errors='replace'):
    app, k, a, b = line.rstrip('\n').split('\t')
    if k == 'imp':
        imports[app].add((a, b))
    elif k == 'sel':
        sels[app].add(a)
    elif k == 'nib':
        nibs[app].add(a)

appkit_from = ('AppKit', 'Cocoa', 'UIFoundation', 'libswiftAppKit')


def kind_of(sym, origin):
    m = re.match(r'^_OBJC_(?:CLASS|METACLASS)_\$_(\w+)$', sym)
    if m:
        return ('class', m.group(1)) if m.group(1) in apple_cls else (None, None)
    if sym not in apple_exports and origin not in appkit_from:
        return None, None
    if origin not in appkit_from and origin != '':
        return None, None
    if sym.startswith('_$s') or sym.startswith('$s'):
        return 'swift', sym
    if sym.startswith('_OBJC_'):
        return 'ivar/ehtype', sym
    return 'c', sym


def is_function(sym):
    return sym in func_syms


func_syms = set()
# split C symbols into functions and data with the Apple export address: data lives above __text
for n in ('AppKit', 'UIFoundation'):
    rows = []
    for line in open(os.path.join(MAC, 'exports-%s.txt' % n), errors='replace'):
        m = re.match(r'\s*0x([0-9A-Fa-f]+)\s+(\S+)', line)
        if m:
            rows.append((int(m.group(1), 16), m.group(2)))
    # names that read as constants end in a noun; functions are verified against the dumped kinds below
    for a, s in rows:
        pass

# ---------------------------------------------------------------- providers
providers = []
p = Provider('cocotron')
read_source(p, [os.path.join(SRC, 'cocotron/AppKit')])
providers.append(p)
p = Provider('cocotron-nonGPL')
read_source(p, [os.path.join(SRC, 'cocotron/AppKit')], skip_gpl=True)
providers.append(p)
p = Provider('cocotron2025-nonGPL')
read_source(p, [os.path.join(SRC, 'cocotron2025/AppKit')], skip_gpl=True)
providers.append(p)
p = Provider('ours')
read_source(p, [os.path.join(PEAR, 'AppKit/decompiled/src'), os.path.join(PEAR, 'UIFoundation/src')],
            extra=[x for x in (os.path.join(PEAR, 'open/stubs-extra.m'), os.path.join(PEAR, 'AppKit/decompiled/test/stubs.m')) if os.path.exists(x)])
providers.append(p)
p = Provider('reef')
read_reef(p, REEF)
providers.append(p)
p = Provider('gnustep')
read_source(p, [os.path.join(SRC, 'gnustep-gui/Source'), os.path.join(SRC, 'gnustep-gui/Headers')])
providers.append(p)

PD = os.environ['PUREDARWIN'] + '/src/Frameworks'
pdl = {}
for line in open(os.environ['PD_LICENCES']):
    f_, k_, n_ = line.split('\t')
    pdl[os.path.join(PD, f_)] = k_
p = Provider('puredarwin')
read_source(p, [os.path.join(PD, 'AppKit')])
providers.append(p)
p = Provider('puredarwin-MIT/BSD')
read_source(p, [os.path.join(PD, 'AppKit')], only=lambda f: pdl.get(f) in ('MIT', 'BSD (MPL or BSD-2)'))
providers.append(p)

# union of the three that may be copied from (GNUstep is LGPL: read only)
u = Provider('ours+reef+coco-nonGPL')
for p in [x for x in providers if x.name in ('ours', 'reef', 'cocotron-nonGPL')]:
    u.classes |= p.classes
    for c, s in p.sup.items():
        u.sup.setdefault(c, s)
    for c, ms in p.methods.items():
        for (sign, sel), g in ms.items():
            u.add(c, sign, sel, g)
    for s, g in p.symbols.items():
        if s not in u.symbols or RANK[g] > RANK[u.symbols[s]]:
            u.symbols[s] = g
providers.append(u)

for p_ in (u,):
    pass
def mk_union(name, parts):
    u = Provider(name)
    for p in [x for x in providers if x.name in parts]:
        u.classes |= p.classes
        for c, s in p.sup.items():
            u.sup.setdefault(c, s)
        for c, ms in p.methods.items():
            for (sign, sel), g in ms.items():
                u.add(c, sign, sel, g)
        for s, g in p.symbols.items():
            if s not in u.symbols or RANK[g] > RANK[u.symbols[s]]:
                u.symbols[s] = g
    providers.append(u)
mk_union('ours+coco', ('ours', 'cocotron-nonGPL'))
mk_union('ours+pd', ('ours', 'puredarwin-MIT/BSD'))
mk_union('ours+pd+coco', ('ours', 'puredarwin-MIT/BSD', 'cocotron-nonGPL'))
mk_union('ours+pd+coco+reef', ('ours', 'puredarwin-MIT/BSD', 'cocotron-nonGPL', 'reef'))

# ---------------------------------------------------------------- demand
demand = {}
for app in APPS:
    classes, c_syms, swift = set(), set(), set()
    for sym, origin in imports[app]:
        k, v = kind_of(sym, origin)
        if k == 'class':
            classes.add(v)
        elif k == 'c':
            c_syms.add(v)
        elif k == 'swift':
            swift.add(v)
            for m in re.finditer(r'So(\d+)', v):
                nm_ = v[m.end():m.end() + int(m.group(1))]
                if nm_ in apple_cls:
                    classes.add(nm_)
    for n in nibs[app]:
        if n in apple_cls:
            classes.add(n)
    closure = set()
    for c in classes:
        while c and c in apple_cls and c not in closure:
            closure.add(c)
            c = apple_sup.get(c)
    methods = {(c, sign, sel) for c in closure for sign, sel in apple_methods.get(c, ()) if sel in sels[app]}
    all_names = {sel for ms in apple_methods.values() for _, sel in ms}
    demand[app] = dict(classes=closure, c=c_syms, swift=swift, methods=methods, sels=sels[app] & all_names)
union = {}
for key in ('classes', 'c', 'swift', 'methods', 'sels'):
    union[key] = set().union(*[demand[a][key] for a in APPS])
demand['all 4'] = union


def pct(a, b):
    return '%d (%d%%)' % (a, round(100.0 * a / b) if b else 0)


res = []
res.append('## Demand\n')
res.append('| app | classes | (class, method) | selector names | C functions and constants | Swift symbols |')
res.append('|---|---|---|---|---|---|')
for app in APPS + ['all 4']:
    d = demand[app]
    res.append('| %s | %d | %d | %d | %d | %d |' % (app, len(d['classes']), len(d['methods']), len(d['sels']), len(d['c']), len(d['swift'])))

names = [p.name for p in providers]


def table(title, fn):
    res.append('\n## %s\n' % title)
    res.append('| app (need) | ' + ' | '.join(names) + ' |')
    res.append('|---' * (len(names) + 1) + '|')
    for app in APPS + ['all 4']:
        d = demand[app]
        cells = [fn(p, d) for p in providers]
        res.append('| %s (%d) | ' % (app, cells[0][1]) + ' | '.join(pct(a, b) for a, b in cells) + ' |')


def f_classes(p, d):
    return sum(1 for c in d['classes'] if c in p.classes), len(d['classes'])


def m_grade(p, d, ok):
    return sum(1 for c, sign, sel in d['methods'] if p.find(c, sign, sel, apple_sup) in ok), len(d['methods'])


table('Classes present', f_classes)
table('(class, method): defined at all', lambda p, d: m_grade(p, d, ('real', 'trivial', 'unimpl')))
table('(class, method): with a real body', lambda p, d: m_grade(p, d, ('real',)))


def f_sel(p, d):
    have = {sel for ms in p.methods.values() for (_, sel), g in ms.items() if g == 'real'}
    return len(d['sels'] & have), len(d['sels'])


table('Selector names with a real body anywhere in the source', f_sel)
table('C functions and constants (not stubs)', lambda p, d: (sum(1 for s in d['c'] if p.symbols.get(s) == 'real'), len(d['c'])))
table('Swift symbols', lambda p, d: (sum(1 for s in d['swift'] if s in p.symbols), len(d['swift'])))

res.append('\n## Whole AppKit (+UIFoundation) of the Mac against each source\n')
tc = len(apple_cls)
tm = sum(len(apple_methods.get(c, ())) for c in apple_cls)
res.append('Apple: %d classes, %d methods on them.\n' % (tc, tm))
res.append('| source | classes of Apple names | own extra classes | methods matching Apple | with real body | trivial | says unimplemented | all methods it has |')
res.append('|---|---|---|---|---|---|---|---|')
for p in providers:
    have = [p.methods.get(c, {}).get(k) for c in apple_cls for k in apple_methods.get(c, ())]
    have = [g for g in have if g]
    total = sum(len(v) for v in p.methods.values())
    res.append('| %s | %s | %d | %s | %s | %d | %d | %d |' % (
        p.name, pct(len(p.classes & set(apple_cls)), tc), len(p.classes - set(apple_cls)), pct(len(have), tm),
        pct(have.count('real'), tm), have.count('trivial'), have.count('unimpl'), total))

os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT, 'tables.md'), 'w').write('\n'.join(res) + '\n')

# detail lists
d = demand['all 4']
with open(os.path.join(OUT, 'classes.tsv'), 'w') as f:
    f.write('class\tapple_image\tapps\tneeded_methods\t' + '\t'.join(n + '_real' for n in names) + '\t' + '\t'.join(n + '_has' for n in names) + '\n')
    for c in sorted(d['classes']):
        ms = [m for m in d['methods'] if m[0] == c]
        f.write('\t'.join([c, apple_cls[c], ','.join(a for a in APPS if c in demand[a]['classes']), str(len(ms))]
                          + [str(sum(1 for _, s, x in ms if p.find(c, s, x, apple_sup) == 'real')) for p in providers]
                          + [str(int(c in p.classes)) for p in providers]) + '\n')
with open(os.path.join(OUT, 'symbols.tsv'), 'w') as f:
    for s in sorted(d['c'] | d['swift']):
        f.write(s + '\t' + '\t'.join(p.symbols.get(s, '-') for p in providers) + '\n')
print('\n'.join(res))

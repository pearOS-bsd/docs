# Foundation / CoreGraphics: which imports of the four apps each source defines (names only)
import os, re, sys, subprocess
code = open('scripts/measure.py').read()
code = code.split('# ---------------------------------------------------------------- Apple')[0]
sys.argv = ['x', 'mac', 'src', '', '/home/alxb421/pearOS', 'out']
exec(code)
imports = {}
for line in open('mac/apps.tsv', errors='replace'):
    app, k, a, b = line.rstrip('\n').split('\t')
    if k == 'imp':
        imports.setdefault(b, set()).add(a)
P = '/home/alxb421/pearOS/'
R = 'reef/usr/lib/cutefish-reef/System/Library/Frameworks/%s.framework/Versions/%s/%s'
def src(name, dirs, skip=False):
    p = Provider(name)
    read_source(p, [d for d in dirs if os.path.isdir(d)], skip_gpl=skip)
    return p
def reef(*fw):
    p = Provider('reef')
    for n in fw:
        v = 'C' if n == 'Foundation' else 'A'
        b = R % (n, v, n)
        if os.path.exists(b):
            for l in subprocess.run(['llvm-nm', '--defined-only', '--extern-only', b], capture_output=True, text=True, errors='replace').stdout.splitlines():
                s = l.split(' ', 2)[-1]
                p.symbols[s] = 'real'
                m = re.match(r'_OBJC_CLASS_\$_(\w+)$', s)
                if m:
                    p.classes.add(m.group(1))
        else:
            print('missing', b)
    return p
def measure(fw, origins, providers):
    syms = set().union(*[imports.get(o, set()) for o in origins])
    cls = {m.group(1) for s in syms for m in [re.match(r'_OBJC_(?:META)?CLASS_\$_(\w+)$', s)] if m}
    rest = {s for s in syms if not s.startswith(('_OBJC_', '_$s'))}
    print('##', fw, ': the apps import', len(cls), 'classes,', len(rest), 'C functions/constants')
    for p in providers:
        have = [p.symbols.get(s) for s in rest]
        print('  %-22s classes %4d   functions/constants %4d (stubs %d)' % (p.name, len(cls & p.classes), sum(1 for g in have if g == 'real'), sum(1 for g in have if g and g != 'real')))
measure('Foundation', ('Foundation',), [
    src('darling-foundation', ['src/dfoundation/src', 'src/dfoundation/include', 'src/dfoundation/Foundation']),
    src('darling-fnd nonGPL', ['src/dfoundation/src', 'src/dfoundation/include', 'src/dfoundation/Foundation'], True),
    src('ours', [P + 'Foundation/ours', P + 'Foundation/upstream']), reef('Foundation', 'CoreFoundation')])
measure('CoreGraphics', ('CoreGraphics',), [
    src('cocotron CG+Onyx2D', ['src/cocotron/CoreGraphics', 'src/cocotron/Onyx2D']),
    src('cocotron nonGPL', ['src/cocotron/CoreGraphics', 'src/cocotron/Onyx2D'], True),
    src('ours', ['src/ourcg']), reef('CoreGraphics')])

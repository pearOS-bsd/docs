# per app: imports of every Mach-O in the bundle, ObjC method names, NS* names found in nibs
import os, re, subprocess
APPS = {
    'Stickies': '/System/Applications/Stickies.app',
    'TextEdit': '/System/Applications/TextEdit.app',
    'Preview': '/System/Applications/Preview.app',
    'Finder': '/System/Library/CoreServices/Finder.app',
}
MAGIC = (b'\xca\xfe\xba\xbe', b'\xcf\xfa\xed\xfe')
def run(*a):
    return subprocess.run(a, capture_output=True).stdout.decode('utf-8', 'replace')
out = open('apps.tsv', 'w')
for app, root in APPS.items():
    seen = set()
    for d, dirs, files in os.walk(root):
        for f in files:
            p = os.path.join(d, f)
            if os.path.islink(p):
                continue
            if f.endswith('.nib') or '.nib' + os.sep in p or '.storyboardc' in p:
                b = open(p, 'rb').read()
                for m in set(re.findall(rb'_?NS[A-Za-z0-9_]{2,}', b)):
                    seen.add(('nib', m.decode(), ''))
                continue
            try:
                head = open(p, 'rb').read(4)
            except OSError:
                continue
            if head not in MAGIC:
                continue
            seen.add(('bin', p[len(root):], ''))
            arch = 'x86_64' if 'x86_64' in run('lipo', '-archs', p) else 'arm64e'
            for line in run('dyld_info', '-arch', arch, '-imports', p).splitlines():
                m = re.match(r'\s*0x[0-9A-Fa-f]+\s+(\S+)(?:\s+\[[^\]]*\])?\s+\((?:from )?([^)]*)\)', line)
                if m:
                    seen.add(('imp', m.group(1), m.group(2)))
            on = False
            for line in run('otool', '-arch', arch, '-v', '-s', '__TEXT', '__objc_methname', p).splitlines():
                m = re.match(r'[0-9a-f]{8,}\s+(\S+)$', line)
                if m:
                    seen.add(('sel', m.group(1), ''))
    for k, a, b in sorted(seen):
        out.write('%s\t%s\t%s\t%s\n' % (app, k, a, b))

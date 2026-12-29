import os, re, sys, collections
root = os.environ['PUREDARWIN'] + '/src/Frameworks'
def kind(p):
    h = open(p, errors='replace').read(3000)
    flat = ' '.join(h.replace('*', ' ').replace('//', ' ').split())
    if 'OR BSD-2-Clause' in flat: return 'BSD (MPL or BSD-2)'
    if 'Mozilla Public License' in flat or re.search(r'SPDX-License-Identifier: MPL', flat): return 'MPL-2.0 only'
    if 'Lesser General Public' in flat or 'Library General Public' in flat: return 'LGPL'
    if 'GNU General Public' in flat or re.search(r'SPDX-License-Identifier: GPL', flat): return 'GPL'
    if 'APPLE_LICENSE_HEADER' in flat or 'Apple Public Source' in flat: return 'APSL'
    if 'Apache License' in flat or 'Apache-2' in flat: return 'Apache'
    if 'Permission is hereby granted' in flat or 'SPDX-License-Identifier: MIT' in flat: return 'MIT'
    if 'Redistribution and use' in flat or 'SPDX-License-Identifier: BSD' in flat or 'PUREDARWIN_LICENSE' in flat: return 'BSD'
    if 'SPDX' in flat: return 'spdx-other'
    if 'Copyright' in flat: return 'copyright only'
    return 'no header'
res = collections.defaultdict(list)
for top in sys.argv[1:]:
    for d, _, fs in os.walk(os.path.join(root, top)):
        for f in fs:
            if f.endswith(('.m', '.h', '.c', '.mm', '.cpp', '.swift')):
                p = os.path.join(d, f)
                res[(top, kind(p))].append((p, sum(1 for _ in open(p, errors='replace'))))
for k in sorted(res):
    print(k[0], k[1], len(res[k]), 'files', sum(n for _, n in res[k]), 'lines', ' '.join(os.path.relpath(p, root) for p, _ in res[k][:3]))
with open(os.environ['PD_LICENCES'], 'w') as o:
    for k in sorted(res):
        for p, n in res[k]:
            o.write('%s\t%s\t%d\n' % (os.path.relpath(p, root), k[1], n))

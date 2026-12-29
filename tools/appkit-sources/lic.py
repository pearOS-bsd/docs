import os, re, sys, collections
res = collections.defaultdict(list)
for top in ('AppKit', 'CoreGraphics', 'Onyx2D', 'QuartzCore', 'CoreData'):
    for d, _, fs in os.walk('src/cocotron/' + top):
        for f in fs:
            if not f.endswith(('.m', '.h', '.c', '.mm')): continue
            p = os.path.join(d, f)
            h = open(p, errors='replace').read(2500)
            flat = ' '.join(h.replace('*', ' ').replace('//', ' ').split())
            if 'Lesser General Public' in flat or 'Library General Public' in flat: k = 'LGPL'
            elif 'GNU General Public' in flat or re.search(r'SPDX-License-Identifier: GPL', flat): k = 'GPL'
            elif 'Permission is hereby granted' in flat or 'SPDX-License-Identifier: MIT' in flat: k = 'MIT'
            elif 'Redistribution and use' in flat: k = 'BSD'
            elif 'Permission to use, copy' in flat: k = 'other-permissive'
            elif 'Copyright' in flat: k = 'copyright, no licence text'
            else: k = 'no header'
            res[(top, k)].append((p, len(open(p, errors='replace').read().splitlines())))
for k in sorted(res):
    print(k[0], k[1], len(res[k]), 'files', sum(n for _, n in res[k]), 'lines')
with open('out/cocotron-licences.tsv', 'w') as o:
    for k in sorted(res):
        for p, n in res[k]: o.write('%s\t%s\t%d\n' % (p[len('src/cocotron/'):], k[1], n))

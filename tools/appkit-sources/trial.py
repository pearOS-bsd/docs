# compile cocotron classes (a) with cocotron's headers, (b) with our AppKit's headers where we have them
import os, re, shutil, subprocess
C = 'cocotron/AppKit'; O = 'ours'
FILES = ['NSGlassEffectView.m', 'NSSplitViewItemAccessoryViewController.m', 'NSSegmentedControl/NSSegmentItem.m', 'NSMenuItemCell.m']
cinc = C + '/include/AppKit'
def shim(d, mixed):
    shutil.rmtree(d, ignore_errors=True); os.makedirs(d + '/AppKit')
    for h in os.listdir(cinc):
        t = '../../%s/%s' % (cinc, h)
        if mixed and os.path.exists(O + '/' + h) and h != 'AppKit.h':
            t = '../../%s/%s' % (O, h)
        open(d + '/AppKit/' + h, 'w').write('#import "%s"\n' % t)
shim('inc-coco', False); shim('inc-mix', True)
for f in FILES:
    for mode in ('coco', 'mix'):
        cmd = ['clang', '-arch', 'x86_64', '-fsyntax-only', '-fno-objc-arc', '-ferror-limit=0', '-Wno-everything',
               '-Iinc-' + mode, '-I' + C, '-I' + C + '/include', '-Icocotron/QuartzCore/include', '-Idshim', '-I' + C + '/private-include', '-I' + C + '/include/AppKit', '-I' + C + '/' + (os.path.dirname(f) or '.'),
               '-framework', 'Foundation', '-framework', 'CoreGraphics', C + '/' + f]
        r = subprocess.run(cmd, capture_output=True, text=True, errors='replace')
        errs = [l for l in r.stderr.splitlines() if re.search(r'\berror:', l)]
        kinds = sorted({re.sub(r'.*error: ', '', l) for l in errs})
        print('##', f, mode, 'errors', len(errs))
        for k in kinds[:25]:
            print('  ', k[:150])

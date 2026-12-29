import os, re
d = 'src/ourcg'; os.makedirs(d, exist_ok=True)
for sub in ('src', 'include'):
    s = '/home/alxb421/pearOS/CoreGraphics/' + sub
    for f in os.listdir(s):
        if f.endswith(('.c', '.h', '.m')):
            open(d + '/' + f, 'w').write(re.sub(r'\bPCG\((\w+)\)', r'\1', open(s + '/' + f).read()))

#!/usr/bin/env python3
"""appkit-stubs.py REPOS: the names of /open/AppKit that are stand-ins, from their sources (open/stubs-extra.m and the test stubs linked into the build)."""
import re, sys

repos = sys.argv[1]
src = open(repos + "/open/stubs-extra.m").read()
names = set()
# functions that only log
names |= {"_" + n for n in re.findall(r'__asm__\("_([^"]+)"\)', src)}
# empty classes
names |= {"_OBJC_CLASS_$_" + n for n in re.findall(r"@implementation\s+(\w+)\s+@end", src)}
# string constants whose value is a guess (the name itself) and other guessed data
names |= {"_" + n for n in re.findall(r"^\s*(?!void)[\w \*]+?\b(\w+)\s*=[^=]", src, re.M)}
# AppKit/decompiled/test/stubs.m is linked into the BSD build (the weak NSBeep there loses to src/NSBeep.m)
names |= {"__NSAddKeyValueDependency"}
print("\n".join(sorted(names)))

# Foundation: the C function layer, compared with Apple's

Goal of the owner: our Foundation must be able to take the place of Apple's on the Mac VM and nobody notices.  Foundation is huge (15,511 exports, 397 classes, closed source).  This is the first coherent slice, finished completely: **the exported C functions and string constants** that our programs and the Mac application set import.  Code: `Foundation/ours/functions` (branch `wf/foundation-functions`), BSD-2-Clause, written from observed behaviour, not from Apple's code.

## 1. Inventory (what has to be provided)

Measured from the Mach-O files (`~/.pear/nomac/py/bins.pkl`, the dyld cache of macOS 26.7.2): C-level `NS*` symbols (functions and data, no classes) imported from Foundation.

| set | imported | provided by `ours/functions` |
|---|---|---|
| our shipped programs (iso) | 30 | **30** |
| Apple programs we run from the cache disk | 30 | 24 |
| the application set (14 Mac apps, 67 executables) | 133 | 118 |
| union | 136 | **120 (88 %)** |

By use (import sites): 808 of 840 are covered.  Not done (16 names): `NSCopyObject NSCreateMapTable NSFreeMapTable NSMapGet NSMapInsert NSMapRemove NSIntegerMapKeyCallBacks NSNonOwnedPointerMapValueCallBacks NSExtensionMain NSFileTypeForHFSTypeCode NSHFSTypeOfFile NSLocalizedFileSizeDescription NSSetUncaughtExceptionHandler NSURLSessionTransferSizeUnknown NSZoneFree NSZoneMalloc`.

What is implemented (122 exported names):
* geometry: `NSZeroPoint/Size/Rect`, `NSEdgeInsetsZero`, `NSEqual{Points,Sizes,Rects}`, `NSIsEmptyRect`, `NSInsetRect`, `NSOffsetRect`, `NSIntegralRect`, `NSIntegralRectWithOptions`, `NSUnionRect`, `NSIntersectionRect`, `NSDivideRect`, `NSContainsRect`, `NSIntersectsRect`, `NSPointInRect`, `NSMouseInRect`, `NSStringFrom{Point,Size,Rect}`, `NS{Point,Size,Rect}FromString`;
* ranges: `NSStringFromRange`, `NSRangeFromString`, `NSUnionRange`, `NSIntersectionRange`;
* runtime strings: `NSStringFromSelector/Class/Protocol`, `NSSelectorFromString`, `NSClassFromString`, `NSProtocolFromString`;
* paths and user: `NSHomeDirectory`, `NSHomeDirectoryForUser`, `NSTemporaryDirectory`, `NSOpenStepRootDirectory`, `NSSearchPathForDirectoriesInDomains` (all 26 directories, 100 to 103, every mask), `NSUserName`, `NSFullUserName`;
* `NSLog`, `NSLogv`;
* 78 string constants (`NSFileType`, `NSLocalizedDescriptionKey`, error domains, notification names, ...): the value of each was read from Apple's Foundation (`evidence/apple-string-constants.tsv`), the source file is generated.

## 2. How it was made (Apple's behaviour, measured)

No Apple source exists (closed).  Each function was written, then run against Apple's on the Mac VM until no difference was left.  What Apple does that a reader of the docs would not guess:

| question | what Apple does (evidence: fn_diff on macOS 26.7.2) |
|---|---|
| `NSStringFromRect` number format | `%.17g` (0.1 prints `0.10000000000000001`), NaN as `nan`, `-0` kept |
| `NSRectFromString` etc. | not a format parser: every character that cannot start a number is a separator (`"1 2"`, `"(1;2)"`, `"{1,2}x"` all work); a sign or dot that is no number ends the scan (`"{-,5}"` is 0,0); `inf`/`nan` words are not numbers; hex (`0x10`) and exponents are |
| `NSRangeFromString` | unsigned integers by `strtoull` base 0 (hex works, sign ignored); a lone `+` counts as a zero, a lone `-` is skipped |
| `NSIsEmptyRect` | `width <= 0 \|\| height <= 0` (a NaN size is NOT empty) |
| `NSPointInRect`, `NSMouseInRect` | empty rect contains nothing; edges half open; negative sizes count from the other side (`NSMinX` looks at the sign) |
| `NSIntersectionRect` | empty input or empty result gives `NSZeroRect`; touching edges do not intersect |
| `NSDivideRect` | amount is clamped to the size with `amount > size ? size : amount` (NaN passes through) |
| `NSIntegralRectWithOptions` | exactly two of {min, max, size} per axis else `NSInvalidArgumentException`; nearest rounds half up, half down on the Y edges when `NSAlignRectFlipped`; size is clamped at 0 |
| `NSIntersectionRange` | `{1,0}` and `{1,1}` give `{1,0}`; touching ranges give `{0,0}` |
| `NSHomeDirectory` | `CFFIXED_USER_HOME`, else the password database; **`HOME` is ignored** |
| `NSTemporaryDirectory` | `confstr(_CS_DARWIN_USER_TEMP_DIR)`; **`TMPDIR` is ignored** |
| `NSHomeDirectoryForUser` | `CFFIXED_USER_HOME` (non-empty) answers for every name; unknown name gives nil, or `/var/empty` when the variable is set but empty |
| `NSSearchPathForDirectoriesInDomains` | domain mask has hidden bits: 0x10 acts as user (reversed list), 0x400 = app cryptex, 0x800 = OS cryptex; system domain is `/System/...` then `/System/Cryptexes/App/System/...`; all-domains puts both cryptexes before `/System`; duplicates removed except for the composite directories 100 and 101 |
| `NSStringFromProtocol(nil)` | returns the string `nil`, not nil |
| `NSLog` | stderr, `YYYY-MM-DD HH:MM:SS.mmm name[pid:tid] message`, local time, decimal tid, newline added unless present, empty message prints nothing, one `write` |

## 3. Test: same program against Apple's and ours

`ours/functions/test/fn_diff.m` links both in ONE process (ours with the prefix `pear_`, see `include/pear_rename.h`) and compares the results bit for bit:
* **2,775,926 cases, 0 differences** (Mac VM macOS 26.7.2 x86_64, and the GitHub macOS runner), among them 1.2 M rect pairs, 900 k point/rect, 304 k alignment-option cases, 9,438 search-path combinations (directories -2..140 x 33 masks x expand), 12 k string-parse inputs (hand-made and mutated), paths and user names in child processes with varied environment, all 78 constants, NSLog text.
* Reported separately, NOT matched: (a) 408 `NSIntersectionRange` cases where `location + length` overflows (Apple's answer there depends on the wrapped sum in a way not yet modelled); (b) about 10,000 rect cases with NaN, or a 1e300 coordinate beside an infinite size, for `NSIntersectionRect`, `NSContainsRect`, `NSIntersectsRect`; (c) directory 23 (`NSApplicationScriptsDirectory`) answers on the CI runner's macOS and not on 26.7.2: not compared where Apple answers.
* CI: `Foundation/.github/workflows/functions-diff.yml` (macOS runner): `make test`, builds the interposer, checks that it took over.

Run by hand: `cd Foundation/ours/functions && make test` (macOS; needs only clang).

## 4. Ours in the place of Apple's, on the Mac VM

`make interpose` builds `libpearFoundationFunctions.dylib` (generated by `tools/gen-interpose.py`): a `__DATA,__interpose` table that makes dyld bind every use of Apple's 40 functions and 82 data symbols to ours.  Nothing in `/System` is touched.

    DYLD_INSERT_LIBRARIES=$PWD/build/libpearFoundationFunctions.dylib PEAR_INTERPOSE_REPORT=1 ./any-program

Proof that the override really loaded ours (`test/interpose_check.m`): `dladdr` on the address the program itself sees says image `Foundation` without the variable and `libpearFoundationFunctions.dylib` with it, results identical, and the exit report counts the calls (`pear-interpose: NSUnionRect 1`, `NSLog 1`, ...).  Apple's own tools load the dylib (`DYLD_PRINT_LIBRARIES`), SIP is off on the VM.

## 5. What is not done

* The 16 names above; the classes (397; `ours/decompiled` has 3), the toll-free bridged ones (NSString, NSArray, ...) need CoreFoundation first.
* Real-mode build (no prefix, exported with Apple's names on pearOS): the source is ready, but it needs our own `Foundation/*.h` headers; with Apple's SDK headers the inline versions clash.  The interposer is the macOS-side proof.
* Locale-dependent output (`NSLog` in other locales, `NSFullUserName` from OpenDirectory instead of the passwd field) is checked only for the Mac VM user.

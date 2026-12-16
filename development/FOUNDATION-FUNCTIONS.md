# Foundation: C functions, constants and first classes, compared with Apple's

Goal of the owner: our Foundation must be able to take the place of Apple's on the Mac VM and nobody notices.  Foundation is huge (15,511 exports, 397 classes, closed source).  This is the first coherent slice: **the exported C functions and string constants** that our programs and the Mac application set import (finished: 125 of 136), plus **seven classes** that need no CoreFoundation bridge (NSIndexSet and NSMutableIndexSet, NSAffineTransform, NSUUID, NSAssertionHandler, the query part of NSProcessInfo, NSNotification and NSNotificationCenter, NSPropertyListSerialization over CFPropertyList).  Code: `Foundation/ours/functions` and `Foundation/ours/classes` (branch `wf/foundation-functions`), BSD-2-Clause, written from observed behaviour, not from Apple's code.

## 1. Inventory (what has to be provided)

Measured from the Mach-O files (`~/.pear/nomac/py/bins.pkl`, the dyld cache of macOS 26.7.2): C-level `NS*` symbols (functions and data, no classes) imported from Foundation.

| set | imported | provided by `ours/functions` |
|---|---|---|
| our shipped programs (iso) | 30 | **30** |
| Apple programs we run from the cache disk | 30 | 24 |
| the application set (14 Mac apps, 67 executables) | 133 | 118 |
| union | 136 | **125 (92 %)** |

By use (import sites): about 820 of 840 are covered.  Not done (11 names): `NSCopyObject NSCreateMapTable NSFreeMapTable NSMapGet NSMapInsert NSMapRemove NSIntegerMapKeyCallBacks NSNonOwnedPointerMapValueCallBacks NSExtensionMain NSLocalizedFileSizeDescription NSSetUncaughtExceptionHandler` (the last one cannot be replaced from outside: Apple's runtime calls its own handler).  Classes: of the 125 classes the application set imports from Foundation only the seven above are done (and `ours/decompiled`: NSNull, NSIndexPath, NSSortDescriptor, tested against measured values only); the rest is not started.

What is implemented (127 exported names):
* geometry: `NSZeroPoint/Size/Rect`, `NSEdgeInsetsZero`, `NSEqual{Points,Sizes,Rects}`, `NSIsEmptyRect`, `NSInsetRect`, `NSOffsetRect`, `NSIntegralRect`, `NSIntegralRectWithOptions`, `NSUnionRect`, `NSIntersectionRect`, `NSDivideRect`, `NSContainsRect`, `NSIntersectsRect`, `NSPointInRect`, `NSMouseInRect`, `NSStringFrom{Point,Size,Rect}`, `NS{Point,Size,Rect}FromString`;
* ranges: `NSStringFromRange`, `NSRangeFromString`, `NSUnionRange`, `NSIntersectionRange`;
* runtime strings: `NSStringFromSelector/Class/Protocol`, `NSSelectorFromString`, `NSClassFromString`, `NSProtocolFromString`;
* paths and user: `NSHomeDirectory`, `NSHomeDirectoryForUser`, `NSTemporaryDirectory`, `NSOpenStepRootDirectory`, `NSSearchPathForDirectoriesInDomains` (all 26 directories, 100 to 103, every mask), `NSUserName`, `NSFullUserName`;
* `NSLog`, `NSLogv`; `NSFileTypeForHFSTypeCode`, `NSHFSTypeOfFile`, `NSZoneMalloc`, `NSZoneFree`, `NSURLSessionTransferSizeUnknown`;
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
| `NSFileTypeForHFSTypeCode` | `'APPL'`: four bytes in quotes, Mac OS Roman characters; it is a C string: trailing zero bytes are dropped (all zero gives `''`), a zero before a non-zero byte cuts the text and loses the closing quote |
| `NSIndexSet` | highest index is `NSNotFound - 1`, a range ending beyond raises `NSRangeException` (own message per method); `shiftIndexesStartingAtIndex:by:` with a negative delta first deletes `[index+delta, index)`; the overflow check of a positive delta looks at the last index whatever the start index (not for an empty set); enumeration of an invalid range raises a signed-number message; archive keys `NSRangeCount`, `NSLocation`/`NSLength` (one range) or `NSRangeData` (NSMutableData of LEB128 pairs) |
| `NSAffineTransform` | row-vector convention; rotate/scale/translate PREPEND to the matrix, `appendTransform:` applies the other transform after; singular when `|det| <= DBL_EPSILON` (not only 0); archive `NSTransformStruct` = 24 bytes of big-endian floats, or 16 bytes (no rotation), or 9 bytes (`01 tX tY` translation, `02 m11 m22` scale), absent for the identity |
| `NSUUID` | the text must be exactly 36 characters, hyphens at 8/13/18/23, hex either case; output upper case; `description` is the bare string; archive key `NS.uuidbytes` |
| `NSAssertionHandler` | one per thread in `threadDictionary["NSAssertionHandler"]`; raises `NSInternalInconsistencyException` with the formatted text (a single space when nil), userInfo `NSAssertFile` and `NSAssertLine` (a STRING, absent when 0) |
| `NSProcessInfo` | `arguments[0]` is the absolute path; `globallyUniqueString` is `UUID-pid-<16 hex digits of the uptime in ns>`; the macOS 26 singleton is of a private Swift class (`_NSSwiftProcessInfo`) |
| `NSNotificationCenter` | synchronous, registration order, snapshot at post time, sender matched by pointer, duplicates allowed, a nil name posts nothing, `postNotification:nil` raises, observers are weak |
| `NSPropertyListSerialization` | on error `*format` stays untouched; `propertyListWithData:nil` raises `data parameter is nil`; writing OpenStep or an unknown format returns nil WITHOUT an NSError (CF only logs), the deprecated `dataFromPropertyList:format:errorDescription:` / `propertyListFromData:...` are NOT done (our version made the autorelease pool crash when the error text was returned, cause not found; they stay Apple's) |
| `NSLog` | stderr, `YYYY-MM-DD HH:MM:SS.mmm name[pid:tid] message`, local time, decimal tid, newline added unless present, empty message prints nothing, one `write` |

## 3. Test: same program against Apple's and ours

`ours/functions/test/fn_diff.m` links both in ONE process (ours with the prefix `pear_`, see `include/pear_rename.h`) and compares the results bit for bit:
* **2,845,942 cases, 0 differences** (Mac VM macOS 26.7.2 x86_64, and the GitHub macOS runner), among them 1.2 M rect pairs, 900 k point/rect, 304 k alignment-option cases, 9,438 search-path combinations (directories -2..140 x 33 masks x expand), 12 k string-parse inputs (hand-made and mutated), paths and user names in child processes with varied environment, all 78 constants, NSLog text, 70,000 HFS type codes and `NSHFSTypeOfFile` with real Finder-info attributes.
* Classes (`ours/classes`, the Objective-C class names get the prefix `PF` in the test build so both live in one process; the same operations run on both): NSIndexSet 1.8 M cases (random operation sequences, queries, enumeration, exceptions, archive both ways: Apple decodes ours and ours decodes Apple's), NSAffineTransform 2.9 M (bit-exact doubles), NSUUID 70 k, NSAssertionHandler 878, NSProcessInfo 686, NSNotificationCenter 2,000 re-entrant scripts (1 script skipped: Apple's center does not finish it, cause not found), NSPropertyListSerialization 108 k (random plists in every format and option, damaged bytes, errors, streams).  All 0 differences.  Not compared: indexes at or above `NSNotFound` in queries (Apple wraps), wrap-around ranges in the mutating calls (Apple's state is corrupt after them).
* Reported separately, NOT matched: (a) 408 `NSIntersectionRange` cases where `location + length` overflows (Apple's answer there depends on the wrapped sum in a way not yet modelled); (b) about 10,000 rect cases with NaN, or a 1e300 coordinate beside an infinite size, for `NSIntersectionRect`, `NSContainsRect`, `NSIntersectsRect`; (c) directory 23 (`NSApplicationScriptsDirectory`) answers on the CI runner's macOS and not on 26.7.2: not compared where Apple answers.
* CI: `Foundation/.github/workflows/functions-diff.yml` (macOS runner): `make test`, builds the interposer, checks that it took over.

Run by hand: `cd Foundation/ours/functions && make test` (macOS; needs only clang).

## 4. Ours in the place of Apple's, on the Mac VM

`make interpose` builds `libpearFoundationFunctions.dylib` (generated by `tools/gen-interpose.py`): a `__DATA,__interpose` table that makes dyld bind every use of Apple's 44 functions and 83 data symbols to ours; a constructor puts our methods on Apple's `NSAssertionHandler`, `NSPropertyListSerialization` and the class of the `NSProcessInfo` singleton (classes whose methods keep no state in instance variables can be replaced this way; NSIndexSet, NSNotificationCenter and the others keep state in their instances and cannot).  Nothing in `/System` is touched.

    DYLD_INSERT_LIBRARIES=$PWD/build/libpearFoundationFunctions.dylib PEAR_INTERPOSE_REPORT=1 ./any-program

Proof that the override really loaded ours (`test/interpose_check.m`): `dladdr` on the address the program itself sees (and on the method implementations of the two classes) says image `Foundation` without the variable and `libpearFoundationFunctions.dylib` with it, results identical, and the exit report counts the calls (`pear-interpose: NSUnionRect 1`, `NSLog 1`, ...).  **Real Apple applications run on it** (`test/run-app-interposed.sh`, Mac VM 2026-12-15): Calculator 26 of our functions called (thousands of calls: `NSIsEmptyRect` 2,493, `NSStringFromSelector` 1,170, `NSIntersectionRect` 1,160, ...), Stickies 31, Font Book 23, window drawn and usable (screenshot of Calculator: window with all buttons).  TextEdit and Preview did not take the variable (0 calls; not investigated).

## 5. What is not done

* The 11 names above; the other ~390 classes.  NSString, NSArray, NSNumber, NSDate, NSData and the other toll-free bridged ones need CoreFoundation first.  Apple's Foundation of macOS 26 is partly Swift (the NSProcessInfo singleton is `_NSSwiftProcessInfo`): `swift-foundation` (Apache-2.0, github.com/swiftlang/swift-foundation) is the open source for those parts and needs a Swift toolchain; not tried.
* NSNotificationQueue, distributed notifications, NSProcessInfo activities (`beginActivity`, sudden termination), NSIndexPath/NSNull/NSSortDescriptor differential tests.
* Real-mode build (no prefix, exported with Apple's names on pearOS): the source is ready, but it needs our own `Foundation/*.h` headers; with Apple's SDK headers the inline versions clash.  The interposer is the macOS-side proof.
* Locale-dependent output (`NSLog` in other locales, `NSFullUserName` from OpenDirectory instead of the passwd field) is checked only for the Mac VM user.

## 6. NSData and NSDate (2026-12-16, round 2)

`ours/classes/src/NSData.{h,m}` (NSData, NSMutableData) and `NSDate.{h,m}`, each with a differential test (`test/data_diff.m`, `test/date_diff.m`: same operations on Apple's class and ours, `PF` prefix) that runs on an x86_64 and an arm64 macOS runner (CI matrix).  What the tests found about Apple's classes, all now in ours:
* **NSData**: `description` has no spaces up to 24 bytes, longer: first 16 and last 8 bytes in groups of four, each group followed by a space, then `}`; `hash` is `CFHashBytes` of the first 80 bytes; base64 with both line length options set does not wrap; ranges: `subdataWithRange:` and `getBytes:range:` accept an empty range anywhere, `rangeOfData:options:range:` says "location N exceeds data length" only for an empty range behind the end and "range {..} exceeds" otherwise, `rangeOfData:` with nil says "nil data argument"; mutating calls (`replaceBytesInRange:withBytes:`, `resetBytesInRange:`) accept an empty range anywhere, **extend the data** when the range runs past the end, and say "location N exceeds data length" for a location behind the end; `replaceBytesInRange:withBytes:length:` says "range {..} exceeds" (location text only for an empty range); file errors: EROFS gives NSCocoaErrorDomain 642, ENOENT 260 / 4, EACCES 257 / 513.  `dataWithBytes:NULL length:5` **crashes Apple's Foundation** (not compared).
* **NSDate**: `hash` is CF's double hash (Knuth's 2654435761 times the rounded value, plus the fraction times ULONG_MAX); `description` is "yyyy-MM-dd HH:mm:ss +0000" in UTC, **rounded to milliseconds**, Julian calendar before 1582-10-15, years below 0 as "-0511", **empty text** outside about +-5.8 million years (ICU's calendar range); `earlierDate:`/`laterDate:` return the receiver when `compare:` does not decide (NaN); a nil date argument does not raise.  Apple's tagged-pointer NSDate stores -0.0 as -1.5e-5 (not reproduced: `-0.0` is not tested).
* Not matched, listed by the test as "known difference": base64 **decoding of malformed input** (Apple needs padding and treats '=' as a zero sextet: `AQID====` gives 01020300, `AQ==AQID` gives 010000010203, `AQI` and `AQ` give nil, `AQI==` gives 0102; with the ignore option a non-ASCII string gives empty data).  Well-formed input, with and without the ignore option, matches.
* NSNotification `isEqual:` differed on the x86_64 runner (2 of 2,013 cases): explained in round 3 by a probe.  Apple's answer depends on the OS version, not the architecture: macOS 15.8 answers NO for two notifications with equal name and object and both userInfo nil, macOS 26.7 (the reference) answers YES, as ours.  The test accepts the old answer before macOS 26 (prints KNOWN).  x86_64 job green at this change.
* NSProcessInfo `hostName`: the case of Apple's answer differs by runner (lower case on arm64, the machine's case on x86_64); the test compares case-insensitively.

**Result (arm64 runner, commit 652ae58 of Foundation):** NSData and NSMutableData 205,627 cases, 0 mismatches (+835 known differences of malformed base64 decoding); NSDate 428,957 cases, 0 mismatches; every other differential test 0 mismatches.  The x86_64 runner is in the same CI matrix; its result for this commit is in the CI of the branch (earlier commits: NSDate 428,957 cases, 3 mismatches on nil arguments, since fixed; NSNotification isEqual 2 of 2,013).

Neither class can be put on Apple's class by the interposer (they are class clusters with their own storage, toll-free bridged to CFData and CFDate; Apple's instances are `_NSInlineData`, `__NSTaggedDate` ...).  They are for the real-mode build on pearOS, where our CoreFoundation's `NSClasses.m` bridge classes and these meet.  **Fraction really implemented: 3 more class names (NSData, NSMutableData, NSDate) of the 397 that Apple's Foundation exports; with the earlier ones (NSIndexSet, NSMutableIndexSet, NSAffineTransform, NSUUID, NSAssertionHandler, NSProcessInfo, NSNotification, NSNotificationCenter, NSPropertyListSerialization) 12, about 3 %.  Not yet: NSString family, NSArray, NSDictionary, NSSet, NSNumber, NSURL, NSValue, NSCharacterSet.**

## 7. NSNumber (2026-12-16, round 4 of the icu-cf-foundation stream)

`ours/classes/src/NSNumber.{h,m}` (class `NSNumber : NSValue`, all 15 factories and initialisers, the 15 value getters, `description`, `stringValue`, `descriptionWithLocale:` (nil locale), `compare:`, `isEqualToNumber:`, `isEqual:`, `hash`, `objCType`, `getValue:`, `copy`) and `test/number_diff.m` (60,000 random numbers of the 15 kinds, with edge values, and a second number for `compare:` / `isEqual:`; nil and wrong-class arguments).  Storage is one 64 bit word plus the type letter, not a CFNumber, so it does not call back into CoreFoundation.  First run of the test on macOS 15 found, as Apple's behaviour:
* **Unsigned values are widened**: `numberWithUnsignedChar:` reports `s`, `UnsignedShort` `i`, `UnsignedInt` `q`; `UnsignedLong`, `UnsignedLongLong` and `UnsignedInteger` report `q` and only above `INT64_MAX` `Q`.  An infinite `float` is stored as a double (`d`).
* **`hash` is the CF double hash for every type** (14 hashes as `14 * 2654435761`, a bool `YES` as 2654435761, infinity as 0), not an integer hash.
* **Integer getters of a float or double**: the value is clamped to 64 bits (`INT64_MIN` / `INT64_MAX`) and then cut to the width asked (2.4e20 gives -1 as char, short and int; -3.5e19 gives 0).  `unsignedLongLongValue` (and `unsignedLongValue`, `unsignedIntegerValue`) of a double wraps round instead (2.4146e20 gives 2.4146e20 - 13 * 2^64; a negative value is added to 2^64 as a double, so the result has double precision).
* **`description`**: a double prints with `%.16g`, a float with `%.7g` (not the shortest text that reads back).
The second run (commit "NSNumber: unsigned values widen ...") applies these; see the Foundation repository (workflow foundation-functions-diff, branch wf/foundation-functions) for the count.  Not matched on purpose: `numberWithBool:` returns Apple's shared `kCFBooleanTrue` / `kCFBooleanFalse` (class `__NSCFBoolean`), ours a separate object; tagged-pointer identity; `descriptionWithLocale:` with a real locale; `NSNumber` as `NSDecimalNumber` base; `decimalValue`.

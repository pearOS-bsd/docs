# Find Input Code

Source: `apps/findinputcode`. Original `com.apple.CCE.CIMFindInputCode`.

A 454 x 302 utility window with a text field and columns character, Pinyin, Wubi, Stroke, Structural. The codes are word properties of `libmecabra`: 2 pinyin, 8 Wubixing, 9 Wubi-hua strokes, 13 structural.

Ours loads `/usr/lib/libmecabra.dylib` at run time; without it the table is empty.

Missing: the traditional Chinese window and the original's row colouring.

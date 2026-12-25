# The on-screen volume display

What draws the picture shown when a volume key is pressed, how it is told, and what pearOS does. Measured on
macOS 26.7.2.

## What the Mac does

    key -> BezelServices.loginPlugin (in loginwindow) -> +[OSDManager sharedManager] (OSD.framework)
        -> NSXPCConnection com.apple.SystemBanner -> ControlCenter draws a system banner

`OSDUIHelper` does not draw it on macOS 26; it is the framework's fallback and is not running.

### Which server (`-[OSDManager remoteObjectProxyForGraphicType:]`)

`com.apple.SystemBanner` if all of these hold, else `com.apple.OSDUIHelper`:

1. the feature flag `Solarium/SystemBanners` or `SwiftUI/Solarium` is on;
2. the session dictionary has `kCGSessionLoginDoneKey` true;
3. `com.apple.controlcenter` has no `EnableSystemBanners` = false;
4. the graphic number is in the set `0x3ee379be`.

The first request of a new connection goes to a nil proxy and is lost, for every client. If the service's port
goes away, the framework never connects again in that process.

### Protocol (`OSDUIHelperProtocol`)

| Selector | Type encoding |
|---|---|
| `showImage:onDisplayID:priority:msecUntilFade:` | `v36@0:8q16I24I28I32` |
| `showImage:onDisplayID:priority:msecUntilFade:withText:` | `v44@0:8q16I24I28I32@36` |
| `showImage:onDisplayID:priority:msecUntilFade:filledChiclets:totalChiclets:locked:` | `v48@0:8q16I24I28I32I36I40c44` |
| `showImageAtPath:onDisplayID:priority:msecUntilFade:withText:` | `v44@0:8@16I24I28I32@36` |
| `fadeClassicImageOnDisplay:` | `v20@0:8I16` |
| `showFullScreenImage:onDisplayID:priority:msecToAnimate:` | `v36@0:8q16I24I28I32` |

ControlCenter accepted an ad hoc signed client without entitlements (SIP and AMFI off).

### What the keys send

| Key | Image | msecUntilFade | Chiclets |
|---|---|---|---|
| volume up/down, press and repeat | 23 | 4000 | level x 10000 of 10000 |
| release | image of the press | 1000 | level |
| mute, or level zero | 4 | 4000 / 1000 | 0 |
| the press that unmutes | 5 | 4000 / 1000 | level |

Priority 500, `locked` 0, main display.

### Graphic numbers

1 continuousBrightness, 2 continuousBrightnessAlt, 3 standardDiscreteVolume, 4 standardMuteOn, 5
standardMuteOff, 7 discreteBrightness, 8 discreteBrightnessAlt, 11 standardKeyboardBrightnessDiscrete, 13
...DiscreteSaturated, 16 standardDigitalMuteOn, 17 standardDigitalMuteOff, 21 standardMuteUnsupported, 22
standardVolumeUnsupported, 23 standardContinuousVolume, 25 standardKeyboardBrightnessContinuous, 27
...ContinuousSaturated. 12, 14, 26, 28 and 29 are refused ("Unsupported graphic type").

### The picture

Window 352 x 149 at level 2005, at the top, centred under the Control Center status item. A glass card 290 x 64
at (31, 40): the output's name or "Display" in 13 pt bold, a slider from x 30 to 251 with an icon at each end
and 17 marks. Fade-out about 0.55 s. Every request restarts the timer.

## pearOS

| Part | Where |
|---|---|
| banner, server of `com.apple.SystemBanner` | `apps/controlcenter-cocoa/CCBanner.m` |
| caller | `d/darwin/bezelservices` (same selector and arguments as BezelServices) |
| session dictionary | SkyLight `server/sls_sessctl.c`, request 29016; without it the framework picks `com.apple.OSDUIHelper`, which nobody serves |

Both directions were checked on the Mac VM: Apple's `loginwindow` showed our banner, and our caller's requests
made Apple's ControlCenter log `showOSD` with the expected values.

Missing or not verified:

* The card is drawn without glass: our WindowServer draws translucent pixels above an `NSGlassEffectView` solid.
* The output is named "Sound" because Control Center runs with `CC_NO_SYSTEM_SERVICES` and does not ask
  CoreAudio.
* No key handling for brightness or keyboard backlight.
* `com.apple.SystemBannerService` banners, dragging the slider, keeping the banner under the pointer, the
  fade-in, ink over bright pictures, several displays.
* Tested with `wskey` in a headless WindowServer and a dummy sound device, not with a physical keyboard or an ISO.

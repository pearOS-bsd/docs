# The on-screen volume display

What draws the picture that appears when a volume key is pressed, how it is told, and what pearOS does.  Measured on
macOS 26.7.2 (Mac VM, 1280 x 800), December 2026.

## What the Mac does

```
key -> BezelServices.loginPlugin (in loginwindow) -> +[OSDManager sharedManager] (OSD.framework)
    -> NSXPCConnection com.apple.SystemBanner -> ControlCenter draws a "system banner"
```

`OSDUIHelper` does **not** draw it on macOS 26.  It is the fallback of the framework and is not even running.

### Which server (`-[OSDManager remoteObjectProxyForGraphicType:]`, decompiled)

`com.apple.SystemBanner` when all of these hold, else `com.apple.OSDUIHelper`:

1. the feature flag `Solarium/SystemBanners` or `SwiftUI/Solarium` is on;
2. the session dictionary has `kCGSessionLoginDoneKey` true;
3. `com.apple.controlcenter` has no `EnableSystemBanners` = false;
4. the graphic number is in the set `0x3ee379be`.

The first request of a new connection is sent to a nil proxy and lost (the method returns the proxy it read before it
made the connection).  The same happens to every client, Apple's included: the first key press after a login shows the
banner only at the release.

If the service's port goes away (not merely an interrupted connection), the framework never connects again in that
process.  Found by moving the service between launchd jobs: `loginwindow` showed nothing until the next login.

### The protocol (`OSDUIHelperProtocol`)

| selector | type encoding |
|---|---|
| `showImage:onDisplayID:priority:msecUntilFade:` | `v36@0:8q16I24I28I32` |
| `showImage:onDisplayID:priority:msecUntilFade:withText:` | `v44@0:8q16I24I28I32@36` |
| `showImage:onDisplayID:priority:msecUntilFade:filledChiclets:totalChiclets:locked:` | `v48@0:8q16I24I28I32I36I40c44` |
| `showImageAtPath:onDisplayID:priority:msecUntilFade:withText:` | `v44@0:8@16I24I28I32@36` |
| `fadeClassicImageOnDisplay:` | `v20@0:8I16` |
| `showFullScreenImage:onDisplayID:priority:msecToAnimate:` | `v36@0:8q16I24I28I32` |

ControlCenter accepted an ad hoc signed client without entitlements (on a Mac with SIP and AMFI off).

### What the keys send (`loginwindow`'s log, and dtrace on the selector)

| key | image | msecUntilFade | chiclets |
|---|---|---|---|
| volume up / down, press and repeat | 23 | 4000 | level x 10000, of 10000 |
| release | the image of the press | 1000 | the level |
| mute, or a level of zero | 4 | 4000 / 1000 | 0 |
| the press that unmutes (mute or volume key) | 5 | 4000 / 1000 | the level |

Priority 500, `locked` 0, the display is the main one.

### Graphic numbers (the names ControlCenter prints for them)

1 continuousBrightness, 2 continuousBrightnessAlt, 3 standardDiscreteVolume, 4 standardMuteOn, 5 standardMuteOff,
7 discreteBrightness, 8 discreteBrightnessAlt, 11 standardKeyboardBrightnessDiscrete, 13 ...DiscreteSaturated,
16 standardDigitalMuteOn, 17 standardDigitalMuteOff, 21 standardMuteUnsupported, 22 standardVolumeUnsupported,
23 standardContinuousVolume, 25 standardKeyboardBrightnessContinuous, 27 ...ContinuousSaturated.
12, 14, 26, 28 (disabled keyboard variants) and 29 (custom) are refused: "Unsupported graphic type".

### The picture

Window 352 x 149, level 2005, at the top of the screen, centred under the Control Center status item (kept on the
screen).  Glass card 290 x 64 at (31, 40) in it: the name of the output ("Speakers", the data source's name) or
"Display" in 13 pt bold, a slider from x 30 to 251 of the card with an icon at each end and 17 marks under it.  The
fade-out takes about 0.55 s.  Every request restarts the timer.

## pearOS

| part | where |
|---|---|
| the banner, server of `com.apple.SystemBanner` | `apps/controlcenter-cocoa/CCBanner.m` |
| the caller | `d/darwin/bezelservices` (same selector and arguments as BezelServices) |
| the session dictionary | SkyLight `server/sls_sessctl.c`, request 29016 (without it the framework picks `com.apple.OSDUIHelper`, which nobody serves) |

### Proof of both directions (Mac VM)

1. Apple's caller, our server: Apple's ControlCenter job disabled, ours installed (`mac/install.sh`), reboot; the
   volume keys handled by Apple's `loginwindow` showed our banner.  Nothing under `/System` was changed; the VM disk
   was put back from a snapshot taken before.
2. Our caller, Apple's server: `bs_handle_event` of our agent, fed with key events that were not posted to the system,
   moved the volume and Apple's ControlCenter logged `showOSD` with the expected images, times and values.

### Not done, not verified

* pearOS draws the card without glass: its WindowServer draws translucent pixels above an `NSGlassEffectView` solid
  (the slider's track hid the level).  The Control Center panel may have the same fault; not checked.
* pearOS names the output "Sound": Control Center runs there with `CC_NO_SYSTEM_SERVICES`, so it does not ask CoreAudio.
* Brightness and keyboard backlight pictures: only sent by hand, no key handling exists for them.
* The banner of `com.apple.SystemBannerService` (AirPods, focus, battery), dragging the slider and keeping the banner
  while the pointer is on it.
* The fade-in animation, the light/dark ink over bright pictures, and more than one display.
* `OSDUIHelper` itself (the framework's fallback when `EnableSystemBanners` is false).
* No physical keyboard and no real desktop session on pearOS: `wskey` into a headless WindowServer with a dummy sound
  device.  Not in an ISO build yet.

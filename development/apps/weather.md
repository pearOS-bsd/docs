# Weather (apps/weather, branch feature/weather)

Original: `/System/Applications/Weather.app`, `com.apple.weather` 6.0 (1318), a Mac Catalyst (UIKit) program (WeatherKit, WeatherCore, WeatherUI, GeoServices, CoreLocation). Measured 2026-12-16.

## Measured
* Window 1048 x 640 at (168,80); toolbar only has the Sidebar button (44 x 52 at the top right of the sidebar).
* Sidebar: floating panel 272 x 624 at 8 points from the edges, search field 240 x 36, one card 252 x 96 per location (name, local time, temperature, condition, High, Low), selected card has a white outline.
* Main: heading group (name, temperature 80 pt thin, condition, H/L), Conditions group 654 wide: Hourly Forecast 654 x 145 (with sunrise), 10-Day Forecast 305 x 465, Precipitation map 305 x 305, small panels 145 x 145 (UV Index, Sunrise, Wind, Precipitation, Feels Like, Moon, Visibility, Humidity, Pressure, Averages), "Weather for <place>" footer.
* Menus: Weather (About, Settings…, Reset Identifier…), File (Add Location to List, Close, Close All), Edit (with Search, AutoFill), View (Fahrenheit, Celsius, Precipitation / Temperature / Air Quality / Wind Map, zoom, Go to Current Location, Expand Map, Hide Sidebar, Enter Full Screen), Help (Weather Help).

## Ours
Same frame, sidebar, cards, panels and menu titles in AppKit (apps/weather). Values show `--`.

## Needs a service we do not have
WeatherKit forecasts and the weather map tiles (Apple credentials), location services, the locations store of the original (keys not decoded; we use `LocationNames`), Settings window, weather backgrounds and animations. Units keys: `TemperatureUnit` (ours).

## Differences
Light band under the title bar (system scroll edge effect), flat card gradients, no weather art.

## Verified
Built and run on the Mac VM, compared with screenshots and accessibility frames; software graphics VM (no translucency).

## Update 2026-12-17
Pictures retaken with the vGPU: the light band under the title bar of the software-graphics picture is gone (it was the missing translucency).

## Update 2026-12-17 (no fakes)
The `--` placeholder panels, the invented hourly strip, 10-day list and panels are removed. The window keeps the real sidebar and the location cards (name and local time only) and says "Not implemented" (WeatherKit needs credentials). Adding a location by typing a name is kept as a local list only: it does not look the place up. Apple's offline state was not measured.

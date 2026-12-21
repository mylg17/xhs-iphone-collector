# Compatibility

## Verified configuration

- iPhone XR (iPhone11,8), iOS 18.7.9
- macOS 26.6.2 (Apple silicon), Xcode 27.2
- Appium 4.0.2, appium-xcuitest-driver 13.8.6
- Xiaohongshu iOS app (winter 2026 version)
- Paid Apple Developer team (WDA signed for ~1 year)

Also verified configuration:

- iPhone 7 (iPhone9,1), iOS 15.8.8
- macOS 26.6.2, Xcode 26.2 (17C52) with the iOS 26.3.1 Simulator platform component
- Appium 4.0.2, appium-xcuitest-driver 13.8.6

Note: Xcode 27 only supports on-device debugging on iOS 17 and later, while
Xcode 26 supports iOS 15 and later. Keep an Xcode 26 copy (`Xcode26.app`) when
you need iOS 15/16 devices and point `DEVELOPER_DIR` at it for the Appium
server / `scripts/build_wda.sh`.

## Other iPhones / iOS versions

| Device / OS | Works? | Notes |
|---|---|---|
| iPhone 6s or later, iOS 15–18 | Yes | iOS 16+ requires Developer Mode (Settings → Privacy & Security); Xcode 26/27 officially supports on-device debugging only on iOS 15 and later |
| iPhone 11 or later, iOS 26 | Yes | Same WDA route; also an option to use a CoreDevice-based agent (not included here) |
| iPhone XR / XS / XS Max | Yes (WDA) | Stuck on iOS 18; new iOS 26-only tools won't run on them |
| iOS < 15 | Not with this Mac setup | Needs an older Xcode that macOS 26 can't run |
| iPad (iPadOS 15+) | Partially | XCUITest supports iPad but the layout differs; re-check element labels and coordinates |
| Android | No | This code is iOS-only; Android needs adb + UIAutomator/Appium or similar |

## Porting notes

- Coordinates in `xhs/flows.py` are fractions of the screen size, so they adapt
  to most iPhone resolutions; still verify the search icon / back button /
  author name / bottom-tab positions on a new device.
- Update `XHS_UDID` / `XHS_DEVICE_NAME` and re-enable Developer Mode + trust on
  the new device. The device is registered automatically to the team with
  `-allowProvisioningDeviceRegistration`.
- App updates can rename accessibility labels; re-dump the page source and
  adjust `xhs/parse.py` / `xhs/flows.py` if `parse_cards` returns nothing.

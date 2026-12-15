# Case study: building this (sanitized)

This project was built end-to-end on an iPhone XR (iOS 18.7.9) + macOS 26 +
Xcode 27.2. The chronological gotchas might save you an afternoon.

## Routes that were rejected first

| Route | Why not |
|---|---|
| Reverse-engineered web API client | Sensitive to risk control; goal was App-level human-like interaction |
| iPhone Mirroring (Continuity) | Requires Mac and iPhone to be signed in with the **same** iCloud account |
| CoreDevice-style iPhone agent (iOS 26+ only) | iPhone XR can't run iOS 26 (A13+ required) |
| Jailbreak / root | Not available on iOS 18.7.9 (A12), and not needed for WDA |

## What had to be fixed along the way

1. **Disk**: Xcode 27 App Store package is ~10 GB, expands to ~15 GB, peak ~25 GB.
   Free that first.
2. **App Store**: if the account region differs from the deep link (`cn` vs `us`),
   downloads fail with `AMSErrorDomain Failed to fetch area identifiers`.
   Open the matching storefront URL.
3. **Xcode license / first launch**: needs `sudo xcodebuild -license accept` and
   `sudo xcodebuild -runFirstLaunch` (Mac admin password — not the phone's).
4. **Developer account**: add the Apple ID in Xcode Settings → Apple Accounts so
   Xcode can fetch provisioning profiles.
5. **Certificate trust**: if a development certificate has custom "Always Trust"
   settings in the user keychain domain, Xcode fails with
   `Invalid trust settings`. Export trust settings, remove that cert entry,
   import back.
6. **PLA**: accept the latest Program License Agreement at developer.apple.com
   or signing fails.
7. **Device registration**: pass `-allowProvisioningDeviceRegistration` so the
   device UDID is added to the team automatically.
8. **Developer Mode** (iOS 16+): Settings → Privacy & Security → Developer Mode,
   reboot, confirm. Without it the build destination times out as "not available".
9. **WDA first launch**: the first Appium session fails until the phone trusts
   the developer certificate under Settings → General → VPN & Device Management.
   Tapping the `WebDriverAgentRunner-Runner` icon once makes that menu appear.
10. **Session timeout**: Appium's default 60 s idle timeout kills the session;
    `session.py` sets `appium:newCommandTimeout` to 3600.
11. **Xiaohongshu specifics**:
    - First launch shows a minor-mode dialog that isn't in the accessibility tree
      → coordinate tap.
    - The search field is `XCUIElementTypeTextView`, not a text field.
    - Card containers are `Cell`/`Image`/`Other` elements with static texts and a
      numeric like button; parse by innermost container.
    - Comment text is rendered by Flutter and missing from the tree → Vision OCR.
    - `zh-Hans` OCR only works with `recognitionLevel=0` (fast).
    - Fast tapping mis-opens notes while lists are still settling → verify the
      opened note's body matches the card title before accepting it.

## Result

`search`, note detail + comments, `author`, and `feed` flows all produced
correct data in live runs. Black-box testing found one crash on empty page XML
when the session was killed mid-run; it now reports a readable error and retries.

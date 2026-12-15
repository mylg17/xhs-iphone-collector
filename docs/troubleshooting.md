# Troubleshooting

## Xcode says the license is not agreed
```bash
sudo xcodebuild -license accept
sudo xcodebuild -runFirstLaunch
```
`sudo` asks for the **Mac** admin password, not the phone's.

## "Invalid trust settings" when signing
A certificate had custom "Always Trust" settings in the user keychain domain.
Export the user-domain trust settings, remove the entry for
`Apple Development: ...`, and import back:

```bash
security trust-settings-export /tmp/trust.plist
# edit trustList in the plist (plistlib) to drop the cert SHA-1 entry
security trust-settings-import /tmp/trust.plist
```

## "Program License Agreement" (PLA) error
Sign in to https://developer.apple.com/account with the team's Apple ID and
accept the latest agreement. Re-run the build afterwards.

## Device not registered in the developer account
Add `-allowProvisioningDeviceRegistration` (scripts/build_wda.sh already has it)
or register the UDID manually in the developer portal.

## "Developer Mode disabled"
On iOS 16+ enable Settings → Privacy & Security → Developer Mode, reboot, then
confirm. The toggle appears after the device has been connected to Xcode once.

## App fails to launch: "Developer App Certificate is not trusted"
Tap the newly installed `WebDriverAgentRunner-Runner` icon once, then go to
Settings → General → VPN & Device Management → Developer App → trust
`Apple Development: ...`.

## Session dies after ~60 seconds
Pass `appium:newCommandTimeout` (the bundled `session.py` uses 3600).

## "读取手机页面失败 ... XML 解析失败"
The Appium session is gone, the phone is locked, or WDA stopped. Unlock the
phone, restart Appium, and run `python3 session.py` again.

## OCR returns garbage / no Chinese
Vision only supports `zh-Hans` at recognition level 0 (fast). Make sure
`XHS_OCR_PYTHON` points to a Python with `pyobjc-framework-Vision` installed.

## First launch shows a "未成年人模式" dialog
It is not in the accessibility tree. Tap the dismiss button on the phone once
(or the flow's `go_home` may need a manual tap the first time).

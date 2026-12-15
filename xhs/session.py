"""Create an Appium session with WebDriverAgent signing settings from env."""
import argparse
import json
import os

from . import config, driver


def build_caps():
    config.require_session_env()
    return {
        "platformName": "iOS",
        "appium:automationName": "XCUITest",
        "appium:udid": config.UDID,
        "appium:deviceName": config.DEVICE_NAME,
        "appium:xcodeOrgId": config.XCODE_ORG_ID,
        "appium:xcodeSigningId": config.XCODE_SIGNING_ID,
        "appium:updatedWDABundleId": config.WDA_BUNDLE_ID,
        "appium:noReset": True,
        "appium:newCommandTimeout": 3600,
        "appium:useNewWDA": False,
        # give Xcode time to download device support / start WDA
        "appium:wdaLaunchTimeout": 600000,
        "appium:wdaConnectionTimeout": 600000,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--show-xcode-log", action="store_true",
                    help="also print xcodebuild output (debugging)")
    ap.add_argument("--timeout", type=int, default=900)
    a = ap.parse_args()
    caps = build_caps()
    if a.show_xcode_log:
        caps["appium:showXcodeLog"] = True
    os.makedirs(config.STATE_DIR, exist_ok=True)
    res = driver.create_session(caps, timeout=a.timeout)
    v = res.get("value")
    if not isinstance(v, dict) or not v.get("sessionId"):
        print(json.dumps(res, ensure_ascii=False)[:1500])
        raise SystemExit(1)
    sid = v["sessionId"]
    with open(config.SESSION_FILE, "w") as f:
        f.write(sid)
    print("SESSION_ID:", sid)


if __name__ == "__main__":
    main()

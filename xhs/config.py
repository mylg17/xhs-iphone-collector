"""All configuration comes from environment variables (see .env.example)."""
import os
import sys

APPIUM_URL = os.environ.get("APPIUM_URL", "http://127.0.0.1:4723").rstrip("/")
UDID = os.environ.get("XHS_UDID", "")
DEVICE_NAME = os.environ.get("XHS_DEVICE_NAME", "")
XCODE_ORG_ID = os.environ.get("XHS_XCODE_ORG_ID", "")
XCODE_SIGNING_ID = os.environ.get("XHS_XCODE_SIGNING_ID", "Apple Development")
WDA_BUNDLE_ID = os.environ.get("XHS_WDA_BUNDLE_ID", "com.example.wda.runner")
APP_BUNDLE_ID = os.environ.get("XHS_APP_BUNDLE_ID", "com.xingin.discover")

DATA_DIR = os.environ.get("XHS_DATA_DIR") or os.path.expanduser("~/xhs-data")
STATE_DIR = os.environ.get("XHS_STATE_DIR") or os.path.expanduser("~/.xhs-agent")
SESSION_FILE = os.path.join(STATE_DIR, "session_id")

# Path to a python interpreter that has pyobjc (Vision/Quartz) installed.
# Defaults to the current interpreter.
OCR_PYTHON = os.environ.get("XHS_OCR_PYTHON") or sys.executable

PAUSE_MIN = float(os.environ.get("XHS_PAUSE_MIN", "1.1"))
PAUSE_MAX = float(os.environ.get("XHS_PAUSE_MAX", "2.2"))


def require_session_env():
    missing = [k for k, v in {
        "XHS_UDID": UDID,
        "XHS_DEVICE_NAME": DEVICE_NAME,
        "XHS_XCODE_ORG_ID": XCODE_ORG_ID,
        "XHS_WDA_BUNDLE_ID": WDA_BUNDLE_ID,
    }.items() if not v]
    if missing:
        raise RuntimeError(
            "缺少环境变量: " + ", ".join(missing)
            + "。请参考 .env.example 设置后再运行。"
        )

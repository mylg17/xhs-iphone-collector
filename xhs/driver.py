"""Minimal Appium/WebDriver HTTP client (no external deps)."""
import base64
import json
import os
import urllib.error
import urllib.request

from . import config


def _session_id():
    sid = os.environ.get("XHS_SESSION_ID", "").strip()
    if sid:
        return sid
    path = config.SESSION_FILE
    if os.path.exists(path):
        s = open(path).read().strip()
        if s:
            return s
    raise RuntimeError(
        "没有会话 ID。先运行 `python3 session.py` 建立 Appium 会话。"
    )


def request(method, path, payload=None, timeout=180):
    url = config.APPIUM_URL + path
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(
        url, data=data, method=method,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        return {"http_error": e.code, "body": e.read().decode(errors="replace")[:2000]}
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        return {"transport_error": f"{type(e).__name__}: {e}"}


def cmd(method, sub, payload=None, timeout=180):
    return request(method, f"/session/{_session_id()}{sub}", payload, timeout)


def create_session(caps, timeout=900):
    return request("POST", "/session", {"capabilities": {"alwaysMatch": caps}}, timeout)


def delete_session(sid=None, timeout=60):
    sid = sid or _session_id()
    return request("DELETE", f"/session/{sid}", None, timeout)


def launch(app_id=None):
    return cmd("POST", "/appium/device/activate_app",
               {"appId": app_id or config.APP_BUNDLE_ID})


def page_source():
    return cmd("GET", "/source").get("value")


def screenshot(path):
    r = cmd("GET", "/screenshot")
    v = r.get("value")
    if not v:
        raise RuntimeError(f"截图失败: {str(r)[:200]}")
    with open(path, "wb") as f:
        f.write(base64.b64decode(v))
    return path

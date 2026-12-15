"""Human-like touch primitives (randomized timing, eased swipes)."""
import random
import time

from . import config, driver


def _pause(a=None, b=None):
    time.sleep(random.uniform(
        config.PAUSE_MIN if a is None else a,
        config.PAUSE_MAX if b is None else b,
    ))


def _w3c(actions, timeout=60):
    return driver.cmd("POST", "/actions", {"actions": actions}, timeout)


def _pointer(seq, pointer_id="finger1", ptype="touch"):
    return {"type": "pointer", "id": pointer_id,
            "parameters": {"pointerType": ptype}, "actions": seq}


def tap(x, y, hold=(60, 140)):
    seq = [
        {"type": "pointerMove", "duration": 0, "x": round(x), "y": round(y)},
        {"type": "pointerDown", "button": 0},
        {"type": "pause", "duration": random.randint(*hold)},
        {"type": "pointerUp", "button": 0},
    ]
    r = _w3c([_pointer(seq)])
    time.sleep(random.uniform(0.15, 0.35))
    return r


def swipe(x1, y1, x2, y2, duration=None, steps=12):
    if duration is None:
        duration = random.randint(350, 700)
    seq = [{"type": "pointerMove", "duration": 0, "x": round(x1), "y": round(y1)},
           {"type": "pointerDown", "button": 0}]
    for i in range(1, steps + 1):
        t = i / steps
        e = 1 - (1 - t) ** 2          # ease-out: fast start, slow end
        seq.append({
            "type": "pointerMove",
            "duration": int(duration / steps),
            "x": round(x1 + (x2 - x1) * e),
            "y": round(y1 + (y2 - y1) * e),
        })
    seq.append({"type": "pointerUp", "button": 0})
    r = _w3c([_pointer(seq)])
    time.sleep(random.uniform(0.15, 0.35))
    return r


def screen_size():
    r = driver.cmd("GET", "/window/rect")
    v = r.get("value") or {}
    return float(v.get("width", 414)), float(v.get("height", 896))


def scroll_up(amount=0.6, x=None):
    """swipe up -> see content below. amount is a fraction of screen height."""
    w, h = screen_size()
    x = w / 2 if x is None else x
    y1 = h * 0.78
    y2 = y1 - h * amount * 0.8
    return swipe(x, y1, x, y2)


def scroll_down(amount=0.6, x=None):
    w, h = screen_size()
    x = w / 2 if x is None else x
    y1 = h * 0.30
    y2 = y1 + h * amount * 0.8
    return swipe(x, y1, x, y2)

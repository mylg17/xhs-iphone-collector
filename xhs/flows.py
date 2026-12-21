"""High-level UI flows for the Xiaohongshu app (iOS)."""
import json
import os
import random
import re
import time
import xml.etree.ElementTree as ET

from . import config, driver, human, parse

# All coordinates are fractions of the screen so other iPhone sizes mostly work.
F = {
    "back": (0.070, 0.085),
    "search_icon": (0.928, 0.081),
    "search_submit": (0.886, 0.083),
    "author_name": (0.314, 0.085),
    "home_tab": (0.099, 0.938),
    "hot_tab": (0.486, 0.081),
    "dismiss_sheet": (0.500, 0.134),
    "dismiss_keyboard": (0.500, 0.335),
}


def _p(fx, fy):
    w, h = human.screen_size()
    return w * fx, h * fy


def tap_frac(name):
    fx, fy = F[name]
    x, y = _p(fx, fy)
    return human.tap(x, y)


def pause(a=None, b=None):
    time.sleep(random.uniform(
        config.PAUSE_MIN if a is None else a,
        config.PAUSE_MAX if b is None else b,
    ))


def long_pause():
    time.sleep(random.uniform(1.5, 3.5))


def source_root(retries=2):
    last = ""
    for i in range(retries + 1):
        r = driver.cmd("GET", "/source")
        v = r.get("value")
        if isinstance(v, str) and v.strip().startswith("<"):
            try:
                return ET.fromstring(v), v
            except ET.ParseError as e:
                last = f"XML 解析失败: {e}"
        else:
            last = json.dumps(r, ensure_ascii=False)[:200]
        if i < retries:
            time.sleep(1.2)
    raise RuntimeError(
        "读取手机页面失败（设备可能锁屏、Appium 会话已断开或 WDA 已停止）：" + last
    )


def _find(label, tag="XCUIElementTypeButton"):
    r = driver.cmd("POST", "/element", {
        "using": "xpath", "value": f'//{tag}[@label="{label}"]'})
    v = r.get("value")
    return v.get("ELEMENT") if isinstance(v, dict) else None


def _click_el(eid):
    return driver.cmd("POST", f"/element/{eid}/click", {})


def labels_of(root):
    return [el.attrib.get("label", "") for el in root.iter()]


def back():
    eid = _find("返回")
    if eid:
        _click_el(eid)
    else:
        tap_frac("back")
    pause()


def go_home(max_steps=12):
    """Activate the app, dismiss overlays and tap back until the feed shows."""
    driver.launch()
    time.sleep(random.uniform(1.5, 2.5))
    for _ in range(max_steps):
        root, _ = source_root()
        labs = labels_of(root)
        if {"关注", "发现", "同城"} <= set(labs):
            return True
        if any("分享至" in l for l in labs):
            tap_frac("dismiss_sheet")
            time.sleep(0.8)
            continue
        if "返回" in labs:
            eid = _find("返回")
            if eid:
                _click_el(eid)
            else:
                tap_frac("back")
        else:
            tap_frac("back")
        time.sleep(random.uniform(1.0, 1.8))
    return False


def open_search():
    tap_frac("search_icon")
    time.sleep(random.uniform(1.4, 2.0))


def type_keyword(kw):
    r = driver.cmd("POST", "/element", {
        "using": "xpath", "value": "//XCUIElementTypeTextView"})
    eid = (r.get("value") or {}).get("ELEMENT") if isinstance(r.get("value"), dict) else None
    if not eid:
        raise RuntimeError("搜索框没找到，可能还停在首页")
    driver.cmd("POST", f"/element/{eid}/clear", {})
    driver.cmd("POST", f"/element/{eid}/value", {"text": kw, "value": list(kw)})
    time.sleep(random.uniform(0.6, 1.2))


def submit_search():
    eid = _find("搜索")
    if eid:
        _click_el(eid)
    else:
        tap_frac("search_submit")
    time.sleep(random.uniform(2.2, 3.2))


def collect_cards(pages=2):
    seen, all_cards = {}, []
    for i in range(pages + 1):
        root, _ = source_root()
        for c in parse.parse_cards(root):
            k = (c["title"], c["author"])
            if k not in seen:
                seen[k] = c
                all_cards.append(c)
        if i < pages:
            human.scroll_up(random.uniform(0.55, 0.8))
            time.sleep(random.uniform(1.6, 2.6))
    return all_cards


def collect_current_list(pages, kind, extra=None):
    seen, rows = {}, []
    for i in range(pages + 1):
        root, _ = source_root()
        for c in parse.parse_cards(root):
            k = (c["title"], c["author"])
            if k in seen:
                continue
            seen[k] = c
            row = {"kind": kind, "title": c["title"], "author": c["author"],
                   "likes": c["likes"], "date": c["date"]}
            if extra:
                row.update(extra)
            rows.append(row)
        if i < pages:
            human.scroll_up(random.uniform(0.55, 0.8))
            time.sleep(random.uniform(1.6, 2.8))
    return rows, list(seen.values())


def _comment_header_y():
    root, _ = source_root()
    for el in root.iter():
        if re.search(r"共\s*\d+\s*条评论", el.attrib.get("label", "")):
            return root, parse.rect(el)[1]
    return root, None


def _comment_usernames(root):
    names = set()
    for el in root.iter():
        if not el.tag.endswith("Button"):
            continue
        lab = el.attrib.get("label", "")
        if not lab or parse.NUM_RE.match(lab.strip()):
            continue
        if lab.startswith("展开") or lab in ("返回", "关注", "搜索", "点赞", "收藏", "评论"):
            continue
        names.add(lab)
    return names


def read_comments(max_scrolls=3):
    """Currently on a note detail page. Scroll to comments, then OCR them."""
    from .ocr import ocr_image
    comments, seen = [], set()
    for _ in range(max_scrolls + 3):
        root, hy = _comment_header_y()
        if hy is not None:
            break
        human.scroll_up(random.uniform(0.5, 0.75))
        time.sleep(random.uniform(1.4, 2.2))
    else:
        return comments

    _, screen_h = human.screen_size()
    tmp = os.path.join(config.STATE_DIR, "ocr_tmp.png")
    os.makedirs(config.STATE_DIR, exist_ok=True)
    for s in range(max_scrolls + 1):
        root, hy = _comment_header_y()
        usernames = _comment_usernames(root)
        top_limit = 0.88
        if hy is not None:
            top_limit = max(0.12, 1 - (hy + 26) / screen_h)
        driver.screenshot(tmp)
        for ln in ocr_image(tmp):
            t = ln["text"].strip()
            if ln["y"] > top_limit or ln["y"] < 0.10:
                continue
            if not t or len(t) < 2 or ln["conf"] < 0.5:
                continue
            if t in usernames or "回复" in t:
                continue
            if re.match(r"^\d{1,2}-\d{1,2}", t):
                continue
            if re.match(r"^(共\s*\d+\s*条评论|留下你的想法吧|说点什么|展开\s*\d+\s*条回复|作者|回复|赞|赞过)$", t):
                continue
            if re.match(r"^[\d.]+[万wkK]?$", t):
                continue
            if t in ("说点什么...", "说点什么⋯", "说点什么…"):
                continue
            if t not in seen:
                seen.add(t)
                comments.append({"text": t, "y": round(ln["y"], 3)})
        if s < max_scrolls:
            human.scroll_up(random.uniform(0.5, 0.75))
            time.sleep(random.uniform(1.4, 2.2))
    return comments


def read_note(max_scrolls=3):
    """Read note detail; on devices where the image fills the screen the body
    appears only after scrolling down, so scroll until 笔记正文 is in the tree."""
    root, _ = source_root()
    d = parse.parse_note_detail(root)
    for _ in range(max_scrolls):
        if d.get("body"):
            break
        human.scroll_up(random.uniform(0.45, 0.65))
        time.sleep(random.uniform(1.3, 2.0))
        root, _ = source_root()
        d = parse.parse_note_detail(root)
    return d


def try_open_note(card):
    """Tap a card, wait for detail, verify it is the same note."""
    x, y, w, h = card["rect"]
    human.tap(x + w / 2, y + min(h * 0.35, 120))
    time.sleep(random.uniform(2.4, 3.6))
    d = read_note()
    body = d.get("body") or ""
    head = card["title"][:6]
    ok = bool(body) and (head in body or card["title"][:12] in body)
    if ok and card["author"] and d.get("author") and card["author"] != d.get("author"):
        ok = False
    return d if ok else None


def save_jsonl(rows, name):
    os.makedirs(config.DATA_DIR, exist_ok=True)
    path = os.path.join(config.DATA_DIR, f"{name}.jsonl")
    with open(path, "a", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return path

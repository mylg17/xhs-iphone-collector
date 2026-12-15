"""Parse Xiaohongshu UI hierarchy XML (no device access needed)."""
import re
import xml.etree.ElementTree as ET

DATE_RE = re.compile(
    r"^(\d{4}-\d{2}-\d{2}|\d{1,2}-\d{1,2}|\d+天前|\d+小时前|\d+分钟前|昨天|前天|\d+月\d{1,2}日)$"
)
NUM_RE = re.compile(r"^\d[\d,.]*(万|w|W|k|K)?$")


def rect(el):
    a = el.attrib
    try:
        return (float(a.get("x", 0)), float(a.get("y", 0)),
                float(a.get("width", 0)), float(a.get("height", 0)))
    except (TypeError, ValueError):
        return 0.0, 0.0, 0.0, 0.0


def _texts(el, tag):
    return [(c.attrib.get("label", ""), rect(c))
            for c in el.iter()
            if c.tag.endswith(tag) and c.attrib.get("label")]


def parse_cards(root):
    """Extract note cards visible on the current screen.

    Works for the feed, search results, hashtag and author pages.
    Each item: title, author, likes, date, cx, cy, rect.
    """
    cands = []
    for el in root.iter():
        if not el.tag.endswith(("Cell", "Image", "Other")):
            continue
        x, y, w, h = rect(el)
        if w < 90 or h < 80:
            continue
        texts = _texts(el, "StaticText")
        btns = _texts(el, "Button")
        if len(texts) < 2 or not btns:
            continue
        cands.append((el, x, y, w, h, texts, btns))

    out = []
    for i, (el, x, y, w, h, texts, btns) in enumerate(cands):
        nums = [b for b in btns if NUM_RE.match(b[0].strip())]
        if not nums:
            continue
        # keep only innermost containers
        if any(
            j != i
            and x2 >= x - 1 and y2 >= y - 1
            and x2 + w2 <= x + w + 1 and y2 + h2 <= y + h + 1
            and (w2, h2) != (w, h)
            for j, (_, x2, y2, w2, h2, _, _) in enumerate(cands)
        ):
            continue
        labels = [(t, r) for t, r in texts if t.strip()]
        if not labels:
            continue
        title_el = max(labels, key=lambda t: len(t[0]))
        title = title_el[0].strip()
        rest = [t for t in labels if t is not title_el]
        date = next((t.strip() for t, _ in rest if DATE_RE.match(t.strip())), "")
        author = next(
            (t.strip() for t, _ in rest
             if not DATE_RE.match(t.strip()) and t.strip() != title),
            "",
        )
        out.append({
            "title": title, "author": author, "likes": nums[0][0],
            "date": date, "cx": round(x + w / 2, 1), "cy": round(y + h / 2, 1),
            "rect": [x, y, w, h],
        })

    seen, res = set(), []
    for c in out:
        k = (c["title"], c["author"])
        if k in seen:
            continue
        seen.add(k)
        res.append(c)
    return res


def parse_note_detail(root):
    """Parse the note detail page (accessibility tree only)."""
    d = {}
    for el in root.iter():
        lab = el.attrib.get("label", "")
        if lab == "笔记正文":
            d["body"] = el.attrib.get("value", "")
        if lab in ("点赞", "收藏", "评论"):
            d[lab] = el.attrib.get("value", "")
    texts = [c.attrib.get("label", "") for c in root.iter()
             if c.tag.endswith("StaticText") and c.attrib.get("label")]
    d["author"] = texts[0] if texts else ""
    for t in texts:
        if re.match(r"^\d{1,2}月\d{1,2}日$", t):
            d["date"] = t
            break
    for el in root.iter():
        m = re.search(r"共\s*(\d+)\s*条评论", el.attrib.get("label", ""))
        if m:
            d["comment_count"] = m.group(1)
            break
    return d


def parse_profile(root):
    """Parse author profile page basic fields."""
    p = {}
    for el in root.iter():
        lab = el.attrib.get("label", "")
        if lab.startswith("小红书号"):
            p["xhs_id"] = lab.split("：", 1)[-1].strip()
        elif lab.startswith("IP"):
            p["ip"] = lab.split("：", 1)[-1].strip()
        elif lab in ("粉丝", "获赞与收藏", "关注"):
            p.setdefault("stats", []).append(lab)
    return p


def parse_source(xml_text):
    return ET.fromstring(xml_text)

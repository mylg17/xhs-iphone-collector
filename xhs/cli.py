#!/usr/bin/env python3
"""CLI for the Xiaohongshu iPhone collector."""
import argparse
import random
import sys
import time

from . import config, driver, flows, human, parse

APP = config.APP_BUNDLE_ID


def cmd_feed(args):
    flows.go_home()
    rows, _ = flows.collect_current_list(args.pages, "feed")
    path = flows.save_jsonl(rows, "feed")
    print(f"[feed] {len(rows)} cards -> {path}")


def cmd_search(args):
    flows.go_home()
    flows.open_search()
    flows.type_keyword(args.keyword)
    flows.submit_search()
    time.sleep(random.uniform(1.2, 2.0))
    rows, cards = flows.collect_current_list(
        args.pages, "search", {"keyword": args.keyword})
    path = flows.save_jsonl(rows, "search")
    print(f"[search] {args.keyword}: {len(rows)} cards -> {path}")
    if not args.notes:
        return
    for _ in range(int(args.pages) + 1):
        human.scroll_down(0.75)
        time.sleep(random.uniform(0.8, 1.3))
    opened, done, attempts = 0, set(), 0
    while opened < args.notes and attempts < args.notes * 5 + 5:
        attempts += 1
        root, _ = flows.source_root()
        visible = parse.parse_cards(root)
        cand = next((c for c in visible
                     if (c["title"], c["author"]) not in done), None)
        if not cand:
            human.scroll_up(random.uniform(0.55, 0.8))
            time.sleep(random.uniform(1.5, 2.4))
            continue
        done.add((cand["title"], cand["author"]))
        flows.long_pause()
        note = flows.try_open_note(cand)
        if not note:
            flows.back()
            continue
        row = {"kind": "note", "keyword": args.keyword,
               "list_title": cand["title"], "list_author": cand["author"], **note}
        if args.comments:
            row["comments"] = flows.read_comments(args.comment_scrolls)
        flows.save_jsonl([row], "notes")
        opened += 1
        print(f"[note {opened}/{args.notes}] {note.get('author')} | "
              f"赞{note.get('点赞')} 藏{note.get('收藏')} 评{note.get('评论')} | "
              f"{len(row.get('comments', []))} comments")
        flows.back()


def cmd_hot(args):
    flows.go_home()
    eid = flows._find("热点", tag="XCUIElementTypeStaticText")
    if eid:
        flows._click_el(eid)
    else:
        flows.tap_frac("hot_tab")
    time.sleep(random.uniform(2.2, 3.2))
    rows, _ = flows.collect_current_list(args.pages, "hot")
    path = flows.save_jsonl(rows, "hot")
    print(f"[hot] {len(rows)} cards -> {path}")


def cmd_author(args):
    """Must be called while a note detail page is open."""
    root, _ = flows.source_root()
    name = None
    for el in root.iter():
        if el.tag.endswith("StaticText"):
            a = el.attrib
            if a.get("label") and float(a.get("y", 999)) < 100:
                name = a["label"]
                break
    if not name:
        print("没找到作者名，请先打开一条笔记", file=sys.stderr)
        return
    flows.tap_frac("author_name")
    time.sleep(random.uniform(2.4, 3.6))
    prof = {"kind": "profile", "name": name, **parse.parse_profile(flows.source_root()[0])}
    flows.save_jsonl([prof], "profiles")
    rows, _ = flows.collect_current_list(args.pages, "author_notes", {"author": name})
    path = flows.save_jsonl(rows, "author_notes")
    print(f"[author] {name}: {len(rows)} notes -> {path}")
    flows.back()


def cmd_launch(args):
    print(driver.launch())


def main():
    ap = argparse.ArgumentParser(prog="xhs")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("feed", help="collect the home discovery feed")
    p.add_argument("--pages", type=int, default=2)
    p.set_defaults(f=cmd_feed)

    p = sub.add_parser("search", help="search a keyword; optionally open notes and OCR comments")
    p.add_argument("keyword")
    p.add_argument("--pages", type=int, default=2)
    p.add_argument("--notes", type=int, default=0)
    p.add_argument("--comments", action="store_true")
    p.add_argument("--comment-scrolls", type=int, default=2)
    p.set_defaults(f=cmd_search)

    p = sub.add_parser("hot", help="collect the trending tab")
    p.add_argument("--pages", type=int, default=2)
    p.set_defaults(f=cmd_hot)

    p = sub.add_parser("author", help="open the author profile from a note detail page")
    p.add_argument("--pages", type=int, default=2)
    p.set_defaults(f=cmd_author)

    p = sub.add_parser("home", help="go back to the discovery feed")
    p.set_defaults(f=lambda a: print("home:", flows.go_home()))

    p = sub.add_parser("launch", help="activate the Xiaohongshu app")
    p.set_defaults(f=cmd_launch)

    a = ap.parse_args()
    try:
        a.f(a)
    except RuntimeError as e:
        print(f"[错误] {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
